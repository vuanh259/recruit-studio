"""Bounded batch screening with per-application progress events."""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractContextManager
from uuid import NAMESPACE_URL, UUID, uuid5

from starlette.concurrency import run_in_threadpool

from src.config import get_settings
from src.core.database import workspace_connection
from src.models.matching import BatchScreeningRequest
from src.services.application_pipeline import prepare_job_jd, run_application_pipeline
from src.services.async_worker import run_workflow_coroutine
from src.services.db_utils import rows
from src.services.document_processing_pipeline import PARSER_VERSION
from src.services.matching_persistence import matching_execution_config, matching_prompt_version
from src.services.matching_service import SCORING_VERSION
from src.services.screening_service import screening_is_stale

ConnectionFactory = Callable[[], AbstractContextManager]


def _event(payload: dict) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, default=str) + "\n").encode("utf-8")


def _latest_run(conn, application_id: UUID):
    found = rows(
        conn,
        "SELECT * FROM screening_results WHERE application_id=%s AND status='COMPLETED' "
        "ORDER BY created_at DESC,id DESC LIMIT 1",
        (str(application_id),),
    )
    return found[0] if found else None


def needs_screening(conn, application_id: UUID, request: BatchScreeningRequest) -> bool:
    """Screen new, stale, or differently configured applications."""
    run = _latest_run(conn, application_id)
    if run is None:
        return True
    expected_mode = matching_prompt_version(
        document_embeddings=request.embed,
        use_embeddings=request.use_embeddings,
        enhance_with_llm=request.enhance_with_llm,
    )
    expected_config = matching_execution_config(
        document_embeddings=request.embed, use_embeddings=request.use_embeddings,
        enhance_with_llm=request.enhance_with_llm, semantic_threshold=request.semantic_threshold,
    )
    saved = (run.get("explanation") or {}).get("execution_config")
    return run["prompt_version"] != expected_mode or saved != expected_config or screening_is_stale(run, conn)


def screening_run_key(conn, application_id: UUID, request: BatchScreeningRequest) -> UUID:
    """Create a stable idempotency key from every input that changes a score."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT a.id,a.resume_id,r.content_sha256,r.cv_version,j.id,j.updated_at,j.weights,
                   d.id,d.version,
                   (SELECT id FROM structured_cv WHERE resume_id=a.resume_id ORDER BY revision DESC LIMIT 1),
                   (SELECT id FROM structured_jd WHERE jd_id=d.id ORDER BY revision DESC LIMIT 1)
            FROM job_applications a
            JOIN candidate_resumes r ON r.id=a.resume_id
            JOIN jobs j ON j.id=a.job_id
            JOIN LATERAL (SELECT id,version FROM jds WHERE job_id=j.id ORDER BY version DESC LIMIT 1) d ON true
            WHERE a.id=%s
            """,
            (str(application_id),),
        )
        row = cur.fetchone()
    if row is None:
        raise LookupError("Application does not exist")
    settings = get_settings()
    fingerprint = {
        "application": str(row[0]),
        "resume": str(row[1]),
        "content_hash": row[2],
        "cv_version": row[3],
        "job": str(row[4]),
        "job_updated_at": row[5],
        "weights": row[6],
        "jd": str(row[7]),
        "jd_version": row[8],
        "structured_cv": str(row[9]) if row[9] else None,
        "structured_jd": str(row[10]) if row[10] else None,
        "parser_version": PARSER_VERSION,
        "scoring_version": SCORING_VERSION,
        "model": settings.active_model_name,
        "embedding_model": settings.active_embedding_model,
        "embed": request.embed,
        "use_embeddings": request.use_embeddings,
        "enhance_with_llm": request.enhance_with_llm,
        "semantic_threshold": request.semantic_threshold,
        "execution_config": matching_execution_config(
            document_embeddings=request.embed, use_embeddings=request.use_embeddings,
            enhance_with_llm=request.enhance_with_llm, semantic_threshold=request.semantic_threshold,
        ),
    }
    canonical = json.dumps(fingerprint, sort_keys=True, separators=(",", ":"), default=str)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return uuid5(NAMESPACE_URL, f"recruit-studio-screening:{digest}")


