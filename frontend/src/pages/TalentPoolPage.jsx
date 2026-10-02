import { useEffect, useState } from 'react';
import { Database, FileText, Plus, RefreshCw } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext.jsx';
import { api } from '../services/api.js';
import { PageHeading, Badge, Avatar, Button, SearchInput, Alert, EmptyState, Loading } from '../components/ui/Primitives.jsx';
import CandidateDetail from '../components/workspace/CandidateDetail.jsx';
import { useAsync } from '../hooks/useAsync.js';
import { matches, dateLabel } from '../utils/format.js';

export default function TalentPoolPage() {
  const { job, attachResume, revision } = useWorkspace();
  const [tab, setTab] = useState('library');
  const [rows, setRows] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [selected, setSelected] = useState(null);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const { run, busy, error, setError } = useAsync();

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    async function loadLibrary() {
      setLoading(true);
      setError('');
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
  }, [revision]);

  async function findRecommendations() {
    run(async () => {
      if (!job?.jd_id) throw new Error('JD này chưa có phiên bản để tìm đề xuất.');
      const data = await api.recommendations(job.jd_id);
      setRecommendations(data.items || []);
    });
  }

  function openApplication(person, application) {
    setSelected({
      ...application,
      candidate_name: person.full_name,
      candidate_email: person.email,
      adjusted_score: application.fit_score,
    });
  }

  const inTab = tab === 'rejected'
    ? rows.filter(person => person.applications?.some(application => application.ever_rejected))
    : rows;
  const visible = inTab.filter(person => matches(
    `${person.full_name} ${person.email} ${(person.applications || []).map(application => application.job_title).join(' ')}`,
    query,
  ));

  return <>
    <PageHeading eyebrow="TÁI SỬ DỤNG" title="Kho ứng viên" description="Gồm ứng viên từ tất cả đợt tuyển đã lưu. Mỗi người có CV mới nhất và lịch sử đánh giá riêng theo từng JD.">
      <Badge>{inTab.length} ứng viên</Badge>
    </PageHeading>
    <p className="pool-explanation">“Từng bị loại” nghĩa là ứng viên đã bị loại ở ít nhất một đợt tuyển; các đợt khác có thể có quyết định khác. Mở từng đợt bên dưới để xem đánh giá và đúng phiên bản CV đã dùng khi đó.</p>
    <div className="pool-tabs tabs">
      <button className={tab === 'library' ? 'active' : ''} onClick={() => setTab('library')}>Tất cả ứng viên</button>
      <button className={tab === 'rejected' ? 'active' : ''} onClick={() => setTab('rejected')}>Từng bị loại</button>
    </div>
    <div className="list-toolbar"><SearchInput value={query} onChange={setQuery} placeholder="Tìm ứng viên, email, vị trí…" /><span className="result-count">{visible.length} kết quả</span></div>
    <Alert>{error}</Alert>
    {loading ? <Loading /> : visible.length ? <div className="pool-grid">{visible.map(person => <article className="pool-card" key={person.candidate_id}>
      <div className="pool-card-head"><Avatar name={person.full_name} size="large" /><div><h3>{person.full_name}</h3><p>{person.email}</p></div><Badge tone="neutral">CV mới nhất</Badge></div>
      <div className="pool-meta"><span><strong>Tệp hiện tại</strong>{person.file_name}</span><span><strong>Phiên bản</strong>{person.cv_version}</span><span><strong>Cập nhật</strong>{dateLabel(person.resume_created_at)}</span></div>
      <div className="pool-history"><h4>Lịch sử ứng tuyển · {person.applications?.length || 0} đợt</h4>
        {(person.applications || []).map(application => <div className="pool-history-row" key={application.application_id}>
          <div className="pool-history-heading"><strong>{application.job_title}</strong><Badge status={application.recruiter_status} /></div>
          <small>{dateLabel(application.applied_at)} · CV phiên bản {application.cv_version} · {application.screening_result_id ? `Điểm AI ${Math.round(Number(application.fit_score))}` : 'Chưa sàng lọc'}</small>
          {application.decision_reason && <p>Lý do quyết định gần nhất: {application.decision_reason}</p>}
          {application.rejection_reason && application.rejection_reason !== application.decision_reason && <p>Lý do từng loại: {application.rejection_reason}</p>}
          <Button variant="outline" onClick={() => openApplication(person, application)}><FileText size={15} />{application.screening_result_id ? 'Xem đánh giá & CV' : 'Xem CV gốc'}</Button>
        </div>)}
      </div>
      <Button variant="outline" busy={busy} disabled={!job || job.status !== 'OPEN' || !person.resume_id} onClick={() => run(() => attachResume(person))}><Plus size={16} />Thêm CV mới nhất vào {job?.title || 'đợt tuyển'}</Button>
    </article>)}</div> : <EmptyState title={query ? 'Chưa tìm thấy hồ sơ' : 'Kho ứng viên đang trống'}>Ứng viên sẽ xuất hiện ở đây sau khi CV được thêm vào một đợt tuyển.</EmptyState>}
    {tab === 'rejected' && <section className="recommendation-panel"><div><Database size={24} /><h2>Khám phá ứng viên phù hợp lại.</h2><p>Đối chiếu kỹ năng của CV từng bị loại với JD hiện tại. Chỉ đề xuất khi độ khớp kỹ năng &gt;85 và thỏa điều kiện thời gian.</p></div><Button variant="dark" onClick={findRecommendations} busy={busy} disabled={!job}><RefreshCw size={16} />Tìm đề xuất</Button>{recommendations.length > 0 && <div className="recommendation-list">{recommendations.map(row => <article key={row.resume_id}><Avatar name={row.full_name} /><div><strong>{row.full_name}</strong><small>{row.email}</small></div><Badge tone="green">{Math.round(row.score)}% độ khớp kỹ năng</Badge><Button busy={busy} disabled={!job || job.status !== 'OPEN'} onClick={() => run(() => attachResume(row))}>Thêm vào JD</Button></article>)}</div>}</section>}
    {selected && <CandidateDetail key={selected.application_id} candidate={selected} onClose={() => setSelected(null)} readOnly initialTab={selected.screening_result_id ? 'compare' : 'original'} />}
  </>;
}
