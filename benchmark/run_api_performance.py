"""Opt-in HTTP warm-snapshot, cold-input batch and fresh-result batch-cache comparisons."""
from __future__ import annotations

import argparse
import csv
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from benchmark.api_evaluation import REFERENCE, ROOT, Case, Reference, digest, grade, latency_statistics
from benchmark.run_api_evaluation import (
    Api,
    credentials,
    cv_timing_table,
    prepare_file,
    prepare_job,
    safe_detail,
    safe_http_error,
    write_json,
)


def load_source(directory: Path, reference: Reference) -> dict[str, dict]:
    """Require the exact frozen approved sample and ten completed source identities, not ten passes."""
    frozen = Reference.model_validate_json((directory / "reference.json").read_text(encoding="utf-8"))
    if frozen.model_dump() != reference.model_dump() or reference.status != "approved":
        raise ValueError("Source and current approved reference must match exactly")
    rows = [json.loads(line) for line in (directory / "raw_outputs.jsonl").read_text(encoding="utf-8").splitlines() if line]
    by_id = {row["case_id"]: row for row in rows}
    if len(rows) != 10 or set(by_id) != {case.id for case in reference.cases}:
        raise ValueError("Source must contain exactly one attempt for each of the ten cases")
    for row in rows:
        if not row.get("completed"):
            raise ValueError("All source cases must have completed HTTP screening")
        UUID(row["runtime"]["job_id"])
        UUID(row["runtime"]["application_id"])
    return by_id


def source_manifest(directory: Path) -> dict:
    """Hash provenance files without rewriting the source session or storing login secrets."""
    return {"directory": str(directory), "sha256": {
        name: digest((directory / name).read_bytes()) for name in ("reference.json", "raw_outputs.jsonl", "metadata.json")}}


def group_cases(cases: list[Case]) -> list[list[Case]]:
    """Only identical JD text and scoring weights may share a newly created campaign."""
    groups: dict[str, list[Case]] = {}
    for case in cases:
        key = digest(json.dumps([case.jd_text, case.weights], sort_keys=True, ensure_ascii=False).encode())
        groups.setdefault(key, []).append(case)
    return list(groups.values())


def source_groups(cases: list[Case], source: dict[str, dict]) -> list[list[Case]]:
    """Keep existing application ownership instead of attaching a CV to a different campaign."""
    groups: dict[str, list[Case]] = {}
    for case in cases:
        groups.setdefault(source[case.id]["runtime"]["job_id"], []).append(case)
    return list(groups.values())


def check_backend(api: Api, source: dict[str, dict]) -> dict:
    """Reject different providers/models before a warm comparison; no provider requests are made here."""
    health = api.call("health", {"method": "GET", "url": "/health"})
    if health.get("ai_mode") != "live" or not health.get("ai_configured"):
        raise ValueError("Backend must have its live provider configured")
    for row in source.values():
        if any(row["runtime"].get(key) != health.get(key) for key in ("model", "embedding_model")):
            raise ValueError("Use the same model and embedding model as the source run")
    return {key: health.get(key) for key in ("ai_mode", "ai_provider", "model", "embedding_model", "screening_engine")}


def failure_code(api: Api, exc: Exception) -> str:
    """Keep static failure codes rather than echoing server, provider or credential-bearing messages."""
    value = str(exc)
    code = value if isinstance(exc, RuntimeError) and value.startswith("HTTP_") and value[5:].isdigit() else type(exc).__name__
    return f"{api.stage}:{code}"


def initial_row(case: Case, reference: Reference) -> dict:
    """Keep every attempted case in the fixed ten-case sample, including infrastructure errors."""
    return {"case_id": case.id, "expected": case.expected.conclusion, "actual": "error", "score": None,
            "pass": False, "completed": False, "error": "", "failures": [], "reviewer": reference.reviewer,
            "elapsed_seconds": None, "cache_hit": None, "mode_verified": False}


def finish_row(row: dict, case: Case, context: dict) -> None:
    """Judge unchanged gold and narrative completeness independently of the chosen timing mode."""
    detail, reference = context["detail"], context["reference"]
    row.update(grade(case, detail, reference.threshold), completed=True, detail=safe_detail(detail))
    if detail.get("narrative_status") != "complete":
        row["pass"] = False
        row["failures"].append("llm_narrative_incomplete")
    if not row["mode_verified"]:
        row["pass"] = False
        row["failures"].append("requested_cache_mode_not_verified")


