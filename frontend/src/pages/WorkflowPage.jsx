import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Plus, ArrowRight, FileText, RefreshCw } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext.jsx';
import { useAsync } from '../hooks/useAsync.js';
import { PageHeading, Button, Badge, Alert, EmptyState } from '../components/ui/Primitives.jsx';
import { workflowSteps } from '../components/landing/HowItWorks.jsx';
import JobEditor from '../components/workspace/JobEditor.jsx';
import CandidateTable from '../components/workspace/CandidateTable.jsx';
import CandidateDetail from '../components/workspace/CandidateDetail.jsx';
import InterviewModal from '../components/workspace/InterviewModal.jsx';
import CriteriaEditor from '../components/workflow/CriteriaEditor.jsx';
import ResumeIntake from '../components/workflow/ResumeIntake.jsx';
import TaskProgress from '../components/ui/TaskProgress.jsx';
import { screeningOptions } from '../services/api.js';
import { screeningKey, clearScreeningKey } from '../services/drafts.js';
import Term from '../guide/Term.jsx';

export default function WorkflowPage() {
  const { job, jobs, selectJob, candidates, loadCriteria, notify, refresh, detachCandidate, screen, rescreenCandidate, rescreeningIds } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const step = Math.min(4, Math.max(1, Number(params.get('step')) || 1));
  const [confirmed, setConfirmed] = useState(false);
  const [editor, setEditor] = useState(null);
  const [candidate, setCandidate] = useState(null);
  const [interview, setInterview] = useState(null);
  const [progress, setProgress] = useState(null);
  const { run, busy, error } = useAsync();
  const screenable = candidates.filter(row => row.cv_processing_status !== 'FAILED');
  // Only new or outdated results need another AI run; re-scoring everything is an explicit choice.
  const pending = screenable.filter(row => row.fit_score == null || row.screening_stale);
  const [confirmAll, setConfirmAll] = useState(false);

  function goStep(value) {
    const next = new URLSearchParams(params);
    next.set('step', String(value));
    if (job) next.set('jd', job.id);
    setParams(next);
  }

  useEffect(() => {
    let active = true;
    setConfirmed(false);
    setProgress(null);
    if (job) loadCriteria().then(result => { if (active) setConfirmed(Boolean(result.confirmed)); })
      .catch(err => { if (active) run(() => Promise.reject(err)); });
    return () => { active = false; };
  }, [job?.id]);

  function rescreen(targets, label) {
    setConfirmAll(false);
    run(async () => {
      if (!confirmed) throw new Error('Xác nhận tiêu chí ở bước 2 trước khi chạy lại.');
      if (!targets.length) throw new Error('Không có CV cần chấm.');
      const failures = [];
      let completed = 0;
      let processed = 0;
      setProgress({ label, completed: 0, total: targets.length, current: '', failed: 0 });
      for (const row of targets) {
        setProgress(current => ({ ...current, current: row.candidate_name }));
        try {
          await screen(row, screeningKey(job, row.application_id, screeningOptions));
          clearScreeningKey(row.application_id);
          completed++;
        } catch (err) { failures.push(`${row.candidate_name}: ${err.message}`); }
        finally { processed++; setProgress(current => ({ ...current, completed: processed, current: '', failed: failures.length })); }
      }
      refresh();
      setProgress(current => ({ ...current, label: failures.length ? 'Đã xong lượt chấm, có CV cần kiểm tra' : 'Đã chấm xong' }));
      if (failures.length) throw new Error(`Đã chấm ${completed}/${targets.length} CV. ${failures.join(' · ')}`);
      notify(`Đã chấm ${completed} CV theo tiêu chí hiện tại.`);
    });
  }

  // A finished batch clears itself after a few seconds; the close button is always available.
  useEffect(() => {
    if (busy || progress?.label !== 'Đã chấm xong') return undefined;
    const timer = setTimeout(() => setProgress(null), 6000);
    return () => clearTimeout(timer);
  }, [busy, progress?.label]);

  function remove(row) { run(() => detachCandidate(row)); }

  return <>
    <PageHeading eyebrow="QUY TRÌNH TUYỂN DỤNG" title="Từ yêu cầu đến quyết định." description={job?.title || 'Bắt đầu bằng việc tạo yêu cầu công việc.'}>
      <Badge>{confirmed ? 'Tiêu chí đã xác nhận' : 'Cần xác nhận tiêu chí'}</Badge>
    </PageHeading>
    <nav className="stepper" data-guide="stepper" aria-label="Các bước sàng lọc">
      {workflowSteps.map(([title], i) => <button key={title} className={step === i + 1 ? 'active' : step > i + 1 ? 'complete' : ''} onClick={() => goStep(i + 1)} disabled={busy} aria-current={step === i + 1 ? 'step' : undefined}><span>0{i + 1}</span>{title}</button>)}
    </nav>
    <Alert>{error}</Alert>
    <section className="workflow-panel">
      {step === 1 ? <>
        <div className="section-heading"><div><h2>Bắt đầu từ yêu cầu công việc.</h2><p className="muted">Chọn vị trí hoặc tạo một JD cho đợt tuyển mới.</p></div><Button variant="outline" data-guide="wf-create" onClick={() => setEditor({})}><Plus size={17} />Tạo JD mới</Button></div>
        <div className="jd-selection-grid" data-guide="jd-picker">{jobs.map(item => <button className={`jd-selection ${item.id === job?.id ? 'selected' : ''}`} key={item.id} onClick={() => { selectJob(item.id); const next = new URLSearchParams(params); next.set('jd', item.id); setParams(next, { replace: true }); }}><FileText size={23} /><strong>{item.label || item.title}</strong><span>{item.department || 'Chưa có phòng ban'}</span><Badge status={item.status} /></button>)}</div>
        {job && <div className="jd-text-preview"><div className="section-heading"><h3>Nội dung JD</h3><Button variant="text" onClick={() => setEditor(job)}>Chỉnh sửa</Button></div><p>{job.body}</p></div>}
        <div className="step-footer"><span className="muted">{job ? 'JD này sẽ được dùng để đối chiếu hồ sơ.' : 'Tạo JD để tiếp tục.'}</span><Button variant="primary" data-guide="wf-next" disabled={!job} onClick={() => goStep(2)}>Thiết lập tiêu chí <ArrowRight size={17} /></Button></div>
      </> : !job ? <EmptyState title="Chưa có yêu cầu công việc" action={<Button onClick={() => goStep(1)}>Quay về bước 1</Button>}>Tạo hoặc chọn một JD trước khi tiếp tục.</EmptyState>
        : step === 2 ? <CriteriaEditor key={job.id} onConfirmed={() => { setConfirmed(true); goStep(3); }} />
          : step === 3 ? <ResumeIntake key={job.id} confirmed={confirmed} onComplete={() => goStep(4)} />
            : <>
              <div className="section-heading"><div><h2>Rõ từng đánh giá.</h2><p className="muted">Xem bằng chứng, kiểm định nhận xét và quyết định trạng thái.</p></div><div className="heading-actions" data-guide="screen-actions">
                <Button variant="outline" disabled={busy || !screenable.length || confirmAll} onClick={() => setConfirmAll(true)}>Chấm lại tất cả</Button>
                <Button variant="primary" busy={busy} disabled={!pending.length} onClick={() => rescreen(pending, 'Đang sàng lọc CV chưa chấm hoặc điểm cũ')}><RefreshCw size={16} />{pending.length ? `Sàng lọc ${pending.length} CV chưa chấm / điểm cũ` : 'Tất cả CV đã có điểm mới'}</Button>
              </div></div>
              {confirmAll && <div className="confirm-strip" role="alert"><span>Chấm lại cả {screenable.length} CV sẽ gọi lại AI cho từng hồ sơ, kể cả CV đã có điểm mới.</span><Button variant="text" onClick={() => setConfirmAll(false)}>Hủy</Button><Button variant="dark" busy={busy} onClick={() => rescreen(screenable, 'Đang chấm lại tất cả CV')}>Chấm lại {screenable.length} CV</Button></div>}
              <div className="screening-summary" data-guide="screen-summary"><Badge>{candidates.length} hồ sơ</Badge><Badge tone="green">{candidates.filter(row => (row.adjusted_score ?? row.fit_score ?? 0) >= 85).length} từ 85 điểm</Badge><span className="muted">Mặc định chỉ chấm CV chưa có điểm hoặc có điểm cũ<Term k="stale" /> (JD, tiêu chí, trọng số hay CV đã thay đổi). CV không hợp lệ được bỏ qua.</span></div>
              {progress && <TaskProgress {...progress} active={busy} />}
              <div data-guide="screen-table"><CandidateTable rows={[...candidates].sort((a, b) => (b.adjusted_score ?? b.fit_score ?? -1) - (a.adjusted_score ?? a.fit_score ?? -1))} onOpen={setCandidate} onInterview={setInterview} onRemove={remove} onRescreen={row => run(() => rescreenCandidate(row))} rescreeningIds={rescreeningIds} /></div>
              <div className="step-footer"><Button onClick={() => goStep(3)}>Thêm CV</Button><span className="muted">AI gợi ý. Bạn quyết định.</span></div>
            </>}
    </section>
    {editor && <JobEditor job={editor.id ? editor : null} onClose={() => setEditor(null)} onSaved={saved => { selectJob(saved.id); setEditor(null); goStep(2); }} />}
    {candidate && <CandidateDetail candidate={candidate} onClose={() => setCandidate(null)} />}
    {interview && <InterviewModal candidate={interview} onClose={() => setInterview(null)} />}
  </>;
}

