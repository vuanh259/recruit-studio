import { useEffect, useMemo, useState } from 'react';
import { Check, FileText, Plus } from 'lucide-react';
import { api } from '../../services/api.js';
import { matches } from '../../utils/format.js';
import Modal from '../ui/Modal.jsx';
import { Alert, Avatar, Badge, Button, EmptyState, Loading, SearchInput } from '../ui/Primitives.jsx';

export default function CandidateLibraryPicker({ job, candidates, onAttached, onClose }) {
  const [rows, setRows] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState('');
  const [attachedResumeIds, setAttachedResumeIds] = useState(() => new Set(
    candidates.map(candidate => String(candidate.resume_id)),
  ));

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

  const visible = useMemo(() => rows.filter(person => matches(
    `${person.full_name} ${person.email} ${person.file_name}`,
    query,
  )), [query, rows]);

  function isAttached(person) {
    return attachedResumeIds.has(String(person.resume_id))
      || (person.applications || []).some(application => String(application.job_id) === String(job.id));
  }

  async function attach(person) {
    if (!person.resume_id || isAttached(person)) return;
    setBusyId(person.candidate_id);
    setError('');
    try {
      await api.attach(job.id, person.resume_id);
      setAttachedResumeIds(current => new Set(current).add(String(person.resume_id)));
      onAttached(person);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  return <Modal
    title={`Chọn CV cho ${job.title}`}
    onClose={onClose}
    wide
    className="candidate-picker-modal"
    footer={<Button type="button" variant="primary" onClick={onClose}>Hoàn tất</Button>}
  >
    <p className="candidate-picker-intro">Chọn trực tiếp CV đã lưu. Hồ sơ sẽ được thêm vào đợt tuyển hiện tại mà không rời bước 3.</p>
    <div className="candidate-picker-toolbar"><SearchInput value={query} onChange={setQuery} placeholder="Tìm ứng viên, email hoặc tên tệp…" /><Badge>{visible.length} ứng viên</Badge></div>
    <Alert>{error}</Alert>
    {loading ? <Loading /> : visible.length ? <div className="candidate-picker-list">
      {visible.map(person => {
        const attached = isAttached(person);
        return <article className="candidate-picker-row" key={person.candidate_id}>
          <Avatar name={person.full_name} />
          <div className="candidate-picker-details"><strong>{person.full_name}</strong><span>{person.email}</span><small><FileText size={13} />{person.file_name || 'CV đã lưu'}</small></div>
          <Button type="button" variant={attached ? 'text' : 'outline'} busy={busyId === person.candidate_id} disabled={attached || busyId !== null} onClick={() => attach(person)}>
            {attached ? <><Check size={15} />Đã có trong đợt tuyển</> : <><Plus size={15} />Chọn CV</>}
          </Button>
        </article>;
      })}
    </div> : <EmptyState title={query ? 'Không tìm thấy ứng viên' : 'Kho ứng viên đang trống'}>Tải CV từ máy hoặc Google Drive để bắt đầu.</EmptyState>}
  </Modal>;
}