def warm_one(api: Api, case: Case, context: dict) -> dict:
    """Reuse a source application's snapshots but demand a new matching run and final persisted result."""
    row = initial_row(case, context["reference"])
    runtime = context["source"][case.id]["runtime"]
    row["runtime"] = {key: runtime.get(key) for key in ("job_id", "application_id", "model", "embedding_model")}
    started, api.stages = time.perf_counter(), []
    try:
        app_id = runtime["application_id"]
        pipeline = api.call("warm_pipeline", {"method": "POST", "url": f"/api/v1/applications/{app_id}/pipeline",
            "headers": {"Idempotency-Key": str(uuid4())}, "json": {
                "embed": True, "use_embeddings": True, "enhance_with_llm": True, "force": False}})
        if pipeline.get("status") != "COMPLETED" or pipeline.get("ai_mode") != "live" or pipeline.get("reused"):
            raise ValueError("Warm mode requires a newly completed live matching run")
        detail = api.call("read_saved_result", {"method": "GET", "url": f"/api/v1/applications/{app_id}/screening"})
        row["backend_timings"] = safe_timings(pipeline.get("timings_seconds", {}))
        row["cache_hit"] = row["backend_timings"].get("cv_snapshot_reparsed") is False
        row["mode_verified"] = row["cache_hit"]
        finish_row(row, case, {**context, "detail": detail})
    except Exception as exc:
        row["error"] = failure_code(api, exc)
    row.update(elapsed_seconds=round(time.perf_counter() - started, 6), stages=list(api.stages),
               recorded_at=datetime.now(UTC).isoformat())
    return row


