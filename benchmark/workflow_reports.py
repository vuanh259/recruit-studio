"""Independent human review exports and concise part 5/6 reports, without AI judges."""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from benchmark.module_reports import csv_cell, read_review
from benchmark.quality import classification
from benchmark.run_jd_parsing import VIETNAM_TIME, percent, write_json
from benchmark.session import read_records, record_key
from benchmark.workflow_dataset import digest
from benchmark.workflow_evidence_metrics import confirmed_profile_lines, evidence_report_lines, evidence_warning_metrics

REVIEW_FIELDS = {5: ("score_supported", "evidence_complete", "comment_useful"),
                 6: ("decision_supported", "reason_grounded", "followup_clear")}


def review_entries(rows: list[dict], part: int) -> list[dict]:
    """Keep hypothetical content separate from CV facts and technical pass/fail controls."""
    entries = []
    for row in rows:
        result = row.get("result") or {}
        if result.get("actual_status") != 200 or (part == 5 and not result.get("evidence")):
            continue
        content = {key: result[key] for key in ("evidence", "recruiter_evidence", "profile", "scorecard", "after") if key in result}
        content["actors"] = row.get("actors", {})
        entries.append({"case_id": row["case_id"], "source_case_id": row.get("source_case_id", row["case_id"].split("::", 1)[0]),
                        "profile": row["profile"], "repetition": row["repetition"],
                        "content_sha256": digest(content), "synthetic": True,
                        "content": json.dumps(content, ensure_ascii=False), **{field: "" for field in REVIEW_FIELDS[part]},
                        "reviewer": "", "notes": ""})
    return entries


def human_key(row: dict) -> tuple:
    """Changed content never inherits a prior human approval."""
    return tuple(str(row[key]) for key in ("case_id", "profile", "repetition", "content_sha256"))


def human_summary(directory: Path, rows: list[dict], part: int) -> dict:
    """Append only blank new rows; preserve all prior manual reviews verbatim."""
    path = directory / "human_review.csv"
    old, current = read_review(path), review_entries(rows, part)
    known = {human_key(row) for row in old}
    new = [row for row in current if human_key(row) not in known]
    if new:
        with path.open("a", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(old[0]) if old else list(current[0]), extrasaction="ignore")
            if not old:
                writer.writeheader()
            writer.writerows({key: csv_cell(value) for key, value in row.items()} for row in new)
    active = {human_key(row) for row in current}
    reviewed = [row for row in old if human_key(row) in active and row.get("reviewer", "").strip()
                and all(row.get(key) in {"pass", "fail"} for key in REVIEW_FIELDS[part])]
    return workflow_review_summary(reviewed, len(current), part)


def review_phase(row: dict) -> str:
    """Explicit acceptance confirms existing judgments, never changes failed criteria to pass."""
    status = row.get("review_status", "").strip().casefold()
    if status in {"accept", "accepted"}:
        return "accept"
    if status == "draft" or row.get("notes", "").startswith("[draft; AI-assisted"):
        return "draft"
    return "accept" if "review_status" not in row else "unconfirmed"


def verdict_counts(rows: list[dict], part: int) -> dict:
    """Coverage and full-rubric pass rate are separate from workflow technical success."""
    return {"count": len(rows), "pass_rate": sum(all(row[field] == "pass" for field in REVIEW_FIELDS[part])
            for row in rows) / len(rows) if rows else None,
            "criteria": {key: {"pass": sum(row[key] == "pass" for row in rows),
                               "fail": sum(row[key] == "fail" for row in rows)} for key in REVIEW_FIELDS[part]}}


