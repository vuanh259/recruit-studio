import { act, renderHook, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, expect, it, vi } from 'vitest';
import { api } from '../src/services/api.js';
import { makeCandidate, makeJob } from './fixtures.js';
import { WorkspaceProvider, useWorkspace } from '../src/context/WorkspaceContext.jsx';

const state = vi.hoisted(() => ({ user: null }));
vi.mock('../src/context/AuthContext.jsx', () => ({ useAuth: () => ({ user: state.user }) }));
vi.mock('../src/services/api.js', async original => {
  const actual = await original();
  return { ...actual, api: Object.fromEntries(Object.keys(actual.api).map(key => [key, vi.fn()])) };
});
beforeEach(() => {
  state.user = { id: 'hr', role: 'RECRUITER' };
  api.jobs.mockResolvedValue([makeJob()]); api.candidates.mockResolvedValue([makeCandidate()]);
  api.results.mockResolvedValue([makeCandidate()]);
});

/** Mount the real provider and wait for both job and candidate requests. */
async function workspace(path = '/candidates') {
  const hook = renderHook(useWorkspace, { wrapper: ({ children }) => <MemoryRouter initialEntries={[path]}><WorkspaceProvider>{children}</WorkspaceProvider></MemoryRouter> });
  await waitFor(() => expect(hook.result.current.loading).toBe(false));
  await waitFor(() => expect(hook.result.current.job?.id).toBe('job-1'));
  return hook;
}

it('loads scoped candidates and keeps selection in the URL', async () => {
  const { result } = await workspace();
  await waitFor(() => expect(result.current.candidates).toHaveLength(1));
  await act(async () => result.current.selectJob('all'));
  await waitFor(() => expect(api.results).toHaveBeenCalled());
  expect(result.current.job.title).toBe('Tất cả đợt tuyển');
});

it('job save/upload/status/delete update the provider and send the right service payloads', async () => {
  const { result } = await workspace(); api.saveJob.mockResolvedValue(makeJob({ title: 'Updated' }));
  await act(async () => result.current.saveJob({ title: 'Updated' }, 'job-1'));
  expect(api.saveJob).toHaveBeenCalledWith({ title: 'Updated' }, 'job-1');
  api.uploadJob.mockResolvedValue(makeJob());
  await act(async () => result.current.uploadJob('Uploaded JD', new File(['PDF'], 'jd.pdf')));
  expect(api.uploadJob.mock.calls[0][0].get('title')).toBe('Uploaded JD');
  await act(async () => result.current.changeJobStatus('job-1', 'CLOSED'));
  expect(api.jobStatus).toHaveBeenCalledWith('job-1', 'CLOSED');
  await act(async () => result.current.deleteJob('job-1'));
  expect(api.deleteJob).toHaveBeenCalledWith('job-1');
});

it('criteria are confirmed with their weights and pending embedding is not claimed ready', async () => {
  const { result } = await workspace(); api.criteria.mockResolvedValue({ confirmed: true });
  expect(await result.current.loadCriteria()).toEqual({ confirmed: true });
  await result.current.analyze(); expect(api.analyze).toHaveBeenCalledWith('job-1');
  api.confirmCriteria.mockResolvedValue({ embedding_status: 'pending' });
  await act(async () => result.current.confirmCriteria({ required_skills: ['Python'] }, { required_skills: 1 }));
  expect(api.weights).toHaveBeenCalledWith('job-1', { required_skills: 1 });
  expect(result.current.notice).toContain('chuẩn bị lại JD');
});

it('recruiter decision, evidence review, interview updates and feedback acknowledgements stay scoped', async () => {
  const { result } = await workspace(); const candidate = makeCandidate({ manager_feedback_notification_id: 'n1' });
  api.decision.mockResolvedValue({ old_status: 'PENDING', new_status: 'SHORTLIST' });
  await act(async () => result.current.decision(candidate, 'SHORTLIST', 'Verified'));
  expect(api.decision).toHaveBeenCalledWith('app-1', 'SHORTLIST', 'Verified');
  api.review.mockResolvedValue({ adjusted_score: 80 });
  await act(async () => result.current.review(candidate, { key: 'Python' }, 'accepted', 'Evidence'));
  expect(api.review).toHaveBeenCalledWith('app-1', 'Python', 'accepted', 'Evidence');
  await act(async () => result.current.updateInterviewScore('app-1', [{ score: 4 }, { score: null }]));
  expect(result.current.candidates[0].interview_score).toBe(4);
  api.readManagerFeedback.mockResolvedValue({ read_at: 'now' });
  await act(async () => result.current.readManagerFeedback(candidate));
  expect(api.readManagerFeedback).toHaveBeenCalledWith('app-1', 'n1');
  await result.current.detail(candidate); expect(api.detail).toHaveBeenCalledWith('app-1');
});

