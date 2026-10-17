import { useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import Modal from '../ui/Modal.jsx';
import { Button, Alert, Loading, Badge } from '../ui/Primitives.jsx';
import { useWorkspace } from '../../context/WorkspaceContext.jsx';
import { useAsync } from '../../hooks/useAsync.js';
import { api } from '../../services/api.js';
import { trackUsage } from '../../services/usage.js';
import Select from '../ui/Select.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { interviewReasonChoice, interviewReasonNote, interviewScoreReasons } from '../../data/interviewScoreReasons.js';
import InterviewEvidence from './InterviewEvidence.jsx';
import { emptyInterviewEvidence, interviewWarnings } from '../../utils/decisionEvidence.js';

function QuestionEditor({ question, onSave, onVariant, busy, locked, readOnly = false }) {
  const [score, setScore] = useState(question.score != null ? String(question.score) : '');
  const [notes, setNotes] = useState(question.notes || '');
  const [reasonChoice, setReasonChoice] = useState(() => interviewReasonChoice(question.notes));
  const [copyStatus, setCopyStatus] = useState('');
  const [evidence, setEvidence] = useState(() => question.evaluation_evidence || emptyInterviewEvidence());

  useEffect(() => {
    setScore(question.score != null ? String(question.score) : '');
    setNotes(question.notes || '');
    setReasonChoice(interviewReasonChoice(question.notes));
    setEvidence(question.evaluation_evidence || emptyInterviewEvidence());
  }, [question.score, question.notes, question.evaluation_evidence]);

  function chooseReason(value) {
    const previousPreset = interviewReasonNote(reasonChoice);
    const nextPreset = interviewReasonNote(value);
    setReasonChoice(value);
    if (nextPreset) setNotes(nextPreset);
    else if (previousPreset === notes) setNotes('');
  }

  const isSaved = question.score != null;

  return <article className="interview-question">
    <header>
      <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
        <Badge>Độ sâu {question.level}/3</Badge>
        {isSaved ? <Badge tone="green">Đã chấm: {question.score}/5</Badge> : <Badge tone="amber">Chưa chấm</Badge>}
      </div>
      <span className="muted">{question.criterion}</span>
      {!readOnly && <Button variant="text" busy={busy} disabled={locked || Boolean(question.score) || Boolean(question.notes)} onClick={() => onVariant(question)} title="Chỉ đổi câu hỏi chưa chấm điểm hoặc ghi chú"><RefreshCw size={14} />Đổi câu hỏi</Button>}
    </header>
    <h3>{question.question}</h3>
    <Button variant="text" onClick={async () => {
      try { await navigator.clipboard.writeText(question.question); setCopyStatus('Đã copy'); void trackUsage('question_copy'); }
      catch { setCopyStatus('Không copy được. Bạn có thể chọn câu hỏi và copy thủ công.'); }
    }}>Copy câu hỏi</Button><span role="status">{copyStatus}</span>
    {question.reason && <p><strong>Mục tiêu:</strong> {question.reason}</p>}
    {question.reason?.startsWith('Xác minh năng lực theo cấp bậc:') && !readOnly && <p className="muted">Gợi ý chấm: 1 — chưa nêu ví dụ cụ thể; 3 — nêu rõ hành động và kết quả; 5 — giải thích quyết định, đánh đổi và tác động đo được. Ghi lại bằng chứng từ câu trả lời.</p>}
    {readOnly ? (
      <div style={{ background: '#f8fafc', borderLeft: '4px solid var(--accent, #936c18)', borderRadius: '4px', padding: '0.75rem 1rem', marginTop: '0.6rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.35rem' }}>
          <span style={{ fontSize: '0.8rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--muted)' }}>
            Đánh giá & Bằng chứng từ HR
          </span>
          {question.score != null && (
            <span style={{ fontWeight: 700, color: 'var(--green, #258742)', fontSize: '0.95rem' }}>
              ★ {question.score} / 5
            </span>
          )}
        </div>
        <InterviewEvidence evidence={evidence} score={question.score} readOnly />
        <p style={{ margin: 0, fontSize: '0.9rem', color: question.notes ? 'var(--ink)' : 'var(--muted)', fontStyle: question.notes ? 'normal' : 'italic' }}>
          {question.notes || 'Chưa có ghi chú hoặc nhận xét từ HR.'}
        </p>
      </div>
    ) : (
      <form onSubmit={event => {
        event.preventDefault();
        if (interviewWarnings(score, evidence).length && !window.confirm('Căn cứ còn thiếu. Lưu điểm ở trạng thái cần xác minh? Điểm cao không được coi là đã đủ bằng chứng.')) return;
        onSave(question.id, Number(score), notes, evidence);
      }}>
        <InterviewEvidence evidence={evidence} onChange={setEvidence} score={score} />
        <div className="interview-score-row">
          <label className="field">Điểm đánh giá
            <Select value={score} onChange={setScore} ariaLabel="Điểm phỏng vấn" options={[{ value: '', label: 'Chưa chấm' }, ...[1, 2, 3, 4, 5].map(value => ({ value: String(value), label: `${value} / 5` }))]} />
          </label>
          <div className="field interview-reason-field"><span>Lý do / Bằng chứng đánh giá</span>
            <Select value={reasonChoice} onChange={chooseReason} ariaLabel="Chọn lý do đánh giá" options={interviewScoreReasons} />
            {reasonChoice === 'custom' && <textarea value={notes} onChange={event => setNotes(event.target.value)} placeholder="Nhập bằng chứng hoặc lý do chấm điểm từ câu trả lời…" rows={3} />}
          </div>
          <Button type="submit" variant="dark" busy={busy} disabled={locked || !score}>{isSaved ? 'Cập nhật điểm' : 'Lưu điểm'}</Button>
        </div>
      </form>
    )}
  </article>;
}
export default function InterviewModal({ candidate, onClose, readOnly = false }) {
  const { updateInterviewScore } = useWorkspace();
  const { user } = useAuth();
  const isHiringManager = user?.role === 'HIRING_MANAGER';
  const isReadOnly = readOnly || isHiringManager;
  const { run, error, busy } = useAsync();
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeQuestionId, setActiveQuestionId] = useState(null);

  useEffect(() => {
    let active = true;
    api.interviews(candidate.application_id).then(async data => {
      if (active) setRows(data);
      if (!isReadOnly) {
        const hasLegacy = data.some(row => row.score == null && !row.notes && (
          row.reason?.startsWith('Câu hỏi kiểm tra tiêu chí ở cấp') ||
          /^(Giải thích kiến thức nền tảng|Anh\/chị đã áp dụng Thiếu|Với Chưa có kinh nghiệm)/i.test(row.question)
        ));
        const current = hasLegacy ? await api.refreshInterviews(candidate.application_id) : data;
        if (active) setRows(current);
      }
    }).catch(err => { if (active) run(() => Promise.reject(err)); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [candidate.application_id, isReadOnly]);

  async function generate() { run(async () => setRows(await api.generateInterviews(candidate.application_id))); }
  async function refreshQuestions() { setActiveQuestionId('all'); await run(async () => setRows(await api.refreshInterviews(candidate.application_id))); setActiveQuestionId(null); }
  async function score(id, value, notes, evidence) { setActiveQuestionId(id); await run(async () => { const result = await api.scoreInterview(id, value, notes, evidence); const updated = rows.map(row => row.id === id ? result : row); setRows(updated); updateInterviewScore(candidate.application_id, updated); }); setActiveQuestionId(null); }
  async function variant(question) { setActiveQuestionId(question.id); await run(async () => { const result = await api.variant(question.id); setRows(current => current.map(row => row.id === question.id ? result : row)); }); setActiveQuestionId(null); }
  const answered = rows.filter(row => row.score != null);
  const average = answered.length ? (answered.reduce((sum, row) => sum + row.score, 0) / answered.length).toFixed(1) : (candidate.interview_score != null ? Number(candidate.interview_score).toFixed(1) : '—');
  return <Modal title={isReadOnly ? `Phỏng vấn · ${candidate.candidate_name} (Đánh giá của HR)` : `Phỏng vấn · ${candidate.candidate_name}`} onClose={onClose} wide><div className="interview-summary"><div><span className="eyebrow">ĐIỂM TRUNG BÌNH</span><strong>{average}<small> / 5</small></strong></div><div><span className="eyebrow">TIẾN ĐỘ</span><strong>{answered.length}<small> / {rows.length} câu</small></strong></div><Badge>{isReadOnly ? 'Đánh giá từ HR' : 'Scorecard phỏng vấn'}</Badge></div><Alert>{error}</Alert>{loading ? <Loading /> : rows.length ? <>{!isReadOnly && <div className="interview-refresh"><Button variant="outline" busy={busy && activeQuestionId === 'all'} disabled={busy || rows.every(row => row.score != null || row.notes)} onClick={refreshQuestions}><RefreshCw size={15} />Tạo lại câu chưa chấm</Button></div>}<div className="interview-list">{rows.map(question => <QuestionEditor key={`${question.id}-${question.variant_version || 0}`} question={question} onSave={score} onVariant={variant} busy={busy && activeQuestionId === question.id} locked={busy} readOnly={isReadOnly} />)}</div></> : <div className="empty-state"><h3>{isReadOnly ? 'Chưa có câu hỏi phỏng vấn' : 'Bắt đầu với bộ câu hỏi có cấu trúc.'}</h3><p>{isReadOnly ? 'HR chưa tạo hoặc chưa lưu câu hỏi phỏng vấn cho ứng viên này.' : 'Câu hỏi theo 3 mức độ để xác minh tiêu chí và khoảng trống trong hồ sơ.'}</p>{!isReadOnly && <Button variant="primary" busy={busy} onClick={generate}>Tạo câu hỏi phỏng vấn</Button>}</div>}</Modal>;
}
