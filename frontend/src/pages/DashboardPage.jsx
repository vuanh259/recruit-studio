import { useState } from 'react';
import { Plus, ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useWorkspace } from '../context/WorkspaceContext.jsx';
import { Button, LinkButton, Loading, Metrics } from '../components/ui/Primitives.jsx';
import { Orbit } from '../components/landing/ClosingSection.jsx';
import { workflowSteps } from '../components/landing/HowItWorks.jsx';
import Select from '../components/ui/Select.jsx';
import CandidateTable from '../components/workspace/CandidateTable.jsx';
import CandidateDetail from '../components/workspace/CandidateDetail.jsx';
import JobEditor from '../components/workspace/JobEditor.jsx';
import ForwardModal from '../components/workspace/ForwardModal.jsx';
import { candidateStatus } from '../utils/candidateStatus.js';
export default function DashboardPage() {
  const { jobs, job, jobGroups, selectJob, candidates, candidatesPending, isHiringManager, senderFilter } = useWorkspace(); const [editing, setEditing] = useState(false); const [candidate, setCandidate] = useState(null); const [forwarding, setForwarding] = useState(null); const [filter, setFilter] = useState('all');
  const jobOptions = [
    { value: 'all', label: 'Tất cả đợt tuyển' },
    ...(isHiringManager
      ? (jobGroups || []).map(group => ({ value: group.id, label: group.label }))
      : jobs.map(item => ({ value: item.id, label: item.label || item.title }))),
  ];
  const navigationParams = new URLSearchParams();
  if (job) navigationParams.set('jd', job.id);
  if (isHiringManager) navigationParams.set('sender', senderFilter);
  const query = navigationParams.size ? `?${navigationParams}` : '';
  const stats = [{ label: 'Đợt tuyển đang mở', value: jobs.filter(row => row.status === 'OPEN').length }, { label: 'Hồ sơ ứng viên', value: jobs.reduce((sum, row) => sum + (row.total_applications || 0), 0) }, { label: 'Chờ xem xét', value: jobs.reduce((sum, row) => sum + (row.pending_count || 0), 0) }, { label: 'Đã duyệt', value: jobs.reduce((sum, row) => sum + (row.approved_count || 0), 0) }];
  const visible = candidates.filter(row => filter === 'all' || candidateStatus(row.recruiter_status) === 'PENDING').sort((a, b) => (b.adjusted_score ?? b.fit_score ?? -1) - (a.adjusted_score ?? a.fit_score ?? -1)).slice(0, 4);
  return <><section className="dashboard-hero"><div><span className="eyebrow">RECRUITMENT WORKSPACE</span><h1>Tìm đúng người.<br />Rõ từng quyết định.</h1><p>Sàng lọc CV, đối chiếu bằng chứng và chọn ứng viên phù hợp.</p><div className="hero-actions" data-guide="hero-actions"><LinkButton to={`/workflow${query}`}>Bắt đầu sàng lọc <ArrowUpRight size={19} /></LinkButton><Button variant="outline" onClick={() => setEditing(true)}><Plus size={18} />Tạo JD mới</Button></div></div><div className="ai-card"><h2>AI gợi ý.<br /><span>Bạn quyết định.</span></h2><p>Mỗi đánh giá đều đi cùng bằng chứng.</p><Orbit /></div></section><Metrics items={stats} guide="metrics" /><div className="dashboard-grid"><div data-guide="featured"><div className="section-heading candidate-section-heading"><div className="featured-candidates-heading"><h2>Ứng viên nổi bật</h2><div className="featured-job-selector"><span>Đợt tuyển / JD</span><Select value={job?.id || ''} onChange={selectJob} options={jobOptions} ariaLabel="Chọn đợt tuyển cho ứng viên nổi bật" disabled={!jobs.length} /></div></div><div className="segmented"><button className={filter === 'all' ? 'active' : ''} onClick={() => setFilter('all')}>Tất cả</button><button className={filter === 'pending' ? 'active' : ''} onClick={() => setFilter('pending')}>Chờ xem xét</button></div></div>{candidatesPending ? <Loading /> : <CandidateTable rows={visible} onOpen={setCandidate} onForward={isHiringManager ? null : setForwarding} />}<Link to={`/candidates${query}`} className="text-link">Xem hồ sơ & sàng lọc <ArrowUpRight size={17} /></Link></div><aside className="workflow-guide" data-guide="workflow-card"><h2>Bắt đầu một đợt tuyển</h2><ol>{workflowSteps.map(([title, text], i) => <li key={title}><span>0{i + 1}</span><div><strong>{title}</strong><p>{text}</p></div></li>)}</ol><LinkButton to={`/workflow${query}`}>Tiếp tục quy trình <ArrowUpRight size={18} /></LinkButton></aside></div>{editing && <JobEditor onClose={() => setEditing(false)} />}{candidate && <CandidateDetail candidate={candidate} onForward={isHiringManager ? null : setForwarding} onClose={() => setCandidate(null)} />}{forwarding && <ForwardModal candidate={forwarding} onClose={() => setForwarding(null)} />}</>;
}
