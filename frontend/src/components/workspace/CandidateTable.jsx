import { ArrowUpRight, ArrowDown, ArrowUp, MessagesSquare, Trash2, Send, StopCircle } from 'lucide-react';
import { Avatar, Badge, Score, EmptyState } from '../ui/Primitives.jsx';
import { dateLabel } from '../../utils/format.js';
import { candidateStatus } from '../../utils/candidateStatus.js';

export default function CandidateTable({ rows, onOpen, onInterview, onForward, onRemove, onStopHiring, results = false, showJob = false, sort = 'desc', onSort }) {
  if (!rows.length) return <EmptyState title="Chưa có ứng viên phù hợp">Thử điều chỉnh bộ lọc hoặc thêm hồ sơ vào đợt tuyển.</EmptyState>;
  return <div className="table-scroll"><table className="data-table"><thead><tr>
    <th>Ứng viên</th>{showJob && <th>Đợt tuyển / JD</th>}
    <th>{onSort ? <button className="sort-button" onClick={onSort}>Điểm phù hợp {sort === 'desc' ? <ArrowDown size={13} /> : <ArrowUp size={13} />}</button> : 'Điểm phù hợp'}</th>
    <th>{results ? 'Phỏng vấn' : 'Trạng thái'}</th><th className="table-date">{results ? 'Trạng thái' : 'Ngày ứng tuyển'}</th><th><span className="sr-only">Thao tác</span></th>
  </tr></thead><tbody>{rows.map(row => <tr key={row.application_id}>
    <td><button className="candidate-cell" onClick={() => onOpen(row)}><Avatar name={row.candidate_name} /><span><strong>{row.candidate_name}{row.manager_decision === 'ACCEPTED' ? <small style={{ marginLeft: '6px', color: 'var(--green, #258742)', fontWeight: 700 }}>• HM Duyệt: Đạt</small> : row.manager_decision === 'REJECTED' ? <small style={{ marginLeft: '6px', color: 'var(--red, #bd4c45)', fontWeight: 700 }}>• HM: Từ chối</small> : row.forwarded_to_manager ? <small style={{ marginLeft: '6px', color: 'var(--accent)', fontWeight: 600 }}>• Đã gửi HM</small> : row.has_hm_rejection_history ? <small style={{ marginLeft: '6px', color: 'var(--accent, #936c18)', fontWeight: 600 }} title="Vị trí này có tiền lệ HM từ chối ứng viên. Xem kỹ để tránh bị loại.">💡 Có tiền lệ HM ({row.hm_rejected_count} bị loại)</small> : null}</strong><small>{row.candidate_email || 'Chưa có email'}</small>{row.interview_score != null && <small style={{ color: 'var(--ink)', display: 'inline-block', marginTop: '2px', background: '#eef2f6', padding: '1px 6px', borderRadius: '4px', fontWeight: 600, fontSize: '11px', width: 'fit-content' }}>Điểm PV: {Number(row.interview_score).toFixed(1)}/5</small>}{row.manager_notes && <small style={{ color: 'var(--muted)', display: 'block', marginTop: '2px', fontStyle: 'italic', maxWidth: '240px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={`Nhận xét HM: ${row.manager_notes}`}>HM: “{row.manager_notes}”</small>}</span></button></td>
    {showJob && <td><strong>{row.job_title}</strong><small className="result-job-date">{dateLabel(row.applied_at)}</small></td>}
    <td><Score value={row.adjusted_score ?? row.fit_score} />{row.scoring_version?.includes('level-rubric') && <Badge tone="amber">Điểm theo cách cũ</Badge>}</td>
    <td>{results ? <span className="interview-average">{row.interview_score == null ? 'Chưa chấm' : `${Number(row.interview_score).toFixed(1)} / 5`}</span> : <Badge status={row.recruiter_status} />}</td>
    <td className="table-date">{results ? <Badge status={row.recruiter_status} /> : dateLabel(row.applied_at)}</td>
    <td><div className="table-actions">
      {onStopHiring && row.manager_decision === 'ACCEPTED' && <button className="button outline" style={{ fontSize: '11px', height: '28px', padding: '0 8px', borderColor: 'var(--green, #258742)', color: 'var(--green, #258742)', display: 'inline-flex', alignItems: 'center', gap: '4px', whiteSpace: 'nowrap', fontWeight: 600 }} onClick={e => { e.stopPropagation(); onStopHiring(row); }} title="Hiring Manager đã duyệt ứng viên này. Bấm để dừng tuyển vị trí."><StopCircle size={13} />Dừng tuyển</button>}
      {onForward && <button className="icon-button" onClick={() => onForward(row)} aria-label={`Chuyển tiếp ${row.candidate_name} cho Hiring Manager`} title={row.forwarded_to_manager ? `Đã gửi cho ${row.recipient_name || 'Hiring Manager'}. Bấm để gửi lại.` : 'Chuyển tiếp cho Hiring Manager'}><Send size={16} /></button>}
      {onInterview && (candidateStatus(row.recruiter_status) === 'SHORTLIST' || row.forwarded_to_manager || row.interview_score != null) && <button className="icon-button" onClick={() => onInterview(row)} aria-label={`Xem câu hỏi và phỏng vấn ${row.candidate_name}`} title={row.interview_score != null ? `Xem câu hỏi và điểm PV (${Number(row.interview_score).toFixed(1)}/5)` : 'Câu hỏi phỏng vấn'}><MessagesSquare size={17} /></button>}
      <button className="icon-button" onClick={() => onOpen(row)} aria-label={`Xem đánh giá ${row.candidate_name}`} title="Xem đánh giá"><ArrowUpRight size={18} /></button>
      {onRemove && <button className="icon-button is-danger" onClick={() => onRemove(row)} aria-label={`Gỡ ${row.candidate_name} khỏi đợt tuyển`} title="Gỡ khỏi đợt tuyển"><Trash2 size={17} /></button>}
    </div></td>
  </tr>)}</tbody></table></div>;
}
