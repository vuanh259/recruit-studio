import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Download, Plus, Bell, BookOpen } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { PageHeading, LinkButton, Button, SearchInput, Badge, Alert } from '../components/ui/Primitives.jsx';
import Select from '../components/ui/Select.jsx';
import CandidateTable from '../components/workspace/CandidateTable.jsx';
import CandidateDetail from '../components/workspace/CandidateDetail.jsx';
import InterviewModal from '../components/workspace/InterviewModal.jsx';
import ForwardModal from '../components/workspace/ForwardModal.jsx';
import HMInsightsModal from '../components/workspace/HMInsightsModal.jsx';
import { matches, dateLabel } from '../utils/format.js';
import { candidateStatus, candidateStatusLabels } from '../utils/candidateStatus.js';
import '../styles/feedback.css';

const headings = {
  candidates: ['Hồ sơ, trong một không gian.', 'Xem điểm phù hợp, kiểm định bằng chứng và theo dõi từng ứng viên.'],
  approved: ['Những ứng viên tiếp theo.', 'Hồ sơ đã được recruiter duyệt. Tiếp tục xác minh qua phỏng vấn.'],
};
const statusOptions = [
  ['all', 'Mọi trạng thái'], ['PENDING', 'Chờ xem xét'],
  ['SHORTLIST', 'Đã duyệt'], ['REJECT', 'Đã loại'],
].map(([value, label]) => ({ value, label }));
const scoreOptions = [
  { value: 'all', label: 'Mọi mức điểm' }, { value: 'high', label: 'Từ 85 điểm' }, { value: 'unscored', label: 'Chưa sàng lọc' },
];

