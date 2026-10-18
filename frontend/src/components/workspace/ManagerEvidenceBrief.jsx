import InterviewEvidence, { EvidenceWarnings } from './InterviewEvidence.jsx';
import './decisionEvidence.css';

export default function ManagerEvidenceBrief({ info, interviews, loading, error }) {
  if (!info) return null;
  const saved = info.manager_rationale || {};
  return <section className="manager-evidence-brief" aria-label="Căn cứ bàn giao HR và Hiring Manager">
    <h3>Đối chiếu căn cứ trước khi quyết định</h3>
    <p>Điểm CV và điểm phỏng vấn là tín hiệu khác nhau, không thay thế bằng chứng hay quyết định của người đánh giá.</p>
    {info.screening_stale && <p role="status">Điểm CV đang cũ. Đối chiếu phiên bản JD/CV hiện tại và chấm lại trước khi sử dụng điểm.</p>}
    <details><summary>Tiêu chí JD → bằng chứng CV → xác nhận của HR</summary><div className="decision-evidence-grid">
      {(info.criteria || []).map(criterion => <article key={criterion.key}>
        <h4>{criterion.label}</h4><strong>Tiêu chí đã xác nhận từ JD</strong>
        <p>{criterion.description || criterion.label}</p>
        <strong>Trích dẫn từ CV</strong>
        {(criterion.evidence || []).filter(item => item.quote).length
          ? (criterion.evidence || []).filter(item => item.quote).map((item, index) => <blockquote key={index}>{item.quote}</blockquote>)
          : <p>Chưa có trích dẫn CV cho tiêu chí này; không suy ra ứng viên không có năng lực.</p>}
        <strong>HR kiểm chứng</strong><p>{criterion.recruiter_review === 'accepted' ? 'Đã xác nhận' : criterion.recruiter_review === 'rejected' ? 'Đã bác bỏ' : 'Chưa xác nhận'}{criterion.review_note ? ` — ${criterion.review_note}` : ''}</p>
      </article>)}
    </div></details>
    <details><summary>Câu trả lời và căn cứ chấm phỏng vấn của HR</summary>
      {loading && <p>Đang tải scorecard…</p>}{error && <p role="alert">{error}</p>}
      {!loading && !error && interviews === null && <p>Chưa tải scorecard; chưa thể kết luận thiếu phỏng vấn.</p>}
      {!loading && !error && Array.isArray(interviews) && !interviews.length && <p>Chưa có câu phỏng vấn được lưu.</p>}
      {(interviews || []).map(question => <article key={question.id}>
        <h4>{question.criterion} — {question.score == null ? 'Chưa chấm' : `${question.score}/5`}</h4>
        <p>{question.question}</p>
        <InterviewEvidence evidence={question.evaluation_evidence || {}} score={question.score} readOnly />
        {question.notes && <p><strong>Ghi chú HR:</strong> {question.notes}</p>}
      </article>)}
    </details>
    {saved.assessment && <article><h4>Căn cứ quyết định HM đã lưu</h4>
      <p><strong>Tiêu chí:</strong> {saved.criterion}</p><blockquote>{saved.evidence}</blockquote>
      <p><strong>Nguồn:</strong> {saved.evidence_source} — {saved.evidence_verified ? 'Trích dẫn khớp dữ liệu đã lưu; chưa chứng minh nhận định đúng' : 'Nhận định riêng, chưa đối chiếu trích dẫn'}</p>
      <p><strong>Nhận định:</strong> {saved.assessment}</p><p><strong>Bước tiếp theo:</strong> {saved.next_step}</p>
      {saved.uncertainty && <p><strong>Cần xác minh:</strong> {saved.uncertainty}</p>}
      <EvidenceWarnings codes={info.manager_evidence_warnings || []} />
    </article>}
  </section>;
}
