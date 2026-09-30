(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const key = "recruit-studio-local-test";
  let state;
  try { state = JSON.parse(sessionStorage.getItem(key) || "{}"); } catch { state = {}; }
  let token = sessionStorage.getItem("recruit-studio-hr-token") || "";
  let ready = false;
  const show = (id, value) => $(id).textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  const save = () => { sessionStorage.setItem(key, JSON.stringify(state)); refresh(); };
  function refresh() {
    for (const id of ["process-jd", "upload", "upload-sample"]) $(id).disabled = !ready || !state.job;
    for (const id of ["process-cv", "download"]) $(id).disabled = !ready || !state.upload;
    $("match").disabled = !ready || !state.jdProcessed || !state.cvProcessed;
    for (const id of ["approve", "interview"]) $(id).disabled = !ready || !state.match;
    $("rag").disabled = !ready || !state.cvProcessed;
    $("verify").disabled = !ready || !state.upload;
    if (state.job) show("job-result", state.job);
    if (state.upload) show("cv-result", state.upload);
    if (state.match) show("match-result", state.match);
  }
  async function api(path, options = {}) {
    const headers = {Authorization: `Bearer ${token}`, ...options.headers};
    if (options.body && !(options.body instanceof FormData)) headers["Content-Type"] = "application/json";
    const response = await fetch(`/api/v1${path}`, {...options, headers});
    const payload = await response.json();
    if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail));
    return payload;
  }
  const post = (path, body = {}) => api(path, {method: "POST", body: JSON.stringify(body)});
  function action(id, fn) {
    $(id).addEventListener("click", async () => {
      const label = $(id).textContent;
      document.querySelectorAll("button").forEach(b => b.disabled = true);
      show("status", `Đang thực hiện: ${label}…`);
      try {
        await fn(); save();
        show("status", `Hoàn tất: ${label}`);
        $("log").textContent += `${new Date().toLocaleTimeString()} ✓ ${label}\n`;
      } catch (error) {
        show("status", `Lỗi: ${error.message}`);
        $("log").textContent += `✗ ${label}: ${error.message}\n`;
      } finally { document.querySelectorAll("button").forEach(b => b.disabled = false); refresh(); }
    });
  }
  async function connect() {
    const health = await fetch("/health").then(r => r.json());
    token = $("token").value.trim() || token;
    if (!token) throw new Error("Nhập HR_API_TOKEN trong mục cấu hình để kết nối.");
    sessionStorage.setItem("recruit-studio-hr-token", token);
    await api("/status"); ready = true;
    show("mode", health.ai_mode === "demo" ? "AI GIẢ LẬP · Không gọi model thật" : "AI LIVE · Có thể gọi dịch vụ model");
    show("status", "Đã kết nối backend và Neon"); refresh();
  }
  action("connect", connect);
  action("create", async () => {
    const job = await post("/jobs", {title: $("title").value, body: $("jd").value, status: "OPEN"});
    state = {job}; show("cv-result", "Chưa có CV."); show("match-result", "Chưa chạy matching."); $("questions").replaceChildren();
  });
  action("process-jd", async () => {
    const processed = await post(`/documents/jobs/${state.job.id}/jd/process`, {embed: true});
    const analysis = await post(`/jobs/${state.job.id}/analyze`);
    const criteria = await post(`/jobs/${state.job.id}/criteria`, {
      required_skills: analysis.required_skills || [],
      preferred_skills: analysis.preferred_skills || [],
      experience_requirements: analysis.experience_years ? [analysis.experience_years] : [],
      education_requirements: [],
    });
    state.jdProcessed = {processed, analysis, criteria}; state.match = null; show("job-result", state.jdProcessed);
  });
  async function upload(file) {
    if (!file) throw new Error("Chọn CV hoặc bấm Dùng CV mẫu.");
    const form = new FormData(); form.append("job_id", state.job.id);
    form.append("candidate_name", $("name").value); form.append("candidate_email", $("email").value); form.append("file", file);
    state.upload = await api("/resumes/upload", {method: "POST", body: form});
    state.cvProcessed = null; state.match = null;
  }
  action("upload", () => upload($("cv").files[0]));
  action("upload-sample", async () => {
    const response = await fetch("/static/samples/local-demo-cv.pdf");
    if (!response.ok) throw new Error("Không tìm thấy CV mẫu; chạy python -m scripts.create_local_demo_files");
    await upload(new File([await response.blob()], "local-demo-cv.pdf", {type: "application/pdf"}));
  });
  action("process-cv", async () => {
    state.cvProcessed = await post(`/documents/resumes/${state.upload.resume_id}/process`, {embed: true});
    state.match = null; show("cv-result", state.cvProcessed);
  });
  action("download", async () => {
    const response = await fetch(`/api/v1/resumes/stream/${encodeURIComponent(state.upload.drive_file_id)}`, {headers: {Authorization: `Bearer ${token}`}});
    if (!response.ok) throw new Error(`Không tải được file: HTTP ${response.status}`);
    const url = URL.createObjectURL(await response.blob()); const a = document.createElement("a");
    a.href = url; a.download = "stored-cv.pdf"; a.click(); setTimeout(() => URL.revokeObjectURL(url), 10000);
  });
  action("match", async () => {
    state.match = await api(`/applications/${state.upload.application_id}/screening`, {
      method: "POST", headers: {"Idempotency-Key": crypto.randomUUID()},
    });
  });
  action("approve", async () => {
    show("score-result", await post(`/applications/${state.upload.application_id}/decision`, {status: "SHORTLIST", reason: "Kiểm tra luồng local với hồ sơ hư cấu", reason_category: "OTHER"}));
  });
  async function questions() {
    const rows = await post(`/applications/${state.upload.application_id}/interviews/generate`);
    $("questions").replaceChildren();
    for (const q of rows) {
      const div = document.createElement("div"); div.className = "question";
      const p = document.createElement("p"); p.textContent = `Mức ${q.level}: ${q.question}`;
      const select = document.createElement("select"); select.setAttribute("aria-label", `Điểm mức ${q.level}`);
      for (let score = 1; score <= 5; score++) select.add(new Option(`${score}/5`, score));
      select.value = q.score || 4;
      const button = document.createElement("button"); button.textContent = `Lưu điểm mức ${q.level}`;
      button.addEventListener("click", async () => {
        button.disabled = true;
        try {
          await api(`/interviews/${q.id}/score`, {method: "PUT", body: JSON.stringify({score: Number(select.value), notes: "Local demo"})});
          show("score-result", await api(`/applications/${state.upload.application_id}/scorecard`));
          show("status", `Đã lưu điểm mức ${q.level} vào Neon`);
        } catch (error) { show("status", error.message); } finally { button.disabled = false; }
      });
      div.append(p, select, button); $("questions").append(div);
    }
  }
  action("interview", questions);
  action("rag", async () => { show("rag-result", await post("/documents/answer", {query: $("query").value, limit: 3})); });
  action("verify", async () => {
    const [candidates, screening, scorecard, analytics] = await Promise.all([
      api(`/jobs/${state.job.id}/candidates`), api(`/applications/${state.upload.application_id}/screening`),
      api(`/applications/${state.upload.application_id}/scorecard`), api(`/analytics/campaign/${state.job.id}`),
    ]);
    show("verify-result", {candidates, screening, scorecard, analytics});
  });
  connect().catch(error => { show("status", error.message); refresh(); });
})();
