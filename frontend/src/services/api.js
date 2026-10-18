import { completionEvent, trackUsage } from './usage.js';
const TOKEN_KEY = 'recruit-studio-session';
export const screeningOptions = Object.freeze({ embed: true, use_embeddings: true, enhance_with_llm: true });
export const getToken = () => { try { return sessionStorage.getItem(TOKEN_KEY) || ''; } catch { return ''; } };
export const setToken = value => value ? sessionStorage.setItem(TOKEN_KEY, value.trim()) : sessionStorage.removeItem(TOKEN_KEY);
export async function request(path, { method = 'GET', body, headers = {}, signal } = {}) {
  const token = getToken();
  const isForm = body instanceof FormData;
  const response = await fetch(`/api/v1${path}`, {
    method, headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body && !isForm ? { 'Content-Type': 'application/json' } : {}), ...headers },
    body: body == null ? undefined : isForm ? body : JSON.stringify(body),
    signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(method === 'GET' ? 30000 : 180000)]) : AbortSignal.timeout(method === 'GET' ? 30000 : 180000),
  });
  const payload = response.status === 204 ? null : response.headers.get('content-type')?.includes('application/json') ? await response.json() : await response.text();
  if (!response.ok) {
    if (token === getToken() && (response.status === 401 || (response.status === 403 && path === '/auth/me')) && !['/auth/login', '/auth/register'].includes(path)) window.dispatchEvent(new Event('auth-expired'));
    const detail = payload?.detail ?? payload;
    const message = typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(item => item.msg).join(' · ') : detail?.message || `Yêu cầu thất bại (${response.status}).`;
    const error = new Error(message); error.status = response.status;
    error.code = typeof detail === 'object' ? detail?.code : undefined;
    const retryAfter = response.headers.get('retry-after');
    if (retryAfter != null) {
      const seconds = Number(retryAfter);
      const milliseconds = Number.isFinite(seconds) ? seconds * 1000 : Date.parse(retryAfter) - Date.now();
      if (Number.isFinite(milliseconds)) error.retryAfterMs = Math.max(0, milliseconds);
    }
    throw error;
  }
  const event = completionEvent(path, method);
  if (event && response.status !== 202) void trackUsage(event);
  return payload;
}

