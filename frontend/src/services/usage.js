// Opt-in only. Never capture page queries, text, documents or clipboard contents.
const KEY = 'hirebrief-usage-opt-in';
const PAGES = new Set(['dashboard', 'jds', 'workflow', 'candidates', 'approved', 'results', 'pool', 'usage']);
export const usageEnabled = () => { try { return localStorage.getItem(KEY) === 'yes'; } catch { return false; } };
export function setUsageEnabled(value) { localStorage.setItem(KEY, value ? 'yes' : 'no'); window.dispatchEvent(new Event('usage-consent')); }
export function pageName() { const name = location.pathname.split('/')[1]; return PAGES.has(name) ? name : 'unknown'; }
export async function trackUsage(event_name, active_seconds = 0) {
  if (!usageEnabled()) return;
  try {
    const token = sessionStorage.getItem('recruit-studio-session');
    if (!token) return;
    let session_id = sessionStorage.getItem('hirebrief-usage-session');
    if (!session_id) { session_id = crypto.randomUUID(); sessionStorage.setItem('hirebrief-usage-session', session_id); }
    const response = await fetch('/api/v1/analytics/usage/events', { method: 'POST',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ event_id: crypto.randomUUID(), session_id, event_name,
        page_name: pageName(), active_seconds }), signal: AbortSignal.timeout(5000) });
    return response.ok;
  } catch { return false; /* Analytics must never interrupt recruiting. */ }
}

export function completionEvent(path, method) {
  if (method === 'GET') return /\/applications\/[^/]+\/screening$/.test(path) ? 'evidence_opened' : null;
  const rules = [
    [/^\/jobs(?:\/[^/]+)?$/, 'job_saved'], [/^\/jobs\/[^/]+\/criteria$/, 'criteria_confirmed'],
    [/^\/resumes\/(upload|import-drive)$/, 'resume_uploaded'],
    [/\/applications\/[^/]+\/pipeline$/, 'screening_completed'],
    [/\/criteria\/[^/]+\/review$/, 'evidence_reviewed'],
    [/\/interviews\/(generate|refresh)$/, 'interview_generated'],
    [/^\/interviews\/[^/]+\/score$/, 'interview_scored'],
    [/\/applications\/[^/]+\/forward$/, 'application_forwarded'],
    [/\/applications\/[^/]+\/manager-decision$/, 'manager_decided'],
    [/\/manager-feedback\/read$/, 'feedback_read'],
  ];
  if (method === 'DELETE') return null;
  return rules.find(([pattern]) => pattern.test(path))?.[1] || null;
}
