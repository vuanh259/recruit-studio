(() => {
  "use strict";

  const API_ROOT = "/api/v1";
  const TOKEN_KEY = "recruit-studio-hr-token";
  const statusMap = { OPEN: "active", DRAFT: "paused", PAUSED: "paused", CLOSED: "closed" };
  const decisionMap = { pending: "PENDING", approved: "SHORTLIST", rejected: "REJECT" };
  let connected = false;
  let weightTimer = null;
  let busy = false;
  let aiMode = "demo";
  let loadVersion = 0;
  const pendingFiles = new Map();
  const localGoStep = goStep;
  const localActivateJd = activateJd;
  const localRenderUploads = renderUploads;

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
    finally { busy = false; document.body.classList.remove("backend-busy"); }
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
    const rows = await api("/talent-pool");
    talentPool.splice(0, talentPool.length, ...rows.map(p => ({...p,
      previousRole: p.previous_role, lastApplied: p.last_applied,
      history: `Ứng tuyển ${p.previous_role || "đợt trước"} · Đã loại`, server: true,
    })));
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
    current.id = saved.id; current.server = true; current.updatedAt = saved.updated_at;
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

  async function fetchCriteria(current) {
    const saved = await api(`/jobs/${current.id}/criteria`);
    if (state.currentJdId !== current.id) return;
    if (saved.confirmed) {
      current.criteriaDraft = saved.criteria;
      current.criteriaConfirmed = true;
      current.confirmedBody = current.body;
    } else {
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
    if (busy) { toast("Vui lòng chờ thao tác hiện tại hoàn tất."); return; }
    localActivateJd(id);
    if (connected && isServerId(id)) {
      state.files = [];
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
      state.files.push({key, name: file.name, size: file.size, status: "queued"});
    }
    save(); renderUploads(); updateSummary();
    if (errors.length) toast(errors.join(" · "));
    else toast("Đã nhận CV. Bấm Chạy sàng lọc để xử lý và xem kết quả.");
  };

  renderUploads = () => {
    if (!connected) return localRenderUploads();
    const uploaded = activeCandidates().filter(c => c.server).map(c => `<div class="upload-row">${icon("file")}<div><strong>${escapeHtml(c.name)}</strong><small>Đã lưu trên Supabase · ${c.score == null ? "Chờ sàng lọc" : "Đã sàng lọc"}</small></div><span class="status ${c.score == null ? "pending" : "approved"}">${c.score == null ? "Đã tải" : "Sẵn sàng"}</span></div>`);
    const queued = state.files.map((f, index) => `<div class="upload-row">${icon("file")}<div><strong>${escapeHtml(f.name)}</strong><small>${escapeHtml(f.error || ({queued:"Chờ tải lên",uploading:"Đang tải lên Supabase",processing:"Đang xử lý CV",screening:"Đang sàng lọc",done:"Hoàn tất"}[f.status] || "Chờ xử lý"))}</small></div><span class="status ${f.error ? "rejected" : "pending"}">${f.error ? "Cần thử lại" : "Đã nhận"}</span>${!busy ? `<button class="icon-button" data-remove-file="${index}" aria-label="Bỏ ${escapeHtml(f.name)}">${icon("trash")}</button>` : ""}</div>`);
    $("upload-list").innerHTML = [...uploaded, ...queued].join("") || '<div class="empty-state">Kéo thả CV vào đây hoặc dùng CV mẫu để thử luồng.</div>';
  };

  async function runScreening() {
    const current = job();
    if (!current.criteriaConfirmed || current.confirmedBody !== current.body) {
      localGoStep(1); throw new Error("Nội dung JD cần được xác nhận trước khi sàng lọc.");
    }
    await syncWeights();
    await loadCandidates(current.id);
    const targets = [];
    const errors = [];
    for (const entry of state.files) {
      try {
        entry.error = null;
        if (!entry.upload) {
          const file = pendingFiles.get(entry.key);
          if (!file) throw new Error("Vui lòng chọn lại tệp từ máy.");
          entry.status = "uploading"; renderUploads();
          const form = new FormData(); form.append("job_id", current.id); form.append("file", file);
          entry.upload = await api("/resumes/upload", {method: "POST", body: form});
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
        await api(`/applications/${target.applicationId}/screening`, {method:"POST", headers:{"Idempotency-Key":crypto.randomUUID()}});
        if (target.entry) { target.entry.status = "done"; pendingFiles.delete(target.entry.key); }
      } catch (error) {
        if (target.entry) target.entry.error = error.message;
        errors.push(`${target.entry?.name || target.name}: ${error.message}`);
      }
    }
    state.files = state.files.filter(f => f.status !== "done");
    await loadCandidates(current.id);
    if (activeCandidates().length) localGoStep(4);
    else renderUploads();
    if (errors.length) throw new Error(`Một số hồ sơ chưa hoàn tất: ${errors.join(" · ")}. Quay lại bước Hồ sơ để thử lại.`);
    toast("Đã lưu và sàng lọc hồ sơ. Bạn có thể xem bằng chứng, duyệt và tạo phỏng vấn.");
  }

  goStep = target => {
    if (target <= 1) return localGoStep(target);
    void operation("Đang chuyển bước…", async () => {
      if (!job().criteriaConfirmed || job().confirmedBody !== job().body) {
        localGoStep(1); throw new Error("Bấm Xác nhận JD ở bước 1 trước khi tiếp tục.");
      }
      if (target >= 3) await syncWeights();
      if (target === 4) {
        if (!state.files.length && !activeCandidates().length) { localGoStep(3); throw new Error("Thêm ít nhất một CV trước khi chạy sàng lọc."); }
        await runScreening();
      } else localGoStep(target);
    });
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
  }

  const localQuestionSets = buildInterviewQuestionSets;
  buildInterviewQuestionSets = c => c.serverQuestions || localQuestionSets(c);
  const localOpenInterview = openInterview;
  openInterview = async id => {
    const c = candidate(id);
    if (!c?.server) return localOpenInterview(id);
    try {
      const rows = await api(`/applications/${c.applicationId}/interviews/generate`, {method: "POST"});
      applyInterviewRecords(c, rows);
      localOpenInterview(id);
    } catch (error) { toast(error.message); }
  };
  const localScore = setInterviewQuestionScore;
  setInterviewQuestionScore = async (index, score) => {
    const c = candidate(interviewCandidateId);
    if (!c?.server) return localScore(index, score);
    const question = c.serverQuestions?.[interviewLevel]?.[index];
    if (!question) return;
    try {
      await api(`/interviews/${question.id}/score`, {method: "PUT", body: JSON.stringify({score})});
      localScore(index, score);
    } catch (error) { toast(`Chưa lưu điểm: ${error.message}`); }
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
    const c = candidate(candidateId);
    if (!c?.server) return localDecide(value, candidateId, toggle);
    const next = toggle && record(c).status === value && value !== "pending" ? "pending" : value;
    try {
      await api(`/applications/${c.applicationId}/decision`, {method: "POST", body: JSON.stringify({
        status: decisionMap[next], reason: "Recruiter xác nhận trên giao diện", reason_category: "OTHER",
      })});
      localDecide(next, candidateId, false);
      await loadTalentPool();
    } catch (error) { toast(`Chưa lưu quyết định: ${error.message}`); }
  };
  const localReview = reviewCriterion;
  reviewCriterion = async value => {
    const c = candidate(selectedId);
    if (!c?.server) return localReview(value);
    try {
      await api(`/applications/${c.applicationId}/criteria/${selectedKey}/review`, {
        method: "POST", body: JSON.stringify({review: value}),
      });
      await loadCandidates(state.currentJdId);
      renderCv();
    } catch (error) { toast(`Chưa lưu xác minh: ${error.message}`); }
  };

  const token = () => sessionStorage.getItem(TOKEN_KEY) || "";
  const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  const isServerId = value => uuidPattern.test(String(value || ""));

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
    document.getElementById("api-token-button").addEventListener("click", configureToken);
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
    const response = await fetch(`${API_ROOT}${path}`, { ...options, headers });
    const contentType = response.headers.get("content-type") || "";
    const payload = contentType.includes("application/json") ? await response.json() : await response.text();
    if (!response.ok) {
      const detail = typeof payload === "object" ? payload.detail : payload;
      throw new Error(typeof detail === "string" ? detail : detail?.message || JSON.stringify(detail) || `HTTP ${response.status}`);
    }
    return payload;
  }

  async function checkConnection() {
    try {
      const health = await fetch("/health").then(response => response.json());
      aiMode = health.ai_mode || "live";
      const label = document.querySelector(".demo-label");
      if (label) label.textContent = `Dữ liệu lưu thật · AI ${aiMode === "demo" ? "giả lập" : "live"}`;
      if (!token()) {
        connected = false;
        setConnection("idle", `Backend ${health.status === "ok" ? "sẵn sàng" : "không rõ"} · cần HR token`);
        return;
      }
      await api("/status");
      connected = true;
      setConnection("online", "Đã kết nối backend");
      await loadJobs();
      await loadTalentPool();
    } catch (error) {
      connected = false;
      setConnection("error", `Chưa kết nối · ${error.message}`);
    }
  }

  async function configureToken() {
    const value = window.prompt("Nhập HR_API_TOKEN cho phiên trình duyệt này. Token chỉ được giữ trong sessionStorage.", token());
    if (value === null) return;
    if (value.trim()) sessionStorage.setItem(TOKEN_KEY, value.trim());
    else sessionStorage.removeItem(TOKEN_KEY);
    setConnection("idle", "Đang kết nối lại…");
    await checkConnection();
  }

  function mapJob(item) {
    const weights = item.weights || {};
    return {
      id: item.id,
      title: item.title,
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
    const items = await api("/jobs");
    if (!Array.isArray(items)) throw new Error("Invalid jobs response");
    if (!items.length) {
      state.jobs = [emptyJob()]; state.currentJdId = "local-draft";
      state.sampleIds = []; state.poolIds = []; state.files = [];
      refreshViews();
      setConnection("online", "Đã kết nối · database chưa có JD");
      return;
    }
    const previousId = state.currentJdId;
    state.jobs = items.map(mapJob);
    state.currentJdId = state.jobs.some(item => item.id === previousId) ? previousId : state.jobs[0].id;
    const active = state.jobs.find(item => item.id === state.currentJdId);
    state.sampleIds = [...active.sampleIds];
    state.poolIds = [];
    state.weights = [...active.weights];
    state.files = [];
    save();
    syncJobFields();
    renderJdLibrary();
    updateSummary();
    await loadCandidates(state.currentJdId);
    await fetchCriteria(job());
    refreshViews();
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
      id: item.candidate_id, applicationId: item.application_id, resumeId: item.resume_id,
      name: item.candidate_name, email: item.candidate_email, status,
      score: raw == null ? null : Number(raw), baseScore: detail.fit_score ?? item.fit_score,
      history: { text: `Ứng tuyển ${item.job_title}`, type: "history" },
      gaps: (detail.gaps || []).join(" · ") || "Chưa có khoảng trống được ghi nhận.",
      criteria, skills: criteria.filter(c => c.category === "SKILL"), prod: [], soft: [],
      cv: cvHtml,
      detail, server: true,
    };
  }

  async function loadCandidates(jobId) {
    if (!connected || !isServerId(jobId)) return;
    const version = ++loadVersion;
    const items = await api(`/jobs/${jobId}/candidates`);
    await Promise.all(items.map(async item => {
      if (item.fit_score != null) item.detail = await api(`/applications/${item.application_id}/screening`);
    }));
    const mapped = items.map(mapCandidate);
    if (version !== loadVersion || state.currentJdId !== jobId) return;
    const serverIds = new Set(mapped.map(item => item.id));
    for (let index = candidates.length - 1; index >= 0; index -= 1) {
      if (candidates[index].server && !serverIds.has(candidates[index].id)) candidates.splice(index, 1);
    }
    for (const item of mapped) {
      const index = candidates.findIndex(candidate => candidate.id === item.id);
      if (index >= 0) candidates[index] = item;
      else candidates.push(item);
    }
    state.sampleIds = mapped.map(item => item.id);
    const active = state.jobs.find(item => item.id === jobId);
    if (active) active.sampleIds = [...state.sampleIds];
    const key = signature();
    state.records[key] = state.records[key] || {};
    for (const item of mapped) state.records[key][item.id] = {
      status: item.status,
      reviews: Object.fromEntries(item.criteria.filter(c => c.recruiter_review).map(c => [c.key, c.recruiter_review])),
    };
    await Promise.all(mapped.map(async item => {
      const questions = await api(`/applications/${item.applicationId}/interviews`);
      if (state.currentJdId === jobId && questions.length) applyInterviewRecords(item, questions);
    }));
    if (version !== loadVersion || state.currentJdId !== jobId) return;
    save();
    renderCandidates();
    renderCandidateHub();
    renderApproved();
    renderUploads();
    renderRecruitmentResults();
    updateSummary();
  }

  function jobPayload(title, team, body, status) {
    return {
      title,
      department: team || null,
      hiring_manager: null,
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
      const savedJob = await api(path, { method, body: JSON.stringify(jobPayload(title, team, body, status)) });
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
      navigate("workflow");
      localGoStep(1);
      renderJdLibrary();
      updateSummary();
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
      save();
      syncJobFields();
      renderJdLibrary();
      updateSummary();
      markSaved();
      toast(`Đã tạo JD “${mapped.title}” từ ${file.name}.`);
      await fetchCriteria(job());
      navigate("workflow"); localGoStep(1);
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
        await fetchCriteria(current);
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
      toast("Đã xác nhận tiêu chí JD trên backend.");
      localGoStep(2);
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
  }

  document.addEventListener("submit", event => {
    if (event.target.id === "jd-edit-form") {
      event.preventDefault(); event.stopImmediatePropagation();
      void operation("Đang lưu JD…", () => saveServerJob(event));
    }
    if (event.target.id === "drive-upload-form") {
      event.preventDefault(); event.stopImmediatePropagation();
      toast("Dùng PDF/DOCX từ máy để lưu vào Supabase.");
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
    const button = event.target.closest("button");
    if (!button) return;
    if (busy && !button.dataset.action?.startsWith("close-")) {
      event.preventDefault(); event.stopImmediatePropagation(); toast("Đang xử lý, vui lòng chờ."); return;
    }
    if (button.dataset.action === "confirm-jd") {
      event.preventDefault(); event.stopImmediatePropagation();
      void confirmCriteriaOnServer(); return;
    }
    if (button.dataset.setJdStatus && isServerId(button.dataset.jd)) {
      event.preventDefault(); event.stopImmediatePropagation();
      const status = { active: "OPEN", paused: "PAUSED", closed: "CLOSED" }[button.dataset.setJdStatus];
      void operation("Đang lưu trạng thái JD…", async () => {
        await api(`/jobs/${button.dataset.jd}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
        state.jobs.find(j => j.id === button.dataset.jd).status = button.dataset.setJdStatus;
        save(); renderJdLibrary(); updateSummary();
      });
    }
    if (button.dataset.action === "restore-samples") {
      event.preventDefault(); event.stopImmediatePropagation();
      if (!connected) { toast("Kết nối backend trước khi dùng CV mẫu."); return; }
      void fetch("/static/samples/local-demo-cv.pdf").then(async r => {
        if (!r.ok) throw new Error("Chưa có file CV mẫu.");
        receiveFiles([new File([await r.blob()], "local-demo-cv.pdf", {type:"application/pdf",lastModified:0})]);
      }).catch(fail);
    }
    if (button.dataset.deleteJd || button.dataset.removeCandidate) {
      event.preventDefault(); event.stopImmediatePropagation();
      toast("Hồ sơ đã lưu trên backend. Dùng trạng thái Đã đóng cho JD hoặc Loại cho ứng viên.");
    }
    if (button.dataset.removeFile !== undefined) {
      const entry = state.files[Number(button.dataset.removeFile)];
      if (entry) pendingFiles.delete(entry.key);
    }

  }, true);

  document.addEventListener("input", event => {
    const field = event.target.dataset.criteriaField;
    if (field && job()?.criteriaDraft) {
      job().criteriaDraft[field] = event.target.textContent.split(";").map(s => s.trim()).filter(Boolean);
      job().criteriaConfirmed = false;
    }
    if (["job-title", "job-body"].includes(event.target.id)) {
      job().criteriaConfirmed = false; job().criteriaDraft = null;
    }
  }, true);
  // The main application is a connected workflow; old prototype records must
  // never be shown as if they had been loaded from the database.
  candidates.splice(0); talentPool.splice(0);
  state.records = {}; state.interviewResults = {}; state.uploadRegistry = [];
  state.sampleIds = []; state.poolIds = []; state.files = [];
  state.jobs = [emptyJob()]; state.currentJdId = "local-draft";
  state.weights = [40,30,15,15]; state.step = 1; state.maxStep = 1;
  const style = document.createElement("style");
  style.textContent = ".backend-busy [data-step],.backend-busy [data-next],.backend-busy [data-action=confirm-jd]{opacity:.6;cursor:wait}.backend-busy input,.backend-busy textarea,.backend-busy [contenteditable=true]{pointer-events:none}";
  document.head.append(style);
  for (const selector of ["#drive-upload-form", "#drive-help", ".upload-divider"]) {
    const element = document.querySelector(selector); if (element) element.hidden = true;
  }
  const runButton = document.querySelector('[data-next="4"]');
  if (runButton) runButton.textContent = "Chạy sàng lọc và xem kết quả";
  const sampleButton = document.querySelector('[data-action="restore-samples"]');
  if (sampleButton) sampleButton.textContent = "Dùng CV mẫu để thử";
  const prototypeTag = document.querySelector("#page-workflow > .page-heading .tag");
  if (prototypeTag) prototypeTag.textContent = "Quy trình kết nối backend";
  refreshViews();
  installConnectionControl();
  void checkConnection();
})();
