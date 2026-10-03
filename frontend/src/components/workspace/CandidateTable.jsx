import { ArrowUpRight, ArrowDown, ArrowUp, MessagesSquare, Trash2, Send } from 'lucide-react';
import { Avatar, Badge, Score, EmptyState } from '../ui/Primitives.jsx';
import { dateLabel } from '../../utils/format.js';
import { candidateStatus } from '../../utils/candidateStatus.js';

export default function CandidateTable({ rows, onOpen, onInterview, onForward, onRemove, results = false, showJob = false, sort = 'desc', onSort }) {
  if (!rows.length) return <EmptyState title="Chưa có ứng viên phù hợp">Thử điều chỉnh bộ lọc hoặc thêm hồ sơ vào đợt tuyển.</EmptyState>;
  return <div className="table-scroll"><table className="data-table"><thead><tr>
    <th>Ứng viên</th>{showJob && <th>Đợt tuyển / JD</th>}
    <th>{onSort ? <button className="sort-button" onClick={onSort}>Điểm phù hợp {sort === 'desc' ? <ArrowDown size={13} /> : <ArrowUp size={13} />}</button> : 'Điểm phù hợp'}</th>
    <th>{results ? 'Phỏng vấn' : 'Trạng thái'}</th><th className="table-date">{results ? 'Trạng thái' : 'Ngày ứng tuyển'}</th><th><span className="sr-only">Thao tác</span></th>
  </tr></thead><tbody>{rows.map(row => <tr key={row.application_id}>
    <td><button className="candidate-cell" onClick={() => onOpen(row)}><Avatar name={row.candidate_name} /><span><strong>{row.candidate_name}{row.forwarded_to_manager && <small style={{ marginLeft: '6px', color: 'var(--accent)', fontWeight: 600 }}>• Đã gửi HM</small>}</strong><small>{row.candidate_email || 'Chưa có email'}</small></span></button></td>
    {showJob && <td><strong>{row.job_title}</strong><small className="result-job-date">{dateLabel(row.applied_at)}</small></td>}
    <td><Score value={row.adjusted_score ?? row.fit_score} />{row.scoring_version?.includes('level-rubric') && <Badge tone="amber">Điểm theo cách cũ</Badge>}</td>
    <td>{results ? <span className="interview-average">{row.interview_score == null ? 'Chưa chấm' : `${Number(row.interview_score).toFixed(1)} / 5`}</span> : <Badge status={row.recruiter_status} />}</td>
    <td className="table-date">{results ? <Badge status={row.recruiter_status} /> : dateLabel(row.applied_at)}</td>
    <td><div className="table-actions">
      {onForward && <button className="icon-button" onClick={() => onForward(row)} aria-label={`Chuyển tiếp ${row.candidate_name} cho Hiring Manager`} title={row.forwarded_to_manager ? `Đã gửi cho ${row.recipient_name || 'Hiring Manager'}. Bấm để gửi lại.` : 'Chuyển tiếp cho Hiring Manager'}><Send size={16} /></button>}
      {onInterview && candidateStatus(row.recruiter_status) === 'SHORTLIST' && <button className="icon-button" onClick={() => onInterview(row)} aria-label={`Tạo câu hỏi cho ${row.candidate_name}`} title="Tạo câu hỏi phỏng vấn"><MessagesSquare size={17} /></button>}
      <button className="icon-button" onClick={() => onOpen(row)} aria-label={`Xem đánh giá ${row.candidate_name}`} title="Xem đánh giá"><ArrowUpRight size={18} /></button>
      {onRemove && <button className="icon-button is-danger" onClick={() => onRemove(row)} aria-label={`Gỡ ${row.candidate_name} khỏi đợt tuyển`} title="Gỡ khỏi đợt tuyển"><Trash2 size={17} /></button>}
    </div></td>
  </tr>)}</tbody></table></div>;
}