async function streamBatch(path, body, onEvent, signal) {
  const token = getToken();
  const timeout = AbortSignal.timeout(15 * 60 * 1000);
  const response = await fetch(`/api/v1${path}`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  });
  if (!response.ok) {
    if (token === getToken() && response.status === 401) window.dispatchEvent(new Event('auth-expired'));
    const payload = response.headers.get('content-type')?.includes('application/json') ? await response.json() : await response.text();
    const detail = payload?.detail ?? payload;
    const error = new Error(typeof detail === 'string' ? detail : detail?.message || `Yêu cầu thất bại (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  if (!response.body) throw new Error('Trình duyệt không hỗ trợ nhận tiến độ chấm điểm.');
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let summary = null;
  function consume(line) {
    if (!line.trim()) return;
    const event = JSON.parse(line);
    onEvent?.(event);
    if (event.type === 'fatal') throw new Error(event.error || 'Không thể chạy chấm điểm hàng loạt.');
    if (event.type === 'complete') summary = event;
  }
  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';
    lines.forEach(consume);
    if (done) break;
  }
  consume(buffer);
  if (!summary) throw new Error('Luồng chấm điểm kết thúc mà không có kết quả tổng hợp.');
  return summary;
}
export const api = {
  jobs: signal => request('/jobs', { signal }),
  saveJob: (job, id) => request(id ? `/jobs/${id}` : '/jobs', { method: id ? 'PUT' : 'POST', body: job }),
  uploadJob: form => request('/jobs/upload', { method: 'POST', body: form }),
  jobStatus: (id, status) => request(`/jobs/${id}/status`, { method: 'PATCH', body: { status } }),
  deleteJob: id => request(`/jobs/${id}`, { method: 'DELETE' }),
  candidates: (id, signal) => request(`/jobs/${id}/candidates`, { signal }),
  results: signal => request('/results/applications', { signal }),
  analyze: id => request(`/jobs/${id}/analyze`, { method: 'POST' }),
  criteria: id => request(`/jobs/${id}/criteria`),
  confirmCriteria: (id, body) => request(`/jobs/${id}/criteria`, { method: 'POST', body }),
  weights: (id, body) => request(`/jobs/${id}/weights`, { method: 'PUT', body }),
  upload: (form, signal) => request('/resumes/upload', { method: 'POST', body: form, signal }),
  preflightResume: async file => {
    const form = new FormData(); form.append('file', file);
    for (let attempt = 0; ; attempt++) {
      try { return await request('/resumes/preflight', { method: 'POST', body: form }); }
      catch (error) {
        if (error.status !== 429 || attempt >= 3) throw error;
        // Retry only this read-only check, preserving all backend safety limits.
        const delay = Math.max(1000, error.retryAfterMs ?? 5000 * (attempt + 1));
        if (delay > 60000) throw error;
        await new Promise(resolve => setTimeout(resolve, delay + Math.random() * 250));
      }
    }
  },
  importDrive: (body, signal) => request('/resumes/import-drive', { method: 'POST', body, signal }),
  checkResumes: body => request('/resumes/check', { method: 'POST', body }),
  resumeBlob: async driveId => {
    const response = await fetch(`/api/v1/resumes/stream/${encodeURIComponent(driveId)}`, {
      headers: { Authorization: `Bearer ${getToken()}` }, signal: AbortSignal.timeout(30000),
    });
    if (!response.ok) throw new Error(`Không mở được CV gốc (${response.status}).`);
    return response.blob();
  },
  // Document vectors ground the LLM explanation; skill matching uses separate vectors.
  pipeline: (id, key) => request(`/applications/${id}/pipeline`, { method: 'POST', headers: { 'Idempotency-Key': key }, body: screeningOptions }),
  batchScreen: (jobId, applicationIds, onEvent, signal) => streamBatch(`/jobs/${jobId}/screening/batch`, {
    application_ids: applicationIds, concurrency: 3, ...screeningOptions,
  }, onEvent, signal),
  detail: id => request(`/applications/${id}/screening`),
  review: (id, key, review, note) => request(`/applications/${id}/criteria/${encodeURIComponent(key)}/review`, { method: 'POST', body: { review, note } }),
  decision: (id, status, reason) => request(`/applications/${id}/decision`, { method: 'POST', body: { status, reason, reason_category: status === 'REJECT' ? 'OTHER' : null } }),
  interviews: id => request(`/applications/${id}/interviews`),
  generateInterviews: id => request(`/applications/${id}/interviews/generate`, { method: 'POST' }),
  refreshInterviews: id => request(`/applications/${id}/interviews/refresh`, { method: 'POST' }),
  scoreInterview: (id, score, notes, evaluationEvidence) => request(`/interviews/${id}/score`, { method: 'PUT', body: { score, notes, ...(evaluationEvidence ? { evaluation_evidence: evaluationEvidence } : {}) } }),
  variant: id => request(`/interviews/${id}/variant`, { method: 'POST' }),
  scorecard: id => request(`/applications/${id}/scorecard`),
  library: (offset = 0, signal) => request(`/resumes/library?limit=100&offset=${offset}`, { signal }),
  removeFromLibrary: id => request(`/resumes/library/${id}`, { method: 'DELETE' }),
  pool: signal => request('/talent-pool', { signal }),
  recommendations: (id, signal) => request(`/jds/${id}/recommendations`, { signal }),
  attach: (id, resume_id) => request(`/jobs/${id}/applications`, { method: 'POST', body: { resume_id } }),
  detachApplication: id => request(`/applications/${id}`, { method: 'DELETE' }),
  forwardApplication: (id, notes) => request(`/applications/${id}/forward`, { method: 'POST', body: { notes } }),
  managerDecision: (id, decision, notes, rejectionReasons = [], rationale = null) => request(`/applications/${id}/manager-decision`, { method: 'POST', body: { decision, notes, rejection_reasons: rejectionReasons, ...(rationale ? { rationale } : {}) } }),
  managerInsights: signal => request('/manager-insights/summary', { signal }),
  syncManagerInsights: () => request('/manager-insights/sync', { method: 'POST' }),
  jobManagerGuidelines: (jobId, signal) => request(`/manager-insights/jobs/${jobId}`, { signal }),
  readManagerFeedback: (id, notificationId) => request(`/applications/${id}/manager-feedback/read`, { method: 'POST', body: { notification_id: notificationId } }),
};
