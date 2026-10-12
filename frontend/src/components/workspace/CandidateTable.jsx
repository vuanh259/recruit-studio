import { candidateEmailLabel } from '../../utils/format.js';
import { ArrowUpRight, ArrowDown, ArrowUp, MessagesSquare, Trash2, Send, RefreshCw } from 'lucide-react';
import { Avatar, Badge, Score, EmptyState } from '../ui/Primitives.jsx';
import { dateLabel } from '../../utils/format.js';
import { candidateStatus } from '../../utils/candidateStatus.js';
import { useAuth } from '../../context/AuthContext.jsx';

export default function CandidateTable({ rows, onOpen, onInterview, onForward, onRemove, onRescreen, rescreeningIds = [], results = false, showJob = false, ranked = false, sort = 'desc', onSort }) {
  const { user } = useAuth();
  const isHiringManager = user?.role === 'HIRING_MANAGER';

  if (!rows.length) return <EmptyState title="Chưa có ứng viên phù hợp">Thử điều chỉnh bộ lọc hoặc thêm hồ sơ vào đợt tuyển.</EmptyState>;

  const renderStatusBadge = row => {
    if (isHiringManager) {
      if (row.manager_decision === 'ACCEPTED') return <Badge tone="green">Đã duyệt</Badge>;
      if (row.manager_decision === 'REJECTED') return <Badge tone="red">Đã loại</Badge>;
      return <Badge tone="amber">Chờ duyệt</Badge>;
    }
    return <Badge status={row.recruiter_status} />;
  };

  return <div className="table-scroll"><table className="data-table candidates-table"><thead><tr>
    {ranked && <th>Hạng</th>}<th>Ứng viên</th>{showJob && <th>Đợt tuyển / JD</th>}
    <th>{onSort ? <button className="sort-button" onClick={onSort}>Điểm phù hợp {sort === 'desc' ? <ArrowDown size={13} /> : <ArrowUp size={13} />}</button> : 'Điểm phù hợp'}</th>
    <th>{results ? 'Phỏng vấn' : 'Trạng thái'}</th><th className="table-date">{results ? 'Trạng thái' : 'Ngày ứng tuyển'}</th><th><span className="sr-only">Thao tác</span></th>
  </tr></thead><tbody>{rows.map((row, index) => <tr key={row.application_id} className={row.manager_decision === 'ACCEPTED' ? 'row-accepted' : row.manager_decision === 'REJECTED' ? 'row-rejected' : ''}>
    {ranked && <td><span className={`rank rank-${index < 3 ? index + 1 : 'n'}`}>{index + 1}</span></td>}
    <td><button className="candidate-cell" onClick={() => onOpen(row)}><Avatar name={row.candidate_name} /><span><strong style={row.candidate_name?.endsWith(' (INJECTION)') ? { color: 'var(--red)' } : undefined}>{row.candidate_name}</strong><small>{candidateEmailLabel(row.candidate_email)}</small>{(row.manager_decision === 'ACCEPTED' || row.manager_decision === 'REJECTED' || row.forwarded_to_manager || (!results && row.interview_score != null) || row.has_hm_rejection_history || row.has_hm_rejection_risk || row.sender_name || row.sender_email) && <span className="cell-tags">
      {isHiringManager ? (
        row.manager_decision === 'ACCEPTED' ? <span className="tag tag-green">HM: Đã duyệt</span>
        : row.manager_decision === 'REJECTED' ? <span className="tag tag-red">HM: Đã từ chối</span>
        : <span className="tag tag-amber">Chờ bạn duyệt</span>
      ) : (
        row.manager_decision === 'ACCEPTED' ? <span className="tag tag-green">HM: Đạt</span>
        : row.manager_decision === 'REJECTED' ? <span className="tag tag-red">HM: Từ chối</span>
        : row.forwarded_to_manager ? <span className="tag tag-blue">Đã gửi HM</span>
        : null
      )}
      {(row.sender_name || row.sender_email) && <span className="tag tag-sender" title={`Người gửi: ${row.sender_name || ''} (${row.sender_email || ''})`}>Từ: {row.sender_name || row.sender_email}</span>}
      {row.has_hm_rejection_risk && row.manager_decision !== 'ACCEPTED' ? <span className="tag tag-red" title={row.hm_risk_message || `Cảnh báo: Ứng viên thiếu tiêu chí từng bị HM từ chối (${(row.hm_risk_factors || []).join(', ')}). HR lưu ý kiểm tra kỹ.`}>🚩 {row.hm_risk_labels?.length ? row.hm_risk_labels.join('; ') : (row.hm_risk_factors && row.hm_risk_factors.length > 0) ? (row.hm_risk_factors.slice(0, 2).join(', ') + (row.hm_risk_factors.length > 2 ? '…' : '')) : 'Cần xác minh theo tiền lệ HM'}</span> : (row.has_hm_rejection_history ? <span className="tag tag-amber" title="Vị trí này có tiền lệ HM từ chối ứng viên">Có tiền lệ HM ({row.hm_rejected_count} bị loại)</span> : null)}
      {!results && row.interview_score != null && <span className="tag">PV {Number(row.interview_score).toFixed(1)}/5</span>}
    </span>}{row.manager_notes && <em className="cell-note" title={`Nhận xét HM: ${row.manager_notes}`}>“{row.manager_notes}”</em>}</span></button></td>
    {showJob && <td><strong>{row.job_title}</strong><small className="result-job-date">{dateLabel(row.applied_at)}</small></td>}
    <td><Score value={row.adjusted_score ?? row.fit_score} tier={row.match_tier} />{row.security_status === 'INJECTION' && <Badge tone="red">INJECTION</Badge>}{row.screening_stale && row.fit_score != null && <span className="tag tag-amber score-stale" title="JD, tiêu chí, trọng số hoặc CV đã thay đổi sau lần chấm này">Điểm cũ</span>}{row.scoring_version?.includes('level-rubric') && <Badge tone="amber">Điểm theo cách cũ</Badge>}</td>
    <td>{results ? (row.interview_score == null ? <span className="muted-cell">Chưa chấm</span> : <span className="interview-average"><b>{Number(row.interview_score).toFixed(1)}</b> / 5</span>) : renderStatusBadge(row)}</td>
    <td className="table-date">{results ? renderStatusBadge(row) : dateLabel(row.applied_at)}</td>
    <td><div className="table-actions">
      {onForward && <button className="icon-button" onClick={() => onForward(row)} aria-label={`Chuyển tiếp ${row.candidate_name} cho Hiring Manager`} title={row.forwarded_to_manager ? `Đã gửi cho ${row.recipient_name || 'Hiring Manager'}. Bấm để gửi lại.` : 'Chuyển tiếp cho Hiring Manager'}><Send size={16} /></button>}
      {onInterview && (candidateStatus(row.recruiter_status) === 'SHORTLIST' || row.forwarded_to_manager || row.interview_score != null) && <button className="icon-button" onClick={() => onInterview(row)} aria-label={`Xem câu hỏi và phỏng vấn ${row.candidate_name}`} title={row.interview_score != null ? `Xem câu hỏi và điểm PV (${Number(row.interview_score).toFixed(1)}/5)` : 'Câu hỏi phỏng vấn'}><MessagesSquare size={17} /></button>}
      {onRescreen && (row.fit_score == null || row.screening_stale || row.cv_processing_status === 'FAILED') && (() => {
        const running = rescreeningIds.includes(String(row.application_id));
        const label = row.fit_score == null ? 'Chấm hồ sơ này' : 'Chấm lại hồ sơ này (điểm cũ)';
        return <button className="icon-button is-rescreen" disabled={running} onClick={() => onRescreen(row)} aria-label={`${label}: ${row.candidate_name}`} title={running ? 'Đang chấm…' : label}><RefreshCw size={16} className={running ? 'spin' : ''} /></button>;
      })()}
      <button className="icon-button" onClick={() => onOpen(row)} aria-label={`Xem đánh giá ${row.candidate_name}`} title="Xem đánh giá"><ArrowUpRight size={18} /></button>
      {onRemove && <button className="icon-button is-danger" onClick={() => onRemove(row)} aria-label={`Gỡ ${row.candidate_name} khỏi đợt tuyển`} title="Gỡ khỏi đợt tuyển"><Trash2 size={17} /></button>}
    </div></td>
  </tr>)}</tbody></table></div>;
}