def plan_batch(conn, job_id: UUID, request: BatchScreeningRequest) -> tuple[list[UUID], list[dict]]:
    """Validate ownership by job and separate work from reusable results."""
    requested = list(dict.fromkeys(request.application_ids))
    with conn.cursor() as cur:
        cur.execute("SELECT status FROM jobs WHERE id=%s AND deleted_at IS NULL", (str(job_id),))
        job = cur.fetchone()
        if job is None:
            raise LookupError("Job does not exist")
        if job[0] != "OPEN":
            raise RuntimeError("Job is not open for screening")
        cur.execute(
            "SELECT a.id,r.processing_status,EXISTS ("
            "SELECT 1 FROM structured_cv sc WHERE sc.resume_id=r.id "
            "AND sc.parser_version=%s) FROM job_applications a "
            "JOIN candidate_resumes r ON r.id=a.resume_id "
            "WHERE a.job_id=%s AND a.id=ANY(%s::uuid[]) AND a.recruiter_status<>'WITHDRAWN'",
            (PARSER_VERSION, str(job_id), [str(item) for item in requested]),
        )
        found = {str(row[0]): (row[1], row[2]) for row in cur.fetchall()}

    ready = []
    skipped = []
    for application_id in requested:
        key = str(application_id)
        if key not in found:
            skipped.append({"type": "item", "application_id": key, "status": "failed", "error": "Hồ sơ không thuộc đợt tuyển này."})
        elif found[key][0] == "FAILED" and not (request.embed and found[key][1]):
            skipped.append({"type": "item", "application_id": key, "status": "failed", "error": "CV xử lý thất bại; cần tải lại trước khi chấm."})
        elif not needs_screening(conn, application_id, request):
            skipped.append({"type": "item", "application_id": key, "status": "skipped", "reason": "Kết quả hiện tại vẫn còn mới."})
        else:
            ready.append(application_id)
    return ready, skipped


async def stream_batch_screening(
    job_id: UUID,
    request: BatchScreeningRequest,
    *,
    connection_factory: ConnectionFactory = workspace_connection,
) -> AsyncIterator[bytes]:
    """Stream NDJSON progress while at most ``concurrency`` CVs are processed."""
    try:
        def plan():
            with connection_factory() as conn:
                return plan_batch(conn, job_id, request)

        pending, initial_events = await run_in_threadpool(plan)
    except Exception as exc:
        yield _event({"type": "fatal", "error": str(exc)})
        return

    total = len(request.application_ids)
    initial_skipped = sum(event["status"] == "skipped" for event in initial_events)
    yield _event({"type": "started", "total": total, "queued": len(pending), "skipped": initial_skipped})
    completed = 0
    failed = 0
    skipped = 0
    for event in initial_events:
        if event["status"] == "skipped":
            skipped += 1
        else:
            failed += 1
        yield _event(event)

    if pending:
        yield _event({"type": "phase", "status": "preparing_jd"})
        try:
            def prepare():
                with connection_factory() as conn:
                    return run_workflow_coroutine(prepare_job_jd(conn, job_id, embed=request.embed))

            await run_in_threadpool(prepare)
        except Exception as exc:
            yield _event({"type": "fatal", "error": f"Không thể chuẩn bị JD: {exc}"})
            return

    queue: asyncio.Queue = asyncio.Queue()
    work: asyncio.Queue = asyncio.Queue()
    for application_id in pending:
        work.put_nowait(application_id)
    worker_count = min(request.concurrency, len(pending))
    for _ in range(worker_count):
        work.put_nowait(None)

    async def worker():
        while True:
            application_id = await work.get()
            if application_id is None:
                return
            await queue.put({"type": "item", "application_id": str(application_id), "status": "running"})
            try:
                def process_one():
                    with connection_factory() as conn:
                        run_key = screening_run_key(conn, application_id, request)
                        return run_workflow_coroutine(run_application_pipeline(
                            conn,
                            application_id,
                            run_key=run_key,
                            embed=request.embed,
                            use_embeddings=request.use_embeddings,
                            enhance_with_llm=request.enhance_with_llm,
                            semantic_threshold=request.semantic_threshold,
                        ))

                result = await asyncio.to_thread(process_one)
                await queue.put({
                    "type": "item",
                    "application_id": str(application_id),
                    "status": "completed",
                    "reused": result.get("reused", False),
                    "timings_seconds": result.get("timings_seconds", {}),
                })
            except Exception as exc:
                await queue.put({"type": "item", "application_id": str(application_id), "status": "failed", "error": str(exc)})

    tasks = [asyncio.create_task(worker()) for _ in range(worker_count)]
    finished = 0
    try:
        while finished < len(pending):
            event = await queue.get()
            if event["status"] in {"completed", "failed"}:
                finished += 1
                completed += int(event["status"] == "completed")
                failed += int(event["status"] == "failed")
            yield _event(event)
    finally:
        if finished < len(pending):
            for task in tasks:
                task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    yield _event({"type": "complete", "total": total, "completed": completed, "skipped": skipped, "failed": failed})