it('CV attach/detach and forwarding use saved identities and preserve recipient metadata', async () => {
  const { result } = await workspace(); const candidate = makeCandidate();
  await act(async () => result.current.attachResume(candidate));
  expect(api.attach).toHaveBeenCalledWith('job-1', 'resume-1');
  api.forwardApplication.mockResolvedValue({ forwarded_to_user_id: 'hm', recipient_name: 'Manager' });
  await act(async () => result.current.forwardApplication(candidate, 'Verify'));
  expect(result.current.candidates[0].recipient_name).toBe('Manager');
  await act(async () => result.current.detachCandidate(candidate));
  expect(api.detachApplication).toHaveBeenCalledWith('app-1');
});

it('upload and Drive import stay distinct, and a non-completed pipeline is rejected', async () => {
  const { result } = await workspace();
  await result.current.uploadResume({ source: 'drive', url: 'https://drive.google.com/file/d/testid/view' });
  expect(api.importDrive).toHaveBeenCalledWith(expect.objectContaining({ job_id: 'job-1' }), undefined);
  await result.current.uploadResume({ source: 'file', file: new File(['PDF'], 'cv.pdf') });
  expect(api.upload.mock.calls[0][0].get('job_id')).toBe('job-1');
  api.pipeline.mockResolvedValue({ status: 'FAILED' });
  await expect(result.current.screen(makeCandidate(), 'key')).rejects.toThrow('Pipeline chưa hoàn tất');
});

it('concurrent re-score clicks share one in-flight operation and success releases the lock', async () => {
  const { result } = await workspace(); let finish;
  api.pipeline.mockImplementation(() => new Promise(resolve => { finish = resolve; }));
  let first; await act(async () => { first = result.current.rescreenCandidate(makeCandidate()); });
  expect(result.current.rescreeningIds).toEqual(['app-1']);
  await act(async () => expect(await result.current.rescreenCandidate(makeCandidate())).toBeNull());
  expect(api.pipeline).toHaveBeenCalledTimes(1);
  await act(async () => { finish({ status: 'COMPLETED' }); await first; });
  expect(result.current.rescreeningIds).toEqual([]);
});

it('HM grouping and sender filters use results scope, and decisions use the HM endpoint', async () => {
  state.user.role = 'HIRING_MANAGER';
  api.results.mockResolvedValue([makeCandidate({ sender_id: 's1', sender_email: 'one@example.test' }),
    makeCandidate({ application_id: 'other', job_id: 'other', sender_email: 'two@example.test' })]);
  const { result } = await workspace();
  await waitFor(() => expect(result.current.campaignCandidates).toHaveLength(1));
  expect(api.candidates).not.toHaveBeenCalled();
  await act(async () => result.current.setSenderFilter('absent'));
  expect(result.current.candidates).toHaveLength(0);
  api.managerDecision.mockResolvedValue({ recruiter_status: 'SHORTLIST', manager_decision: 'ACCEPTED' });
  await act(async () => result.current.decision(makeCandidate(), 'SHORTLIST', 'Confirmed', []));
  expect(api.managerDecision).toHaveBeenCalledWith('app-1', 'ACCEPTED', 'Confirmed', [], null);
});

it('guest workspace never fetches recruitment data and missing provider fails explicitly', async () => {
  state.user = null;
  const hook = renderHook(useWorkspace, { wrapper: ({ children }) => <MemoryRouter><WorkspaceProvider>{children}</WorkspaceProvider></MemoryRouter> });
  expect(hook.result.current.connected).toBe(false); expect(api.jobs).not.toHaveBeenCalled();
  await expect(hook.result.current.analyze()).rejects.toThrow('Chọn JD');
  await expect(hook.result.current.uploadResume({ source: 'file' })).rejects.toThrow('Chọn một đợt tuyển');
  vi.spyOn(console, 'error').mockImplementation(() => {});
  expect(() => renderHook(useWorkspace)).toThrow('WorkspaceProvider is missing');
});
