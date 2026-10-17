import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Download } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext.jsx';
import { api } from '../services/api.js';
import { matches } from '../utils/format.js';
import { candidateStatus, candidateStatusLabels } from '../utils/candidateStatus.js';
import { Alert, Button, Loading, Metrics, PageHeading, SearchInput } from '../components/ui/Primitives.jsx';
import Select from '../components/ui/Select.jsx';
import CandidateTable from '../components/workspace/CandidateTable.jsx';
import CandidateDetail from '../components/workspace/CandidateDetail.jsx';
import InterviewModal from '../components/workspace/InterviewModal.jsx';

const statusOptions = [
  { value: 'all', label: 'Mọi trạng thái' },
  { value: 'PENDING', label: 'Chờ xem xét' },
  { value: 'SHORTLIST', label: 'Đã duyệt' },
  { value: 'REJECT', label: 'Đã loại' },
];

export default function ResultsPage() {
  const { revision, jobs } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const jobId = params.get('jd') || 'all';
  const jobOptions = [{ value: 'all', label: 'Tất cả đợt tuyển' }, ...jobs.map(item => ({ value: item.id, label: item.label || item.title }))];
  function changeJob(id) {
    setParams(previous => {
      const next = new URLSearchParams(previous);
      next.set('jd', id);
      return next;
    }, { replace: true });
  }
  const screenedOnly = params.get('screened') === '1';
  const [allRows, setAllRows] = useState([]);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [scoreFilter, setScoreFilter] = useState('all');
  const [sort, setSort] = useState('desc');
  const [selected, setSelected] = useState(null);
  const [interview, setInterview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadResults = useCallback(async (signal) => {
    try {
      const data = await api.results(signal);
      setAllRows(data);
      setError('');
    } catch (err) {
      if (!signal?.aborted) setError(err.message);
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    loadResults(controller.signal);
    return () => controller.abort();
  }, [loadResults, revision]);

  const jobRows = jobId === 'all' ? allRows : allRows.filter(row => row.job_id === jobId);
  const campaignRows = screenedOnly ? jobRows.filter(row => row.fit_score != null) : jobRows;
  const rows = campaignRows.filter(row =>
    matches(`${row.candidate_name} ${row.candidate_email} ${row.job_title}`, query)
    && (status === 'all' || candidateStatus(row.recruiter_status) === status)
    && (scoreFilter === 'all' || (scoreFilter === 'unscored' ? row.fit_score == null : (row.adjusted_score ?? row.fit_score ?? -1) >= 85)),
  ).sort((a, b) => ((a.adjusted_score ?? a.fit_score ?? -1) - (b.adjusted_score ?? b.fit_score ?? -1)) * (sort === 'desc' ? -1 : 1));

  const stats = [
    { label: 'Lần ứng tuyển', value: jobRows.length },
    { label: 'Đã sàng lọc', value: jobRows.filter(row => row.fit_score != null).length },
    { label: 'Đã duyệt', value: jobRows.filter(row => candidateStatus(row.recruiter_status) === 'SHORTLIST').length },
    { label: 'Đã phỏng vấn', value: jobRows.filter(row => row.interview_score != null).length },
  ];

  function exportCsv() {
    const cell = value => `"${String(value ?? '').replace(/^[=+@-]/, "'").replaceAll('"', '""')}"`;
    const content = [['Ứng viên', 'Email', 'Đợt tuyển', 'Điểm phù hợp', 'Cách tính điểm', 'Điểm phỏng vấn', 'Trạng thái'],
      ...rows.map(row => [row.candidate_name, row.candidate_email, row.job_title, row.adjusted_score ?? row.fit_score, row.fit_score == null ? 'Chưa sàng lọc' : row.scoring_version?.includes('level-rubric') ? 'Cũ: có thể gồm hành vi từ CV' : 'Điểm CV chuyên môn', row.interview_score, candidateStatusLabels[candidateStatus(row.recruiter_status)]])]
      .map(row => row.map(cell).join(',')).join('\r\n');
    const url = URL.createObjectURL(new Blob(['\uFEFF' + content], { type: 'text/csv;charset=utf-8;' }));
    const link = document.createElement('a'); link.href = url; link.download = 'recruit-studio-results.csv'; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <>
    <PageHeading eyebrow="KẾT QUẢ TUYỂN DỤNG" title={screenedOnly ? 'Xếp hạng CV đã sàng lọc.' : 'Kết quả qua mọi đợt tuyển.'} description="Mỗi dòng là một lần ứng tuyển vào một JD: điểm sàng lọc, phỏng vấn và quyết định. Kho ứng viên gom lịch sử theo từng người.">
      <label className="job-selector"><span>Đợt tuyển</span><Select value={jobId} onChange={changeJob} options={jobOptions} ariaLabel="Chọn đợt tuyển" /></label>
      <Button data-guide="res-export" onClick={exportCsv} disabled={!rows.length}><Download size={17} />Xuất CSV</Button>
    </PageHeading>
    <Metrics items={stats} guide="res-metrics" />
    <div className="list-toolbar" data-guide="res-filter">
      <SearchInput value={query} onChange={setQuery} placeholder="Tìm ứng viên hoặc JD…" />
      <Select value={status} onChange={setStatus} options={statusOptions} ariaLabel="Lọc trạng thái" />
      <Select value={scoreFilter} onChange={setScoreFilter} options={[{ value: 'all', label: 'Mọi mức điểm' }, { value: 'high', label: 'Từ 85 điểm' }, ...(!screenedOnly ? [{ value: 'unscored', label: 'Chưa sàng lọc' }] : [])]} ariaLabel="Lọc điểm" />
      <span className="result-count">{rows.length} kết quả</span>
    </div>
    <Alert>{error}</Alert>
    {loading ? <Loading /> : <CandidateTable rows={rows} showJob results ranked={screenedOnly} onOpen={setSelected} onInterview={setInterview} sort={sort} onSort={screenedOnly ? null : () => setSort(value => value === 'desc' ? 'asc' : 'desc')} />}
    {selected && <CandidateDetail candidate={selected} initialTab={selected.screening_result_id ? 'compare' : 'original'} onClose={() => { setSelected(null); loadResults(); }} />}
    {interview && <InterviewModal candidate={interview} onClose={() => { setInterview(null); loadResults(); }} />}
  </>;
}
