import { act, renderHook } from '@testing-library/react';
import { beforeEach, expect, it, vi } from 'vitest';
import { api, getToken, request, screeningOptions, setToken } from '../src/services/api.js';
import { clearScreeningKey, readDrafts, screeningKey, writeDrafts } from '../src/services/drafts.js';
import { completionEvent, pageName, setUsageEnabled, trackUsage, usageEnabled } from '../src/services/usage.js';
import { buildScoreBreakdown, getMatchedSkillsForQuote, getSkillsForCriterion } from '../src/utils/scoring.js';

/** Build a small HTTP-shaped response; all requests stay in this process. */
function response(payload = {}, status = 200, extra = {}) {
  return { ok: status < 400, status, headers: new Headers({ 'content-type': 'application/json', ...extra }),
    json: async () => payload, text: async () => String(payload), blob: async () => new Blob(['PDF']) };
}
beforeEach(() => { fetch.mockResolvedValue(response()); });

it('request encodes JSON, preserves form uploads and maps backend validation details', async () => {
  setToken(' test-token '); expect(getToken()).toBe('test-token');
  await request('/jobs', { method: 'POST', body: { title: 'AI' } });
  expect(fetch).toHaveBeenCalledWith('/api/v1/jobs', expect.objectContaining({ body: '{"title":"AI"}',
    headers: expect.objectContaining({ Authorization: 'Bearer test-token', 'Content-Type': 'application/json' }) }));
  const form = new FormData(); await request('/resumes/upload', { method: 'POST', body: form });
  expect(fetch.mock.lastCall[1].body).toBe(form);
  fetch.mockResolvedValue(response({ detail: [{ msg: 'Invalid field' }] }, 422));
  await expect(request('/jobs')).rejects.toThrow('Invalid field');
  fetch.mockResolvedValue(response({ detail: { message: 'Quota', code: 'LIMIT' } }, 429, { 'retry-after': '12' }));
  await expect(request('/jobs')).rejects.toMatchObject({ code: 'LIMIT', status: 429, retryAfterMs: 12000 });
  setToken(''); expect(getToken()).toBe('');
});

it('auth failures expire only the current session and 204 stays null', async () => {
  setToken('session'); const expired = vi.fn(); window.addEventListener('auth-expired', expired);
  fetch.mockResolvedValue(response({ detail: 'Expired' }, 401));
  await expect(request('/jobs')).rejects.toThrow('Expired'); expect(expired).toHaveBeenCalledTimes(1);
  await expect(request('/auth/login')).rejects.toThrow('Expired'); expect(expired).toHaveBeenCalledTimes(1);
  fetch.mockResolvedValue(response(null, 204)); expect(await request('/jobs')).toBeNull();
  window.removeEventListener('auth-expired', expired);
});

const contracts = [
  ['jobs', [], '/jobs', 'GET'], ['saveJob', [{ title: 'AI' }], '/jobs', 'POST'],
  ['saveJob', [{ title: 'AI' }, 'j'], '/jobs/j', 'PUT'], ['uploadJob', [new FormData()], '/jobs/upload', 'POST'],
  ['jobStatus', ['j', 'CLOSED'], '/jobs/j/status', 'PATCH'], ['deleteJob', ['j'], '/jobs/j', 'DELETE'],
  ['candidates', ['j'], '/jobs/j/candidates', 'GET'], ['results', [], '/results/applications', 'GET'],
  ['analyze', ['j'], '/jobs/j/analyze', 'POST'], ['criteria', ['j'], '/jobs/j/criteria', 'GET'],
  ['confirmCriteria', ['j', {}], '/jobs/j/criteria', 'POST'], ['weights', ['j', {}], '/jobs/j/weights', 'PUT'],
  ['upload', [new FormData()], '/resumes/upload', 'POST'], ['preflightResume', [new File(['x'], 'cv.pdf')], '/resumes/preflight', 'POST'],
  ['importDrive', [{}], '/resumes/import-drive', 'POST'], ['checkResumes', [{}], '/resumes/check', 'POST'],
  ['pipeline', ['a', 'key'], '/applications/a/pipeline', 'POST'], ['detail', ['a'], '/applications/a/screening', 'GET'],
  ['review', ['a', 'Python/SQL', 'accepted', 'note'], '/applications/a/criteria/Python%2FSQL/review', 'POST'],
  ['decision', ['a', 'REJECT', 'note'], '/applications/a/decision', 'POST'], ['interviews', ['a'], '/applications/a/interviews', 'GET'],
  ['generateInterviews', ['a'], '/applications/a/interviews/generate', 'POST'], ['refreshInterviews', ['a'], '/applications/a/interviews/refresh', 'POST'],
  ['scoreInterview', ['q', 4, 'evidence'], '/interviews/q/score', 'PUT'], ['variant', ['q'], '/interviews/q/variant', 'POST'],
  ['scorecard', ['a'], '/applications/a/scorecard', 'GET'], ['library', [], '/resumes/library?limit=100&offset=0', 'GET'],
  ['removeFromLibrary', ['c'], '/resumes/library/c', 'DELETE'], ['pool', [], '/talent-pool', 'GET'],
  ['recommendations', ['j'], '/jds/j/recommendations', 'GET'], ['attach', ['j', 'r'], '/jobs/j/applications', 'POST'],
  ['detachApplication', ['a'], '/applications/a', 'DELETE'], ['forwardApplication', ['a', 'note'], '/applications/a/forward', 'POST'],
  ['managerDecision', ['a', 'REJECTED', 'note'], '/applications/a/manager-decision', 'POST'],
  ['managerInsights', [], '/manager-insights/summary', 'GET'], ['syncManagerInsights', [], '/manager-insights/sync', 'POST'],
  ['jobManagerGuidelines', ['j'], '/manager-insights/jobs/j', 'GET'], ['readManagerFeedback', ['a', 'n'], '/applications/a/manager-feedback/read', 'POST'],
];

