"""Opt-in, sequential HTTP upload-to-screening evaluation; never adjusts gold from outputs."""
from __future__ import annotations

import argparse
import csv
import getpass
import ipaddress
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

from benchmark.api_evaluation import (
    REFERENCE,
    ROOT,
    Case,
    Reference,
    digest,
    draft_reference,
    grade,
    latency_statistics,
    review_markdown,
    summary,
)
from benchmark.prepare_cv_files import docx_bytes

CRITERIA_FIELDS = ("required_skills", "preferred_skills", "experience_requirements", "education_requirements",
                   "certification_requirements", "language_requirements", "seniority_level", "behavioral_requirements", "structured_jd")
CSV_FIELDS = ("case_id", "expected", "actual", "pass", "elapsed_seconds", "error", "reviewer",
              "score", "failures", "completed", "full_case_elapsed_seconds", "jd_setup_seconds")
SAFE_ERROR_FIELDS = frozenset((*CRITERIA_FIELDS, "body", "query", "path", "job_id", "name", "normalized_name",
    "minimum_years", "proficiency", "alternatives", "hard_required", "evidence", "text", "locator", "section",
    "minimum_years_total", "minimum_years_relevant", "relevant_roles", "relevant_domains", "required",
    "minimum_level", "fields_of_study", "key", "label", "expectation", "anchors", "schema_version"))
SAFE_ERROR_TYPES = frozenset(("missing", "string_type", "list_type", "dict_type", "model_type", "literal_error",
    "value_error", "extra_forbidden", "too_long", "too_short", "string_too_long", "string_too_short",
    "int_parsing", "float_parsing", "bool_parsing", "uuid_parsing", "json_invalid", "model_attributes_type"))
SAFE_ERROR_REASONS = frozenset(("Criteria must be nonempty and at most 500 characters",
    "At least one confirmed criterion is required", "A seniority level is required for behavioral criteria",
    "At least one skill, experience, education, certification, or language criterion is required for scoring"))


def safe_http_error(response: httpx.Response) -> dict:
    """Keep bounded validation locations/types, never input, arbitrary messages, tokens or traces."""
    if len(response.content) > 65536:
        return {"category": "response_body_omitted"}
    try:
        body = response.json()
    except ValueError:
        return {"category": "non_json_error"}
    detail = body.get("detail") if isinstance(body, dict) else None
    if not isinstance(detail, list):
        category = "security_rejection" if detail == "INJECTION: JD/criteria rejected by security guard" else "server_detail_omitted"
        return {"category": category}
    errors = []
    for item in detail[:20]:
        if not isinstance(item, dict):
            continue
        location = item.get("loc", [])
        location = location[:12] if isinstance(location, (list, tuple)) else []
        fields = [part if (type(part) is int and 0 <= part <= 10000) or (isinstance(part, str) and part in SAFE_ERROR_FIELDS)
                  else "<field>" for part in location]
        kind = item.get("type")
        error = {"location": fields, "type": kind if isinstance(kind, str) and kind in SAFE_ERROR_TYPES else "validation_error"}
        message = item.get("msg")
        if isinstance(message, str) and message.removeprefix("Value error, ") in SAFE_ERROR_REASONS:
            error["reason"] = message.removeprefix("Value error, ")
        errors.append(error)
    return {"category": "request_validation", "errors": errors}


