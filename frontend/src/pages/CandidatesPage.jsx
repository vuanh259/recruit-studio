import { useState } from 'react';
import { Download, Plus } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { PageHeading, LinkButton, Button, SearchInput, Badge } from '../components/ui/Primitives.jsx';
import Select from '../components/ui/Select.jsx';
import CandidateTable from '../components/workspace/CandidateTable.jsx';
import CandidateDetail from '../components/workspace/CandidateDetail.jsx';
import InterviewModal from '../components/workspace/InterviewModal.jsx';
import ForwardModal from '../components/workspace/ForwardModal.jsx';
import { matches } from '../utils/format.js';
import { candidateStatus, candidateStatusLabels } from '../utils/candidateStatus.js';

const headings = {
  candidates: ['Hồ sơ, trong một không gian.', 'Xem điểm phù hợp, kiểm định bằng chứng và theo dõi từng ứng viên.'],
  approved: ['Những ứng viên tiếp theo.', 'Hồ sơ đã được recruiter duyệt. Tiếp tục xác minh qua phỏng vấn.'],
};
const statusOptions = [
  ['all', 'Mọi trạng thái'], ['PENDING', 'Chờ xem xét'],
  ['SHORTLIST', 'Đã duyệt'], ['REJECT', 'Đã loại'],
].map(([value, label]) => ({ value, label }));
const scoreOptions = [
  { value: 'all', label: 'Mọi mức điểm' }, { value: 'high', label: 'Từ 85 điểm' }, { value: 'unscored', label: 'Chưa sàng lọc' },
];

export default function CandidatesPage({ view = 'candidates' }) {
  const { candidates, job } = useWorkspace();
  const { user } = useAuth();
  const isHiringManager = user?.role === 'HIRING_MANAGER';
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [scoreFilter, setScoreFilter] = useState('all');
  const [sort, setSort] = useState('desc');
  const [selected, setSelected] = useState(null);
  const [interview, setInterview] = useState(null);
  const [forwarding, setForwarding] = useState(null);

  const base = view === 'approved' ? candidates.filter(row => candidateStatus(row.recruiter_status) === 'SHORTLIST') : candidates;
  const rows = base.filter(row => matches(`${row.candidate_name} ${row.candidate_email}`, query)
    && (status === 'all' || candidateStatus(row.recruiter_status) === status)
    && (scoreFilter === 'all' || (scoreFilter === 'unscored' ? row.fit_score == null : (row.adjusted_score ?? row.fit_score ?? -1) >= 85)))
    .sort((a, b) => ((a.adjusted_score ?? a.fit_score ?? -1) - (b.adjusted_score ?? b.fit_score ?? -1)) * (sort === 'desc' ? -1 : 1));

  function exportCsv() {
    const cell = value => `"${String(value ?? '').replace(/^[=+@-]/, "'").replaceAll('"', '""')}"`;
    const content = [['Ứng viên', 'Email', 'Vị trí', 'Điểm phù hợp', 'Cách tính điểm', 'Trạng thái', 'Điểm phỏng vấn'], ...rows.map(row => [row.candidate_name, row.candidate_email, row.job_title, row.adjusted_score ?? row.fit_score, row.fit_score == null ? 'Chưa sàng lọc' : row.scoring_version?.includes('level-rubric') ? 'Cũ: có thể gồm hành vi từ CV' : 'Điểm CV chuyên môn', candidateStatusLabels[candidateStatus(row.recruiter_status)], row.interview_score])]
      .map(row => row.map(cell).join(',')).join('\r\n');
    const url = URL.createObjectURL(new Blob(['\uFEFF' + content], { type: 'text/csv;charset=utf-8;' }));
    const link = document.createElement('a'); link.href = url; link.download = 'recruit-studio-candidates.csv'; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <>
    <PageHeading eyebrow={isHiringManager ? 'HIRING MANAGER WORKSPACE' : 'CANDIDATE WORKSPACE'} title={isHiringManager ? (view === 'approved' ? 'Hồ sơ đã duyệt' : 'Hồ sơ được chuyển tiếp') : headings[view][0]} description={isHiringManager ? 'Kiểm tra bằng chứng đối chiếu CV - JD và đưa ra quyết định duyệt hoặc loại.' : headings[view][1]}>
      <Button onClick={exportCsv} disabled={!rows.length}><Download size={17} />Xuất CSV</Button>
      {!isHiringManager && <LinkButton to={`/workflow${job ? `?jd=${job.id}&step=3` : ''}`}><Plus size={17} />Thêm hồ sơ</LinkButton>}
    </PageHeading>
    <div className="candidate-summary"><span>{job?.title || 'Chưa chọn JD'}</span><Badge>{base.length} hồ sơ</Badge><span className="muted">Điểm cao không tự động duyệt ứng viên.</span></div>
    <div className="list-toolbar">
      <SearchInput value={query} onChange={setQuery} placeholder="Tìm tên hoặc email ứng viên…" />
      <Select value={status} onChange={setStatus} options={statusOptions} ariaLabel="Lọc trạng thái ứng viên" />
      <Select value={scoreFilter} onChange={setScoreFilter} options={scoreOptions} ariaLabel="Lọc điểm" />
      <span className="result-count">{rows.length} hồ sơ</span>
    </div>
    <CandidateTable rows={rows} onOpen={setSelected} onInterview={isHiringManager ? null : setInterview} onForward={isHiringManager ? null : setForwarding} sort={sort} onSort={() => setSort(value => value === 'desc' ? 'asc' : 'desc')} />
    {selected && <CandidateDetail candidate={selected} onForward={isHiringManager ? null : setForwarding} onClose={() => setSelected(null)} />}
    {interview && <InterviewModal candidate={interview} onClose={() => setInterview(null)} />}
    {forwarding && <ForwardModal candidate={forwarding} onClose={() => setForwarding(null)} />}
  </>;
}
