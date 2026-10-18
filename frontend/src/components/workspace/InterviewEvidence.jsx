import { evidenceWarningLabels, interviewWarnings, scoreAnchors } from '../../utils/decisionEvidence.js';
import './decisionEvidence.css';

export function EvidenceWarnings({ codes = [] }) {
  if (!codes.length) return null;
  return <div className="note-panel" role="status"><strong>Cần xác minh căn cứ</strong><ul>{codes.map(code => <li key={code}>{evidenceWarningLabels[code] || code}</li>)}</ul></div>;
}

export default function InterviewEvidence({ evidence = {}, onChange, score, readOnly = false }) {
  const fields = [['answer_excerpt', 'Câu trả lời / trích đoạn ứng viên đã nói'], ['observation', 'Ví dụ hoặc hành động quan sát được'], ['score_reason', 'Vì sao căn cứ hỗ trợ mức điểm đã chọn'], ['follow_up', 'Còn thiếu gì / cần hỏi tiếp gì']];
  return <section className="interview-evidence-fields">
    {!readOnly && <details><summary>Hướng dẫn chấm 1–5 theo bằng chứng</summary><ol>{scoreAnchors.map(anchor => <li key={anchor}>{anchor}</li>)}</ol><p>Đối chiếu tiêu chí câu hỏi. Không hiểu thiếu dữ liệu là 0 điểm.</p></details>}
    {fields.map(([key, label]) => readOnly
      ? <div key={key}><strong>{label}</strong><p style={{ whiteSpace: 'pre-wrap' }}>{evidence[key] || 'Chưa ghi nhận'}</p></div>
      : <label className="field" key={key}>{label}<textarea rows={2} maxLength={key === 'answer_excerpt' ? 3000 : key === 'follow_up' ? 1000 : 2000} value={evidence[key] || ''} onChange={event => onChange({ ...evidence, [key]: event.target.value })} placeholder="Chỉ ghi điều đã nghe/quan sát; chưa xác minh thì ghi rõ, không tự thêm bằng chứng." /></label>)}
    <EvidenceWarnings codes={interviewWarnings(score, evidence)} />
    <small>Cảnh báo chỉ kiểm tra trường còn thiếu, không chứng minh câu trả lời đúng hay mức điểm hợp lý.</small>
  </section>;
}
