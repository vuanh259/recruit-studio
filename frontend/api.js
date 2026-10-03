(() => {
  "use strict";

  const API_ROOT = "/api/v1";
  const TOKEN_KEY = "recruit-studio-hr-token";
  const statusMap = { OPEN: "active", DRAFT: "paused", PAUSED: "paused", CLOSED: "closed" };
  const decisionMap = { pending: "PENDING", approved: "SHORTLIST", rejected: "REJECT" };
  let connected = false;
  let viewGeneration = 0;
  let weightTimer = null;
  let busy = false;
  let aiMode = "demo";
  const candidateLoadVersions = new Map();
  let initialBootDone = false;
  const SNAPSHOT_KEY = "recruit-studio-live-snapshot-v2";
  const getStorage = () => {
    try {
      if (typeof window !== "undefined" && window.sessionStorage) return window.sessionStorage;
      if (typeof sessionStorage !== "undefined") return sessionStorage;
    } catch { /* Storage unavailable */ }
    return null;
  };
  const candidateCache = new Map();
  try {
    for (const [id, rows] of JSON.parse(sessionStorage.getItem('recruit-studio-candidates') || '[]')) candidateCache.set(id, rows);
  } catch { /* Ignore obsolete or unavailable session cache. */ }

  let snapshotSaveTimer = null;
  function persistCachedSnapshot(immediate = false) {
    const run = () => {
      const storage = getStorage();
      if (!storage) return;
      try {
        const snapshot = {
          version: 1,
          timestamp: Date.now(),
          currentJdId: state.currentJdId,
          step: state.step,
          page: state.page,
          jobs: (state.jobs || []).map(j => ({ ...j })),
          candidates: (candidates || []).map(c => ({
            id: c.id, candidateId: c.candidateId, applicationId: c.applicationId, resumeId: c.resumeId,
            name: c.name, email: c.email, status: c.status, score: c.score, baseScore: c.baseScore,
            history: c.history, gaps: c.gaps, criteria: c.criteria, skills: c.skills,
            jobId: c.jobId, server: c.server, detail: c.detail, cv: c.cv
          })),
          talentPool: (talentPool || []).map(p => ({ ...p })),
          records: state.records || {},
          interviewResults: state.interviewResults || {},
          candidateCache: [...candidateCache.entries()],
        };
        storage.setItem(SNAPSHOT_KEY, JSON.stringify(snapshot));
      } catch { /* Ignore storage quota */ }
    };
    clearTimeout(snapshotSaveTimer);
    if (immediate) run();
    else snapshotSaveTimer = setTimeout(run, 250);
  }

  if (typeof window !== "undefined" && window.addEventListener) {
    window.addEventListener("beforeunload", () => {
      persistCachedSnapshot(true);
    });
  }

  const localSave = typeof save === "function" ? save : () => {};
  let saveTimer = null;
  save = (immediate = false) => {
    if (typeof syncActiveJob === "function") syncActiveJob();
    if (typeof syncUploadRegistry === "function") syncUploadRegistry();
    const run = () => {
      try {
        const { files, fileSessions, page, step, maxStep, query, approvedQuery, poolQuery, resultsQuery, filter, scoreFilter, jdQuery, ...persistent } = state;
        const storage = getStorage();
        if (storage && typeof storageKey !== "undefined") storage.setItem(storageKey, JSON.stringify(persistent));
        if (typeof markSaved === "function") markSaved();
      } catch {
        if (typeof setSystemState === "function") setSystemState("error", "Chưa lưu được");
      }
    };
    clearTimeout(saveTimer);
    if (immediate) run();
    else saveTimer = setTimeout(run, 150);
  };

  const SNAPSHOT_MAX_AGE_MS = 24 * 60 * 60 * 1000;
  function restoreCachedSnapshot() {
    const storage = getStorage();
    if (!storage) return false;
    try {
      const raw = storage.getItem(SNAPSHOT_KEY);
      if (!raw) return false;
      const snapshot = JSON.parse(raw);
      if (!snapshot || !Array.isArray(snapshot.jobs) || !snapshot.jobs.length) return false;
      if (snapshot.timestamp && (Date.now() - snapshot.timestamp > SNAPSHOT_MAX_AGE_MS)) {
        try { storage.removeItem(SNAPSHOT_KEY); } catch { /* Ignore */ }
        return false;
      }

      state.jobs = snapshot.jobs;
      const previousId = isServerId(initialJobId) ? initialJobId : snapshot.currentJdId;
      state.currentJdId = state.jobs.some(item => item.id === previousId) ? previousId : state.jobs[0].id;

      if (Array.isArray(snapshot.candidates) && snapshot.candidates.length) {
        candidates.splice(0, candidates.length, ...snapshot.candidates);
      }
      if (Array.isArray(snapshot.talentPool) && snapshot.talentPool.length) {
        talentPool.splice(0, talentPool.length, ...snapshot.talentPool);
      }
      if (Array.isArray(snapshot.candidateCache)) {
        for (const [id, rows] of snapshot.candidateCache) {
          candidateCache.set(id, rows);
        }
      }
      if (snapshot.records && typeof snapshot.records === "object") {
        state.records = snapshot.records;
      }
      if (snapshot.interviewResults && typeof snapshot.interviewResults === "object") {
        state.interviewResults = snapshot.interviewResults;
      }

      const active = state.jobs.find(item => item.id === state.currentJdId);
      if (active) {
        const cached = candidateCache.get(state.currentJdId);
        if (cached && cached.length) {
          state.sampleIds = cached.map(c => c.id);
          active.sampleIds = [...state.sampleIds];
        } else if (Array.isArray(active.sampleIds) && active.sampleIds.length) {
          state.sampleIds = [...active.sampleIds];
        } else {
          state.sampleIds = candidates.filter(c => c.jobId === state.currentJdId).map(c => c.id);
          active.sampleIds = [...state.sampleIds];
        }
        state.poolIds = Array.isArray(active.poolIds) ? [...active.poolIds] : [];
        state.weights = Array.isArray(active.weights) ? [...active.weights] : [40, 30, 15, 15];
      }

      state.step = Math.min(4, Math.max(1, initialStep || snapshot.step || 1));
      return true;
    } catch {
      return false;
    }
  }
  const pendingFiles = new Map();
  const draftUploads = new Map();
  const localGoStep = goStep;
  const localActivateJd = activateJd;
  const localRenderUploads = renderUploads;
  const localNavigate = navigate;
  const pages = new Set(['dashboard','workflow','jds','candidates','approved','results','analytics','pool']);
  const hmAllowedPages = new Set(['candidates','approved','results','analytics']);
  const initialRoute = window.location ? new URL(window.location.href) : null;
  const initialJobId = initialRoute?.searchParams.get('jd') || state.currentJdId;
  const initialStep = Number(initialRoute?.searchParams.get('step')) || 1;
  let restoringHistory = false;
  function updateRoute() {
    if (!window.history || restoringHistory) return;
    const url = new URL(window.location.href);
    url.pathname = '/' + (state.page || 'dashboard');
    url.search = '';
    if (isServerId(state.currentJdId)) url.searchParams.set('jd', state.currentJdId);
    if (state.page === 'workflow') url.searchParams.set('step', state.step);
    if (url.href !== window.location.href) window.history.pushState({}, '', url);
  }
  navigate = page => {
    if (window.__currentUser?.role === 'HIRING_MANAGER' && !hmAllowedPages.has(page)) page = 'candidates';
    localNavigate(page);
    updateRoute();
  };
  if (window.addEventListener) window.addEventListener('popstate', () => {
    restoringHistory = true;
    const url = new URL(window.location.href);
    const id = url.searchParams.get('jd');
    if (id && id !== state.currentJdId && state.jobs.some(j => j.id === id)) activateJd(id);
    state.step = Math.min(4, Math.max(1, Number(url.searchParams.get('step')) || 1));
    let target = pages.has(url.pathname.slice(1)) ? url.pathname.slice(1) : 'dashboard';
    if (window.__currentUser?.role === 'HIRING_MANAGER' && !hmAllowedPages.has(target)) target = 'candidates';
    localNavigate(target);
    restoringHistory = false;
  });

  // IndexedDB preserves selected File objects across reloads, before any server upload.
  async function draftStore(mode, work) {
    if (!window.indexedDB || !currentUser?.id) return;
    const ownerId = currentUser.id;
    const db = await new Promise((resolve, reject) => {
      const request = indexedDB.open(`recruit-studio-cv-drafts:${ownerId}`, 1);
      request.onupgradeneeded = () => request.result.createObjectStore('files', {keyPath:'key'});
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
    try {
      return await new Promise((resolve, reject) => {
        const transaction = db.transaction('files', mode);
        const request = work(transaction.objectStore('files'));
        transaction.oncomplete = () => resolve(request.result);
        transaction.onerror = () => reject(transaction.error);
        transaction.onabort = () => reject(transaction.error);
      });
    } finally { db.close(); }
  }
  async function loadAccountDrafts() {
    const ownerId = currentUser?.id;
    const rows = await draftStore('readonly', store => store.getAll());
    if (ownerId !== currentUser?.id) return;
    pendingFiles.clear(); draftUploads.clear();
    for (const row of rows || []) {
      pendingFiles.set(row.key, row.file);
      if (row.upload) draftUploads.set(row.key, row.upload);
    }
  }
  function restoreDrafts(id) {
    state.files = [...pendingFiles].filter(([key]) => key.startsWith(id + ':')).map(([key, file]) => ({key,name:file.name,size:file.size,status:'queued',upload:draftUploads.get(key)}));
  }

  function fail(error) {
    setSystemState("error", "Chưa hoàn tất");
    toast(error.message || String(error));
  }

  async function operation(label, work) {
    if (busy) { toast("Đang xử lý, vui lòng chờ hoàn tất."); return; }
    if (!connected) { toast("Kết nối backend bằng nút Cấu hình trước khi tiếp tục."); return; }
    busy = true;
    document.body.classList.add("backend-busy");
    markBusy(label);
    try { await work(); markSaved(); }
    catch (error) { fail(error); }
    finally { busy = false; document.body.classList.remove("backend-busy"); if (state.page === "workflow" && state.step === 3) renderUploads(); }
  }

  function refreshViews() {
    renderStep(); renderJdLibrary(); renderCandidateHub(); renderApproved();
    renderRecruitmentResults(); updateSummary();
  }

  function emptyJob() {
    return {id: "local-draft", title: "Đợt tuyển mới", team: "", body: "", status: "active",
      sampleIds: [], poolIds: [], uploads: [], weights: [40, 30, 15, 15]};
  }

  async function loadTalentPool() {
    const generation = viewGeneration;
    const rows = await api("/talent-pool");
    if (generation !== viewGeneration) return;
    talentPool.splice(0, talentPool.length, ...rows.map(p => ({...p,
      previousRole: p.previous_role, lastApplied: p.last_applied,
      history: `Ứng tuyển ${p.previous_role || "đợt trước"} · Đã loại`, server: true,
    })));
    persistCachedSnapshot();
    renderPool();
  }
  poolEntries = () => talentPool.map(p => ({key:`legacy-${p.id}`,kind:"legacy",id:p.id,sourceIds:[]}));
  attachPoolEntry = key => void operation("Đang thêm hồ sơ vào đợt tuyển…", async () => {
    const p = talentPool.find(p => `legacy-${p.id}` === key);
    if (!p?.resume_id || !isServerId(state.currentJdId)) throw new Error("Chọn JD đã lưu trước khi thêm ứng viên.");
    await api(`/jobs/${state.currentJdId}/applications`, {method:"POST",body:JSON.stringify({resume_id:p.resume_id})});
    await loadCandidates(state.currentJdId);
    renderPool(); toast("Đã thêm hồ sơ vào đợt tuyển. Chạy sàng lọc ở bước 4.");
  });
  sendPoolJd = sendPoolJdAll = () => toast("Chưa kết nối dịch vụ gửi email. Chưa có lời mời nào được gửi.");

  async function ensureJobSaved() {
    if (!jobIsValid()) throw new Error("Điền tên vị trí và nội dung JD trước khi tiếp tục.");
    const current = job();
    const payload = jobPayload(current.title, current.team, current.body, current.status);
    const saved = await api(isServerId(current.id) ? `/jobs/${current.id}` : "/jobs", {
      method: isServerId(current.id) ? "PUT" : "POST", body: JSON.stringify(payload),
    });
    const mapped = mapJob(saved);
    Object.assign(current, mapped);
    current.server = true;
    current.localEdits = false;
    state.currentJdId = saved.id;
    save();
    return current;
  }

  renderJdAnalysis = () => {
    const current = job();
    const confirmButton = document.querySelector('[data-action="confirm-jd"]');
    if (confirmButton) confirmButton.textContent = current?.criteriaDraft ? "Xác nhận JD và tiếp tục" : "Phân tích JD";
    if (!current?.criteriaDraft) {
      $("jd-ai-grid").innerHTML = '<p class="muted">Nhập hoặc chọn JD, sau đó bấm Phân tích JD để xem tiêu chí trước khi xác nhận.</p>';
      $("jd-confirm-state").textContent = "Chưa phân tích nội dung JD hiện tại";
      return;
    }
    const fields = [["required_skills", "BẮT BUỘC"], ["preferred_skills", "ƯU TIÊN"],
      ["experience_requirements", "KINH NGHIỆM"], ["education_requirements", "HỌC VẤN"]];
    $("jd-ai-grid").innerHTML = fields.map(([key, label]) => `<article class="jd-ai-card"><span>${label}</span><div class="jd-ai-chip-row"><span class="jd-ai-chip" data-criteria-field="${key}" ${jdCriteriaEditing ? 'contenteditable="true"' : ''}>${escapeHtml(current.criteriaDraft[key].join("; ") || "")}</span></div></article>`).join("");
    $("jd-confirm-state").textContent = jdCriteriaEditing ? "Chỉnh tiêu chí; phân cách bằng dấu chấm phẩy (;)" :
      current.criteriaConfirmed ? "✓ Tiêu chí đã lưu trên backend" : "Kiểm tra và xác nhận tiêu chí trước khi tải CV";
  };

  async function fetchCriteria(current, analyze = false) {
    if (!current?.id || !isServerId(current.id)) return;
    const saved = await api(`/jobs/${current.id}/criteria`);
    if (saved.confirmed) {
      current.criteriaDraft = saved.criteria;
      current.criteriaConfirmed = true;
      current.confirmedBody = current.body;
    } else if (analyze) {
      const analysis = await api(`/jobs/${current.id}/analyze`, {method: "POST"});
      current.criteriaDraft = {
        required_skills: analysis.required_skills || [], preferred_skills: analysis.preferred_skills || [],
        experience_requirements: analysis.experience_years ? [analysis.experience_years] : [], education_requirements: [],
      };
      current.criteriaConfirmed = false;
    }
    if (state.currentJdId === current.id) renderJdAnalysis();
  }

  activateJd = id => {
    if (busy) return toast("Đang xử lý, vui lòng chờ trước khi đổi JD.");
    localActivateJd(id);
    restoreDrafts(id);
    if (candidateCache.has(id)) {
      paintCandidates(id, candidateCache.get(id));
    }
    updateRoute();
    if (connected && isServerId(id)) {
      void Promise.all([loadCandidates(id), fetchCriteria(job())]).catch(fail);
    }
  };

  viewJdCandidates = id => {
    if (busy) return toast("Đang xử lý, vui lòng chờ trước khi đổi JD.");
    state.step = 4;
    localActivateJd(id);
    restoreDrafts(id);
    if (candidateCache.has(id)) {
      paintCandidates(id, candidateCache.get(id));
    }
    localNavigate('workflow');
    const jobHeading = $('workflow-job');
    if (jobHeading) jobHeading.textContent = (job()?.title || 'JD') + ' · Hồ sơ riêng của JD';
    renderStep();
    updateRoute();
    if (connected && isServerId(id)) {
      void Promise.all([loadCandidates(id), fetchCriteria(job())]).catch(fail);
    }
  };

  receiveFiles = files => {
    if (busy) { toast("Đang xử lý hồ sơ, vui lòng chờ."); return; }
    if (!connected) { toast("Cần kết nối backend trước khi tải CV."); return; }
    const current = job();
    if (!current.criteriaConfirmed || current.confirmedBody !== current.body) {
      toast("Hãy xác nhận tiêu chí JD ở bước 1 trước khi thêm CV."); localGoStep(1); return;
    }
    const errors = [];
    for (const file of files) {
      if (!/\.(pdf|docx)$/i.test(file.name) || file.size === 0 || file.size > 10 * 1024 * 1024) {
        errors.push(`${file.name}: cần PDF/DOCX có text, tối đa 10 MB`); continue;
      }
      if (state.files.length + activeCandidates().length >= 50) { errors.push("Tối đa 50 hồ sơ mỗi đợt"); break; }
      const key = `${current.id}:${file.name}:${file.size}:${file.lastModified}`;
      if (pendingFiles.has(key)) continue;
      pendingFiles.set(key, file);
      void draftStore('readwrite', store => store.put({key, file})).catch(fail);
      state.files.push({key, name: file.name, size: file.size, status: "queued"});
    }
    save(); renderUploads(); updateSummary();
    if (errors.length) toast(errors.join(" · "));
    else toast("Đã nhận CV. Bấm Chạy sàng lọc để xử lý và xem kết quả.");
  };

  const localReceiveGoogleDriveLink = typeof receiveGoogleDriveLink === "function" ? receiveGoogleDriveLink : () => {};
  receiveGoogleDriveLink = value => {
    if (busy) { toast("Đang xử lý hồ sơ, vui lòng chờ."); return; }
    if (!connected) return localReceiveGoogleDriveLink(value);
    const current = job();
    if (!current.criteriaConfirmed || current.confirmedBody !== current.body) {
      toast("Hãy xác nhận tiêu chí JD ở bước 1 trước khi thêm CV."); localGoStep(1); return;
    }
    const sourceUrl = (value || "").trim();
    const fileId = googleDriveFileId(sourceUrl);
    if (!fileId) {
      toast("Link không hợp lệ. Hãy dùng link chia sẻ từ Google Drive (drive.google.com hoặc docs.google.com).");
      $("drive-url")?.focus();
      return;
    }
    if (state.files.length + activeCandidates().length >= 50) {
      toast("Tối đa 50 hồ sơ mỗi đợt.");
      return;
    }
    if (state.files.some(f => f.source === "google-drive" && f.driveFileId === fileId)) {
      toast("CV từ Google Drive này đã có trong danh sách.");
      return;
    }
    const name = `CV_GoogleDrive_${fileId.slice(-8)}.pdf`;
    const key = `drive:${current.id}:${fileId}`;
    state.files.push({
      key,
      name,
      size: null,
      source: "google-drive",
      sourceUrl,
      driveFileId: fileId,
      status: "queued",
    });
    if ($("drive-url")) $("drive-url").value = "";
    save();
    renderUploads();
    updateSummary();
    toast("Đã thêm CV từ Google Drive vào hàng đợi. Bấm Chạy sàng lọc để nạp và chấm điểm.");
  };

  renderUploads = () => {
    if (!connected) return localRenderUploads();
    const uploaded = activeCandidates().filter(c => c.server && !state.files.some(f => f.upload?.application_id === c.applicationId)).map(c => `<div class="upload-row">${icon("file")}<div><strong>${escapeHtml(c.name)}</strong><small>Đã lưu trên Supabase · ${c.score == null ? "Chờ sàng lọc" : "Đã sàng lọc"}</small></div><span class="status ${c.score == null ? "pending" : "approved"}">${c.score == null ? "Đã tải" : "Sẵn sàng"}</span></div>`);
    const queued = state.files.map((f, index) => {
      const fromDrive = f.source === "google-drive";
      const iconName = fromDrive ? "external" : "file";
      const statusText = f.error || ({
        queued: fromDrive ? "Chờ nạp từ Google Drive" : "Chờ tải lên",
        uploading: fromDrive ? "Đang nạp từ Google Drive…" : "Đang tải lên Supabase…",
        uploaded: "Đã lưu trên Supabase · Sẵn sàng",
        processing: "Đang xử lý CV",
        screening: "Đang sàng lọc",
        done: "Hoàn tất"
      }[f.status] || "Chờ xử lý");
      return `<div class="upload-row">${icon(iconName)}<div><strong>${escapeHtml(f.name)}</strong><small>${escapeHtml(statusText)}</small></div><span class="status ${f.error ? "rejected" : f.status === "uploaded" ? "approved" : "pending"}">${f.error ? "Cần thử lại" : f.status === "uploaded" ? "Sẵn sàng" : f.status === "uploading" ? "Đang nạp" : "Đã nhận"}</span>${fromDrive && f.sourceUrl ? `<a class="icon-button" href="${escapeHtml(f.sourceUrl)}" target="_blank" rel="noopener noreferrer" aria-label="Mở tệp trên Google Drive">${icon('external')}</a>` : ""}${!busy ? `<button class="icon-button" data-remove-file="${index}" aria-label="Bỏ ${escapeHtml(f.name)}">${icon("trash")}</button>` : ""}</div>`;
    });
    $("upload-list").innerHTML = [...uploaded, ...queued].join("") || '<div class="empty-state">Kéo thả CV vào đây, dán link Google Drive hoặc dùng CV mẫu để thử.</div>';
  };

  function screeningKey(id) {
    const key = `screening-run:${id}`;
    const signature = JSON.stringify([job().id, job().body, job().criteriaDraft, state.weights]);
    let stored;
    try { stored = JSON.parse(sessionStorage.getItem(key) || 'null'); } catch { /* Old key format. */ }
    if (stored?.signature !== signature) {
      stored = {signature, value:crypto.randomUUID()};
      sessionStorage.setItem(key, JSON.stringify(stored));
    }
    return stored.value;
  }

  async function runScreening() {
    const current = job();
    if (!current.criteriaConfirmed || current.confirmedBody !== current.body) {
      localGoStep(1); throw new Error("Nội dung JD cần được xác nhận trước khi sàng lọc.");
    }
    const batch = [...state.files];
    await syncWeights();
    await loadCandidates(current.id);
    const targets = [];
    const errors = [];
    for (const entry of batch) {
      try {
        entry.error = null;
        if (!entry.upload) {
          if (entry.source === "google-drive" && entry.sourceUrl) {
            entry.status = "uploading"; renderUploads();
            markBusy(`Đang nạp CV từ Google Drive: ${entry.name}…`);
            entry.upload = await api("/resumes/import-drive", {
              method: "POST",
              body: JSON.stringify({
                url: entry.sourceUrl,
                candidate_name: "",
                candidate_email: "",
                job_id: current.id,
              }),
            });
            draftUploads.set(entry.key, entry.upload);
          } else {
            const file = pendingFiles.get(entry.key);
            if (!file) throw new Error("Vui lòng chọn lại tệp từ máy.");
            entry.status = "uploading"; renderUploads();
            const form = new FormData(); form.append("job_id", current.id); form.append("file", file);
            entry.upload = await api("/resumes/upload", {method: "POST", body: form});
            draftUploads.set(entry.key, entry.upload);
            await draftStore('readwrite', store => store.put({key:entry.key, file, upload:entry.upload}));
          }
        }
        targets.push({applicationId: entry.upload.application_id, resumeId: entry.upload.resume_id, entry});
      } catch (error) { entry.error = error.message; errors.push(`${entry.name}: ${error.message}`); }
    }
    for (const c of activeCandidates().filter(c => c.server && (c.score == null || c.detail?.screening_stale))) {
      if (!targets.some(t => t.applicationId === c.applicationId)) targets.push(c);
    }
    for (const target of targets) {
      try {
        if (target.entry) { target.entry.status = "processing"; renderUploads(); }
        markBusy(`Đang xử lý ${target.entry?.name || target.name}…`);
        const processed = await api(`/resumes/${target.resumeId}/process`, {method: "POST"});
        if (processed.status !== "READY") throw new Error(processed.error || "Không đọc được văn bản CV.");
        if (target.entry) { target.entry.status = "screening"; renderUploads(); }
        await api(`/applications/${target.applicationId}/screening`, {method:"POST", headers:{"Idempotency-Key":screeningKey(target.applicationId)}});
        sessionStorage.removeItem(`screening-run:${target.applicationId}`);
        if (target.entry) {
          target.entry.status = "done"; pendingFiles.delete(target.entry.key);
          draftUploads.delete(target.entry.key);
          await draftStore('readwrite', store => store.delete(target.entry.key));
        }
      } catch (error) {
        if (target.entry) target.entry.error = error.message;
        errors.push(`${target.entry?.name || target.name}: ${error.message}`);
      }
    }
    state.files = state.files.filter(f => f.status !== "done");
    await loadCandidates(current.id);
    persistCachedSnapshot();
    if (activeCandidates().length) localGoStep(4);
    else renderUploads();
    updateRoute();
    if (errors.length) throw new Error(`Một số hồ sơ chưa hoàn tất: ${errors.join(" · ")}. Quay lại bước Hồ sơ để thử lại.`);
    toast("Đã lưu và sàng lọc hồ sơ. Bạn có thể xem bằng chứng, duyệt và tạo phỏng vấn.");
  }

  goStep = target => {
    if (busy) return toast("Đang xử lý, vui lòng chờ.");
    if (target <= 1) { localGoStep(target); updateRoute(); return; }
    if (!job().criteriaConfirmed || job().confirmedBody !== job().body) {
      localGoStep(1); toast("Bấm Xác nhận JD ở bước 1 trước khi tiếp tục."); return;
    }
    if (target >= 3 && !weightsValid()) {
      toast("Tổng trọng số phải bằng 100%."); return;
    }
    if (target === 4) {
      if (!state.files.length && !activeCandidates().length) {
        localGoStep(3); toast("Thêm ít nhất một CV trước khi chạy sàng lọc."); return;
      }
      void operation("Đang sàng lọc hồ sơ…", async () => {
        await runScreening();
      });
      return;
    }
    if (target >= 3 && connected && isServerId(state.currentJdId)) {
      void syncWeights().catch(fail);
    }
    localGoStep(target);
    updateRoute();
  };

  function applyInterviewRecords(item, questions) {
    item.serverQuestions = {1: [], 2: [], 3: []};
    const result = getInterviewResult(state.currentJdId, item.id, true);
    for (const level of [1, 2, 3]) {
      const rows = questions.filter(q => q.level === level);
      item.serverQuestions[level] = rows;
      result.levelScores[level] = rows.map(q => q.score);
      result.levelQuestionTexts[level] = rows.map(q => q.question);
    }
    result.updatedAt = questions.at(-1)?.updated_at;
    result.candidateName = item.name;
    result.jobTitle = job()?.title;
    const scored = [1, 2, 3].flatMap(l => result.levelScores[l] || []).filter(s => s >= 1 && s <= 5);
    if (scored.length) {
      item.interviewScore = scored.reduce((a, b) => a + b, 0) / scored.length;
    }
  }

  const localQuestionSets = buildInterviewQuestionSets;
  buildInterviewQuestionSets = c => c.serverQuestions || localQuestionSets(c);
  let profileOpenVersion = 0;
  async function prepareCandidateView(id) {
    if (busy) return null;
    const version = ++profileOpenVersion;
    const generation = viewGeneration;
    const item = candidate(id);
    if (!item) return null;
    if (item.server && item.jobId && item.jobId !== state.currentJdId) {
      if (!state.jobs.some(j => j.id === item.jobId)) return null;
      localActivateJd(item.jobId);
      restoreDrafts(item.jobId);
      state.hmViewingJd = item.jobId;
      updateRoute();
      await Promise.all([loadCandidates(item.jobId), fetchCriteria(job())]);
    } else if (item.server && item.jobId) {
      await loadCandidates(item.jobId);
    }
    if (version !== profileOpenVersion || generation !== viewGeneration || (item.jobId && item.jobId !== state.currentJdId)) return null;
    return candidate(id);
  }
  const localOpenCv = openCv;
  openCv = async id => {
    try {
      if (await prepareCandidateView(id)) localOpenCv(id);
    } catch (error) { fail(error); }
  };
  const localOpenInterview = openInterview;
  openInterview = async id => {
    let c;
    try { c = await prepareCandidateView(id); } catch (error) { fail(error); return; }
    if (!c) return;
    if (!c?.server) return localOpenInterview(id);
    if (c.serverQuestions && (c.serverQuestions[1]?.length || c.serverQuestions[2]?.length || c.serverQuestions[3]?.length)) {
      localOpenInterview(id);
      return;
    }
    try {
      const rows = currentUser?.role === 'HIRING_MANAGER'
        ? await api(`/applications/${c.applicationId}/interviews`)
        : await api(`/applications/${c.applicationId}/interviews/generate`, {method: "POST"});
      applyInterviewRecords(c, rows);
      localOpenInterview(id);
      persistCachedSnapshot();
    } catch (error) { toast(error.message); }
  };
  const localScore = setInterviewQuestionScore;
  setInterviewQuestionScore = async (index, score) => {
    const c = candidate(interviewCandidateId);
    if (!c?.server) return localScore(index, score);
    const question = c.serverQuestions?.[interviewLevel]?.[index];
    if (!question) return;
    const previousScore = question.score;
    localScore(index, score);
    question.score = score;
    try {
      await api(`/interviews/${question.id}/score`, {method: "PUT", body: JSON.stringify({score})});
      const allQuestions = [1, 2, 3].flatMap(lvl => c.serverQuestions?.[lvl] || []);
      const scored = allQuestions.filter(q => q && q.score >= 1 && q.score <= 5);
      if (scored.length > 0) {
        c.interviewScore = scored.reduce((sum, q) => sum + Number(q.score), 0) / scored.length;
      }
      persistCachedSnapshot();
      if (typeof renderCandidates === "function") renderCandidates();
      if (typeof renderCandidateHub === "function") renderCandidateHub();
      if (typeof renderApproved === "function") renderApproved();
    } catch (error) {
      question.score = previousScore;
      localScore(index, previousScore);
      toast(`Chưa lưu điểm: ${error.message}`);
    }
  };
  const localVariant = regenerateInterviewQuestion;
  regenerateInterviewQuestion = async index => {
    const c = candidate(interviewCandidateId);
    if (!c?.server) return localVariant(index);
    const question = c.serverQuestions?.[interviewLevel]?.[index];
    try {
      const updated = await api(`/interviews/${question.id}/variant`, {method: "POST"});
      Object.assign(question, updated);
      renderInterviewQuestions();
    } catch (error) { toast(error.message); }
  };
  const localRegenerateSet = regenerateInterviewSet;
  regenerateInterviewSet = () => {
    if (!candidate(interviewCandidateId)?.server) return localRegenerateSet();
    toast("Đổi từng câu bằng nút Tạo lại; câu đã chấm được giữ nguyên trên backend.");
  };
  const localDecide = decide;
  decide = async (value, candidateId = selectedId, toggle = false) => {
    if (window.__currentUser?.role === "HIRING_MANAGER") {
      toast("Hiring Manager vui lòng mở chi tiết hồ sơ để thực hiện đánh giá Duyệt hoặc Từ chối.");
      return;
    }
    const c = candidate(candidateId);
    if (!c?.server) return localDecide(value, candidateId, toggle);
    const prevStatus = record(c).status;
    const next = toggle && prevStatus === value && value !== "pending" ? "pending" : value;
    localDecide(next, candidateId, false);
    if (typeof renderCv === "function" && selectedId) renderCv();
    try {
      await api(`/applications/${c.applicationId}/decision`, {method:"POST", body:JSON.stringify({
        status:decisionMap[next], reason:"Recruiter xác nhận trên giao diện", reason_category:"OTHER",
      })});
      c.status = next;
      void loadTalentPool();
      persistCachedSnapshot();
    } catch (error) {
      localDecide(prevStatus, candidateId, false);
      if (typeof renderCv === "function" && selectedId) renderCv();
      toast(`Chưa lưu quyết định: ${error.message}`);
    }
  };
  const localReview = reviewCriterion;
  reviewCriterion = async value => {
    const c = candidate(selectedId);
    if (!c?.server) return localReview(value);
    const criterionKey = selectedKey;
    const r = record(c);
    const prevReview = r.reviews ? r.reviews[criterionKey] : undefined;
    localReview(value);
    if (typeof renderCv === "function") renderCv();
    try {
      await api(`/applications/${c.applicationId}/criteria/${criterionKey}/review`, {
        method:"POST", body:JSON.stringify({review:value}),
      });
      persistCachedSnapshot();
    } catch (error) {
      if (prevReview !== undefined) r.reviews[criterionKey] = prevReview;
      else delete r.reviews[criterionKey];
      if (typeof renderCv === "function") renderCv();
      if (typeof renderCandidates === "function") renderCandidates();
      if (typeof renderApproved === "function") renderApproved();
      if (typeof updateSummary === "function") updateSummary();
      toast(`Chưa lưu xác minh: ${error.message}`);
    }
  };

  if (typeof textFromCv !== "undefined") {
    const originalTextFromCv = textFromCv;
    textFromCv = c => {
      if (!c) return "";
      if (c._plainText) return c._plainText;
      if (c.detail?.cv_text) {
        c._plainText = c.detail.cv_text;
        return c._plainText;
      }
      if (typeof c.cv === "string") {
        c._plainText = c.cv.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
        return c._plainText;
      }
      return originalTextFromCv(c);
    };
  }

  if (typeof scoreInfo !== "undefined") {
    const localScoreInfo = scoreInfo;
    scoreInfo = c => {
      if (!c) return { value: null, kind: "" };
      if (c.server) {
        // The backend is the sole authority for adjusted scores.
        const base = c.score == null ? (c.baseScore ?? null) : Number(c.score);
        return {
          value: base == null ? null : Math.max(0, base),
          kind: "Điểm đã lưu trên backend",
        };
      }
      return localScoreInfo(c);
    };
  }

  const token = () => sessionStorage.getItem(TOKEN_KEY) || "";
  const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  const isServerId = value => uuidPattern.test(String(value || ""));

  let currentUser = null;
  let currentAuthTab = "login";

  function formatInitials(name) {
    if (!name || typeof name !== "string") return "?";
    const parts = name.trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "?";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[parts.length - 2][0] + parts[parts.length - 1][0]).toUpperCase();
  }

  function updateUserUI(user) {
    currentUser = user;
    window.__currentUser = user;
    state.role = user?.role || "RECRUITER";
    const isAuth = Boolean(user);
    const isHM = user?.role === "HIRING_MANAGER";
    document.body.classList.toggle?.("hm-role", isHM);
    if (isHM && !hmAllowedPages.has(state.page)) { navigate("candidates"); }
    const roleSelect = document.getElementById("profile-role-select");
    if (roleSelect) { roleSelect.value = user?.role || "RECRUITER"; roleSelect.disabled = !user || !["RECRUITER","HIRING_MANAGER"].includes(user.role); }
    const accountId = document.getElementById("profile-account-id");
    if (accountId) accountId.value = user?.id || "";
    const devButton = document.getElementById("auth-google-dev-btn");
    if (devButton) devButton.hidden = true;
    const roleLabel = isHM ? "Hiring Manager" : (user?.role === "ADMIN" ? "Admin" : "Recruiter");
    const workspaceName = user?.org_name || "Recruit Studio";
    const displayName = user?.full_name || (user?.email ? user.email.split("@")[0] : "");
    const inits = formatInitials(displayName || user?.email || "AN");

    // 1. Sidebar profile trigger & menu
    const sbAvatar = document.getElementById("sidebar-user-avatar");
    if (sbAvatar) {
      if (user?.avatar_url) sbAvatar.innerHTML = `<img src="${escapeHtml(user.avatar_url)}" style="width:100%;height:100%;object-fit:cover;border-radius:50%" alt="">`;
      else sbAvatar.textContent = isAuth ? inits : "?";
    }
    const sbName = document.getElementById("sidebar-user-name");
    if (sbName) sbName.textContent = isAuth ? (user.full_name || user.email) : "Chưa đăng nhập";
    const sbRole = document.getElementById("sidebar-user-role");
    if (sbRole) sbRole.textContent = isAuth ? `${roleLabel} · ${workspaceName}` : "Bấm để đăng nhập";

    const menuAvatar = document.getElementById("sidebar-menu-avatar");
    if (menuAvatar) {
      if (user?.avatar_url) menuAvatar.innerHTML = `<img src="${escapeHtml(user.avatar_url)}" style="width:100%;height:100%;object-fit:cover;border-radius:50%" alt="">`;
      else menuAvatar.textContent = isAuth ? inits : "?";
    }
    const menuName = document.getElementById("sidebar-menu-name");
    if (menuName) menuName.textContent = isAuth ? (user.full_name || user.email) : "Khách";
    const menuEmail = document.getElementById("sidebar-menu-email");
    if (menuEmail) menuEmail.textContent = isAuth ? user.email : "Chưa xác thực tài khoản";
    const menuRole = document.getElementById("sidebar-menu-role");
    if (menuRole) menuRole.textContent = isAuth ? roleLabel : "Khách";
    const menuWorkspace = document.getElementById("sidebar-menu-workspace");
    if (menuWorkspace) menuWorkspace.textContent = isAuth ? workspaceName : "Recruit Studio";

    const authActionBtn = document.getElementById("profile-auth-action");
    if (authActionBtn) authActionBtn.hidden = isAuth;
    const logoutBtn = document.getElementById("profile-logout-btn");
    if (logoutBtn) logoutBtn.hidden = !isAuth;

    // 2. Topbar user pill / login button
    const topbarContainer = document.getElementById("topbar-auth-container");
    if (topbarContainer) {
      if (isAuth) {
        topbarContainer.innerHTML = `
          <div class="topbar-user-pill" id="topbar-user-pill" title="${escapeHtml(user.email || '')}">
            <span class="topbar-user-avatar">${user.avatar_url ? `<img src="${escapeHtml(user.avatar_url)}" alt="">` : inits}</span>
            <span class="topbar-user-name">${escapeHtml(displayName || "Recruiter")} <small style="opacity:0.75">(${roleLabel})</small></span>
          </div>
          <button type="button" class="topbar-auth-logout" id="topbar-auth-logout" title="Đăng xuất">Đăng xuất</button>
        `;
        document.getElementById("topbar-user-pill")?.addEventListener("click", () => {
          if (typeof toggleProfileMenu === "function") toggleProfileMenu();
        });
        document.getElementById("topbar-auth-logout")?.addEventListener("click", handleLogout);
      } else {
        topbarContainer.innerHTML = `
          <button type="button" class="topbar-login-btn" id="topbar-auth-login">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><polyline points="10 17 15 12 10 7"/><line x1="15" y1="12" x2="3" y2="12"/></svg>
            <span>Đăng nhập / Đăng ký</span>
          </button>
        `;
        document.getElementById("topbar-auth-login")?.addEventListener("click", () => openAuthModal("login"));
      }
    }

    // 3. Bottom connection widget button label
    const connBtn = document.getElementById("api-token-button");
    if (connBtn) connBtn.textContent = isAuth ? "Tài khoản" : "Đăng nhập";
  }

  function setAuthTab(tab) {
    currentAuthTab = tab;
    const dialog = document.getElementById("auth-dialog");
    if (!dialog) return;
    const tabs = dialog.querySelectorAll ? dialog.querySelectorAll("[data-auth-tab]") : [];
    tabs.forEach(t => {
      const active = t.dataset.authTab === tab;
      t.classList?.toggle?.("active", active);
      t.setAttribute?.("aria-selected", active ? "true" : "false");
    });
    const nameField = document.getElementById("auth-field-name");

    const roleField = document.getElementById("auth-field-role");
    const titleEl = document.getElementById("auth-modal-title");
    const descEl = document.getElementById("auth-modal-desc");
    const submitBtn = document.getElementById("auth-submit-btn");
    const alertEl = document.getElementById("auth-alert");
    if (alertEl) alertEl.hidden = true;

    if (tab === "signup") {
      if (nameField) nameField.hidden = false;

      if (roleField) roleField.hidden = false;
      if (titleEl) titleEl.textContent = "Tạo tài khoản Recruiter / Hiring Manager";
      if (descEl) descEl.textContent = "Đăng ký tài khoản để bắt đầu cộng tác tuyển dụng.";
      if (submitBtn) submitBtn.textContent = "Tạo tài khoản";
    } else {
      if (nameField) nameField.hidden = true;

      if (roleField) roleField.hidden = true;
      if (titleEl) titleEl.textContent = "Đăng nhập Recruit Studio";
      if (descEl) descEl.textContent = "Đăng nhập để đồng bộ dữ liệu tuyển dụng và bảo mật phiên làm việc.";
      if (submitBtn) submitBtn.textContent = "Đăng nhập";
    }
  }

  function showAuthAlert(message, type = "error") {
    const alertEl = document.getElementById("auth-alert");
    if (!alertEl) return;
    alertEl.className = `auth-alert ${type}`;
    alertEl.textContent = message;
    alertEl.hidden = false;
  }

  function openAuthModal(tab = "login") {
    const dialog = document.getElementById("auth-dialog");
    if (!dialog || typeof dialog.showModal !== "function") {
      configureTokenFallback();
      return;
    }
    setAuthTab(tab);
    const tokenInput = document.getElementById("auth-manual-token");
    if (tokenInput) tokenInput.value = token();
    const alertEl = document.getElementById("auth-alert");
    if (alertEl) alertEl.hidden = true;
    try {
      if (!dialog.open) {
        dialog.showModal();
        if (document.body) document.body.style.overflow = "hidden";
      }
    } catch {
      // polyfill or already open
    }
  }

  function closeAuthModal() {
    const dialog = document.getElementById("auth-dialog");
    if (!dialog || !dialog.open) return;
    try { dialog.close(); } catch {}
    if (document.body) document.body.style.overflow = "";
    const alertEl = document.getElementById("auth-alert");
    if (alertEl) alertEl.hidden = true;
  }

  async function switchWorkingRole(role) {
    if (busy || !currentUser || !["RECRUITER", "HIRING_MANAGER"].includes(role)) {
      updateUserUI(currentUser); return;
    }
    if (document.querySelector('dialog[open]')) {
      toast("Hãy lưu hoặc đóng hộp thoại đang mở trước khi đổi vai trò."); updateUserUI(currentUser); return;
    }
    await operation("Đang đổi chế độ làm việc…", async () => {
      // Keep local JD drafts and selection separately for each role.
      save(true);
      const previous = currentUser.role;
      const viewKey = r => `recruit-role-view:${currentUser.id}:${r}`;
      sessionStorage.setItem(viewKey(previous), JSON.stringify({jobs:state.jobs, currentJdId:state.currentJdId, step:state.step}));
      const user = await api('/auth/role', {method:'PATCH', body:JSON.stringify({role})});
      viewGeneration += 1;
      updateUserUI(user);
      candidateLoadVersions.clear(); candidateCache.clear();
      sessionStorage.removeItem('recruit-studio-candidates');
      getStorage()?.removeItem(SNAPSHOT_KEY);
      candidates.splice(0); talentPool.splice(0);
      state.jobs = [emptyJob()]; state.currentJdId = "local-draft";
      state.sampleIds = []; state.poolIds = []; state.files = [];
      state.records = {}; state.interviewResults = {}; state.step = 1; state.hmViewingJd = null;
      let previousView;
      try { previousView = JSON.parse(sessionStorage.getItem(viewKey(role)) || 'null'); } catch { /* No view saved. */ }
      if (previousView) state.currentJdId = previousView.currentJdId;
      await loadJobs(); await loadTalentPool();
      if (role === 'HIRING_MANAGER') {
        await loadManagerInbox();
      }
      if (role === 'RECRUITER' && previousView) {
        for (const draft of previousView.jobs || []) {
          const existing = state.jobs.find(j=>j.id===draft.id);
          if (existing && (draft.localEdits || !isServerId(draft.id))) {
            Object.assign(existing, {title:draft.title, team:draft.team, body:draft.body,
              criteriaDraft:draft.criteriaDraft, criteriaConfirmed:draft.criteriaConfirmed,
              confirmedBody:draft.confirmedBody, localEdits:draft.localEdits});
          } else if (!existing && !isServerId(draft.id)) state.jobs.push(draft);
        }
      }
      state.role = role;
      state.step = role === 'HIRING_MANAGER' ? 4 : (previousView?.step || 1);
      syncJobFields(); navigate(role === 'HIRING_MANAGER' ? 'candidates' : 'dashboard'); refreshViews();
      persistCachedSnapshot();
      toast(`Đã chuyển sang ${role === 'HIRING_MANAGER' ? 'Hiring Manager' : 'HR'}. Dữ liệu đã lưu được giữ nguyên.`);
    });
    updateUserUI(currentUser);
  }
  document.getElementById('profile-role-select')?.addEventListener('change', event => {
    void switchWorkingRole(event.target.value);
  });

  async function handleLogout() {
    try {
      if (token()) {
        await api("/auth/logout", { method: "POST" }).catch(() => {});
      }
    } finally {
      viewGeneration += 1; connected = false;
      sessionStorage.removeItem(TOKEN_KEY);
      candidateCache.clear();
      sessionStorage.removeItem("recruit-studio-candidates");
      const storage = getStorage();
      if (storage) storage.removeItem(SNAPSHOT_KEY);
      currentUser = null;
      pendingFiles.clear(); draftUploads.clear();
      candidates.splice(0); talentPool.splice(0);
      state.jobs = [emptyJob()]; state.currentJdId = "local-draft";
      state.sampleIds = []; state.poolIds = []; state.files = [];
      state.records = {}; state.interviewResults = {};
      refreshViews();
      updateUserUI(null);
      setConnection("idle", "Đã đăng xuất · cần đăng nhập");
      if (typeof toast === "function") toast("Đã đăng xuất khỏi tài khoản.");
    }
  }

  async function submitLogin(email, password) {
    const submitBtn = document.getElementById("auth-submit-btn");
    if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = "Đang đăng nhập…"; }
    try {
      const res = await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: email.trim(), password }),
      });
      sessionStorage.setItem(TOKEN_KEY, res.token);
      currentUser = res.user;
      updateUserUI(res.user);
      closeAuthModal();
      if (typeof toast === "function") toast(`Chào mừng ${res.user.full_name || res.user.email}!`);
      await checkConnection();
    } catch (err) {
      showAuthAlert(err.message || "Đăng nhập không thành công.", "error");
    } finally {
      if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = "Đăng nhập"; }
    }
  }

  async function submitSignup(email, password, fullName, role) {
    const submitBtn = document.getElementById("auth-submit-btn");
    if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = "Đang tạo tài khoản…"; }
    try {
      const res = await api("/auth/signup", {
        method: "POST",
        body: JSON.stringify({
          email: email.trim(),
          password,
          full_name: fullName.trim(),
          company_name: null,
          role: role || "RECRUITER",
        }),
      });
      sessionStorage.setItem(TOKEN_KEY, res.token);
      currentUser = res.user;
      updateUserUI(res.user);
      closeAuthModal();
      if (typeof toast === "function") toast(`Đăng ký thành công! Chào mừng ${res.user.full_name || res.user.email} (${res.user.role === 'HIRING_MANAGER' ? 'Hiring Manager' : 'Recruiter'}).`);
      await checkConnection();
    } catch (err) {
      showAuthAlert(err.message || "Đăng ký không thành công.", "error");
    } finally {
      if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = "Tạo tài khoản"; }
    }
  }

  async function submitGoogleDevAuth() {
    const btn = document.getElementById("auth-google-dev-btn");
    if (btn) btn.disabled = true;
    try {
      const res = await api("/auth/google", {
        method: "POST",
        body: JSON.stringify({
          is_dev_mode: true,
          email: "recruiter.local@gmail.com",
          name: "Recruiter Pro (Google)",
        }),
      });
      sessionStorage.setItem(TOKEN_KEY, res.token);
      currentUser = res.user;
      updateUserUI(res.user);
      closeAuthModal();
      if (typeof toast === "function") toast(`Đăng nhập Google thành công: ${res.user.full_name}!`);
      await checkConnection();
    } catch (err) {
      showAuthAlert(err.message || "Đăng nhập Google không thành công.", "error");
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function installAuthModalListeners() {
    const dialog = document.getElementById("auth-dialog");
    if (!dialog) return;

    if (dialog.querySelectorAll) {
      dialog.querySelectorAll("[data-auth-tab]").forEach(tabBtn => {
        tabBtn.addEventListener("click", () => setAuthTab(tabBtn.dataset.authTab));
      });
      dialog.querySelectorAll("[data-action='close-auth']").forEach(closeBtn => {
        closeBtn.addEventListener("click", closeAuthModal);
      });
    }

    const googleBtn = document.getElementById("auth-google-dev-btn");
    if (googleBtn) {
      googleBtn.addEventListener("click", submitGoogleDevAuth);
    }

    const authForm = document.getElementById("auth-form");
    if (authForm) {
      authForm.addEventListener("submit", async event => {
        if (event && event.preventDefault) event.preventDefault();
        const email = document.getElementById("auth-input-email")?.value || "";
        const password = document.getElementById("auth-input-password")?.value || "";
        const fullName = document.getElementById("auth-input-name")?.value || "";

        if (!email.trim() || !password) {
          showAuthAlert("Vui lòng điền đầy đủ email và mật khẩu.");
          return;
        }

        if (currentAuthTab === "signup") {

          const role = document.querySelector('input[name="auth-role"]:checked')?.value || "RECRUITER";
          await submitSignup(email, password, fullName, role);
        } else {
          await submitLogin(email, password);
        }
      });
    }

    const applyTokenBtn = document.getElementById("auth-apply-token-btn");
    if (applyTokenBtn) {
      applyTokenBtn.addEventListener("click", async () => {
        const val = document.getElementById("auth-manual-token")?.value || "";
        if (val.trim()) {
          sessionStorage.setItem(TOKEN_KEY, val.trim());
        } else {
          sessionStorage.removeItem(TOKEN_KEY);
        }
        closeAuthModal();
        setConnection("idle", "Đang kết nối lại…");
        await checkConnection();
      });
    }

    const profileAuthBtn = document.getElementById("profile-auth-action");
    if (profileAuthBtn) {
      profileAuthBtn.addEventListener("click", () => {
        if (typeof closeProfileMenu === "function") closeProfileMenu();
        openAuthModal("login");
      });
    }

    const profileLogoutBtn = document.getElementById("profile-logout-btn");
    if (profileLogoutBtn) {
      profileLogoutBtn.addEventListener("click", () => {
        if (typeof closeProfileMenu === "function") closeProfileMenu();
        handleLogout();
      });
    }
  }

  function installConnectionControl() {
    const style = document.createElement("style");
    style.textContent = `
      .api-connection{position:fixed;right:18px;bottom:18px;z-index:250;display:flex;align-items:center;gap:9px;padding:9px 11px;border:1px solid var(--line);border-radius:10px;background:var(--surface);box-shadow:0 10px 32px #0002;font-size:12px}
      .api-connection-dot{width:8px;height:8px;border-radius:50%;background:var(--amber)}
      .api-connection.online .api-connection-dot{background:var(--green)}
      .api-connection.error .api-connection-dot{background:var(--red)}
      .api-connection button{border:0;background:transparent;color:var(--secondary);padding:2px 4px;text-decoration:underline}
    `;
    document.head.append(style);
    const control = document.createElement("div");
    control.id = "api-connection";
    control.className = "api-connection";
    control.innerHTML = '<span class="api-connection-dot"></span><span id="api-connection-text">Đang kiểm tra backend…</span><button type="button" id="api-token-button">Cấu hình</button>';
    document.body.append(control);
    document.getElementById("api-token-button").addEventListener("click", () => openAuthModal("login"));
    installAuthModalListeners();
  }

  function setConnection(mode, message) {
    const control = document.getElementById("api-connection");
    if (!control) return;
    control.classList.toggle("online", mode === "online");
    control.classList.toggle("error", mode === "error");
    document.getElementById("api-connection-text").textContent = message;
  }

  async function api(path, options = {}) {
    const headers = new Headers(options.headers || {});
    if (token()) headers.set("Authorization", `Bearer ${token()}`);
    if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    const signal = options.signal || (typeof AbortSignal !== "undefined" && AbortSignal.timeout
      ? AbortSignal.timeout(options.method && options.method !== "GET" ? 180000 : 30000) : undefined);
    const response = await fetch(`${API_ROOT}${path}`, { ...options, headers, signal });
    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json") ? await response.json() : await response.text();
    if (!response.ok) {
      const detail = typeof payload === "object" ? payload.detail : payload;
      throw new Error(typeof detail === "string" ? detail : detail?.message || JSON.stringify(detail) || `HTTP ${response.status}`);
    }
    return payload;
  }

  async function preloadAllData() {
    await Promise.all([loadJobs(), loadTalentPool()]);
    if (currentUser?.role === 'HIRING_MANAGER') await loadManagerInbox();
  }

  async function loadManagerInbox() {
    const generation = viewGeneration;
    const queue = state.jobs.filter(j => isServerId(j.id) && j.id !== state.currentJdId);
    await Promise.all(Array.from({length: Math.min(3, queue.length)}, async () => {
      while (queue.length && generation === viewGeneration) {
        await loadCandidates(queue.shift().id, false);
      }
    }));
    if (generation === viewGeneration) refreshViews();
  }

  async function checkConnection() {
    try {
      const health = await fetch("/health").then(response => response.json());
      aiMode = health.ai_mode || "live";
      const label = document.querySelector(".demo-label");
      if (label) label.textContent = `Dữ liệu lưu thật · AI ${aiMode === "demo" ? "giả lập" : "live"}`;
      if (!token()) {
        connected = false;
        setConnection("idle", `Backend ${health.status === "ok" ? "sẵn sàng" : "không rõ"} · cần đăng nhập`);
        updateUserUI(null);
        return;
      }
      let me = null;
      try {
        me = await api("/auth/me");
      } catch (authErr) {
        if (authErr?.message?.includes("401") || authErr?.message?.includes("Chưa đăng nhập")) {
          sessionStorage.removeItem(TOKEN_KEY);
          connected = false;
          setConnection("idle", "Phiên đăng nhập đã hết hạn · cần đăng nhập lại");
          updateUserUI(null);
          return;
        }
      }
      await api("/status").catch(() => {});
      connected = true;
      currentUser = me && (me.email || me.id) ? me : { full_name: "Recruiter Admin", role: "RECRUITER" };
      setConnection("online", `Đã kết nối · ${currentUser.full_name || "Recruiter"}`);
      updateUserUI(currentUser);
      await loadAccountDrafts();
      await preloadAllData();
    } catch (error) {
      connected = false;
      setConnection("error", `Chưa kết nối · ${error.message}`);
    }
  }

  async function configureToken() {
    openAuthModal();
  }

  function configureTokenFallback() {
    const value = window.prompt("Nhập HR_API_TOKEN cho phiên trình duyệt này. Token chỉ được giữ trong sessionStorage.", token());
    if (value === null) return;
    candidateCache.clear();
    sessionStorage.removeItem('recruit-studio-candidates');
    const storage = getStorage();
    if (storage) storage.removeItem(SNAPSHOT_KEY);
    if (value.trim()) sessionStorage.setItem(TOKEN_KEY, value.trim());
    else {
      sessionStorage.removeItem(TOKEN_KEY);
      candidates.splice(0); talentPool.splice(0);
      state.jobs = [emptyJob()]; state.currentJdId = "local-draft";
      state.sampleIds = []; state.poolIds = []; state.files = [];
      state.records = {}; state.interviewResults = {};
      refreshViews();
    }
    setConnection("idle", "Đang kết nối lại…");
    void checkConnection();
  }

  function mapJob(item) {
    const weights = item.weights || {};
    return {
      id: item.id,
      title: item.title,
      hiringManagerId: item.hiring_manager_id || null,
      hiringManagerName: item.hiring_manager_name || "",
      hiringManagerEmail: item.hiring_manager_email || "",
      recruiterId: item.recruiter_id || null,
      recruiterName: item.recruiter_name || "",
      recruiterEmail: item.recruiter_email || "",
      team: [item.department, item.hiring_manager].filter(Boolean).join(" · "),
      body: item.body || "",
      status: statusMap[item.status] || "paused",
      sampleIds: [],
      poolIds: [],
      uploads: [],
      weights: [
        weights.required_skills ?? 0.4,
        weights.relevant_experience ?? 0.3,
        weights.education ?? 0.15,
        weights.preferred_projects ?? 0.15,
      ].map(value => Math.round(Number(value) * 100)),
      updatedAt: item.updated_at || item.created_at,
      server: true,
      totalApplications: item.total_applications || 0,
    };
  }

  async function loadJobs() {
    const generation = viewGeneration;
    const items = await api("/jobs");
    if (generation !== viewGeneration) return;
    if (!Array.isArray(items)) throw new Error("Invalid jobs response");
    if (!items.length) {
      state.jobs = [emptyJob()]; state.currentJdId = "local-draft";
      state.sampleIds = []; state.poolIds = []; state.files = [];
      refreshViews();
      setConnection("online", "Đã kết nối · database chưa có JD");
      persistCachedSnapshot();
      return;
    }
    const previousId = isServerId(state.currentJdId) ? state.currentJdId : initialJobId;
    state.jobs = items.map(mapJob);
    state.currentJdId = state.jobs.some(item => item.id === previousId) ? previousId : state.jobs[0].id;
    const active = state.jobs.find(item => item.id === state.currentJdId);
    if (candidateCache.has(state.currentJdId)) {
      const cached = candidateCache.get(state.currentJdId);
      state.sampleIds = cached.map(item => item.id);
      active.sampleIds = [...state.sampleIds];
    } else {
      state.sampleIds = [...active.sampleIds];
    }
    for (const j of state.jobs) {
      if (candidateCache.has(j.id)) {
        j.sampleIds = candidateCache.get(j.id).map(c => c.id);
      }
    }
    state.poolIds = [];
    state.weights = [...active.weights];
    restoreDrafts(state.currentJdId);
    save();
    syncJobFields();
    renderJdLibrary();
    updateSummary();
    await Promise.all([loadCandidates(state.currentJdId), fetchCriteria(job())]);
    if (!initialBootDone) {
      initialBootDone = true;
      state.step = Math.min(4, Math.max(1, initialStep));
      const targetPage = initialRoute && pages.has(initialRoute.pathname.slice(1)) ? initialRoute.pathname.slice(1) : (state.page || 'dashboard');
      localNavigate(targetPage);
    }
    refreshViews();
    updateRoute();
    persistCachedSnapshot();
  }

  function mapCandidate(item) {
    const detail = item.detail || {};
    const criteria = detail.criteria || [];
    const status = ["SHORTLIST", "HIRED"].includes(item.recruiter_status) ? "approved"
      : ["REJECT", "WITHDRAWN"].includes(item.recruiter_status) ? "rejected" : "pending";
    const raw = detail.adjusted_score ?? item.adjusted_score ?? item.fit_score;
    const cvHtml = (detail.cv_text || "Chưa xử lý CV. Hãy chạy sàng lọc ở bước Hồ sơ.").split("\n").map((line, i) => {
      const anchors = criteria.filter(c => Number(c.locator) === i + 1).map(c => `<span id="${escapeHtml(c.key)}"></span>`).join("");
      return `${anchors}<span class="cv-unit">${escapeHtml(line)}</span>`;
    }).join("<br>");
    return {
      id: item.application_id, candidateId: item.candidate_id, applicationId: item.application_id, resumeId: item.resume_id,
      name: item.candidate_name, email: item.candidate_email, status,
      score: raw == null ? null : Number(raw), baseScore: detail.fit_score ?? item.fit_score,
      history: { text: `Ứng tuyển ${item.job_title}${item.sender_name || item.sender_email ? ` · HR gửi: ${item.sender_name || item.sender_email} (${item.sender_email || item.forwarded_by_user_id}) · ${new Date(item.forwarded_at).toLocaleString("vi-VN")}${item.forwarding_notes ? ` · Ghi chú HR: ${item.forwarding_notes}` : ""}` : ""}`, type: "history" },
      gaps: (detail.gaps || []).join(" · ") || "Chưa có khoảng trống được ghi nhận.",
      criteria, skills: criteria.filter(c => c.category === "SKILL"), prod: [], soft: [],
      cv: cvHtml,
      _plainText: (detail.cv_text || "").replace(/<[^>]*>/g, " ").trim(),
      forwardingNotes: item.forwarding_notes || "",
      forwardedToManager: !!(item.forwarded_to_manager ?? detail.forwarded_to_manager),
      managerDecision: item.manager_decision ?? detail.manager_decision ?? "PENDING",
      managerNotes: item.manager_notes ?? detail.manager_notes ?? "",
      managerReviewedAt: item.manager_reviewed_at ?? detail.manager_reviewed_at ?? null,
      interviewScore: item.interview_score != null ? Number(item.interview_score) : null,
      interviewAnswered: Number(item.interview_answered || 0),
      interviewStatus: item.interview_status || null,
      senderName: item.sender_name || "",
      senderEmail: item.sender_email || "",
      recipientName: item.recipient_name || "",
      recipientEmail: item.recipient_email || "",
      forwardedAt: item.forwarded_at || null,
      detail, server: true,
    };
  }

  async function loadCandidates(jobId, hydrate = true) {
    if (!connected || !isServerId(jobId)) return;
    const generation = viewGeneration;
    const version = (candidateLoadVersions.get(jobId) || 0) + 1;
    candidateLoadVersions.set(jobId, version);
    if (state.currentJdId === jobId && candidateCache.has(jobId) && !state.sampleIds.length) {
      paintCandidates(jobId, candidateCache.get(jobId));
    }
    const items = await api(`/jobs/${jobId}/candidates`);
    const cachedRows = candidateCache.get(jobId) || [];
    const cachedDetailMap = new Map(cachedRows.map(c => [c.id, c.detail]));
    for (const item of items) {
      if (!item.detail && cachedDetailMap.has(item.application_id)) {
        item.detail = cachedDetailMap.get(item.application_id);
      }
    }
    if (!candidateCache.has(jobId) && version === candidateLoadVersions.get(jobId) && state.currentJdId === jobId) {
      paintCandidates(jobId, items.map(mapCandidate));
    }
    await Promise.all(items.map(async item => {
      if (hydrate && item.fit_score != null) {
        item.detail = await api(`/applications/${item.application_id}/screening`);
      }
    }));
    if (generation !== viewGeneration || version !== candidateLoadVersions.get(jobId)) return;
    const mapped = items.map(mapCandidate);
    for (const item of mapped) {
      item.jobId = jobId;
      const index = candidates.findIndex(c => c.id === item.id);
      if (index >= 0) candidates[index] = item;
      else candidates.push(item);
    }
    candidateCache.set(jobId, mapped);
    try { sessionStorage.setItem('recruit-studio-candidates', JSON.stringify([...candidateCache])); } catch { /* Cache is optional. */ }
    const targetJob = state.jobs.find(j => j.id === jobId);
    if (targetJob) { targetJob.sampleIds = mapped.map(item => item.id); targetJob.totalApplications = mapped.length; }
    persistCachedSnapshot();

    if (version !== candidateLoadVersions.get(jobId) || state.currentJdId !== jobId) return;
    paintCandidates(jobId, mapped);
    // Interview history must not delay showing the candidate list and CVs.
    if (state.currentJdId === jobId) {
      void Promise.all(mapped.map(async item => {
        const questions = await api(`/applications/${item.applicationId}/interviews`);
        if (version === candidateLoadVersions.get(jobId) && state.currentJdId === jobId && questions.length) applyInterviewRecords(item, questions);
      })).then(() => {
        if (version === candidateLoadVersions.get(jobId) && state.currentJdId === jobId) { renderRecruitmentResults(); updateSummary(); }
      }).catch(fail);
    }
  }

  function paintCandidates(jobId, mapped) {
    const serverIds = new Set(mapped.map(item => item.id));
    for (let index = candidates.length - 1; index >= 0; index -= 1) {
      if (candidates[index].server && candidates[index].jobId === jobId && !serverIds.has(candidates[index].id)) candidates.splice(index, 1);
    }
    for (const item of mapped) {
      item.jobId = jobId;
      const index = candidates.findIndex(candidate => candidate.id === item.id);
      if (index >= 0) candidates[index] = item;
      else candidates.push(item);
    }
    state.sampleIds = mapped.map(item => item.id);
    const active = state.jobs.find(item => item.id === jobId);
    if (active) { active.sampleIds = [...state.sampleIds]; active.totalApplications = mapped.length; }
    const key = signature();
    state.records[key] = state.records[key] || {};
    for (const item of mapped) state.records[key][item.id] = {
      status: item.status,
      reviews: Object.fromEntries(item.criteria.filter(c => c.recruiter_review).map(c => [c.key, c.recruiter_review])),
    };
    save();
    renderCandidates();
    renderCandidateHub();
    renderApproved();
    renderUploads();
    renderRecruitmentResults();
    updateSummary();
    if (selectedId && candidate(selectedId) && typeof renderCv === "function") renderCv();
    persistCachedSnapshot();
  }

  function jobPayload(title, team, body, status) {
    let defaultManager = null;
    try {
      if (currentUser?.id) defaultManager = localStorage.getItem(`default_hiring_manager:${currentUser.id}`);
    } catch { /* Optional browser storage. */ }
    return {
      title,
      department: team || null,
      hiring_manager: null,
      hiring_manager_id: isServerId(job()?.id) ? (job()?.hiringManagerId ?? null) : (job()?.hiringManagerId || defaultManager || null),
      body,
      status: { active: "OPEN", paused: "PAUSED", closed: "CLOSED" }[status] || "OPEN",
    };
  }

  async function saveServerJob(event) {
    event.preventDefault();
    event.stopImmediatePropagation();
    if (!connected) { toast("Cần kết nối backend trước khi lưu JD."); return; }
    const title = $("jd-edit-name").value.trim();
    const team = $("jd-edit-team").value.trim();
    const body = $("jd-edit-body").value.trim();
    const status = $("jd-edit-status").value;
    if (!title || !body) {
      $("jd-edit-error").textContent = "Vui lòng nhập tên vị trí và nội dung JD.";
      return;
    }
    try {
      markBusy("Đang lưu JD vào backend…");
      const editing = state.jobs.find(item => item.id === editingJdId);
      const method = editing && isServerId(editing.id) ? "PUT" : "POST";
      const path = method === "PUT" ? `/jobs/${editing.id}` : "/jobs";
      const payload = jobPayload(title, team, body, status);
      payload.hiring_manager_id = $("jd-edit-manager-id").value.trim() || null;
      const savedJob = await api(path, { method, body: JSON.stringify(payload) });
      if (payload.hiring_manager_id && currentUser?.id) {
        try { localStorage.setItem(`default_hiring_manager:${currentUser.id}`, savedJob.hiring_manager_id || payload.hiring_manager_id); } catch {}
      }
      const mapped = mapJob(savedJob);
      if (editing) Object.assign(editing, mapped);
      else state.jobs.push(mapped);
      state.currentJdId = mapped.id;
      state.sampleIds = [];
      state.poolIds = [];
      state.weights = [...mapped.weights];
      save();
      closeJdEditor();
      syncJobFields();
      await fetchCriteria(job());
      await loadCandidates(mapped.id);
      renderJdLibrary();
      updateSummary();
      persistCachedSnapshot();
      if (state.page === "workflow" && state.step !== 1) {
        localGoStep(1);
      }
      updateRoute();
      toast(`Đã lưu JD “${title}” vào backend.`);
    } catch (error) {
      setSystemState("error", "Lưu backend thất bại");
      $("jd-edit-error").textContent = error.message;
    }
  }

  async function uploadJd(file) {
    if (!connected || !file) return;
    if (!/\.(pdf|docx)$/i.test(file.name)) {
      toast("Backend chỉ nhận JD PDF hoặc DOCX.");
      return;
    }
    const form = new FormData();
    form.append("title", file.name.replace(/\.[^.]+$/, "").replace(/[-_]+/g, " "));
    form.append("file", file);
    try {
      markBusy(`Đang tải JD ${file.name}…`);
      const savedJob = await api("/jobs/upload", { method: "POST", body: form });
      const mapped = mapJob(savedJob);
      state.jobs.push(mapped);
      state.currentJdId = mapped.id;
      state.sampleIds = [];
      state.poolIds = [];
      state.weights = [...mapped.weights];
      state.files = [];
      jdSource = "upload";
      setJdSource("upload");
      if ($("jd-upload-status")) $("jd-upload-status").hidden = false;
      if ($("jd-upload-name")) $("jd-upload-name").textContent = `${file.name} · Đã phân tích trên máy chủ`;
      save();
      syncJobFields();
      renderJdLibrary();
      updateSummary();
      markSaved();
      persistCachedSnapshot();
      toast(`Đã tạo JD “${mapped.title}” từ ${file.name}.`);
      await fetchCriteria(job());
      if (state.page !== "workflow") {
        navigate("workflow");
      }
      if (state.step !== 1) {
        localGoStep(1);
      }
      updateRoute();
    } catch (error) {
      setSystemState("error", "Upload JD thất bại");
      toast(`${file.name}: ${error.message}`);
    }
  }

  async function confirmCriteriaOnServer() {
    await operation("Đang lưu JD và tiêu chí…", async () => {
      markBusy("Đang xác nhận tiêu chí…");
      const current = await ensureJobSaved();
      if (!current.criteriaDraft) {
        await fetchCriteria(current, true);
        renderJdAnalysis();
        toast("Đã phân tích JD. Kiểm tra tiêu chí, rồi bấm Xác nhận JD và tiếp tục.");
        return;
      }
      await api(`/jobs/${state.currentJdId}/criteria`, {
        method: "POST",
        body: JSON.stringify(current.criteriaDraft),
      });
      current.criteriaConfirmed = true; current.confirmedBody = current.body;
      jdCriteriaEditing = false;
      save(); renderJdAnalysis();
      persistCachedSnapshot();
      toast("Đã xác nhận tiêu chí JD trên backend.");
      localGoStep(2);
      updateRoute();
    });
  }

  async function syncWeights() {
    if (!connected || !isServerId(state.currentJdId)) throw new Error("Lưu và xác nhận JD trước khi chỉnh trọng số.");
    if (!weightsValid()) throw new Error("Tổng trọng số phải bằng 100%.");
      await api(`/jobs/${state.currentJdId}/weights`, {
        method: "PUT",
        body: JSON.stringify({
          required_skills: state.weights[0] / 100,
          relevant_experience: state.weights[1] / 100,
          education: state.weights[2] / 100,
          preferred_projects: state.weights[3] / 100,
        }),
      });
      persistCachedSnapshot();
  }

  document.addEventListener("submit", event => {
    if (event.target.id === "jd-edit-form") {
      event.preventDefault(); event.stopImmediatePropagation();
      void operation("Đang lưu JD…", () => saveServerJob(event));
    }
    if (event.target.id === "drive-upload-form") {
      event.preventDefault(); event.stopImmediatePropagation();
      const input = $("drive-url");
      const val = input ? input.value.trim() : "";
      if (val) {
        receiveGoogleDriveLink(val);
      } else {
        toast("Vui lòng dán link Google Drive trước khi bấm.");
        input?.focus();
      }
    }
  }, true);

  document.addEventListener("change", event => {
    if (event.target.id === "jd-file-input" && connected) {
      event.stopImmediatePropagation();
      const file = event.target.files[0];
      event.target.value = "";
      void operation("Đang tải JD…", () => uploadJd(file));
      return;
    }
    if (event.target.id === "file-input") {
      event.stopImmediatePropagation();
      const files = [...event.target.files];
      event.target.value = "";
      receiveFiles(files);
      return;
    }
    if (/^weight-[0-3]$/.test(event.target.id)) {
      clearTimeout(weightTimer);
      weightTimer = setTimeout(() => { if (connected && weightsValid()) void syncWeights().catch(fail); }, 350);
    }
  }, true);

  document.addEventListener("click", event => {
    const hmCard = event.target.closest("[data-hm-select-jd]");
    if (hmCard && hmCard.dataset && hmCard.dataset.hmSelectJd) {
      event.preventDefault(); event.stopImmediatePropagation();
      const targetJobId = hmCard.dataset.hmSelectJd;
      state.hmViewingJd = targetJobId;
      if (typeof activateJd === "function") activateJd(targetJobId);
      if (typeof renderCandidateHub === "function") renderCandidateHub();
      return;
    }
    const hmBack = event.target.closest("#hm-back-to-catalog");
    if (hmBack && hmBack.id === "hm-back-to-catalog") {
      event.preventDefault(); event.stopImmediatePropagation();
      state.hmViewingJd = null;
      if (typeof renderCandidateHub === "function") renderCandidateHub();
      return;
    }
    const button = event.target.closest("button");
    if (!button) return;
    const isMutationAction = button.dataset.action === "confirm-jd" ||
      button.dataset.next === "4" ||
      button.dataset.deleteJd !== undefined ||
      button.dataset.action === "restore-samples";
    if (busy && isMutationAction) {
      event.preventDefault(); event.stopImmediatePropagation(); toast("Đang xử lý, vui lòng chờ."); return;
    }
    if (button.dataset.action === "confirm-jd") {
      event.preventDefault(); event.stopImmediatePropagation();
      void confirmCriteriaOnServer(); return;
    }
    if (button.dataset.action === "new-jd" && window.__currentUser?.role === "HIRING_MANAGER") {
      event.preventDefault(); event.stopImmediatePropagation();
      toast("Chỉ HR/Recruiter mới có quyền tạo JD mới.");
      return;
    }
    if (button.dataset.editJd && window.__currentUser?.role === "HIRING_MANAGER") {
      event.preventDefault(); event.stopImmediatePropagation();
      toast("Chỉ HR/Recruiter mới có quyền chỉnh sửa JD.");
      return;
    }
    if (button.dataset.setJdStatus && isServerId(button.dataset.jd)) {
      event.preventDefault(); event.stopImmediatePropagation();
      if (window.__currentUser?.role === "HIRING_MANAGER") {
        toast("Chỉ HR/Recruiter mới có quyền đổi trạng thái JD.");
        return;
      }
      const status = { active: "OPEN", paused: "PAUSED", closed: "CLOSED" }[button.dataset.setJdStatus];
      const targetJob = state.jobs.find(j => j.id === button.dataset.jd);
      const prevStatus = targetJob?.status;
      if (targetJob) targetJob.status = button.dataset.setJdStatus;
      save(); renderJdLibrary(); updateSummary();
      void api(`/jobs/${button.dataset.jd}/status`, { method: "PATCH", body: JSON.stringify({ status }) })
        .then(() => { persistCachedSnapshot(); })
        .catch(err => {
          if (targetJob) targetJob.status = prevStatus;
          save(); renderJdLibrary(); updateSummary();
          fail(err);
        });
      return;
    }
    if (button.dataset.action === "restore-samples") {
      event.preventDefault(); event.stopImmediatePropagation();
      if (!connected) { toast("Kết nối backend trước khi dùng CV mẫu."); return; }
      void fetch("/static/samples/local-demo-cv.pdf").then(async r => {
        if (!r.ok) throw new Error("Chưa có file CV mẫu.");
        receiveFiles([new File([await r.blob()], "local-demo-cv.pdf", {type:"application/pdf",lastModified:0})]);
      }).catch(fail);
    }
    if (button.dataset.viewJd) {
      event.preventDefault(); event.stopImmediatePropagation();
      viewJdCandidates(button.dataset.viewJd);
      return;
    }
    if (button.dataset.deleteJd) {
      event.preventDefault(); event.stopImmediatePropagation();
      if (window.__currentUser?.role === "HIRING_MANAGER") {
        toast("Chỉ HR/Recruiter mới có quyền xóa JD.");
        return;
      }
      const id = button.dataset.deleteJd;
      if (!window.confirm('Xóa JD này khỏi danh sách? Lịch sử sàng lọc vẫn được lưu để đối chiếu.')) return;
      void operation('Đang xóa JD…', async () => {
        await api(`/jobs/${id}`, {method:'DELETE'});
        candidateCache.delete(id);
        try { sessionStorage.setItem('recruit-studio-candidates', JSON.stringify([...candidateCache])); } catch { /* Cache is optional. */ }
        for (const key of pendingFiles.keys()) if (key.startsWith(id + ':')) {
          pendingFiles.delete(key);
          await draftStore('readwrite', store => store.delete(key));
        }
        state.jobs = state.jobs.filter(j => j.id !== id);
        if (!state.jobs.length) state.jobs = [emptyJob()];
        for (let index = candidates.length - 1; index >= 0; index -= 1) {
          if (candidates[index].jobId === id) candidates.splice(index, 1);
        }
        if (state.currentJdId === id) {
          const next = state.jobs[0];
          state.currentJdId = next.id; state.sampleIds = [...next.sampleIds];
          state.poolIds = []; state.weights = [...next.weights]; restoreDrafts(next.id);
        }
        closeJdEditor();
        renderJdLibrary();
        refreshViews();
        updateRoute();
        persistCachedSnapshot();
        toast('Đã xóa JD.');
        await loadJobs();
      });
      return;
    }
    if (button.dataset.forward) {
      event.preventDefault(); event.stopImmediatePropagation();
      const candId = button.dataset.forward;
      const c = (typeof candidate === "function" ? candidate(candId) : null) || candidates.find(item => item.id === candId || item.applicationId === candId);
      if (!c) { toast("Không tìm thấy thông tin ứng viên."); return; }

      const receiver = job()?.hiringManagerName || job()?.hiringManagerEmail || job()?.hiringManagerId || "chưa cấu hình";
      const promptMsg = c.forwardedToManager
        ? `Gửi lại đến ${receiver}; ghi chú cho ứng viên “${c.name}”:`
        : `Chuyển hồ sơ “${c.name}” đến ${receiver} để đánh giá.\nNhập ghi chú hoặc yêu cầu đánh giá đính kèm (tùy chọn):`;
      const notes = window.prompt(promptMsg, c.forwardingNotes || "");
      if (notes === null) return;

      const trimmedNotes = notes.trim();

      if (!connected || !c.server) { toast("Đăng nhập và lưu hồ sơ trước khi gửi."); return; }
      if (!job()?.hiringManagerId) { toast("Mở Sửa JD và cấu hình ID Hiring Manager trước khi gửi."); return; }

      void operation("Đang chuyển tiếp hồ sơ sang Hiring Manager…", async () => {
        const appId = c.applicationId || c.id;
        const res = await api(`/applications/${appId}/forward`, {
          method: "POST",
          body: JSON.stringify({ notes: trimmedNotes || undefined }),
        });
        await loadCandidates(state.currentJdId);
        c.forwardedToManager = true;
        c.forwardingNotes = trimmedNotes;
        c.recipientName = res.recipient_name || job()?.hiringManagerName || "";
        c.recipientEmail = res.recipient_email || job()?.hiringManagerEmail || "";
        c.forwardedAt = res.forwarded_at || new Date().toISOString();
        c.managerNotes = res.manager_notes || "";
        const cached = candidateCache.get(state.currentJdId);
        if (cached) {
          const item = cached.find(x => x.id === c.id || x.applicationId === c.id);
          if (item) {
            item.forwardedToManager = true;
            item.forwardingNotes = c.forwardingNotes;
            item.recipientName = c.recipientName;
            item.recipientEmail = c.recipientEmail;
            item.forwardedAt = c.forwardedAt;
            item.managerNotes = c.managerNotes;
          }
        }
        if (typeof renderCv === "function" && selectedId) renderCv();
        if (typeof renderCandidates === "function") renderCandidates();
        if (typeof renderCandidateHub === "function") renderCandidateHub();
        if (typeof renderApproved === "function") renderApproved();
        persistCachedSnapshot();
        toast(`Đã chuyển tiếp hồ sơ “${c.name}” cho Hiring Manager thành công.`);
      });
      return;
    }
    if (button.dataset?.action === "interview-forward" || button.id === "interview-forward-btn") {
      event.preventDefault(); event.stopImmediatePropagation();
      const candId = interviewCandidateId || selectedId;
      const c = (typeof candidate === "function" ? candidate(candId) : null) || candidates.find(item => item.id === candId || item.applicationId === candId);
      if (!c) { toast("Không tìm thấy thông tin ứng viên để chuyển tiếp."); return; }

      const receiver = job()?.hiringManagerName || job()?.hiringManagerEmail || job()?.hiringManagerId || "chưa cấu hình";
      const defaultNote = c.forwardingNotes || (c.interviewScore != null ? `Điểm phỏng vấn: ${c.interviewScore.toFixed(1)}/5` : "");
      const promptMsg = c.forwardedToManager
        ? `Gửi lại hồ sơ và kết quả phỏng vấn đến ${receiver}; ghi chú cho ứng viên “${c.name}”:`
        : `Chuyển thẳng hồ sơ “${c.name}” cùng kết quả phỏng vấn đến ${receiver} để đánh giá.\nNhập ghi chú hoặc yêu cầu đánh giá đính kèm (tùy chọn):`;
      const notes = window.prompt(promptMsg, defaultNote);
      if (notes === null) return;

      const trimmedNotes = notes.trim();

      if (!connected || !c.server) { toast("Đăng nhập và lưu hồ sơ trước khi gửi."); return; }
      if (!job()?.hiringManagerId) { toast("Mở Sửa JD và cấu hình ID Hiring Manager trước khi gửi."); return; }

      void operation("Đang chuyển thẳng hồ sơ sang Hiring Manager…", async () => {
        const appId = c.applicationId || c.id;
        const res = await api(`/applications/${appId}/forward`, {
          method: "POST",
          body: JSON.stringify({ notes: trimmedNotes || undefined }),
        });
        await loadCandidates(state.currentJdId);
        c.forwardedToManager = true;
        c.forwardingNotes = trimmedNotes;
        c.recipientName = res.recipient_name || job()?.hiringManagerName || "";
        c.recipientEmail = res.recipient_email || job()?.hiringManagerEmail || "";
        c.forwardedAt = res.forwarded_at || new Date().toISOString();
        c.managerNotes = res.manager_notes || "";
        const cached = candidateCache.get(state.currentJdId);
        if (cached) {
          const item = cached.find(x => x.id === c.id || x.applicationId === c.id);
          if (item) {
            item.forwardedToManager = true;
            item.forwardingNotes = c.forwardingNotes;
            item.recipientName = c.recipientName;
            item.recipientEmail = c.recipientEmail;
            item.forwardedAt = c.forwardedAt;
            item.managerNotes = c.managerNotes;
          }
        }
        if (typeof closeInterview === "function") closeInterview();
        if (typeof renderCv === "function" && selectedId) renderCv();
        if (typeof renderCandidates === "function") renderCandidates();
        if (typeof renderCandidateHub === "function") renderCandidateHub();
        if (typeof renderApproved === "function") renderApproved();
        persistCachedSnapshot();
        toast(`Đã chuyển thẳng hồ sơ “${c.name}” cho Hiring Manager thành công.`);
      });
      return;
    }
    if (button.dataset.action === "manager-accept" || button.dataset.action === "manager-reject") {
      event.preventDefault(); event.stopImmediatePropagation();
      const decision = button.dataset.action === "manager-accept" ? "ACCEPTED" : "REJECTED";
      const c = (typeof candidate === "function" ? candidate(selectedId) : null) || candidates.find(item => item.id === selectedId || item.applicationId === selectedId);
      if (!c) { toast("Không tìm thấy thông tin ứng viên."); return; }

      const notesEl = document.getElementById("hm-notes-input");
      const notes = notesEl ? notesEl.value.trim() : "";
      const nextRecruiterStatus = decision === "ACCEPTED" ? "approved" : "rejected";

      if (!connected || !c.server) { toast("Cần kết nối backend để lưu đánh giá."); return; }

      void operation("Đang lưu đánh giá của Hiring Manager…", async () => {
        const appId = c.applicationId || c.id;
        const res = await api(`/applications/${appId}/manager-decision`, {
          method: "POST",
          body: JSON.stringify({ decision, notes: notes || undefined }),
        });
        c.managerDecision = res.manager_decision;
        c.managerNotes = res.manager_notes || notes;
        c.managerReviewedAt = res.manager_reviewed_at;
        c.status = nextRecruiterStatus;
        if (typeof record === "function") {
          const r = record(c);
          if (r) r.status = nextRecruiterStatus;
        }
        const cached = candidateCache.get(state.currentJdId);
        if (cached) {
          const item = cached.find(x => x.id === c.id || x.applicationId === c.id);
          if (item) {
            item.managerDecision = res.manager_decision;
            item.managerNotes = c.managerNotes;
            item.managerReviewedAt = res.manager_reviewed_at;
            item.status = nextRecruiterStatus;
          }
        }
        if (typeof renderCv === "function" && selectedId) renderCv();
        if (typeof renderCandidates === "function") renderCandidates();
        if (typeof renderApproved === "function") renderApproved();
        if (typeof updateSummary === "function") updateSummary();
        persistCachedSnapshot();
        toast(decision === "ACCEPTED" ? `✓ Đã duyệt để tuyển ứng viên “${c.name}”. HR sẽ nhận được kết quả để dừng tuyển tiếp.` : `✕ Đã từ chối hồ sơ ứng viên “${c.name}”.`);
      });
      return;
    }
    if (button.dataset.action === "pause-jd-status") {
      event.preventDefault(); event.stopImmediatePropagation();
      const currentJob = job();
      if (!currentJob) return;
      void operation("Đang tạm dừng đợt tuyển…", async () => {
        await api(`/jobs/${currentJob.id}/status`, {
          method: "PATCH",
          body: JSON.stringify({ status: "PAUSED" }),
        });
        currentJob.status = "paused";
        if (typeof renderJdLibrary === "function") renderJdLibrary();
        if (typeof updateSummary === "function") updateSummary();
        if (typeof syncJobFields === "function") syncJobFields();
        persistCachedSnapshot();
        toast(`Đã chuyển vị trí “${currentJob.title}” sang trạng thái Tạm dừng tuyển.`);
      });
      return;
    }
    if (button.dataset.removeCandidate) {
      event.preventDefault(); event.stopImmediatePropagation();
      toast("Hồ sơ đã lưu trên backend. Dùng trạng thái Đã đóng cho JD hoặc Loại cho ứng viên.");
    }
    if (button.dataset.removeFile !== undefined) {
      const entry = state.files[Number(button.dataset.removeFile)];
      if (entry) {
        pendingFiles.delete(entry.key);
        void draftStore('readwrite', store => store.delete(entry.key)).catch(fail);
      }
    }

  }, true);

  let hmSearchTimer = null;
  document.addEventListener("input", event => {
    if (event.target && event.target.id === "jd-edit-manager-id") {
      clearTimeout(hmSearchTimer);
      const val = event.target.value.trim();
      const datalist = document.getElementById("hm-suggestions");
      if (!datalist) return;
      if (!val || val.length < 2) {
        datalist.innerHTML = "";
        return;
      }
      hmSearchTimer = setTimeout(async () => {
        try {
          const users = await api(`/auth/users/search?q=${encodeURIComponent(val)}`);
          if (Array.isArray(users)) {
            datalist.innerHTML = users
              .map(u => `<option value="${escapeHtml(u.email)}">${escapeHtml(u.full_name)} (${escapeHtml(u.role)})</option>`)
              .join("");
          }
        } catch (_) {
          // silently ignore suggestions errors
        }
      }, 250);
      return;
    }
    const field = event.target.dataset.criteriaField;
    if (field && job()?.criteriaDraft) {
      job().criteriaDraft[field] = event.target.textContent.split(";").map(s => s.trim()).filter(Boolean);
      job().criteriaConfirmed = false;
    }
    if (["job-title", "job-body"].includes(event.target.id)) {
      job().criteriaConfirmed = false; job().criteriaDraft = null; job().localEdits = true;
    }
  }, true);

  try { window.localStorage?.removeItem("recruit-studio-live-snapshot-v1"); } catch { /* Old persistent cache. */ }
  const restored = Boolean(token()) && restoreCachedSnapshot();
  if (!restored) {
    candidates.splice(0); talentPool.splice(0);
    state.records = {}; state.interviewResults = {}; state.uploadRegistry = [];
    state.sampleIds = []; state.poolIds = []; state.files = [];
    state.jobs = [emptyJob()]; state.currentJdId = "local-draft";
    state.weights = [40,30,15,15]; state.step = 1; state.maxStep = 1;
  } else {
    syncJobFields();
    if (job()?.criteriaDraft) renderJdAnalysis();
  }
  const style = document.createElement("style");
  style.textContent = ".backend-busy [data-step],.backend-busy [data-next],.backend-busy [data-action=confirm-jd]{opacity:.75;cursor:wait;transition:opacity .15s ease}.backend-busy input,.backend-busy textarea,.backend-busy [contenteditable=true]{pointer-events:none}";
  document.head.append(style);
  const runButton = document.querySelector('[data-next="4"]');
  if (runButton) runButton.textContent = "Chạy sàng lọc và xem kết quả";
  const sampleButton = document.querySelector('[data-action="restore-samples"]');
  if (sampleButton) sampleButton.textContent = "Dùng CV mẫu để thử";
  const prototypeTag = document.querySelector("#page-workflow > .page-heading .tag");
  if (prototypeTag) prototypeTag.textContent = "Quy trình kết nối backend";
  refreshViews();
  if (initialRoute) localNavigate(pages.has(initialRoute.pathname.slice(1)) ? initialRoute.pathname.slice(1) : 'dashboard');
  installConnectionControl();
  void checkConnection();
})();