export default function CandidatesPage({ view = 'candidates' }) {
  const {
    candidates, job, jobs, selectJob, readManagerFeedback, rescreenCandidate, rescreeningIds,
    senderFilter, setSenderFilter, senderOptions,
  } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const changeSender = value => {
    setSenderFilter(value);
    const next = new URLSearchParams(params);
    next.set('sender', value);
    setParams(next, { replace: true });
  };
  const { user } = useAuth();
  const isHiringManager = user?.role === 'HIRING_MANAGER';
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [scoreFilter, setScoreFilter] = useState('all');
  const [sort, setSort] = useState('desc');
  const [selected, setSelected] = useState(null);
  const [interview, setInterview] = useState(null);
  const [forwarding, setForwarding] = useState(null);
  const [showInsights, setShowInsights] = useState(false);
  const [feedbackError, setFeedbackError] = useState('');
  const [readingId, setReadingId] = useState(null);

  const effectiveStatusOptions = isHiringManager
    ? [
        ['all', 'Mọi trạng thái'],
        ['PENDING', 'Chờ duyệt'],
        ['SHORTLIST', 'Đã duyệt'],
        ['REJECT', 'Đã loại'],
      ].map(([value, label]) => ({ value, label }))
    : statusOptions;

  const base = view === 'approved'
    ? (isHiringManager
        ? candidates.filter(row => row.manager_decision === 'ACCEPTED')
        : candidates.filter(row => candidateStatus(row.recruiter_status) === 'SHORTLIST'))
    : candidates;

  const matchStatus = row => {
    if (status === 'all') return true;
    if (isHiringManager) {
      if (status === 'PENDING') return !row.manager_decision || row.manager_decision === 'PENDING';
      if (status === 'SHORTLIST') return row.manager_decision === 'ACCEPTED';
      if (status === 'REJECT') return row.manager_decision === 'REJECTED';
    }
    return candidateStatus(row.recruiter_status) === status;
  };

  const rows = base.filter(row => matches(`${row.candidate_name} ${row.candidate_email}`, query)
    && matchStatus(row)
    && (scoreFilter === 'all' || (scoreFilter === 'unscored' ? row.fit_score == null : (row.adjusted_score ?? row.fit_score ?? -1) >= 85)))
    .sort((a, b) => ((a.adjusted_score ?? a.fit_score ?? -1) - (b.adjusted_score ?? b.fit_score ?? -1)) * (sort === 'desc' ? -1 : 1));

  const unreadFeedback = view === 'candidates' && !isHiringManager
    ? candidates.filter(row => row.manager_feedback_notification_id && !row.manager_feedback_read_at)
      .sort((a, b) => new Date(b.manager_reviewed_at) - new Date(a.manager_reviewed_at))
    : [];

  const pendingHmMessages = view === 'candidates' && isHiringManager
    ? candidates.filter(row => (!row.manager_decision || row.manager_decision === 'PENDING') && row.forwarded_to_manager)
      .sort((a, b) => new Date(b.forwarded_at || 0) - new Date(a.forwarded_at || 0))
    : [];

  async function markFeedbackRead(candidate) {
    if (!candidate.manager_feedback_notification_id || candidate.manager_feedback_read_at) return;
    setFeedbackError('');
    setReadingId(candidate.application_id);
    try {
      await readManagerFeedback(candidate);
    } catch (error) {
      setFeedbackError(error.message);
    } finally {
      setReadingId(null);
    }
  }

  function openCandidate(candidate) {
    setSelected(candidate);
  }

  function exportCsv() {
    const cell = value => `"${String(value ?? '').replace(/^[=+@-]/, "'").replaceAll('"', '""')}"`;
    const content = [['Ứng viên', 'Email', 'Vị trí', 'Người gửi', 'Điểm phù hợp', 'Cách tính điểm', 'Trạng thái', 'Điểm phỏng vấn'], ...rows.map(row => [
      row.candidate_name,
      row.candidate_email,
      row.job_title,
      row.sender_name ? `${row.sender_name} (${row.sender_email || ''})` : (row.sender_email || ''),
      row.adjusted_score ?? row.fit_score,
      row.fit_score == null ? 'Chưa sàng lọc' : row.scoring_version?.includes('level-rubric') ? 'Cũ: có thể gồm hành vi từ CV' : 'Điểm CV chuyên môn',
      candidateStatusLabels[candidateStatus(row.recruiter_status)],
      row.interview_score,
    ])]
      .map(row => row.map(cell).join(',')).join('\r\n');
    const url = URL.createObjectURL(new Blob(['\uFEFF' + content], { type: 'text/csv;charset=utf-8;' }));
    const link = document.createElement('a'); link.href = url; link.download = 'recruit-studio-candidates.csv'; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <>
    <PageHeading eyebrow={isHiringManager ? 'HIRING MANAGER WORKSPACE' : 'CANDIDATE WORKSPACE'} title={isHiringManager ? (view === 'approved' ? 'Hồ sơ đã duyệt' : 'Hồ sơ được chuyển tiếp') : headings[view][0]} description={isHiringManager ? 'Kiểm tra bằng chứng đối chiếu CV - JD và đưa ra quyết định duyệt hoặc loại.' : headings[view][1]}>
      <Button data-guide="cand-insights" onClick={() => setShowInsights(true)} title="Xem tổng hợp lý do bị loại và cẩm nang sàng lọc từ Hiring Manager"><BookOpen size={17} />Kinh nghiệm từ HM</Button>
      <Button onClick={exportCsv} disabled={!rows.length}><Download size={17} />Xuất CSV</Button>
      {!isHiringManager && <LinkButton to={`/workflow${job ? `?jd=${job.id}&step=3` : ''}`}><Plus size={17} />Thêm hồ sơ</LinkButton>}
    </PageHeading>
    <div className="candidate-summary">
      <Badge>{base.length} hồ sơ</Badge>
      {isHiringManager && senderFilter !== 'all' && (
        <span className="tag tag-sender" style={{ fontSize: '11px' }}>
          Lọc người gửi: {senderOptions?.find(o => o.value === senderFilter)?.label || senderFilter}
        </span>
      )}
      <span className="muted" style={{ marginLeft: 0 }}>Điểm cao không tự động duyệt ứng viên.</span>
      {!isHiringManager && <label className="job-selector summary-job-select"><span>Đợt tuyển</span><Select value={job?.id || ''} onChange={selectJob} options={jobs.map(item => ({ value: item.id, label: item.label || item.title }))} ariaLabel="Chọn đợt tuyển" /></label>}
    </div>
    <div aria-live="polite"><Alert>{feedbackError}</Alert></div>
    {unreadFeedback.length > 0 && <section className="feedback-notifications" data-guide="cand-feedback" aria-label="Phản hồi chưa đọc từ Hiring Manager">
      <h2><Bell size={18} />Phản hồi mới từ Hiring Manager <span>{unreadFeedback.length}</span></h2>
      <div className="feedback-notification-list">{unreadFeedback.map(candidate => <article className="feedback-notification" key={candidate.manager_feedback_notification_id}>
        <div><strong>{candidate.candidate_name}</strong><span className={candidate.manager_decision === 'ACCEPTED' ? 'feedback-accepted' : 'feedback-rejected'}>{candidate.manager_decision === 'ACCEPTED' ? 'Chấp thuận' : 'Từ chối'}</span>
          <p>{candidate.manager_reviewer_name || candidate.recipient_name || 'Hiring Manager'}{candidate.manager_notes ? ` · ${candidate.manager_notes}` : ''}</p>
        </div>
        <div className="feedback-notification-actions"><Button onClick={() => openCandidate(candidate)}>Xem hồ sơ</Button><Button variant="text" busy={readingId === candidate.application_id} onClick={() => markFeedbackRead(candidate)}>Đánh dấu đã đọc</Button></div>
      </article>)}</div>
    </section>}
    {pendingHmMessages.length > 0 && <section className="feedback-notifications" aria-label="Hồ sơ mới cần Hiring Manager đánh giá">
      <h2><Bell size={18} />Hồ sơ chuyển tiếp cần bạn đánh giá <span>{pendingHmMessages.length}</span></h2>
      <div className="feedback-notification-list">{pendingHmMessages.map(candidate => <article className="feedback-notification" key={candidate.application_id}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <strong>{candidate.candidate_name}</strong>
            <span className="feedback-pending">Chờ đánh giá</span>
            <span className="tag tag-sender" title={`Người gửi: ${candidate.sender_name || 'Recruiter'} (${candidate.sender_email || ''})`}>
              Người gửi: <b>{candidate.sender_name || 'Recruiter'}</b>{candidate.sender_email ? ` (${candidate.sender_email})` : ''}
            </span>
            {candidate.job_title && (
              <span className="tag">Vị trí: {candidate.job_title}</span>
            )}
          </div>
          {candidate.forwarding_notes && (
            <p style={{ margin: '4px 0 0', fontSize: '12px', color: 'var(--ink)' }}>
              <em>Ghi chú từ {candidate.sender_name || 'HR'}:</em> “{candidate.forwarding_notes}”
            </p>
          )}
          {candidate.forwarded_at && (
            <small style={{ display: 'block', marginTop: '4px', color: 'var(--muted)', fontSize: '11px' }}>
              Thời gian gửi: {dateLabel(candidate.forwarded_at)}
            </small>
          )}
        </div>
        <div className="feedback-notification-actions">
          <Button onClick={() => openCandidate(candidate)}>Xem & Đánh giá</Button>
        </div>
      </article>)}</div>
    </section>}
    <div className="list-toolbar" data-guide="cand-filter">
      <SearchInput value={query} onChange={setQuery} placeholder="Tìm tên hoặc email ứng viên…" />
      {isHiringManager && (
        <Select value={senderFilter} onChange={changeSender} options={senderOptions} ariaLabel="Lọc theo người gửi" />
      )}
      <Select value={status} onChange={setStatus} options={effectiveStatusOptions} ariaLabel="Lọc trạng thái ứng viên" />
      <Select value={scoreFilter} onChange={setScoreFilter} options={scoreOptions} ariaLabel="Lọc điểm" />
      <span className="result-count">{rows.length} hồ sơ</span>
    </div>
    <div data-guide="cand-table"><CandidateTable rows={rows} showJob={isHiringManager || job?.id === 'all'} onOpen={openCandidate} onInterview={setInterview} onForward={isHiringManager ? null : setForwarding} onRescreen={isHiringManager ? null : row => rescreenCandidate(row).catch(err => setFeedbackError(`${row.candidate_name}: ${err.message}`))} rescreeningIds={rescreeningIds} sort={sort} onSort={() => setSort(value => value === 'desc' ? 'asc' : 'desc')} /></div>
    {selected && <CandidateDetail candidate={selected} onForward={isHiringManager ? null : setForwarding} onClose={() => setSelected(null)} />}
    {interview && <InterviewModal candidate={interview} readOnly={isHiringManager} onClose={() => setInterview(null)} />}
    {forwarding && <ForwardModal candidate={forwarding} onClose={() => setForwarding(null)} />}
    {showInsights && <HMInsightsModal jobId={job?.id} onClose={() => setShowInsights(false)} />}
  </>;
}