def write_json(path: Path, value: dict) -> None:
    """Write generated evidence, not application configuration or credentials."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def prepare() -> None:
    """Create new draft inputs once; never overwrite approved answers or prior files."""
    review = REFERENCE.with_name("API_SMOKE10_REVIEW.md")
    if REFERENCE.exists() or review.exists():
        raise ValueError("Reference/review already exists; review the existing files, do not regenerate")
    reference = draft_reference()
    write_json(REFERENCE, reference.model_dump())
    review.write_text(review_markdown(reference), encoding="utf-8")
    print(f"Draft: {REFERENCE.relative_to(ROOT)}; review: {review.relative_to(ROOT)}")


def local_base_url(value: str) -> str:
    """Restrict this write-capable evaluation to local HTTP APIs and reject credentials/redirects."""
    parsed = urlsplit(value)
    host = parsed.hostname or ""
    loopback = host == "localhost"
    try:
        loopback = loopback or ipaddress.ip_address(host).is_loopback
    except ValueError:
        pass
    if not loopback or parsed.scheme not in {"http", "https"} or parsed.username or parsed.password:
        raise ValueError("Only local API URLs without embedded credentials are accepted")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise ValueError("Use the server origin, e.g. http://127.0.0.1:8000, not an API path")
    return value.rstrip("/")


class Api:
    """Small no-redirect client recording timings and allowlisted validation diagnostics."""

    def __init__(self, base_url: str, timeout: float) -> None:
        """Use real HTTP and the application's normal security and AI budgets."""
        self.client = httpx.Client(base_url=local_base_url(base_url), timeout=timeout, follow_redirects=False)
        self.stages: list[dict] = []
        self.stage = "not_started"

    def call(self, stage: str, request: dict) -> dict:
        """Record failure latency too; never expose provider/server error bodies or secrets."""
        self.stage = stage
        started, status, diagnostic = time.perf_counter(), None, None
        try:
            response = self.client.request(**request)
            status = response.status_code
            if status not in {200, 201, 204}:
                diagnostic = safe_http_error(response)
                raise RuntimeError(f"HTTP_{status}")
            result = response.json() if status != 204 else {}
            if not isinstance(result, dict):
                raise ValueError("Unexpected API response type")
            return result
        finally:
            entry = {"stage": stage, "seconds": round(time.perf_counter() - started, 4), "status": status}
            if diagnostic is not None:
                entry["error_detail"] = diagnostic
            self.stages.append(entry)


def credentials(api: Api, email: str | None) -> bool:
    """Read a token from the process or prompt for a password; never put secrets in CLI arguments."""
    token = os.environ.get("EVAL_API_TOKEN", "").strip()
    owned = not token
    if not token:
        if not email:
            raise ValueError("Provide --email for interactive login or EVAL_API_TOKEN in this terminal")
        password = getpass.getpass("Evaluation account password (not saved): ")
        result = api.call("login", {"method": "POST", "url": "/api/v1/auth/login",
                                    "json": {"email": email, "password": password}})
        token = result["token"]
    api.client.headers["Authorization"] = f"Bearer {token}"
    account = api.call("verify_account", {"method": "GET", "url": "/api/v1/auth/me"})
    if account.get("role") not in {"RECRUITER", "ADMIN"}:
        if owned:
            api.call("logout", {"method": "POST", "url": "/api/v1/auth/logout"})
        raise ValueError("Use a dedicated RECRUITER/ADMIN evaluation account, not Hiring Manager")
    return owned


def prepare_job(api: Api, case: Case, run: str) -> str:
    """Create a new campaign and confirm the live JD analysis without feeding gold to AI."""
    job = api.call("create_jd", {"method": "POST", "url": "/api/v1/jobs", "json": {
        "title": f"[EVAL {run}] {case.id}"[:255], "body": case.jd_text, "status": "OPEN"}})
    job_id = str(job["id"])
    analysis = api.call("analyze_jd", {"method": "POST", "url": f"/api/v1/jobs/{job_id}/analyze"})
    api.call("set_weights", {"method": "PUT", "url": f"/api/v1/jobs/{job_id}/weights", "json": case.weights})
    criteria = {key: analysis[key] for key in CRITERIA_FIELDS if key in analysis}
    api.call("confirm_criteria", {"method": "POST", "url": f"/api/v1/jobs/{job_id}/criteria", "json": criteria})
    return job_id


def prepare_file(case: Case, directory: Path) -> bytes:
    """Materialize a DOCX outside timed HTTP operations; no facts are added to source CVs."""
    content = docx_bytes(case.cv_text)
    path = directory / f"{case.id}.docx"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return content


