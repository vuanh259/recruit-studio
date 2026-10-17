import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { api } from '../services/api.js';
import { candidateStatus } from '../utils/candidateStatus.js';
import { getSenderKey, getSenderOptions } from '../utils/workspaceFilters.js';

import { useAuth } from './AuthContext.jsx';

const WorkspaceContext = createContext(null);

import { getCampaignLabel, groupJobsByOriginalJd } from '../utils/jobGrouping.js';


export function WorkspaceProvider({ children }) {
  const { user } = useAuth();
  const routerLocation = useLocation();
  const navigate = useNavigate();
  const isHiringManager = user?.role === 'HIRING_MANAGER';
  const connected = Boolean(user);
  const [liveJobs, setLiveJobs] = useState([]);
  const [liveCandidates, setLiveCandidates] = useState([]);
  const [selectedId, setSelectedId] = useState(() => new URLSearchParams(location.search).get('jd') || '');
  const [senderFilter, setSenderFilter] = useState(() => new URLSearchParams(location.search).get('sender') || 'all');
  const [revision, setRevision] = useState(0);
  const [jobsLoading, setJobsLoading] = useState(false);
  const [candidatesLoading, setCandidatesLoading] = useState(false);
  const [loadedCandidateScope, setLoadedCandidateScope] = useState('');
  const loading = jobsLoading || candidatesLoading;
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [settingsOpen, setSettingsOpen] = useState(false);
  const refresh = useCallback(() => setRevision(value => value + 1), []);
  const jobs = useMemo(() => liveJobs.map(item => ({ ...item, label: getCampaignLabel(item, liveJobs) })), [liveJobs]);

  const jobGroups = useMemo(() => {
    if (!isHiringManager) return [];
    return groupJobsByOriginalJd(liveJobs);
  }, [isHiringManager, liveJobs]);

  const job = useMemo(() => {
    if (routerLocation.pathname !== '/workflow' && selectedId === 'all') {
      return {
        id: 'all',
        title: 'Tất cả đợt tuyển',
        label: 'Tất cả đợt tuyển',
        status: 'ALL',
        jobIds: liveJobs.map(j => j.id),
      };
    }
    if (isHiringManager && jobGroups.length > 0) {
      const found = jobGroups.find(g => g.id === selectedId || g.jobIds.includes(selectedId)) || jobGroups[0];
      return {
        ...found.primaryJob,
        id: found.id,
        title: found.title,
        label: found.label,
        jobIds: found.jobIds,
      };
    }
    const selected = liveJobs.find(item => item.id === selectedId) || liveJobs[0];
    return selected ? { ...selected, label: getCampaignLabel(selected, liveJobs) } : null;
  }, [selectedId, isHiringManager, jobGroups, liveJobs, routerLocation.pathname]);

  const selectJob = useCallback(id => {
    setSelectedId(id);
    const next = new URLSearchParams(routerLocation.search);
    if (id) next.set('jd', id); else next.delete('jd');
    navigate({ pathname: routerLocation.pathname, search: next.toString() }, { replace: true });
  }, [navigate, routerLocation.pathname, routerLocation.search]);

  useEffect(() => {
    const requested = new URLSearchParams(routerLocation.search).get('jd');
    if (routerLocation.pathname === '/results' || routerLocation.pathname === '/pool') return;
    if (requested === 'all' && routerLocation.pathname === '/workflow') {
      // List filters are not valid job identifiers for editing or screening.
      if (liveJobs.length) selectJob(liveJobs[0].id);
    } else if (requested && (requested === 'all' || liveJobs.some(row => row.id === requested))) {
      setSelectedId(requested);
    }
  }, [routerLocation.pathname, routerLocation.search, isHiringManager, liveJobs, selectJob]);

  useEffect(() => {
    if (!notice) return undefined;
    const timer = setTimeout(() => setNotice(''), 4500);
    return () => clearTimeout(timer);
  }, [notice]);

  useEffect(() => {
    if (!connected) {
      setLiveJobs([]);
      setJobsLoading(false);
      return undefined;
    }
    const controller = new AbortController();
    setJobsLoading(true);
    setError('');
    api.jobs(controller.signal)
      .then(rows => {
        if (controller.signal.aborted) return;
        setLiveJobs(rows);
        setSelectedId(current => (current === 'all' || rows.some(item => item.id === current)) ? current : rows[0]?.id || '');
      })
      .catch(err => { if (!controller.signal.aborted) setError(err.message); })
      .finally(() => { if (!controller.signal.aborted) setJobsLoading(false); });
    return () => controller.abort();
  }, [connected, user?.id, isHiringManager, revision]);

  // HM campaigns share one dataset: changing the selected group only filters locally.
  const candidateScope = (isHiringManager || job?.id === 'all') ? 'all' : job?.id;
  // True until candidates for the currently selected scope have arrived, so the list never shows empty while loading.
  const candidatesPending = Boolean(candidateScope) && connected
    && (candidatesLoading || loadedCandidateScope !== `${user?.id}:${candidateScope}`);
  const lastCandidateScope = useRef('');
  useEffect(() => {
    if (!connected || !candidateScope) {
      setLiveCandidates([]);
      setCandidatesLoading(false);
      setLoadedCandidateScope('');
      lastCandidateScope.current = '';
      return undefined;
    }
    const scope = `${user?.id}:${candidateScope}`;
    if (lastCandidateScope.current !== scope) setLiveCandidates([]);
    lastCandidateScope.current = scope;
    const controller = new AbortController();
    setCandidatesLoading(true);
    const fetchPromise = candidateScope === 'all'
      ? api.results(controller.signal)
      : api.candidates(candidateScope, controller.signal);
    fetchPromise
      .then(rows => {
        if (!controller.signal.aborted) setLiveCandidates(rows || []);
      })
      .catch(err => { if (!controller.signal.aborted) setError(err.message); })
      .finally(() => {
        if (controller.signal.aborted) return;
        setLoadedCandidateScope(scope);
        setCandidatesLoading(false);
      });
    return () => controller.abort();
  }, [connected, user?.id, candidateScope, revision]);

  // Candidates for the currently selected campaign/group (matching original JD across HRs)
  const campaignCandidates = useMemo(() => {
    if (!isHiringManager) {
      return liveCandidates;
    }
    if (!job || job.id === 'all') {
      return liveCandidates;
    }
    const targetJobIds = new Set(job.jobIds || [job.id]);
    return liveCandidates.filter(c => targetJobIds.has(c.job_id));
  }, [isHiringManager, liveCandidates, job]);

  // Keep the current sender selectable even when this campaign has no matching rows.
  const senderOptions = useMemo(() => getSenderOptions(campaignCandidates, liveCandidates, senderFilter),
    [campaignCandidates, liveCandidates, senderFilter]);

  // Final filtered candidate list based on campaign and selected sender
  const candidates = useMemo(() => {
    if (!isHiringManager) {
      return liveCandidates;
    }
    if (!senderFilter || senderFilter === 'all') {
      return campaignCandidates;
    }
    return campaignCandidates.filter(c =>
      getSenderKey(c) === senderFilter
    );
  }, [isHiringManager, liveCandidates, campaignCandidates, senderFilter]);

  async function saveJob(payload, id) {
    const result = await api.saveJob(payload, id);
    setLiveJobs(rows => [result, ...rows.filter(row => row.id !== result.id)]);
    selectJob(result.id);
    refresh();
    setNotice(id ? 'Đã cập nhật JD.' : 'Đã tạo đợt tuyển mới.');
    return result;
  }

  async function uploadJob(title, file) {
    const form = new FormData();
    form.append('title', title);
    form.append('file', file);
    const result = await api.uploadJob(form);
    setLiveJobs(rows => [result, ...rows.filter(row => row.id !== result.id)]);
    selectJob(result.id);
    refresh();
    setNotice('Đã tạo JD từ tệp.');
    return result;
  }

  async function changeJobStatus(id, status) {
    await api.jobStatus(id, status);
    refresh();
    setNotice('Đã cập nhật trạng thái đợt tuyển.');
  }

  async function deleteJob(id) {
    await api.deleteJob(id);
    if (selectedId === id) setSelectedId('');
    refresh();
    setNotice('Đã xóa JD.');
  }

  async function loadCriteria() {
    if (!job || job.id === 'all') return { confirmed: false, criteria: {} };
    return api.criteria(job.id);
  }

  async function analyze() {
    if (!job || job.id === 'all') throw new Error('Chọn JD trước khi phân tích.');
    return api.analyze(job.id);
  }

  function requireJob() {
    if (!job || job.id === 'all') throw new Error('Chọn một đợt tuyển cụ thể trước khi tiếp tục.');
    return job.id;
  }

  async function confirmCriteria(criteria, weights) {
    requireJob();
    await api.weights(job.id, weights);
    const confirmation = await api.confirmCriteria(job.id, criteria);
    refresh();
    setNotice(confirmation.embedding_status === 'pending'
      ? 'Đã xác nhận tiêu chí. Hệ thống sẽ chuẩn bị lại JD khi sàng lọc CV.'
      : 'Đã xác nhận tiêu chí và chuẩn bị JD để sàng lọc CV.');
  }

  async function decision(candidate, status, reason, rejectionReasons = [], rationale = null) {
    if (user?.role === 'HIRING_MANAGER') {
      const decisionType = status === 'SHORTLIST' ? 'ACCEPTED' : 'REJECTED';
      const result = await api.managerDecision(candidate.application_id, decisionType, reason, rejectionReasons, rationale);
      setLiveCandidates(rows => rows.map(row => row.application_id === candidate.application_id
        ? { ...row, recruiter_status: result.recruiter_status, manager_decision: result.manager_decision, manager_notes: result.manager_notes } : row));
      refresh();
      setNotice(result.evidence_warnings?.length ? 'Đã lưu quyết định của HM; căn cứ vẫn còn nội dung cần xác minh.' : 'Đã lưu quyết định đánh giá của Hiring Manager.');
      return result;
    }
    const result = await api.decision(candidate.application_id, status, reason);
    setLiveCandidates(rows => rows.map(row => row.application_id === candidate.application_id
      ? { ...row, recruiter_status: result.new_status } : row));
    const countField = { PENDING: 'pending_count', SHORTLIST: 'approved_count', REJECT: 'rejected_count' };
    const previous = countField[candidateStatus(result.old_status)];
    const next = countField[candidateStatus(result.new_status)];
    if (previous !== next) setLiveJobs(rows => rows.map(row => row.id === candidate.job_id ? {
      ...row,
      [previous]: Math.max(0, (row[previous] || 0) - 1),
      [next]: (row[next] || 0) + 1,
    } : row));
    setNotice('Đã lưu quyết định của recruiter.');
    return result;
  }

  async function readManagerFeedback(candidate) {
    const notificationId = candidate.manager_feedback_notification_id;
    if (!notificationId) return;
    const result = await api.readManagerFeedback(candidate.application_id, notificationId);
    setLiveCandidates(rows => rows.map(row => row.application_id === candidate.application_id
      && row.manager_feedback_notification_id === notificationId
      ? { ...row, manager_feedback_read_at: result.read_at } : row));
  }

  async function detail(candidate) {
    return api.detail(candidate.application_id);
  }

  async function review(candidate, criterion, reviewValue, note) {
    const result = await api.review(candidate.application_id, criterion.key, reviewValue, note);
    setLiveCandidates(rows => rows.map(row => row.application_id === candidate.application_id
      ? { ...row, adjusted_score: result.adjusted_score } : row));
    setNotice('Đã lưu kiểm định bằng chứng.');
    refresh();
    return result;
  }

  async function uploadResume(entry, signal) {
    requireJob();
    if (entry.source === 'drive') {
      return api.importDrive({ url: entry.url, job_id: job.id }, signal);
    }
    const form = new FormData();
    form.append('file', entry.file);
    form.append('job_id', job.id);
    return api.upload(form, signal);
  }

  async function screen(candidate, key) {
    const result = await api.pipeline(candidate.application_id, key);
    if (result.status !== 'COMPLETED') throw new Error('Pipeline chưa hoàn tất. Vui lòng kiểm tra lại hồ sơ.');
    return result;
  }

  function updateInterviewScore(applicationId, questions) {
    const answered = questions.filter(question => question.score != null);
    const average = answered.length
      ? answered.reduce((total, question) => total + question.score, 0) / answered.length : null;
    setLiveCandidates(rows => rows.map(row => row.application_id === applicationId ? {
      ...row,
      interview_score: average,
      interview_status: answered.length === 0 ? null : answered.length === questions.length ? 'completed' : 'in_progress',
    } : row));
  }

  async function attachResume(row) {
    requireJob();
    if (!job || job.status !== 'OPEN') throw new Error('Chọn đợt tuyển đang mở trước khi thêm hồ sơ.');
    await api.attach(job.id, row.resume_id);
    refresh();
    setNotice('Đã thêm hồ sơ vào đợt tuyển.');
  }

  async function detachCandidate(row) {
    await api.detachApplication(row.application_id);
    setLiveCandidates(current => current.filter(item => item.application_id !== row.application_id));
    refresh();
    setNotice(`Đã gỡ ${row.candidate_name} khỏi đợt tuyển. CV vẫn còn trong kho.`);
  }

  async function forwardApplication(candidate, notes) {
    const result = await api.forwardApplication(candidate.application_id, notes);
    setLiveCandidates(rows => rows.map(row => row.application_id === candidate.application_id
      ? {
        ...row,
        forwarded_to_manager: true,
        forwarded_to_user_id: result.forwarded_to_user_id,
        recipient_name: result.recipient_name,
        recipient_email: result.recipient_email,
        forwarding_notes: result.forwarding_notes,
        forwarded_at: result.forwarded_at,
      } : row));
    setNotice(`Đã chuyển tiếp hồ sơ của ${candidate.candidate_name} cho ${result.recipient_name || 'Hiring Manager'}.`);
    return result;
  }

  // Re-score one application on demand. The key is reused if a retry follows a failure,
  // so a double click or network retry never creates two screening runs.
  const rescreenKeys = useRef(new Map());
  const rescreenInFlight = useRef(new Set());
  const [rescreeningIds, setRescreeningIds] = useState([]);
  async function rescreenCandidate(candidate) {
    const id = String(candidate.application_id);
    if (rescreenInFlight.current.has(id)) return null;
    rescreenInFlight.current.add(id);
    if (!rescreenKeys.current.has(id)) rescreenKeys.current.set(id, crypto.randomUUID());
    setRescreeningIds(ids => [...ids, id]);
    try {
      const result = await screen(candidate, rescreenKeys.current.get(id));
      rescreenKeys.current.delete(id);
      refresh();
      setNotice(`Đã chấm lại hồ sơ của ${candidate.candidate_name || 'ứng viên'}.`);
      return result;
    } finally {
      rescreenInFlight.current.delete(id);
      setRescreeningIds(ids => ids.filter(item => item !== id));
    }
  }

  const value = {
    connected, jobs, job, jobGroups, candidates, rawCandidates: liveCandidates, campaignCandidates,
    selectedId: job?.id || '', selectJob,
    readManagerFeedback,
    senderFilter, setSenderFilter, senderOptions, isHiringManager,
    loading, candidatesPending, error, notice, notify: setNotice, refresh, revision, settingsOpen,
    setSettingsOpen, saveJob, uploadJob, changeJobStatus, deleteJob,
    loadCriteria, analyze, confirmCriteria, decision, detail, review, uploadResume,
    screen, attachResume, detachCandidate, updateInterviewScore, forwardApplication,
    rescreenCandidate, rescreeningIds,
  };
  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
}

export function useWorkspace() {
  const value = useContext(WorkspaceContext);
  if (!value) throw new Error('WorkspaceProvider is missing.');
  return value;
}
