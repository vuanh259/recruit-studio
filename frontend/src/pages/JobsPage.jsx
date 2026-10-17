import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Plus, FileText, ArrowUpRight, Pencil, Trash2, Users } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext.jsx';
import { useAsync } from '../hooks/useAsync.js';
import { PageHeading, Button, SearchInput, Badge, EmptyState, Alert } from '../components/ui/Primitives.jsx';
import Modal from '../components/ui/Modal.jsx';
import Select from '../components/ui/Select.jsx';
import JobEditor from '../components/workspace/JobEditor.jsx';
import { matches, dateLabel } from '../utils/format.js';

export default function JobsPage() {
  const navigate = useNavigate();
  const { jobs, selectJob, changeJobStatus, deleteJob } = useWorkspace();
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [editor, setEditor] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const { run, busy, error } = useAsync();
  const rows = jobs.filter(job => matches(`${job.label || job.title} ${job.department || ''} ${job.hiring_manager || ''}`, query) && (status === 'all' || job.status === status));

  function confirmDelete() {
    run(async () => { await deleteJob(deleting.id); setDeleting(null); });
  }

  return <>
    <PageHeading eyebrow="YÊU CẦU TUYỂN DỤNG" title="Một JD rõ ràng." description="Quản lý vị trí, yêu cầu công việc và từng đợt tuyển của bạn.">
      <Button variant="primary" data-guide="jd-create" onClick={() => setEditor({})}><Plus size={18} />Tạo JD mới</Button>
    </PageHeading>
    <div className="list-toolbar" data-guide="jd-filter">
      <SearchInput value={query} onChange={setQuery} placeholder="Tìm vị trí, phòng ban…" />
      <Select value={status} onChange={setStatus} ariaLabel="Lọc trạng thái JD" options={[
        { value: 'all', label: 'Mọi trạng thái' }, { value: 'OPEN', label: 'Đang tuyển' },
        { value: 'DRAFT', label: 'Bản nháp' }, { value: 'PAUSED', label: 'Tạm dừng' }, { value: 'CLOSED', label: 'Đã đóng' },
      ]} />
      <span className="result-count">{rows.length} vị trí</span>
    </div>
    <Alert>{error}</Alert>
    <div data-guide="jd-list"><div className="jobs-grid">{rows.map(job => <article className="job-card" key={job.id}>
      <header><span className="job-card-icon"><FileText size={22} /></span><Badge status={job.status} /></header>
      <h2>{job.label || job.title}</h2><p>{job.department || 'Chưa có phòng ban'}{job.hiring_manager && ` · ${job.hiring_manager}`}</p>
      <p className="job-body-preview">{job.body}</p>
      <div className="job-card-stats"><span><strong>{job.total_applications || 0}</strong>Hồ sơ</span><span><strong>{job.approved_count || 0}</strong>Đã duyệt</span></div>
      <small className="muted">Cập nhật {dateLabel(job.updated_at || job.created_at)}</small>
      <footer>
        <Link className="button dark" to={`/workflow?jd=${job.id}`} onClick={() => selectJob(job.id)}>Mở đợt tuyển <ArrowUpRight size={16} /></Link>
        <Link className="button" to={`/workflow?jd=${job.id}&step=3`} onClick={() => selectJob(job.id)}><Plus size={16} />Thêm CV</Link>
        <Link className="button" to={`/workflow?jd=${job.id}&step=4`} onClick={() => selectJob(job.id)}><Users size={16} />Xem kết quả đánh giá</Link>
        <button className="icon-button is-outlined" onClick={() => setEditor(job)} aria-label={`Sửa ${job.label || job.title}`}><Pencil size={17} /></button>
        <button className="icon-button is-outlined is-danger" onClick={() => setDeleting(job)} aria-label={`Xóa ${job.label || job.title}`}><Trash2 size={17} /></button>
        <Select value={job.status} disabled={busy} onChange={value => run(() => changeJobStatus(job.id, value))} ariaLabel={`Trạng thái ${job.label || job.title}`} options={[
          { value: 'OPEN', label: 'Đang tuyển' }, { value: 'DRAFT', label: 'Nháp' }, { value: 'PAUSED', label: 'Tạm dừng' }, { value: 'CLOSED', label: 'Đã đóng' },
        ]} />
      </footer>
    </article>)}</div>
    {!rows.length && <EmptyState title="Chưa tìm thấy vị trí" action={<Button onClick={() => setEditor({})}>Tạo JD mới</Button>}>Thử từ khóa khác hoặc bắt đầu một đợt tuyển mới.</EmptyState>}</div>
    {editor && <JobEditor job={editor.id ? editor : null} onClose={() => setEditor(null)} onSaved={saved => { selectJob(saved.id); setEditor(null); navigate(`/workflow?jd=${saved.id}&step=2`); }} />}
    {deleting && <Modal title="Xóa yêu cầu công việc?" onClose={() => setDeleting(null)}>
      <p className="form-intro">Bạn đang xóa “{deleting.title}”. Hãy kiểm tra các hồ sơ và kết quả của đợt tuyển trước khi tiếp tục.</p>
      <Alert>{error}</Alert>
      <div className="form-actions"><Button onClick={() => setDeleting(null)}>Giữ lại JD</Button><Button busy={busy} onClick={confirmDelete}>Xóa JD</Button></div>
    </Modal>}
  </>;
}