def workflow_review_summary(rows: list[dict], total: int, part: int) -> dict:
    """A coordinator's name on draft AI annotations is not a completed human review."""
    confirmed = [row for row in rows if review_phase(row) == "accept"]
    drafts = [row for row in rows if review_phase(row) == "draft"]
    human, assisted = verdict_counts(confirmed, part), verdict_counts(drafts, part)
    return {"eligible": total, "reviewed": human["count"], "pass_rate": human["pass_rate"],
            "reviewers": sorted({row["reviewer"] for row in confirmed}),
            "confirmed_per_criterion": human["criteria"], "draft_reviewed": assisted["count"],
            "confirmed_by_profile": {profile: verdict_counts([row for row in confirmed if row.get('profile', 'unspecified') == profile], part)
                                     for profile in sorted({row.get('profile', 'unspecified') for row in confirmed})},
            "draft_pass_rate": assisted["pass_rate"], "draft_per_criterion": assisted["criteria"],
            "draft_owners": sorted({row["reviewer"] for row in drafts}),
            "draft_by_profile": {profile: verdict_counts([row for row in drafts if row.get("profile", "unspecified") == profile], part)
                                 for profile in sorted({row.get("profile", "unspecified") for row in drafts})}}


def workflow_quality_rows(human: dict) -> list[str]:
    """Display draft judgments as proposals, not as human-validated hiring quality."""
    return [f"| Đã duyệt chất lượng / cần duyệt | {human['reviewed']}/{human['eligible']} |",
        f"| Chất lượng căn cứ giả lập đã xác nhận — không phải accuracy app | {percent(human['pass_rate'])} |",
        f"| AI hỗ trợ đánh giá — draft | {human.get('draft_reviewed', 0)}/{human['eligible']} |",
        f"| Đạt cả 3 tiêu chí theo draft | {percent(human.get('draft_pass_rate'))} |"]


def workflow_quality_table(human: dict) -> list[str]:
    """Give criterion-level results alongside the scope and explicit acceptance instructions."""
    lines = []
    for key, label in (("draft_per_criterion", "Draft — chờ người xác nhận"),
                       ("confirmed_per_criterion", "Đã xác nhận")):
        counts = human.get(key, {})
        if not any(sum(value.values()) for value in counts.values()):
            continue
        lines += ["", f"| Chất lượng: {label} | Pass | Fail |", "|---|---:|---:|"]
        lines += [f"| {field} | {value['pass']} | {value['fail']} |" for field, value in counts.items()]
    if human.get("draft_reviewed"):
        lines += ["", "Draft do Codex hỗ trợ; người phụ trách: " + ", ".join(human["draft_owners"]) + ". "
            "Đọc nhận định trong human_review.csv, sửa nếu cần, rồi đổi review_status từ draft thành accept. "
            "Accept là xác nhận nhãn hiện tại, kể cả fail; không phải biến mọi tiêu chí thành pass."]
        lines += ["", "| Nhóm tình huống — draft | Số dòng | Đạt cả 3 tiêu chí |", "|---|---:|---:|"]
        lines += [f"| {profile} | {value['count']} | {percent(value['pass_rate'])} |"
                  for profile, value in human.get("draft_by_profile", {}).items()]
        lines += ["", "Bộ tình huống chứa cả ca cố ý thiếu câu trả lời hoặc bằng chứng chưa đủ cho điểm tối đa. "
            "Tỷ lệ chất lượng trên các ca giả lập này không phải accuracy của app hay năng lực của các thành viên HR. "
            "Nhóm weak đạt nghĩa là mức điểm thấp có căn cứ, không phải ứng viên đạt yêu cầu; partial thiếu bằng chứng có chủ ý. "
            "Câu trả lời mẫu chung có thể chưa đáp ứng câu hỏi cụ thể; nhãn fail không tự chứng minh lỗi SQL/thuật toán. "
            "Không đổi điểm, raw output hay reference đã duyệt để làm đẹp tỷ lệ."]
    return lines


