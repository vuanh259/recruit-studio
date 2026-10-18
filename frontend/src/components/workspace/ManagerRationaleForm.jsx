import { useId } from 'react';
import { interviewQuote } from '../../utils/decisionEvidence.js';

export default function ManagerRationaleForm({ value, onChange, interviews = [], criteria = [] }) {
  const id = useId();
  const change = (key, text) => onChange({ ...value, [key]: text });
  const labels = [...new Set([...criteria.map(item => item.label), ...interviews.map(item => item.criterion)].filter(Boolean))];
  return <fieldset className="manager-rationale-form"><legend>Căn cứ cho cả chấp thuận và từ chối</legend>
    <p>Không dùng riêng điểm tổng để kết luận. Chọn nguồn và ghi nhận định của chính bạn; hệ thống chỉ kiểm tra trích dẫn có tồn tại trong nguồn đã lưu.</p>
    <label className="field">Tiêu chí JD đang đánh giá<input list={id} value={value.criterion} maxLength={500} onChange={event => change('criterion', event.target.value)} /><datalist id={id}>{labels.map(label => <option key={label} value={label} />)}</datalist></label>
    <label className="field">Nguồn căn cứ<select value={value.evidence_source} onChange={event => onChange({ ...value, evidence_source: event.target.value, evidence: '', interview_id: '' })}><option value="CV">Trích dẫn CV</option><option value="INTERVIEW">Phỏng vấn đã lưu</option><option value="HM_ASSESSMENT">Quan sát/nhận định riêng của HM — chưa đối chiếu nguồn</option></select></label>
    {value.evidence_source === 'INTERVIEW' && <label className="field">Câu hỏi đã chấm<select value={value.interview_id} onChange={event => {
      const question = interviews.find(item => item.id === event.target.value);
      onChange({ ...value, interview_id: event.target.value, evidence: question ? interviewQuote(question) : '' });
    }}><option value="">Chọn câu hỏi</option>{interviews.filter(item => item.score != null).map(item => <option key={item.id} value={item.id}>{item.criterion} — {item.score}/5 — {item.question}</option>)}</select></label>}
    {[['evidence', value.evidence_source === 'HM_ASSESSMENT' ? 'Quan sát thực tế của HM (không gắn là bằng chứng CV)' : 'Trích đoạn nguyên văn từ nguồn đã chọn', 2000], ['assessment', 'Nhận định: căn cứ này đáp ứng/chưa đáp ứng tiêu chí thế nào?', 2000], ['next_step', 'Bước tiếp theo cần thực hiện', 1000], ['uncertainty', 'Nội dung còn chưa rõ / cần xác minh (nếu có)', 1000]].map(([key, label, limit]) => <label className="field" key={key}>{label}<textarea rows={2} value={value[key]} maxLength={limit} onChange={event => change(key, event.target.value)} /></label>)}
  </fieldset>;
}