it.each(contracts)('%s uses its documented API route and verb', async (method, args, path, verb) => {
  await api[method](...args);
  expect(fetch).toHaveBeenCalledWith(`/api/v1${path}`, expect.objectContaining({ method: verb }));
  if (method === 'pipeline') expect(JSON.parse(fetch.mock.lastCall[1].body)).toEqual(screeningOptions);
});

it('batch stream joins split JSON lines and reports every event before completion', async () => {
  const events = [{ type: 'progress', application_id: 'a' }, { type: 'complete', completed: 1 }];
  const bytes = new TextEncoder().encode(events.map(item => JSON.stringify(item)).join('\n'));
  const body = new ReadableStream({ start(controller) { controller.enqueue(bytes.slice(0, 7)); controller.enqueue(bytes.slice(7)); controller.close(); } });
  fetch.mockResolvedValue({ ...response(), body }); const progress = vi.fn();
  expect(await api.batchScreen('j', ['a'], progress)).toEqual(events[1]);
  expect(progress.mock.calls.map(([event]) => event)).toEqual(events);
  expect(JSON.parse(fetch.mock.lastCall[1].body)).toMatchObject({ concurrency: 3, embed: true });
});

it.each([['fatal', 'Stop batch'], ['progress', 'Luồng chấm điểm kết thúc']])('batch %s does not turn an incomplete run into success', async (type, message) => {
  const body = new ReadableStream({ start(controller) { controller.enqueue(new TextEncoder().encode(JSON.stringify({ type, error: 'Stop batch' }))); controller.close(); } });
  fetch.mockResolvedValue({ ...response(), body });
  await expect(api.batchScreen('j', ['a'])).rejects.toThrow(message);
});

it('batch HTTP errors and original document errors retain the failure', async () => {
  fetch.mockResolvedValue(response({ detail: 'Not authorized' }, 401));
  await expect(api.batchScreen('j', [])).rejects.toMatchObject({ status: 401 });
  await expect(api.resumeBlob('drive/id')).rejects.toThrow('Không mở được CV gốc (401)');
  fetch.mockResolvedValue(response()); await expect(api.resumeBlob('drive/id')).resolves.toBeInstanceOf(Blob);
  expect(fetch.mock.lastCall[0]).toContain('drive%2Fid');
});

it('IndexedDB drafts round-trip, empty scopes stay empty, and idempotency changes only with inputs', async () => {
  const key = crypto.randomUUID(); expect(await readDrafts(key)).toEqual([]);
  await writeDrafts(key, [{ id: 'cv', status: 'ready', source: 'drive', url: 'https://drive.google.com/file/d/example/view' }]);
  expect(await readDrafts(key)).toMatchObject([{ id: 'cv', status: 'ready' }]);
  const job = { id: 'j', body: 'Python' }; const original = screeningKey(job, 'a');
  expect(screeningKey(job, 'a')).toBe(original);
  expect(screeningKey({ ...job, body: 'Python and SQL' }, 'a')).not.toBe(original);
  clearScreeningKey('a'); expect(sessionStorage.getItem('recruit-react-run:a')).toBeNull();
});

it('analytics is opt-in, sends no document content and fails without blocking the UI', async () => {
  expect(usageEnabled()).toBe(false); await trackUsage('page_view'); expect(fetch).not.toHaveBeenCalled();
  setUsageEnabled(true); sessionStorage.setItem('recruit-studio-session', 'test-token');
  await trackUsage('active_time', 30);
  const body = JSON.parse(fetch.mock.lastCall[1].body);
  expect(Object.keys(body).sort()).toEqual(['active_seconds', 'event_id', 'event_name', 'page_name', 'session_id']);
  expect(body.active_seconds).toBe(30);
  fetch.mockRejectedValue(new Error('Offline')); expect(await trackUsage('page_view')).toBe(false);
  expect(completionEvent('/jobs', 'POST')).toBe('job_saved'); expect(completionEvent('/jobs', 'DELETE')).toBeNull();
});

it('score breakdown keeps unknown skills distinct and never labels experience with an unrelated skill', () => {
  const skills = [{ requirement: 'Python', candidate_skill: 'Python', matched: true }, { requirement: 'SQL', matched: false, required: false }];
  expect(getMatchedSkillsForQuote('Built Python APIs', skills)).toEqual([skills[0]]);
  expect(getSkillsForCriterion({ key: 'preferred_projects' }, skills)).toEqual([skills[1]]);
  expect(getSkillsForCriterion({ key: 'relevant_experience' }, skills)).toEqual([]);
  const breakdown = buildScoreBreakdown({ fit_score: 50, adjusted_score: 44, criteria: [{ key: 'required_skills', score: 50, weight: 1, quote: 'Python' }], skill_assessments: skills });
  expect(breakdown).toMatchObject({ valid: true, sum: 50, adjustment: -6, reconciles: true });
  expect(buildScoreBreakdown({})).toMatchObject({ valid: false, items: [] });
});