def process_cv(api: Api, case: Case, context: dict) -> tuple[dict, dict]:
    """Time preflight/upload/new live pipeline and the final persisted screening response."""
    file = ("cv.docx", context["content"], "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    api.call("cv_preflight", {"method": "POST", "url": "/api/v1/resumes/preflight", "files": {"file": file}})
    upload = api.call("cv_upload", {"method": "POST", "url": "/api/v1/resumes/upload", "files": {"file": file},
        "data": {"job_id": context["job_id"], "candidate_email": f"{uuid4().hex}@eval.example.test"}})
    app_id = str(upload["application_id"])
    pipeline = api.call("pipeline", {"method": "POST", "url": f"/api/v1/applications/{app_id}/pipeline",
        "headers": {"Idempotency-Key": str(uuid4())},
        "json": {"embed": True, "use_embeddings": True, "enhance_with_llm": True, "force": True}})
    if pipeline.get("status") != "COMPLETED" or pipeline.get("ai_mode") != "live" or pipeline.get("reused"):
        raise ValueError("Pipeline did not produce a new completed live result")
    detail = api.call("read_saved_result", {"method": "GET", "url": f"/api/v1/applications/{app_id}/screening"})
    context.update(application_id=app_id, model=pipeline.get("model"), embedding_model=pipeline.get("embedding_model"))
    return detail, pipeline


def safe_detail(detail: dict) -> dict:
    """Retain measured fields only, not contacts, full CV/JD text or unrestricted error messages."""
    fields = ("fit_score", "score_maximum", "score_status", "security_status", "screening_stale",
              "scoring_version", "narrative_status", "match_tier")
    result = {key: detail.get(key) for key in fields}
    result["criteria"] = [{key: item.get(key) for key in ("key", "label", "category", "state", "score", "weight")}
                          for item in detail.get("criteria", [])]
    result["skill_assessments"] = [{key: item.get(key) for key in ("requirement", "candidate_skill", "matched")}
                                   for item in detail.get("skill_assessments", [])]
    return result


def evaluate_one(api: Api, case: Case, context: dict) -> dict:
    """Persist one attempted case, including setup failure and elapsed time up to a failure."""
    row = {"case_id": case.id, "expected": case.expected.conclusion, "reviewer": context["reviewer"],
           "actual": "error", "pass": False, "completed": False, "error": "", "failures": [], "elapsed_seconds": None}
    api.stages = []
    started, cv_started = time.perf_counter(), None
    try:
        context["job_id"] = prepare_job(api, case, context["run"])
        row["jd_setup_seconds"] = round(time.perf_counter() - started, 4)
        cv_started = time.perf_counter()
        detail, pipeline = process_cv(api, case, context)
        row["elapsed_seconds"] = round(time.perf_counter() - cv_started, 4)
        row.update(grade(case, detail, context["threshold"]), completed=True, detail=safe_detail(detail))
        if detail.get("narrative_status") != "complete":
            row["pass"] = False
            row["failures"].append("llm_narrative_incomplete")
        row["runtime"] = {key: context.get(key) for key in ("job_id", "application_id", "model", "embedding_model")}
        row["backend_timings"] = pipeline.get("timings_seconds")
    except Exception as exc:
        code = str(exc) if isinstance(exc, RuntimeError) and str(exc).startswith("HTTP_") and str(exc)[5:].isdigit() else type(exc).__name__
        row["error"] = f"{api.stage}:{code}"
        if cv_started is not None:
            row["elapsed_seconds"] = round(time.perf_counter() - cv_started, 4)
        row["runtime"] = {key: context.get(key) for key in ("job_id", "application_id")}
    row.update(full_case_elapsed_seconds=round(time.perf_counter() - started, 4), stages=api.stages,
               recorded_at=datetime.now(UTC).isoformat())
    return row


def case_table(rows: list[dict]) -> str:
    """Append real per-case outcomes to the short report without synthesizing missing rows."""
    lines = ["", "## Kết quả từng ca", "", "| Ca | Kỳ vọng | Thực tế | Pass | Điểm | CV (s) | Lỗi / điều kiện sai |",
             "|---|---|---|---|---|---|---|"]
    for row in rows:
        reason = row.get("error") or "; ".join(row.get("failures", []))
        values = [row["case_id"], row.get("expected"), row.get("actual"), row["pass"], row.get("score"),
                  row.get("elapsed_seconds"), reason]
        lines.append("| " + " | ".join(str(value if value is not None else "—").replace("|", "\\|").replace("\n", " ")
                                       for value in values) + " |")
    return "\n".join(lines) + "\n"


def export_report(reference: Reference, rows: list[dict], directory: Path) -> None:
    """Export all planned identities; do not drop failures or overwrite the main evaluation report."""
    write_json(directory / "summary.json", summary(reference, rows))
    with (directory / "results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows({**row, "failures": ";".join(row["failures"])} for row in rows)
    stats = summary(reference, rows)
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    report = report_markdown(reference, stats, metadata) + case_table(rows) + cv_timing_table(rows)
    (directory / "summary.md").write_text(report, encoding="utf-8")
    report_path = ROOT / "benchmark" / f"BAO_CAO_API_{directory.name}.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")


def cv_timing_table(rows: list[dict]) -> str:
    """Display disjoint CV substages only when the backend actually returned measurements."""
    stages = ("db_begin", "extraction_and_local_guard", "classification", "llm_parse_and_validation",
              "post_parse_security", "chunking", "embedding", "db_persistence", "other_seconds",
              "document_total", "readiness_storage_and_overhead", "total")
    lines = ["", "## Chi tiết xử lý CV (giây)", "", "| Bước | N đo được | Trung bình | Median | P95 |",
             "|---|---:|---:|---:|---:|"]
    for stage in stages:
        samples = [(row.get("backend_timings") or {}).get("cv_processing_breakdown", {}).get(stage) for row in rows]
        stats = latency_statistics([value for value in samples if value is not None])
        values = [f"{stats[key]:.4f}" if stats[key] is not None else "—" for key in ("mean", "median", "p95")]
        lines.append(f"| {stage} | {stats['count']} | " + " | ".join(values) + " |")
    lines += ["", "`llm_parse_and_validation` gồm parser/repair/grounding, không chỉ HTTP provider;",
              "`extraction_and_local_guard` có thể dùng cache trích xuất trong process. `other_seconds` gồm lock/kết nối và overhead.",
              "`document_total` là subtotal; `total` gồm cả readiness/storage/overhead ngoài hàm process. Không cộng subtotal hai lần.",
              "Các bước con thuộc thời gian xử lý CV; không cộng P95 của chúng. Thiếu đo là —, không phải 0."]
    return "\n".join(lines) + "\n"


def report_markdown(reference: Reference, stats: dict, metadata: dict) -> str:
    """Show both unchanged submission targets and the predeclared secondary MVP profile."""
    return f"""# HTTP smoke — Accuracy và latency

- Chấm: 10 cặp JD/CV (DOCX tái dựng), từ API tạo JD đến đọc screening đã lưu; không phải UI E2E.
- Cách: LLM/embedding thật của backend; backend chấm quy tắc; đáp án khóa trước chạy.
- Người chốt: {reference.reviewer}; ngày duyệt: {reference.reviewed_on}; phạm vi phiên: {metadata.get('case_limit', 10)}/10 ca (chưa đủ 10 chỉ là chẩn đoán).
- Bắt đầu (UTC): {metadata['started_at']}; API: {metadata['base_url']}; reference SHA-256: `{metadata['reference_sha256']}`.
- Kết luận/điểm/kỹ năng/tiêu chí phải đồng thời đúng; lỗi không loại khỏi mẫu số 10.

| Chỉ số | Kết quả |
|---|---:|
| Đã ghi nhận / kế hoạch | {stats['recorded']}/{stats['planned']} |
| Hoàn tất luồng | {stats['completed']}/{stats['planned']} |
| Ca đạt toàn bộ điều kiện | {stats['passed']}/{stats['planned']} ({stats['accuracy']:.1%}) |
| Median xử lý CV (giây) | {stats['median_seconds']} |
| P95 xử lý CV (giây) | {stats['p95_seconds']} |
| P95 toàn ca, gồm chuẩn bị JD (giây) | {stats['full_case_p95_seconds']} |
| Số ca hoàn tất dùng đo latency | {stats['latency_sample']} |
| Target gốc accuracy >80% | {stats['original_accuracy_met']} |
| Target gốc P95 <3s, đủ 10 ca hoàn tất | {stats['original_latency_met']} |
| Mức khá MVP: accuracy ≥{reference.fair_accuracy:.0%}, hoàn tất ≥{reference.fair_completion:.0%}, P95 ≤{reference.fair_p95_seconds:g}s | {stats['fair_mvp_met']} |

Latency CV gồm preflight → upload → pipeline → GET kết quả cuối; chuẩn bị JD được đo riêng.
`full_case_elapsed_seconds` gồm cả tạo/phân tích/xác nhận JD. Lỗi giữ thời gian tới lỗi trong CSV;
median/P95 chỉ tính ca hoàn tất, không dùng thời gian báo lỗi nhanh để làm đẹp latency.
P95 dùng nearest-rank; với 10 ca là ca chậm nhất. Không lấy latency nhận ACK hay cộng P95 từng bước.
Đây là bộ nhỏ phát triển từ các smoke đã dùng, không độc lập; không đại diện toàn thị trường.
Nhãn fit/not_fit/insufficient_evidence là mức bằng chứng theo tiêu chí, không phải quyết định tuyển dụng.
"""


def execute(reference: Reference, args: argparse.Namespace) -> None:
    """Run once sequentially; keep a frozen reference and every attempt without automatic retry."""
    if reference.status != "approved":
        raise ValueError("Review all ten cases and approve the JSON before --live")
    directory = args.session_dir or ROOT / "benchmark/runs" / f"api_smoke10_{datetime.now(UTC):%Y%m%dT%H%M%SZ}"
    if directory.exists():
        raise ValueError("Session already exists; use a new directory, never mix or retry into old results")
    api = Api(args.base_url, args.timeout)
    owned = False
    try:
        owned = credentials(api, args.email)
        directory.mkdir(parents=True)
        write_json(directory / "reference.json", reference.model_dump())
        write_json(directory / "metadata.json", {"started_at": datetime.now(UTC).isoformat(), "base_url": args.base_url,
            "reference_sha256": digest(REFERENCE.read_bytes()), "force_reparse": True, "repetitions": 1,
            "request_timeout_seconds": args.timeout, "inter_case_pause_seconds": args.pause_seconds,
            "runner_sha256": digest(Path(__file__).read_bytes()), "case_limit": getattr(args, "limit", 10)})
        run_cases(api, reference, {"directory": directory, "pause": args.pause_seconds, "limit": getattr(args, "limit", 10)})
    finally:
        if owned:
            try:
                api.call("logout", {"method": "POST", "url": "/api/v1/auth/logout"})
            except Exception:
                print("Could not revoke evaluation login; no token was saved in evidence")
        api.client.close()


def run_cases(api: Api, reference: Reference, options: dict) -> None:
    """Write evidence after every case so an interruption cannot erase completed output."""
    rows, directory = [], options["directory"]
    cases = reference.cases[:options.get("limit", 10)]
    for index, case in enumerate(cases, 1):
        context = {"run": directory.name[-20:], "reviewer": reference.reviewer, "threshold": reference.threshold}
        context["content"] = prepare_file(case, ROOT / "data/benchmark-api-smoke10" / directory.name)
        row = evaluate_one(api, case, context)
        row["input_sha256"] = digest(context["content"])
        rows.append(row)
        with (directory / "raw_outputs.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        export_report(reference, rows, directory)
        print(f"{index}/{len(cases)} {case.id}: pass={row['pass']} seconds={row['elapsed_seconds']} error={row['error']}")
        for stage in row["stages"]:
            if "error_detail" in stage:
                print(f"Safe diagnostic: {json.dumps(stage['error_detail'], ensure_ascii=True)}")
        if index < len(cases):
            time.sleep(options["pause"])
    print(f"Results: {directory}; report: benchmark/BAO_CAO_API_{directory.name}.md")


def main() -> None:
    """Default to a read-only plan; live requests need explicit approval and --live."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--email")
    parser.add_argument("--session-dir", type=Path)
    parser.add_argument("--limit", type=int, choices=range(1, 11), default=10)
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--pause-seconds", type=float, default=5)
    args = parser.parse_args()
    if args.prepare:
        prepare()
        return
    reference = Reference.model_validate_json(REFERENCE.read_text(encoding="utf-8"))
    print(f"Plan: {args.limit}/10 cases, LLM + embedding real, sequential; reference={reference.status}")
    print(f"Creates up to {args.limit} campaigns/uploads; no auto-cleanup, no safety/quota overrides")
    print("Use a test backend/DB/storage: normal upload deduplication can update an existing library CV")
    print(f"Original >80%/<3s remain; secondary fair MVP: >={reference.fair_accuracy:.0%} cases, "
          f">={reference.fair_completion:.0%} completed, P95 <={reference.fair_p95_seconds:g}s")
    if args.live:
        if not 1 <= args.timeout <= 600 or not 0 <= args.pause_seconds <= 120:
            raise ValueError("timeout must be 1..600s and pause 0..120s")
        execute(reference, args)


if __name__ == "__main__":
    main()
