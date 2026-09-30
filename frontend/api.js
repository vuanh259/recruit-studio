(() => {
  "use strict";

  const API_ROOT = "/api/v1";
  const TOKEN_KEY = "recruit-studio-hr-token";
  const statusMap = { OPEN: "active", DRAFT: "paused", PAUSED: "paused", CLOSED: "closed" };
  const decisionMap = { pending: "PENDING", approved: "SHORTLIST", rejected: "REJECT" };
  let connected = false;
  let syncing = false;
  let weightTimer = null;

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
      if (!token()) {
        connected = false;
        setConnection("idle", `Backend ${health.status === "ok" ? "sẵn sàng" : "không rõ"} · cần HR token`);
        return;
      }
      await api("/status");
      connected = true;
      setConnection("online", "Đã kết nối backend");
      await loadJobs();
    } catch (error) {
      connected = false;
      setConnection("error", `Demo offline · ${error.message}`);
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
    };
  }

  async function loadJobs() {
    const items = await api("/jobs");
    if (!Array.isArray(items)) throw new Error("Invalid jobs response");
    if (!items.length) {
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
  }

  function mapCandidate(item) {
    const detail = item.detail || {};
    const criteria = detail.criteria || [];
    const status = ["SHORTLIST", "HIRED"].includes(item.recruiter_status) ? "approved"
      : ["REJECT", "WITHDRAWN"].includes(item.recruiter_status) ? "rejected" : "pending";
    const raw = detail.adjusted_score ?? item.adjusted_score ?? item.fit_score;
    return {
      id: item.candidate_id, applicationId: item.application_id, resumeId: item.resume_id,
      name: item.candidate_name, email: item.candidate_email, status,
      score: raw == null ? null : Number(raw), baseScore: detail.fit_score ?? item.fit_score,
      history: { text: `?ng tuy?n ${item.job_title}`, type: "history" },
      gaps: (detail.gaps || []).join(" ? ") || "Ch?a c? kho?ng tr?ng ???c ghi nh?n.",
      criteria, skills: criteria.filter(c => c.category === "SKILL"), prod: [], soft: [],
      cv: escapeHtml(detail.cv_text || "Ch?a x? l? CV. H?y ch?y x? l? v? s?ng l?c.").replace(/\n/g, "<br>"),
      detail, server: true,
    };
  }

  async function loadCandidates(jobId) {
    if (!connected || !isServerId(jobId)) return;
    const items = await api(`/jobs/${jobId}/candidates`);
    await Promise.all(items.map(async item => {
      if (item.fit_score != null) item.detail = await api(`/applications/${item.application_id}/screening`);
    }));
    const mapped = items.map(mapCandidate);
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
      if (questions.length) applyInterviewRecords(item, questions);
    }));
    save();
    renderCandidates();
    renderCandidateHub();
    renderApproved();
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
    if (!connected) return;
    event.preventDefault();
    event.stopImmediatePropagation();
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
      renderJdLibrary();
      updateSummary();
      toast(`Đã lưu JD “${title}” vào backend.`);
    } catch (error) {
      setSystemState("error", "Lưu backend thất bại");
      $("jd-edit-error").textContent = error.message;
    }
  }

  async function uploadFiles(fileList) {
    if (!connected || !isServerId(state.currentJdId)) return false;
    const supported = [...fileList].filter(file => /\.(pdf|docx)$/i.test(file.name));
    if (!supported.length) {
      toast("Backend chỉ nhận CV PDF hoặc DOCX.");
      return true;
    }
    for (const file of supported) {
      const defaultName = file.name.replace(/\.[^.]+$/, "").replace(/[-_]+/g, " ");
      const form = new FormData();
      form.append("candidate_name", "");
      form.append("candidate_email", "");
      form.append("job_id", state.currentJdId);
      form.append("file", file);
      try {
        markBusy(`Đang tải ${file.name}…`);
        const uploaded = await api("/resumes/upload", { method: "POST", body: form });
        try {
          await api(`/resumes/${uploaded.resume_id}/process`, { method: "POST" });
          await api(`/applications/${uploaded.application_id}/screening`, {
            method: "POST",
            headers: { "Idempotency-Key": crypto.randomUUID() },
          });
        } catch (processingError) {
          toast(`Đã upload ${file.name}; xử lý AI cần kiểm tra: ${processingError.message}`);
        }
      } catch (error) {
        setSystemState("error", "Upload thất bại");
        toast(`${file.name}: ${error.message}`);
      }
    }
    await loadCandidates(state.currentJdId);
    markSaved();
    return true;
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
    } catch (error) {
      setSystemState("error", "Upload JD thất bại");
      toast(`${file.name}: ${error.message}`);
    }
  }

  async function confirmCriteriaOnServer() {
    if (!connected || !isServerId(state.currentJdId)) return;
    try {
      markBusy("Đang xác nhận tiêu chí…");
      const current = job();
      await api(`/jobs/${current.id}`, { method: "PUT", body: JSON.stringify(jobPayload(current.title, current.team, current.body, current.status)) });
      const analysis = await api(`/jobs/${state.currentJdId}/analyze`, { method: "POST" });
      await api(`/jobs/${state.currentJdId}/criteria`, {
        method: "POST",
        body: JSON.stringify({
          required_skills: analysis.required_skills || [],
          preferred_skills: analysis.preferred_skills || [],
          experience_requirements: analysis.experience_years ? [analysis.experience_years] : [],
          education_requirements: [],
        }),
      });
      markSaved();
      toast("Đã xác nhận tiêu chí JD trên backend.");
    } catch (error) {
      setSystemState("error", "Xác nhận backend thất bại");
      toast(error.message);
    }
  }

  async function syncWeights() {
    if (!connected || syncing || !isServerId(state.currentJdId)) return;
    syncing = true;
    try {
      await api(`/jobs/${state.currentJdId}/weights`, {
        method: "PUT",
        body: JSON.stringify({
          required_skills: state.weights[0] / 100,
          relevant_experience: state.weights[1] / 100,
          education: state.weights[2] / 100,
          preferred_projects: state.weights[3] / 100,
        }),
      });
    } catch (error) {
      setSystemState("error", "Chưa đồng bộ trọng số");
    } finally {
      syncing = false;
    }
  }

  document.addEventListener("submit", event => {
    if (event.target.id === "jd-edit-form") void saveServerJob(event);
  }, true);

  document.addEventListener("change", event => {
    if (event.target.id === "jd-file-input" && connected) {
      event.stopImmediatePropagation();
      const file = event.target.files[0];
      event.target.value = "";
      void uploadJd(file);
      return;
    }
    if (event.target.id === "file-input" && connected && isServerId(state.currentJdId)) {
      event.stopImmediatePropagation();
      const files = [...event.target.files];
      event.target.value = "";
      void uploadFiles(files);
      return;
    }
    if (/^weight-[0-3]$/.test(event.target.id)) {
      clearTimeout(weightTimer);
      weightTimer = setTimeout(syncWeights, 350);
    }
  }, true);

  document.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button || !connected) return;
    if (button.dataset.action === "confirm-jd") {
      event.preventDefault(); event.stopImmediatePropagation();
      void confirmCriteriaOnServer(); return;
    }
    if (button.dataset.viewJd && isServerId(button.dataset.viewJd)) {
      setTimeout(() => void loadCandidates(button.dataset.viewJd), 0);
    }
    if (button.dataset.setJdStatus && isServerId(button.dataset.jd)) {
      const status = { active: "OPEN", paused: "PAUSED", closed: "CLOSED" }[button.dataset.setJdStatus];
      void api(`/jobs/${button.dataset.jd}/status`, { method: "PATCH", body: JSON.stringify({ status }) })
        .catch(error => toast(`Chưa cập nhật được trạng thái JD: ${error.message}`));
    }

  }, true);

  const walkthrough = document.createElement("a");
  walkthrough.href = "/static/local-test.html";
  walkthrough.textContent = "Test lu?ng ??y ?? (AI gi? l?p)";
  walkthrough.style.cssText = "position:fixed;bottom:62px;right:18px;z-index:249;background:var(--surface);padding:10px;border:1px solid var(--line);border-radius:8px";
  document.body.append(walkthrough);
  installConnectionControl();
  void checkConnection();
})();
