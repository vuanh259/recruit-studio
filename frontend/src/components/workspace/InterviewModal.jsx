import { useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import Modal from '../ui/Modal.jsx';
import { Button, Alert, Loading, Badge } from '../ui/Primitives.jsx';
import { useWorkspace } from '../../context/WorkspaceContext.jsx';
import { useAsync } from '../../hooks/useAsync.js';
import { api } from '../../services/api.js';
import Select from '../ui/Select.jsx';

function QuestionEditor({ question, onSave, onVariant, busy, locked }) {
  const [score, setScore] = useState(question.score != null ? String(question.score) : '');
  const [notes, setNotes] = useState(question.notes || '');

  useEffect(() => {
    setScore(question.score != null ? String(question.score) : '');
    setNotes(question.notes || '');
  }, [question.score, question.notes]);

  const isSaved = question.score != null;

  return <article className="interview-question">
    <header>
      <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
        <Badge>Độ sâu {question.level}/3</Badge>
        {isSaved && <Badge tone="green">Đã chấm: {question.score}/5</Badge>}
      </div>
      <span className="muted">{question.criterion}</span>
      <Button variant="text" busy={busy} disabled={locked || Boolean(question.score) || Boolean(question.notes)} onClick={() => onVariant(question)} title="Chỉ đổi câu hỏi chưa chấm điểm hoặc ghi chú"><RefreshCw size={14} />Đổi câu hỏi</Button>
    </header>
    <h3>{question.question}</h3>
    {question.reason && <p><strong>Mục tiêu:</strong> {question.reason}</p>}
    {question.reason?.startsWith('Xác minh năng lực theo cấp bậc:') && <p className="muted">Gợi ý chấm: 1 — chưa nêu ví dụ cụ thể; 3 — nêu rõ hành động và kết quả; 5 — giải thích quyết định, đánh đổi và tác động đo được. Ghi lại bằng chứng từ câu trả lời.</p>}
    <form onSubmit={event => { event.preventDefault(); onSave(question.id, Number(score), notes); }}>
      <div className="interview-score-row">
        <label className="field">Điểm đánh giá
          <Select value={score} onChange={setScore} ariaLabel="Điểm phỏng vấn" options={[{ value: '', label: 'Chưa chấm' }, ...[1, 2, 3, 4, 5].map(value => ({ value: String(value), label: `${value} / 5` }))]} />
        </label>
        <label className="field">Lý do / Bằng chứng đánh giá
          <input value={notes} onChange={event => setNotes(event.target.value)} placeholder="Nhập bằng chứng hoặc lý do chấm điểm từ câu trả lời…" />
        </label>
        <Button type="submit" variant="dark" busy={busy} disabled={locked || !score}>{isSaved ? 'Cập nhật điểm' : 'Lưu điểm'}</Button>
      </div>
    </form>
  </article>;
}
export default function InterviewModal({ candidate, onClose }) {
  const { updateInterviewScore } = useWorkspace(); const { run, error, busy } = useAsync(); const [rows, setRows] = useState([]); const [loading, setLoading] = useState(true); const [activeQuestionId, setActiveQuestionId] = useState(null);
  useEffect(() => {
    let active = true;
    api.interviews(candidate.application_id).then(async data => {
      if (active) setRows(data);
      const hasLegacy = data.some(row => row.score == null && !row.notes && (
        row.reason?.startsWith('Câu hỏi kiểm tra tiêu chí ở cấp') ||
        /^(Giải thích kiến thức nền tảng|Anh\/chị đã áp dụng Thiếu|Với Chưa có kinh nghiệm)/i.test(row.question)
      ));
      const current = hasLegacy ? await api.refreshInterviews(candidate.application_id) : data;
      if (active) setRows(current);
    }).catch(err => { if (active) run(() => Promise.reject(err)); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [candidate.application_id]);
  async function generate() { run(async () => setRows(await api.generateInterviews(candidate.application_id))); }
  async function refreshQuestions() { setActiveQuestionId('all'); await run(async () => setRows(await api.refreshInterviews(candidate.application_id))); setActiveQuestionId(null); }
  async function score(id, value, notes) { setActiveQuestionId(id); await run(async () => { const result = await api.scoreInterview(id, value, notes); const updated = rows.map(row => row.id === id ? result : row); setRows(updated); updateInterviewScore(candidate.application_id, updated); }); setActiveQuestionId(null); }
  async function variant(question) { setActiveQuestionId(question.id); await run(async () => { const result = await api.variant(question.id); setRows(current => current.map(row => row.id === question.id ? result : row)); }); setActiveQuestionId(null); }
  const answered = rows.filter(row => row.score); const average = answered.length ? (answered.reduce((sum, row) => sum + row.score, 0) / answered.length).toFixed(1) : '—';
  return <Modal title={`Phỏng vấn · ${candidate.candidate_name}`} onClose={onClose} wide><div className="interview-summary"><div><span className="eyebrow">ĐIỂM TRUNG BÌNH</span><strong>{average}<small> / 5</small></strong></div><div><span className="eyebrow">TIẾN ĐỘ</span><strong>{answered.length}<small> / {rows.length} câu</small></strong></div><Badge>Scorecard phỏng vấn</Badge></div><Alert>{error}</Alert>{loading ? <Loading /> : rows.length ? <><div className="interview-refresh"><Button variant="outline" busy={busy && activeQuestionId === 'all'} disabled={busy || rows.every(row => row.score != null || row.notes)} onClick={refreshQuestions}><RefreshCw size={15} />Tạo lại câu chưa chấm</Button></div><div className="interview-list">{rows.map(question => <QuestionEditor key={`${question.id}-${question.variant_version || 0}`} question={question} onSave={score} onVariant={variant} busy={busy && activeQuestionId === question.id} locked={busy} />)}</div></> : <div className="empty-state"><h3>Bắt đầu với bộ câu hỏi có cấu trúc.</h3><p>Câu hỏi theo 3 mức độ để xác minh tiêu chí và khoảng trống trong hồ sơ.</p><Button variant="primary" busy={busy} onClick={generate}>Tạo câu hỏi phỏng vấn</Button></div>}</Modal>;
}
