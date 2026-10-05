import { useEffect, useState } from 'react';
import { BookOpen, RefreshCw } from 'lucide-react';
import Modal from '../ui/Modal.jsx';
import { Alert, Badge, Button, Loading } from '../ui/Primitives.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { api } from '../../services/api.js';

export default function HMInsightsModal({ jobId, onClose }) {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [selectedJob, setSelectedJob] = useState(jobId || 'ALL');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [syncing, setSyncing] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    api.managerInsights(controller.signal).then(setData).catch(err => {
      if (!controller.signal.aborted) setError(err.message);
    });
    return () => controller.abort();
  }, []);

  async function sync() {
    setSyncing(true);
    setError('');
    setNotice('');
    try {
      setData(await api.syncManagerInsights());
      setNotice('Đã cập nhật bản tổng hợp quyết định của HM.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSyncing(false);
    }
  }

  const jobs = data?.guidelines_by_job || {};
  const selected = jobs[selectedJob] ? selectedJob : 'ALL';
  const guidelines = selected === 'ALL' ? Object.values(jobs) : [jobs[selected]];
  const history = (data?.recent_decisions || []).filter(d => selected === 'ALL' || d.job_id === selected);
  return <Modal title="Kinh nghiệm từ quyết định Hiring Manager" onClose={onClose} wide>
    <p>Chỉ hiển thị hồ sơ bạn có quyền xem. Tiền lệ là gợi ý xác minh theo từng JD, không phải quyết định tuyển dụng hoặc ngưỡng điểm mới.</p>
    <Alert>{error}</Alert>
    {notice && <p role="status">{notice}</p>}
    {!data && !error ? <Loading /> : data && <>
      <div className="list-toolbar">
        <span>{data.meta.total_decisions} quyết định · {data.meta.accepted_count} duyệt · {data.meta.rejected_count} từ chối</span>
        {user?.role !== 'HIRING_MANAGER' && <Button variant="outline" busy={syncing} onClick={sync}><RefreshCw size={15} />Cập nhật bản tổng hợp</Button>}
      </div>
      <label className="field">Đợt tuyển / JD
        <select value={selected} onChange={e => setSelectedJob(e.target.value)}>
          <option value="ALL">Tất cả JD trong phạm vi quyền xem</option>
          {Object.entries(jobs).map(([id, g]) => <option key={id} value={id}>{g.job_title} · {g.department || 'Chưa có phòng ban'} · {id.slice(0, 8)}</option>)}
        </select>
      </label>
      {!guidelines.length && <p>Chưa có quyết định HM trong phạm vi này.</p>}
      {guidelines.map(g => <section key={g.job_id} className="note-panel" style={{ margin: '1rem 0', padding: '1rem', border: '1px solid var(--border)' }}>
        <h3><BookOpen size={17} /> {g.job_title}</h3>
        <p>{g.department || 'Chưa có phòng ban'} · JD {g.job_id.slice(0, 8)} · {g.rejected_count}/{g.total_reviews} hồ sơ bị từ chối</p>
        <h4>Lý do HM đã xác nhận và bằng chứng</h4>
        {!g.confirmed_reasons?.length && <p>Chưa có lý do được ghi theo tiêu chí và bằng chứng. Ghi chú cũ chỉ dùng để tham khảo.</p>}
        {g.confirmed_reasons?.map(r => <div key={`${r.category}:${r.subject}`} style={{ marginBottom: '0.8rem' }}>
          <strong>{r.subject}</strong> <Badge tone="amber">{r.count} hồ sơ</Badge>
          {r.category === 'OTHER' && <small> · HR xem xét thủ công theo hoàn cảnh hiện tại</small>}
          <ul>{r.examples?.map(example => <li key={example.application_id}>{example.evidence} <small className="muted">({example.reviewed_at?.slice(0, 10) || 'Chưa có ngày'} · {example.evidence_source === 'CV' ? 'Trích dẫn có trong CV' : example.evidence_source === 'INTERVIEW' ? 'Kết quả phỏng vấn do HM xác nhận' : 'Đánh giá độc lập do HM xác nhận'})</small></li>)}</ul>
        </div>)}
        {g.hr_screening_rules?.length > 0 && <><h4>Gợi ý cho lần sàng lọc sau</h4><ul>{g.hr_screening_rules.map(rule => <li key={rule}>{rule}</li>)}</ul></>}
        {g.unstructured_rejection_count > 0 && <p className="muted">{g.unstructured_rejection_count} quyết định chưa có lý do có cấu trúc; không suy luận lý do từ khoảng trống AI.</p>}
        {g.manager_direct_feedback?.length > 0 && <details><summary>Ghi chú nguyên văn của HM (tham khảo)</summary><ul>{g.manager_direct_feedback.map(note => <li key={note}>{note}</li>)}</ul></details>}
        <p className="muted">{g.advice_summary}</p>
      </section>)}
      <h4>Quyết định gần đây trong phạm vi quyền xem</h4>
      <div className="table-scroll"><table className="data-table">
        <thead><tr><th>Ứng viên</th><th>JD</th><th>Quyết định</th><th>Ghi chú HM</th><th>Ngày</th></tr></thead>
        <tbody>{history.map(d => <tr key={d.application_id}><td>{d.candidate_name}</td><td>{d.job_title}</td><td>{d.decision === 'ACCEPTED' ? 'Duyệt' : 'Từ chối'}</td><td>{d.manager_notes || 'Không có ghi chú'}</td><td>{d.manager_reviewed_at?.slice(0, 10)}</td></tr>)}</tbody>
      </table></div>
    </>}
    <Button onClick={onClose}>Đóng</Button>
  </Modal>;
}