function BatchProgress({ progress, candidates, busy, onRetry }) {
  const events = Object.values(progress.items || {});
  const finished = events.filter(item => ['completed', 'skipped', 'failed'].includes(item.status)).length;
  const percent = progress.total ? Math.round((finished / progress.total) * 100) : 0;
  const names = new Map(candidates.map(item => [String(item.application_id), item.candidate_name]));
  const labels = { running: 'Đang chấm', completed: 'Hoàn tất', skipped: 'Dùng kết quả hiện tại', failed: 'Thất bại' };
  return <section className="batch-progress" aria-live="polite">
    <header><div><strong>{progress.phase === 'preparing_jd' ? 'Đang chuẩn bị JD…' : progress.phase === 'complete' ? 'Đã hoàn tất lượt chấm' : progress.phase === 'failed' ? 'Lượt chấm bị gián đoạn' : `Đang xử lý ${Math.min(finished + 1, progress.total)}/${progress.total}`}</strong><span>{percent}%</span></div><div className="batch-progress-track"><i style={{ width: `${percent}%` }} /></div>{progress.error && <p className="text-error">{progress.error}</p>}</header>
    {events.length > 0 && <div className="batch-progress-items">{events.map(item => <div key={item.application_id}><span>{names.get(String(item.application_id)) || item.application_id}</span><Badge tone={item.status === 'failed' ? 'red' : item.status === 'completed' ? 'green' : 'neutral'}>{labels[item.status] || item.status}</Badge>{item.status === 'failed' && <Button type="button" variant="text" disabled={busy} onClick={() => onRetry(item.application_id)}>Thử lại</Button>}</div>)}</div>}
  </section>;
}