def upload_case(api: Api, case: Case, context: dict) -> dict:
    """Prepare new input bytes and upload to the matching JD; never silently attach to a different JD."""
    content = prepare_file(case, ROOT / "data/benchmark-api-smoke10" / context["directory"].name)
    file = ("cv.docx", content, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    api.call("cv_preflight", {"method": "POST", "url": "/api/v1/resumes/preflight", "files": {"file": file}})
    uploaded = api.call("cv_upload", {"method": "POST", "url": "/api/v1/resumes/upload", "files": {"file": file},
        "data": {"job_id": context["job_id"], "candidate_email": f"{uuid4().hex}@eval.example.test"}})
    return {"job_id": context["job_id"], "application_id": str(UUID(uploaded["application_id"])),
            "model": context["backend"]["model"], "embedding_model": context["backend"]["embedding_model"],
            "input_sha256": digest(content)}


def prepare_batch(api: Api, cases: list[Case], context: dict) -> tuple[dict, list[dict]]:
    """Create/confirm each shared JD once, or use source identities for a fresh-result cache test."""
    bindings, errors = {}, []
    if context["mode"] == "batch-cache":
        return {case.id: context["source"][case.id]["runtime"] for case in cases}, errors
    try:
        context["job_id"] = prepare_job(api, cases[0], context["directory"].name[-20:])
    except Exception as exc:
        for case in cases:
            errors.append({**initial_row(case, context["reference"]), "error": failure_code(api, exc),
                           "stages": list(api.stages)})
        return bindings, errors
    for case in cases:
        api.stages = []
        try:
            bindings[case.id] = upload_case(api, case, context)
        except Exception as exc:
            errors.append({**initial_row(case, context["reference"]), "error": failure_code(api, exc),
                           "stages": list(api.stages)})
    return bindings, errors


def safe_batch_event(event: dict) -> dict:
    """Allow only fixed progress fields; omit arbitrary worker error strings and payloads."""
    allowed = {"started", "phase", "item", "complete", "fatal"}
    kind = event.get("type")
    if kind not in allowed:
        raise ValueError("Unexpected batch event type")
    result = {"type": kind}
    for key in ("total", "queued", "skipped", "completed", "failed"):
        if type(event.get(key)) is int:
            result[key] = event[key]
    if event.get("status") in {"preparing_jd", "running", "completed", "skipped", "failed"}:
        result["status"] = event["status"]
    if event.get("application_id"):
        result["application_id"] = str(UUID(event["application_id"]))
    if type(event.get("reused")) is bool:
        result["reused"] = event["reused"]
    timings = event.get("timings_seconds")
    if isinstance(timings, dict):
        result["timings_seconds"] = safe_timings(timings)
    if "error" in event:
        result["error"] = "batch_worker_error_detail_omitted"
    return result


def safe_timings(timings: dict) -> dict:
    """Preserve numeric known timing fields only; provider text and arbitrary nested data are not logs."""
    fields = {"cv_processing", "jd_processing", "matching", "total", "skill_embeddings", "rag_retrieval",
              "llm_explanation", "db_persistence", "db_begin", "extraction_and_local_guard", "classification",
              "llm_parse_and_validation", "post_parse_security", "chunking", "embedding", "other_seconds",
              "document_total", "readiness_storage_and_overhead"}
    result = {key: value for key, value in timings.items() if key in fields and type(value) in (int, float)
              and 0 <= value < float("inf")}
    if type(timings.get("cv_snapshot_reparsed")) is bool:
        result["cv_snapshot_reparsed"] = timings["cv_snapshot_reparsed"]
    for key in ("cv_processing_breakdown", "matching_breakdown"):
        if isinstance(timings.get(key), dict):
            result[key] = {name: value for name, value in timings[key].items() if name in fields
                           and type(value) in (int, float) and 0 <= value < float("inf")}
    return result


def stream_batch(api: Api, batch: dict, context: dict) -> list[dict]:
    """Wait for terminal NDJSON, never treating HTTP headers or a started event as completion."""
    job_id = batch["job_id"]
    request = {"application_ids": batch["application_ids"], "concurrency": context["concurrency"],
               "embed": True, "use_embeddings": True, "enhance_with_llm": True}
    api.stage = "batch_pipeline"
    events = []
    with api.client.stream("POST", f"/api/v1/jobs/{job_id}/screening/batch", json=request) as response:
        if response.status_code != 200:
            response.read()
            context["batch_http_error"] = safe_http_error(response)
            raise RuntimeError(f"HTTP_{response.status_code}")
        for line in response.iter_lines():
            if not line:
                continue
            if len(line) > 65536 or len(events) > 400:
                raise ValueError("Batch stream exceeds diagnostic limits")
            events.append(record_batch_event(line, batch, context))
    if not events or events[-1]["type"] != "complete":
        raise ValueError("Batch stream did not complete")
    return events


def record_batch_event(line: str, batch: dict, context: dict) -> dict:
    """Validate ownership and flush safe progress without turning arrival time into final-result latency."""
    event = safe_batch_event(json.loads(line))
    if event.get("application_id") and event["application_id"] not in batch["application_ids"]:
        raise ValueError("Unexpected application identity in batch stream")
    event["observed_seconds"] = round(time.perf_counter() - context["batch_started"], 6)
    with (context["directory"] / "batch_events.jsonl").open("a", encoding="utf-8") as output:
        output.write(json.dumps({"job_id": batch["job_id"], **event}, ensure_ascii=False) + "\n")
    return event


def batch_result(api: Api, case: Case, context: dict) -> dict:
    """Include queue/stream wait and the final GET in client-visible per-CV batch latency."""
    binding = context["bindings"][case.id]
    row = {**initial_row(case, context["reference"]), "runtime": binding}
    events = context["events"]
    terminal = [event for event in events if event.get("application_id") == binding["application_id"]
                and event.get("status") in {"completed", "failed", "skipped"}]
    api.stages = []
    api.stage = "batch_item_result"
    try:
        if len(terminal) != 1 or terminal[0]["status"] == "failed":
            raise ValueError("Missing, duplicate or failed terminal item")
        event = terminal[0]
        row["backend_timings"] = event.get("timings_seconds", {})
        row["cache_hit"] = event["status"] == "skipped" or event.get("reused") is True
        row["mode_verified"] = (event["status"] == "skipped" if context["mode"] == "batch-cache" else
                                event["status"] == "completed" and not row["cache_hit"]
                                and row["backend_timings"].get("cv_snapshot_reparsed") is True)
        detail = api.call("read_saved_result", {"method": "GET", "url":
            f"/api/v1/applications/{binding['application_id']}/screening"})
        finish_row(row, case, {**context, "detail": detail})
    except Exception as exc:
        row["error"] = failure_code(api, exc)
    row.update(elapsed_seconds=round(time.perf_counter() - context["batch_started"], 6), stages=list(api.stages),
               recorded_at=datetime.now(UTC).isoformat())
    return row


def batch_group(api: Api, cases: list[Case], context: dict) -> tuple[list[dict], dict]:
    """Keep setup outside batch latency, while reporting both group wall time and setup separately."""
    started, api.stages = time.perf_counter(), []
    bindings, rows = prepare_batch(api, cases, context)
    context["bindings"] = bindings
    setup = round(time.perf_counter() - started, 6)
    context["batch_started"] = time.perf_counter()
    active = [case for case in cases if case.id in bindings]
    if active:
        try:
            job_id = bindings[active[0].id]["job_id"]
            batch = {"job_id": job_id, "application_ids": [bindings[case.id]["application_id"] for case in active]}
            context["events"] = stream_batch(api, batch, context)
            rows += [batch_result(api, case, context) for case in active]
        except Exception as exc:
            rows += [{**initial_row(case, context["reference"]), "runtime": bindings[case.id],
                      "error": failure_code(api, exc), "error_detail": context.get("batch_http_error"),
                      "elapsed_seconds": round(time.perf_counter() - context["batch_started"], 6)} for case in active]
    return rows, {"case_ids": [case.id for case in cases], "count": len(active), "setup_seconds": setup,
                  "wall_seconds": round(time.perf_counter() - context["batch_started"], 6)}


def performance_summary(rows: list[dict], groups: list[dict], wall: float) -> dict:
    """Keep errors in accuracy and report lot throughput separately from per-CV latency."""
    completed = [row for row in rows if row.get("completed")]
    processing_wall = sum(group["wall_seconds"] for group in groups)
    return {"planned": 10, "recorded": len(rows), "completed": len(completed), "passed": sum(row["pass"] for row in rows),
            "accuracy": sum(row["pass"] for row in rows) / 10,
            "mode_verified": sum(row.get("mode_verified", False) for row in rows),
            "cache_hits": sum(row.get("cache_hit") is True for row in rows),
            "latency_seconds": latency_statistics([row["elapsed_seconds"] for row in completed]),
            "processing_wall_seconds": processing_wall, "total_session_wall_seconds": wall,
            "completed_per_minute": len(completed) * 60 / processing_wall if processing_wall > 0 else None,
            "completed_per_minute_total": len(completed) * 60 / wall if wall > 0 else None,
            "groups": groups}


def export_performance(context: dict, rows: list[dict], stats: dict) -> None:
    """Save a separate performance report without replacing the cold baseline or Evaluation Report."""
    directory = context["directory"]
    write_json(directory / "summary.json", stats)
    with (directory / "results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ("case_id", "expected", "actual", "score", "pass", "completed", "cache_hit", "mode_verified", "elapsed_seconds", "error")
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    report = performance_markdown(context, stats) + cv_timing_table(rows)
    (directory / "summary.md").write_text(report, encoding="utf-8")
    (ROOT / "benchmark" / f"BAO_CAO_API_PERFORMANCE_{directory.name}.md").write_text(report, encoding="utf-8")


def performance_markdown(context: dict, stats: dict) -> str:
    """Distinguish completed HTTP measurements, cache proof, queue time and observed batch sizes."""
    latency = stats["latency_seconds"]
    return f"""# HTTP performance — {context['mode']}

- Nguồn: `{context['source_dir']}`; người chốt: {context['reference'].reviewer}; chạy UTC: {context['started_at']}. {source_latency_note(context)}
- 10 ca, model/provider thật, không chỉnh đáp án; phiên chẩn đoán một phần chưa đại diện cả lô.
- Warm: không upload/JD setup; dùng snapshot cũ, matching/giải thích mới. Batch-cache: yêu cầu batch, kiểm chứng skipped.
- Batch: {len(stats['groups'])} nhóm, lớn nhất {max((g['count'] for g in stats['groups']), default=0)} CV; các nhóm lần lượt, worker/nhóm ≤{context['concurrency']}; không phải 10 CV cùng JD.
- Warm đo POST pipeline → GET; batch đo từ gửi batch đến GET từng CV, gồm queue/chờ cả stream. Không đo ACK.
- Setup JD/upload báo riêng. Throughput là số CV hoàn tất / tổng wall xử lý các nhóm, không phải 1 / latency trung bình.

| Chỉ số | Kết quả |
|---|---:|
| Hoàn tất / ghi nhận / kế hoạch | {stats['completed']} / {stats['recorded']} / 10 |
| Đạt gold và đúng chế độ yêu cầu | {stats['passed']}/10 |
| Chế độ được kiểm chứng / cache hit | {stats['mode_verified']} / {stats['cache_hits']} |
| Median / P95 client (s), N={latency['count']} | {latency['median']} / {latency['p95']} |
| Wall xử lý / toàn phiên (s) | {stats['processing_wall_seconds']} / {stats['total_session_wall_seconds']} |
| Throughput xử lý / toàn phiên gồm setup, pause (CV/phút) | {stats['completed_per_minute']} / {stats['completed_per_minute_total']} |

Raw output/stages/events và bindings được giữ trong runs/. Chưa đạt gold không bị loại khỏi mẫu số.
Cache miss được ghi và không coi như đo cache thành công; không so tỷ lệ tăng tốc cold/warm như cùng khối lượng công việc.
"""


def source_latency_note(context: dict) -> str:
    """Show source latency as context, not an invalid speed-up ratio across different measurement scopes."""
    values = [row.get("elapsed_seconds") for row in context["source"].values()
              if row.get("completed") and row.get("elapsed_seconds") is not None]
    stats = latency_statistics(values)
    return f"Nguồn median/P95: {stats['median']} / {stats['p95']}s, N={stats['count']}; phạm vi nguồn có thể khác, không tính speed-up trực tiếp."


def record_rows(context: dict, rows: list[dict]) -> None:
    """Flush every completed group/attempt so interruption does not erase already recorded evidence."""
    with (context["directory"] / "raw_outputs.jsonl").open("a", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{row['case_id']}: pass={row['pass']} completed={row['completed']} cache={row['cache_hit']} error={row['error']}")


def run_performance(api: Api, context: dict) -> None:
    """Use real batch HTTP for batch modes; never emulate it using client-side Promise.all."""
    reference, source = context["reference"], context["source"]
    cases = reference.cases[:context["limit"]]
    batches = ([[case] for case in cases] if context["mode"] == "warm" else group_cases(cases)
               if context["mode"] == "batch" else source_groups(cases, source))
    rows, groups, started = [], [], time.perf_counter()
    for cases_in_group in batches:
        if context["mode"] == "warm":
            before = time.perf_counter()
            latest = [warm_one(api, cases_in_group[0], context)]
            timing = {"case_ids": [cases_in_group[0].id], "count": 1, "setup_seconds": 0,
                      "wall_seconds": round(time.perf_counter() - before, 6)}
        else:
            latest, timing = batch_group(api, cases_in_group, context)
        rows += latest
        groups.append(timing)
        record_rows(context, latest)
        stats = performance_summary(rows, groups, round(time.perf_counter() - started, 6))
        export_performance(context, rows, stats)
        if len(rows) < len(cases):
            time.sleep(context["pause_seconds"])


def execute(args: argparse.Namespace, reference: Reference, source: dict[str, dict]) -> None:
    """Require normal authentication; preserve source runs and provider/guard limits."""
    directory = args.session_dir
    if directory.exists() or directory.resolve() == args.source_run.resolve():
        raise ValueError("Choose a new session directory; never overwrite source evidence")
    api, owned = Api(args.base_url, args.timeout), False
    try:
        owned = credentials(api, args.email)
        health = check_backend(api, source)
        context = {**vars(args), "directory": directory, "reference": reference, "source": source, "backend": health,
                   "source_dir": str(args.source_run), "started_at": datetime.now(UTC).isoformat()}
        directory.mkdir(parents=True)
        write_json(directory / "reference.json", reference.model_dump())
        write_json(directory / "metadata.json", {"started_at": context["started_at"], "mode": args.mode,
            "base_url": args.base_url, "case_limit": args.limit, "concurrency": args.concurrency,
            "reference_sha256": digest(REFERENCE.read_bytes()), "source": source_manifest(args.source_run),
            "runner_sha256": digest(Path(__file__).read_bytes()), "backend": health})
        run_performance(api, context)
    finally:
        if owned:
            try:
                api.call("logout", {"method": "POST", "url": "/api/v1/auth/logout"})
            except Exception:
                print("Logout failed; no token was saved in evidence")
        api.client.close()


def main() -> None:
    """Default to a read-only plan; require --live, a frozen source run and normal login to execute."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("warm", "batch", "batch-cache"), required=True)
    parser.add_argument("--source-run", type=Path, required=True)
    parser.add_argument("--session-dir", type=Path, required=True)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--email")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--concurrency", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--limit", type=int, choices=range(1, 11), default=10)
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--pause-seconds", type=float, default=5)
    args = parser.parse_args()
    if not 1 <= args.timeout <= 600 or not 0 <= args.pause_seconds <= 120:
        raise ValueError("Timeout must be 1..600s; pause 0..120s")
    reference = Reference.model_validate_json(REFERENCE.read_text(encoding="utf-8"))
    source = load_source(args.source_run, reference)
    print(f"Plan only unless --live: mode={args.mode}, {args.limit}/10 cases, worker limit={args.concurrency}")
    print("Warm rewrites screening results; batch creates campaigns/uploads; batch-cache can recompute on cache miss.")
    print("Use a test DB/storage. Existing guard/provider quotas stay enabled; no automatic retries or cleanup.")
    if args.live:
        execute(args, reference, source)


if __name__ == "__main__":
    main()
