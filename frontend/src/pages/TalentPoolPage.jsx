import { useEffect, useState } from 'react';
import { ChevronDown, ExternalLink, FileText, Plus, Trash2 } from 'lucide-react';
import { api } from '../services/api.js';
import { useWorkspace } from '../context/WorkspaceContext.jsx';
import { PageHeading, Badge, Avatar, Button, SearchInput, Alert, EmptyState, Loading } from '../components/ui/Primitives.jsx';
import Modal from '../components/ui/Modal.jsx';
import DocumentViewer from '../components/workspace/DocumentViewer.jsx';
import { matches, dateLabel } from '../utils/format.js';

export default function TalentPoolPage() {
  const { jobs, refresh } = useWorkspace();
  const [rows, setRows] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(null);
  const [document, setDocument] = useState(null);
  const [documentError, setDocumentError] = useState('');
  const [deleting, setDeleting] = useState(null);
  const [expandedId, setExpandedId] = useState(null);
  const [notice, setNotice] = useState('');

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    async function loadLibrary() {
      try {
        const all = [];
        while (true) {
          const page = await api.library(all.length, controller.signal);
          const items = page.items || [];
          all.push(...items);
          if (items.length < 100) break;
        }
        if (active) setRows(all);
      } catch (err) {
        if (active && !controller.signal.aborted) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    loadLibrary();
    return () => { active = false; controller.abort(); };
  }, []);

  useEffect(() => {
    if (!selected) return undefined;
    let active = true;
    let url;
    setDocument(null);
    setDocumentError('');
    api.resumeBlob(selected.drive_file_id).then(blob => {
      if (!active) return;
      url = URL.createObjectURL(blob);
      setDocument({ url, mime: blob.type, blob });
    }).catch(err => { if (active) setDocumentError(err.message); });
    return () => { active = false; if (url) URL.revokeObjectURL(url); };
  }, [selected]);

  async function removeCandidate() {
    if (!deleting) return;
    setBusyId(deleting.candidate_id);
    setError('');
    try {
      await api.removeFromLibrary(deleting.candidate_id);
      setRows(current => current.filter(person => person.candidate_id !== deleting.candidate_id));
      setDeleting(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  async function attachCandidate(person, job) {
    setBusyId(person.candidate_id);
    setError('');
    setNotice('');
    try {
      const result = await api.attach(job.id, person.resume_id);
      if (!result.reused) {
        setRows(current => current.map(row => row.candidate_id === person.candidate_id ? {
          ...row,
          applications: [{ application_id: result.application_id, job_id: job.id, job_title: job.title }, ...(row.applications || [])],
        } : row));
      }
      setNotice(result.reused ? `${person.full_name} đã có CV này trong ${job.title}.` : `Đã thêm CV của ${person.full_name} vào ${job.title}.`);
      setExpandedId(null);
      refresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  const openJobs = jobs.filter(job => job.status === 'OPEN');

  const visible = rows.filter(person => matches(
    `${person.full_name} ${person.email} ${(person.applications || []).map(application => application.job_title).join(' ')}`,
    query,
  ));

  return <>
    <PageHeading eyebrow="HỒ SƠ" title="Kho ứng viên" description="Xem CV hiện tại và các vị trí ứng viên đã ứng tuyển.">
      <Badge>{rows.length} ứng viên</Badge>
    </PageHeading>
    <div className="list-toolbar" data-guide="pool-search"><SearchInput value={query} onChange={setQuery} placeholder="Tìm ứng viên, email, vị trí…" /><span className="result-count">{visible.length} kết quả</span></div>
    <Alert>{error}</Alert>
    {notice && <div className="pool-notice" role="status">{notice}</div>}
    <div data-guide="pool-list">{loading ? <Loading /> : visible.length ? <div className="pool-grid">{visible.map(person => <article className="pool-card" key={person.candidate_id}>
      <div className="pool-card-head"><Avatar name={person.full_name} size="large" /><div><h3>{person.full_name}</h3><p>{person.email}</p></div></div>
      <div className="pool-meta"><span><strong>CV hiện tại</strong>{person.file_name}</span><span><strong>Cập nhật</strong>{dateLabel(person.resume_created_at)}</span></div>
      <div className="pool-history"><h4>Vị trí đã ứng tuyển</h4>
        {(person.applications || []).length ? [...new Set(person.applications.map(application => application.job_title))].map(title => <p key={title}>{title}</p>) : <p>Chưa có vị trí ứng tuyển</p>}
      </div>
      <div className="pool-actions"><Button variant="outline" disabled={!person.drive_file_id} onClick={() => setSelected(person)}><FileText size={15} />Xem CV</Button><Button variant="outline" onClick={() => setDeleting(person)}><Trash2 size={15} />Xóa ứng viên</Button><Button variant="outline" disabled={!person.resume_id || !openJobs.length} title={!openJobs.length ? 'Chưa có đợt tuyển đang mở' : undefined} aria-expanded={expandedId === person.candidate_id} aria-controls={expandedId === person.candidate_id ? `pool-jobs-${person.candidate_id}` : undefined} onClick={() => setExpandedId(current => current === person.candidate_id ? null : person.candidate_id)}><Plus size={15} />Thêm CV vào đợt tuyển <ChevronDown size={14} /></Button></div>
      {expandedId === person.candidate_id && <div id={`pool-jobs-${person.candidate_id}`} className="pool-job-menu" aria-label={`Chọn đợt tuyển cho ${person.full_name}`}>
        {openJobs.map(job => <Button key={job.id} variant="text" busy={busyId === person.candidate_id} onClick={() => attachCandidate(person, job)}>{job.title}</Button>)}
      </div>}
    </article>)}</div> : <EmptyState title={query ? 'Chưa tìm thấy hồ sơ' : 'Kho ứng viên đang trống'}>Ứng viên sẽ xuất hiện ở đây sau khi CV được thêm vào một đợt tuyển.</EmptyState>}</div>
    {selected && <Modal title={`CV của ${selected.full_name}`} onClose={() => setSelected(null)} wide><Alert>{documentError}</Alert>{!document && !documentError ? <Loading /> : document ? <DocumentViewer url={document.url} mime={document.mime} blob={document.blob} filename={selected.file_name || 'CV.docx'} title={`CV của ${selected.full_name}`} /> : null}</Modal>}
    {deleting && <Modal title="Xóa ứng viên khỏi kho?" onClose={() => setDeleting(null)} footer={<div className="pool-actions"><Button variant="outline" onClick={() => setDeleting(null)}>Hủy</Button><Button variant="primary" busy={busyId === deleting.candidate_id} onClick={removeCandidate}>Xóa khỏi kho</Button></div>}><p>Ứng viên {deleting.full_name} sẽ không còn trong Kho ứng viên. Lịch sử ứng tuyển và kết quả đánh giá trước đây vẫn được giữ.</p></Modal>}
  </>;
}
