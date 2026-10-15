import { useEffect, useRef, useState } from 'react';
import { Upload, FileText, X, Link as LinkIcon, Check, ArrowRight, ExternalLink } from 'lucide-react';
import { useWorkspace } from '../../context/WorkspaceContext.jsx';
import { Button, Alert, Badge } from '../ui/Primitives.jsx';
import { validateFile } from '../../utils/format.js';
import { resumeValidity } from '../../utils/candidateStatus.js';
import { readDrafts, writeDrafts, screeningKey, clearScreeningKey } from '../../services/drafts.js';
import { api, screeningOptions } from '../../services/api.js';
import CandidateLibraryPicker from './CandidateLibraryPicker.jsx';
import TaskProgress from '../ui/TaskProgress.jsx';

const PREFLIGHT_CONCURRENCY = 2;

export default function ResumeIntake({ confirmed, onComplete }) {
  const { job, candidates, uploadResume, screen, notify, refresh } = useWorkspace(); const [entries, setEntries] = useState([]); const [ready, setReady] = useState(false); const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [source, setSource] = useState('file'); const [driveUrl, setDriveUrl] = useState('');
  const [dragging, setDragging] = useState(false);
  const [checking, setChecking] = useState(false);
  const [removingId, setRemovingId] = useState(null);
  const [phase, setPhase] = useState('idle');
  const [progress, setProgress] = useState(null);
  const [libraryOpen, setLibraryOpen] = useState(false);
  const [showExisting, setShowExisting] = useState(false);
  const stopRequested = useRef(false);
  const uploadAbort = useRef(null);
  const pipelineInFlight = useRef(false);
  useEffect(() => { let active = true; setReady(false); readDrafts(job.id).then(rows => { if (active) setEntries(rows.filter(row => row.status !== 'error' && row.status !== 'done' && row.status !== 'duplicate').map(row => ({ ...row, status: row.upload ? 'uploaded' : 'ready' }))); }).catch(() => { if (active) setError('Trình duyệt không lưu được tệp nháp. Giữ trang mở đến khi hoàn tất upload.'); }).finally(() => { if (active) setReady(true); }); return () => { active = false; }; }, [job.id]);
  useEffect(() => { if (ready) writeDrafts(job.id, entries).catch(() => setError('Không thể lưu tệp nháp trong trình duyệt.')); }, [entries, ready, job.id]);
  const update = (id, patch) => setEntries(current => current.map(row => row.id === id ? { ...row, ...patch } : row));
  async function addFiles(files) {
    if (checking || busy || !files.length) return;
    setError('');
    if (entries.length + files.length > 50) { setError('Tối đa 50 CV mỗi lượt. Hoàn tất lượt này rồi bấm “Lượt mới”.'); return; }
    setChecking(true);
    const errors = [];
    try {
      const valid = [];
      for (const file of files) {
        try { validateFile(file); valid.push(file); } catch (err) { errors.push(`${file.name}: ${err.message}`); }
      }
      if (!valid.length) return;
      // 1) Hash locally and look up saved CVs first, so known files are never sent for checking.
      const seen = new Set(entries.map(row => row.hash).filter(Boolean));
      const hashed = [];
      for (const file of valid) {
        const bytes = await file.arrayBuffer();
        const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), byte => byte.toString(16).padStart(2, '0')).join('');
        const duplicate = seen.has(hash); seen.add(hash);
        hashed.push({ id: crypto.randomUUID(), file, hash, duplicate });
      }
      let knownByHash = new Map();
      const fresh = hashed.filter(item => !item.duplicate).map(item => item.hash);
      if (fresh.length) {
        try {
          const checked = await api.checkResumes({ job_id: job.id, hashes: fresh });
          knownByHash = new Map(checked.items.map(item => [item.hash, item]));
        } catch (err) {
          errors.push(`Chưa kiểm tra được CV đã lưu: ${err.message}. Hệ thống vẫn kiểm tra khi tải lên.`);
        }
      }
      // 2) Only new files need the server-side CV check, a few at a time.
      const queue = hashed.filter(item => !item.duplicate && !knownByHash.has(item.hash));
      const total = queue.length;
      const rejected = new Set();
      let checkedCount = 0;
      if (total) setProgress({ label: 'Đang kiểm tra CV', completed: 0, total, current: '', failed: 0 });
      async function worker() {
        while (queue.length) {
          const item = queue.shift();
          try { const checked = await api.preflightResume(item.file); item.warnings = checked.warnings || []; }
          catch (err) { rejected.add(item.id); errors.push(`${item.file.name}: ${err.message}`); }
          finally { checkedCount++; setProgress(current => current && { ...current, completed: checkedCount, failed: rejected.size }); }
        }
      }
      await Promise.all(Array.from({ length: Math.min(PREFLIGHT_CONCURRENCY, total) }, worker));
      const accepted = hashed.filter(item => !rejected.has(item.id)).map(item => {
        const known = knownByHash.get(item.hash);
        return {
          id: item.id, file: item.file, hash: item.hash, source: 'file', label: item.file.name, known,
          status: item.duplicate ? 'duplicate' : known ? 'known' : 'ready',
          error: item.duplicate ? 'Tệp này đã có trong lượt hiện tại.' : '',
          warnings: item.warnings || [],
        };
      });
      setEntries(current => [...current, ...accepted]);
    } catch (err) {
      errors.push(err.message);
    } finally { setChecking(false); setProgress(null); setError(errors.join(' ')); }
  }
  async function removeExisting(row) {
    setRemovingId(row.application_id); setError('');
    try {
      await api.detachApplication(row.application_id);
      setEntries(current => current.filter(entry => entry.known?.application_id !== row.application_id && entry.upload?.application_id !== row.application_id));
      refresh(); notify(`Đã gỡ ${row.candidate_name} khỏi đợt tuyển. CV vẫn còn trong kho.`);
    } catch (err) { setError(err.message); }
    finally { setRemovingId(null); }
  }
  function candidateAttached(person) {
    refresh();
    notify(`Đã thêm CV của ${person.full_name} vào ${job.title}.`);
  }
  function addDrive() {
    try {
      const url = new URL(driveUrl.trim());
      const id = url.pathname.match(/\/d\/([a-zA-Z0-9_-]+)(?:\/|$)/)?.[1] || url.searchParams.get('id') || '';
      if (url.protocol !== 'https:' || !['drive.google.com', 'docs.google.com'].includes(url.hostname) || url.username || url.password || url.pathname.includes('/folders/') || !/^[a-zA-Z0-9_-]{5,200}$/.test(id)) throw new Error();
      if (entries.length >= 50) { setError('Tối đa 50 CV mỗi lượt. Hoàn tất lượt này rồi bấm “Lượt mới”.'); return; }
      if (entries.some(row => row.url === url.href)) { setError('Liên kết này đã có trong lượt hiện tại.'); return; }
      setEntries(current => [...current, { id: crypto.randomUUID(), source: 'drive', url: url.href, label: 'CV từ Google Drive', status: 'ready' }]);
      setDriveUrl(''); setError('');
    } catch { setError('Nhập liên kết HTTPS đến một tệp trên Google Drive hoặc Google Docs, không dùng link thư mục.'); }
  }
  async function runPipeline(event) {
    event.preventDefault();
    if (pipelineInFlight.current || busy || checking) return;
    pipelineInFlight.current = true;
    setBusy(true); setPhase('uploading'); setProgress(null); setError(''); stopRequested.current = false; const failures = []; const uploadedRows = [];
    const batchEntries = entries.map(row => ({ ...row }));
    const mark = (id, patch) => {
      if (!id) return;
      const row = batchEntries.find(item => item.id === id);
      if (row) Object.assign(row, patch);
      update(id, patch);
    };
    if (!confirmed) { setError('Xác nhận tiêu chí ở bước 2 trước khi sàng lọc.'); setPhase('idle'); setBusy(false); pipelineInFlight.current = false; return; }
    if (job.status !== 'OPEN') { setError('Đợt tuyển đang tạm dừng hoặc đã đóng. Mở lại đợt tuyển để tiếp tục.'); setPhase('idle'); setBusy(false); pipelineInFlight.current = false; return; }
    let completed = 0; let duplicates = 0;
    const pendingEntries = entries.filter(row => !['done', 'duplicate'].includes(row.status));
    let uploadProcessed = 0; let uploadFailures = 0;
    setProgress({ label: 'Đang tải và gắn CV', completed: 0, total: pendingEntries.length, current: '', failed: 0 });
    try {
      for (const entry of pendingEntries) {
        if (stopRequested.current) break;
        let countUpload = true;
        setProgress(current => ({ ...current, current: entry.label }));
        try {
          mark(entry.id, { status: entry.upload ? 'uploaded' : 'uploading', error: '' });
          let uploaded = entry.upload;
          if (!uploaded && entry.known?.application_id) uploaded = { ...entry.known, reused: true, already_applied: true };
          if (!uploaded && entry.known?.resume_id) {
            try {
              uploaded = { ...entry.known, ...await api.attach(job.id, entry.known.resume_id), reused: true };
            } catch (attachErr) {
              console.warn('Could not attach existing CV, falling back to direct upload:', attachErr);
              uploaded = null;
            }
          }
          if (!uploaded) {
            if (!entry.file && entry.source === 'file') {
              throw new Error('Vui lòng chọn lại tệp CV từ máy để tải lên.');
            }
            const controller = new AbortController();
            uploadAbort.current = controller;
            uploaded = await uploadResume(entry, controller.signal);
            uploadAbort.current = null;
          }
          if (uploaded.already_applied && candidates.some(row => row.application_id === uploaded.application_id && row.fit_score != null)) {
            mark(entry.id, { upload: uploaded, status: 'duplicate' }); duplicates++; continue;
          }
          mark(entry.id, { upload: uploaded, status: 'uploaded' }); uploadedRows.push({ entry, uploaded });
        } catch (err) {
          uploadAbort.current = null;
          if (stopRequested.current && err.name === 'AbortError') { countUpload = false; mark(entry.id, { status: entry.known ? 'known' : 'ready' }); break; }
          uploadFailures++; failures.push(`${entry.label}: ${err.message}`); mark(entry.id, { status: 'error', error: err.message });
        } finally {
          if (countUpload) uploadProcessed++;
          setProgress(current => ({ ...current, completed: uploadProcessed, current: '', failed: uploadFailures }));
        }
      }
      setPhase('screening');
      // CVs attached earlier (e.g. from the talent pool) but never scored are screened in the same pass.
      const queued = new Set(uploadedRows.map(row => String(row.uploaded?.application_id || '')));
      if (!stopRequested.current) for (const row of unscreenedExisting) {
        const appId = String(row.application_id || '');
        if (appId && !queued.has(appId)) {
          queued.add(appId);
          uploadedRows.push({ entry: { id: null, label: row.candidate_name }, uploaded: { application_id: row.application_id } });
        }
      }
      // Deduplicate uploadedRows by application_id so no application is screened twice in the same pass
      const seenScreeningAppIds = new Set();
      const rowsToScreen = uploadedRows.filter(row => {
        const appId = String(row.uploaded?.application_id || '');
        if (!appId || seenScreeningAppIds.has(appId)) return false;
        seenScreeningAppIds.add(appId);
        return true;
      });
      let screened = 0; let screeningFailures = 0;
      setProgress({ label: 'Đang sàng lọc CV', completed: 0, total: rowsToScreen.length, current: '', failed: 0 });
      for (const { entry, uploaded } of rowsToScreen) {
        const markApplication = patch => uploadedRows.filter(row => String(row.uploaded.application_id) === String(uploaded.application_id)).forEach(row => mark(row.entry.id, patch));
        setProgress(current => ({ ...current, current: entry.label }));
        try {
          markApplication({ status: 'screening' });
          await screen({ application_id: uploaded.application_id }, screeningKey(job, uploaded.application_id, screeningOptions));
          clearScreeningKey(uploaded.application_id);
          markApplication({ status: 'done' });
          completed++;
        }
        catch (err) {
          screeningFailures++;
          failures.push(`${entry.label}: ${err.message}`);
          markApplication({ status: 'error', error: err.message });
          // Quota affects the whole batch. Keep the remaining saved CVs queued.
          if (err.status === 429) break;
        }
        finally {
          screened++;
          setProgress(current => ({ ...current, completed: screened, current: '', failed: screeningFailures }));
        }
      }
      try { await writeDrafts(job.id, batchEntries); } catch { setError('Không thể lưu trạng thái lượt CV trong trình duyệt.'); }
      setEntries(current => current.filter(row => row.status !== 'done' && row.status !== 'duplicate'));
      refresh(); setPhase('idle'); setBusy(false); setProgress(current => current?.total ? { ...current, label: failures.length ? 'Đã xong lượt sàng lọc, có CV cần kiểm tra' : 'Đã sàng lọc xong', current: '' } : null); if (failures.length) setError(failures.join(' · ')); else if (completed) { notify(`Đã sàng lọc ${completed} CV${stopRequested.current ? ' sau khi dừng upload' : ''}.`); onComplete(); } else if (duplicates) { notify('Các CV này đã có trong JD và đã được sàng lọc.'); onComplete(); } else if (candidates.length) onComplete();
    } catch (err) {
      setError(err.message || 'Không thể hoàn tất lượt sàng lọc. Vui lòng thử lại.');
    } finally {
      pipelineInFlight.current = false;
      uploadAbort.current = null;
      setBusy(false);
      setPhase('idle');
    }
  }
  function stopUpload() { stopRequested.current = true; uploadAbort.current?.abort(); }
  const statuses = { ready: 'Sẵn sàng', checking: 'Đang kiểm tra…', known: 'Đã lưu trong kho', uploading: 'Đang upload…', uploaded: 'Đã upload', screening: 'Đang phân tích…', done: 'Đã sàng lọc', duplicate: 'Đã có · không tải lại', error: 'Chưa hoàn tất' };
  const remaining = entries.filter(entry => !['done', 'duplicate'].includes(entry.status)).length;
  const unscored = candidates.filter(candidate => candidate.fit_score == null).length;
  const unscreenedExisting = candidates.filter(candidate => candidate.fit_score == null);
  return <form className="resume-intake" onSubmit={runPipeline} aria-busy={busy}>
    <div className="section-heading"><div><h2>Thêm CV ứng viên</h2><p className="muted">Kéo thả tệp hoặc nhập link Google Drive. Mỗi lượt tối đa 50 CV; hệ thống nhận diện và dùng lại CV đã lưu.</p></div><Badge>{entries.length}/50 CV trong lượt</Badge></div>
    <Alert>{error}</Alert>
    {progress && <TaskProgress {...progress} active={checking || busy} />}
    {!confirmed && <p className="note-panel">Bạn có thể thêm CV trước. Hãy xác nhận tiêu chí ở bước 2 trước khi bắt đầu sàng lọc.</p>}
    {job.status !== 'OPEN' && <p className="note-panel">Đợt tuyển chưa mở. Mở đợt tuyển trong Quản lý JD để tải lên và sàng lọc CV.</p>}
    <fieldset disabled={busy || !ready || checking}>
      <div className="segmented source-tabs" data-guide="cv-source" role="group" aria-label="Nguồn CV">
        <button type="button" className={source === 'file' ? 'active' : ''} aria-pressed={source === 'file'} onClick={() => setSource('file')}><Upload size={16} />Tải CV từ máy</button>
        <button type="button" className={source === 'drive' ? 'active' : ''} aria-pressed={source === 'drive'} onClick={() => setSource('drive')}><LinkIcon size={16} />Link Google Drive</button>
      </div>
      {source === 'file' ? <label data-guide="cv-input" className={`file-drop cv-drop ${dragging ? 'dragging' : ''}`} onDragOver={event => { event.preventDefault(); if (!busy && ready) setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={event => { event.preventDefault(); setDragging(false); if (!busy && ready) addFiles(Array.from(event.dataTransfer.files)); }}>
        <Upload size={32} strokeWidth={1.5} /><strong>{dragging ? 'Thả tệp vào đây để thêm CV' : 'Kéo thả CV vào đây'}</strong><span>hoặc nhấn để chọn tệp từ máy</span><small>PDF hoặc Word (.docx) · Tối đa 10 MB/tệp · 50 CV/lượt</small>
        <input type="file" multiple accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" aria-label="Chọn tệp CV" onChange={event => { addFiles(Array.from(event.target.files || [])); event.target.value = ''; }} />
      </label> : <div className="cv-drive-panel" data-guide="cv-input"><div className="drive-input"><label className="field">Liên kết tệp CV trên Google Drive<input type="url" value={driveUrl} onChange={event => setDriveUrl(event.target.value)} onKeyDown={event => { if (event.key === 'Enter') { event.preventDefault(); addDrive(); } }} placeholder="https://drive.google.com/file/d/.../view" /></label><Button type="button" onClick={addDrive} disabled={!driveUrl.trim()}><LinkIcon size={16} />Thêm liên kết</Button></div><p className="hint">Dùng liên kết đến một tệp PDF, DOCX hoặc Google Docs, không phải thư mục. Tệp cần cho phép hệ thống đọc qua liên kết hoặc tài khoản Google Drive đã kết nối.</p></div>}
      {!ready && <p role="status" className="hint">Đang khôi phục danh sách CV đã chọn…</p>}
      {entries.length > 0 && <div className="upload-list" aria-label="Danh sách CV đã chọn">{entries.map(entry => <article className="upload-row" key={entry.id}>
        {entry.source === 'drive' ? <LinkIcon size={21} /> : <FileText size={21} />}
        <div className="upload-row-main"><strong>{entry.label}</strong>{entry.source === 'drive' && <a className="cv-source-link" href={entry.url} target="_blank" rel="noreferrer">Xem tệp Drive <ExternalLink size={12} /></a>}{entry.known && <small className="cv-known">Đã lưu: {entry.known.candidate_name} · CV phiên bản {entry.known.cv_version}{entry.known.application_id ? ' · Đã có trong JD này' : ' · Sẽ dùng lại cho JD này'}</small>}{entry.upload && <small className="cv-known">{entry.upload.reused ? 'Dùng CV đã lưu' : 'Đã tải lên kho'} · Phiên bản {entry.upload.cv_version || entry.known?.cv_version || 1}</small>}
          {entry.error && <p className="text-error" role="alert">{entry.error}</p>}
          {entry.warnings?.map(message => <p className="hint" role="status" key={message}>{message}</p>)}
        </div><Badge tone={['done', 'uploaded', 'known', 'duplicate'].includes(entry.status) ? 'green' : entry.status === 'error' ? 'red' : 'neutral'}>{entry.status === 'known' && entry.known?.application_id ? 'Đã có trong JD' : statuses[entry.status] || 'Sẵn sàng'}</Badge><button type="button" className="icon-button" aria-label={`Bỏ ${entry.label} khỏi danh sách`} onClick={() => setEntries(current => current.filter(row => row.id !== entry.id))}><X size={17} /></button>
      </article>)}</div>}
    </fieldset>
    {candidates.length > 0 && (
      <section className="attached-resumes attached-resumes-compact" aria-label="CV đã có trong đợt tuyển" style={{ margin: '14px 0', padding: '10px 14px', borderRadius: '8px' }}>
        <div className="attached-resumes-header" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Check size={16} style={{ color: 'var(--green, #258742)' }} />
            <span style={{ fontSize: '13px', fontWeight: 600 }}>
              Đợt tuyển đã có {candidates.length} hồ sơ{unscored > 0 ? ` (${unscored} chưa chấm)` : ''}
            </span>
          </div>
          <Button
            type="button"
            variant="text"
            style={{ fontSize: '12px', padding: '4px 8px' }}
            onClick={() => setShowExisting(!showExisting)}
          >
            {showExisting ? '▲ Thu gọn danh sách CV đã có' : `▼ Xem danh sách CV đã có (${candidates.length})`}
          </Button>
        </div>

        {showExisting && (
          <div className="attached-resumes-list" style={{ marginTop: '10px', maxHeight: '240px', overflowY: 'auto' }}>
            {candidates.map(row => {
              const validity = resumeValidity(row);
              return (
                <div className="attached-resume" key={row.application_id} style={{ padding: '6px 4px' }}>
                  <FileText size={15} />
                  <span>
                    <strong>{row.candidate_name}</strong>
                    <small>{row.file_name || `CV phiên bản ${row.cv_version}`} · {row.cv_processing_status === 'FAILED' ? 'Tệp cần kiểm tra lại' : row.fit_score == null ? 'Chưa sàng lọc' : 'Đã sàng lọc'}</small>
                  </span>
                  <Badge tone={validity.tone}>{validity.label}</Badge>
                  <Button type="button" variant="text" busy={removingId === row.application_id} onClick={() => removeExisting(row)}>
                    Gỡ
                  </Button>
                </div>
              );
            })}
          </div>
        )}
      </section>
    )}
    <div className="step-footer" data-guide="cv-actions"><Button type="button" variant="outline" disabled={busy || job.status !== 'OPEN'} onClick={() => setLibraryOpen(true)}>Chọn từ kho ứng viên</Button>{!busy && entries.some(row => ['done', 'duplicate'].includes(row.status)) && <Button type="button" onClick={() => setEntries(current => current.filter(row => !['done', 'duplicate'].includes(row.status)))}>Lượt mới</Button>}{busy && phase === 'uploading' && <Button type="button" onClick={stopUpload}>Dừng upload, sàng lọc CV đã nhận</Button>}<Button type="submit" variant="primary" busy={busy} disabled={!ready || checking || !confirmed || job.status !== 'OPEN' || (!remaining && !candidates.length)}>{busy ? phase === 'uploading' ? 'Đang tải CV…' : 'Đang sàng lọc…' : remaining ? 'Tải lên và sàng lọc' : unscreenedExisting.length ? `Sàng lọc ${unscreenedExisting.length} CV chưa chấm` : 'Xem kết quả'}<ArrowRight size={17} /></Button></div>
    {libraryOpen && <CandidateLibraryPicker job={job} candidates={candidates} onAttached={candidateAttached} onClose={() => setLibraryOpen(false)} />}
  </form>;
}