def summarize(rows: list[dict], spec: dict) -> dict:
    """Report check denominators, workflow confusion and arithmetic separately from business quality."""
    valid = [row for row in rows if row.get("result")]
    results = [row["result"] for row in valid]
    fields = sorted({key for result in results for key in result["checks"]})
    checks = {key: {"passed": sum(bool(result["checks"].get(key)) for result in results),
                    "assessed": sum(key in result["checks"] for result in results)} for key in fields}
    return {"completed": len(rows), "planned": len(spec["case_ids"]) * spec["repetitions"],
            "passed": sum(row["success"] for row in rows), "infrastructure_errors": len(rows) - len(valid),
            "checks": checks, "request_acceptance": classification([
                (result["expected_status"] == 200, result["actual_status"] == 200) for result in results]),
            "ai_calls": 0, "embeddings": 0, 'evidence_warning_detection': {
                **evidence_warning_metrics(rows), 'reference_status': spec.get('reference_review', {}).get('status', 'unverified')}}


def short_report(spec: dict, summary: dict, timing: dict) -> str:
    """Describe precisely the service/DB scope; never claim HTTP, auth sessions or human hiring correctness."""
    human = summary["human"]
    reference = spec["reference_review"]
    lines = [f"# Benchmark phần {spec['part']} — workflow", "",
        "- Chấm: scorecard phỏng vấn (5) hoặc HR review/phân quyền/audit/thông báo (6).",
        "- Cách: hàm nghiệp vụ + dependency quyền thật + SQL view trên PostgreSQL test; rollback toàn bộ.",
        "- Không chạy HTTP/login, worker, LLM, embedding; không phải E2E. Câu trả lời là tình huống giả lập.",
        f"- Người chạy: {spec['operator']}; reference: {reference}; người duyệt output: {', '.join(human['reviewers']) or 'chưa duyệt'}.",
        f"- Thời gian VN: {timing['started']} → {timing['finished']}.", "",
        "| Chỉ số | Kết quả |", "|---|---:|",
        f"| Hoàn thành / kế hoạch | {summary['completed']}/{summary['planned']} |",
        f"| Contract đạt / đã chạy | {summary['passed']}/{summary['completed']} |",
        f"| Lỗi hạ tầng/thực thi | {summary['infrastructure_errors']} |",
        f"| AI / embedding | {summary['ai_calls']} / {summary['embeddings']} |",
        *workflow_quality_rows(human), *evidence_report_lines(summary), "",
        "| Kiểm tra | Đạt / Đã đo |", "|---|---:|"]
    lines += [f"| {key} | {value['passed']}/{value['assessed']} |" for key, value in summary["checks"].items()]
    lines += ["", "Request acceptance (positive = cho phép ghi, không phải ứng viên tốt):",
              "```json", json.dumps(summary["request_acceptance"], ensure_ascii=False), "```", "",
              "Điểm phỏng vấn: trung bình không trọng số thang 1–5; không dùng trọng số matching. "
              "Đạt workflow không chứng minh quyết định tuyển dụng đúng. Chưa có rubric HR chuyên môn đã duyệt thì không kết luận chất lượng nghiệp vụ."]
    return "\n".join([*lines, *workflow_quality_table(human), *confirmed_profile_lines(human)]) + "\n"


def export_results(directory: Path, manifest: dict, report_dir: Path) -> Path:
    """Regenerate reports/review queues without DB, AI or modifying the append-only journal."""
    latest = {record_key(row): row for row in read_records(directory)}
    rows = list(latest.values())
    spec = manifest["spec"]
    summary = summarize(rows, spec)
    summary["human"] = human_summary(directory, rows, spec["part"])
    started = manifest["started_at"]
    finished = max((row["recorded_at"] for row in rows), default=started)
    timing = {"started": datetime.fromisoformat(started).astimezone(VIETNAM_TIME).isoformat(),
              "finished": datetime.fromisoformat(finished).astimezone(VIETNAM_TIME).isoformat()}
    write_json(directory / "results.json", rows)
    write_json(directory / "summary.json", summary)
    with (directory / "results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["case_id", "profile", "repetition", "success", "error_type"])
        writer.writeheader()
        writer.writerows({key: csv_cell(row.get(key)) for key in writer.fieldnames} for row in rows)
    report_dir.mkdir(parents=True, exist_ok=True)
    report = report_dir / f"BAO_CAO_PART{spec['part']}_{directory.name}.md"
    report.write_text(short_report(spec, summary, timing), encoding="utf-8")
    return report
