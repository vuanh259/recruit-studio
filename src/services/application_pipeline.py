"""Connected application workflow used by the browser and API clients."""

import logging
from time import perf_counter
from uuid import UUID

from starlette.concurrency import run_in_threadpool

from src.config import get_settings
from src.core.tracing import trace_backend, trace_stage
from src.models.processing import DocumentProcessingResponse
from src.services.db_utils import set_transaction_workspace
from src.services.document_cache import take_upload
from src.services.document_processing_pipeline import (
    PARSER_VERSION,
    embed_confirmed_jd_document,
    embed_parsed_cv_document,
    process_jd_document,
    process_resume_document,
)
from src.services.matching_persistence import (
    ApplicationNotFoundError,
    get_persisted_match_by_run_key,
    run_and_persist_application_match_ai,
    serialize_screening_run,
)
from src.services.storage_service import storage_service

logger = logging.getLogger(__name__)


@trace_backend("screening.prepare_job_jd")
async def prepare_job_jd(conn, job_id: UUID, *, embed: bool) -> str:
    """Prepare the current JD once before a bounded application batch."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT d.id FROM jobs j JOIN LATERAL ("
            "SELECT id FROM jds WHERE job_id=j.id ORDER BY version DESC LIMIT 1"
            ") d ON true WHERE j.id=%s AND j.deleted_at IS NULL AND j.status='OPEN'",
            (str(job_id),),
        )
        row = cur.fetchone()
    if row is None:
        raise ApplicationNotFoundError("Open job or current JD does not exist")
    jd_id = row[0]
    if not _document_ready(conn, "jd", jd_id, require_embedding=embed) and not (
        embed and await embed_confirmed_jd_document(conn, jd_id)
    ):
        await process_jd_document(conn, jd_id, embed=embed, force=False)
    return str(jd_id)


@trace_backend("screening.application_pipeline")
@serialize_screening_run
async def run_application_pipeline(
    conn,
    application_id: UUID,
    *,
    run_key: UUID | None = None,
    embed: bool = True,
    use_embeddings: bool = True,
    enhance_with_llm: bool = True,
    semantic_threshold: float = 0.76,
    force: bool = False,
) -> dict:
    """Ensure current documents are parsed, then score and persist one run."""
    started = perf_counter()
    timings = {}
    with trace_stage(
        "screening.check_idempotency",
        inputs={"application_id": application_id, "run_key": run_key},
    ) as span:
        existing = span.set_output(get_persisted_match_by_run_key(conn, application_id, run_key))
    if existing is not None:
        response = _response(existing, cv=None, jd=None, reused=True)
        response["timings_seconds"] = {"total": round(perf_counter() - started, 3)}
        return response

    with trace_stage("screening.load_application", inputs={"application_id": application_id}) as span:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT a.resume_id, r.drive_file_id, d.id, j.status
                FROM job_applications a
                JOIN candidate_resumes r ON r.id = a.resume_id
                JOIN jobs j ON j.id = a.job_id
                JOIN LATERAL (
                    SELECT id FROM jds WHERE job_id = a.job_id
                    ORDER BY version DESC LIMIT 1
                ) d ON true WHERE a.id = %s
                """,
                (str(application_id),),
            )
            row = cur.fetchone()
        span.set_output({"status": "found" if row else "not_found"})
    if row is None:
        raise ApplicationNotFoundError("Application does not exist")
    resume_id, drive_file_id, jd_id, job_status = row
    if job_status != "OPEN":
        raise RuntimeError("Job is not open for screening")

    cv_result = None
    stage_started = perf_counter()
    with trace_stage(
        "screening.prepare_cv",
        inputs={"application_id": application_id, "resume_id": resume_id, "embed": embed, "force": force},
    ) as span:
        if force or not _document_ready(conn, "cv", resume_id, require_embedding=embed):
            if force or not (embed and await embed_parsed_cv_document(conn, resume_id)):
                # A CV uploaded moments ago by this worker is reused without a
                # round-trip to storage; otherwise download it as before.
                content = take_upload(drive_file_id)
                if content is None:
                    stream = await run_in_threadpool(storage_service.download_bytes_stream, drive_file_id)
                    content = stream.read()
                cv_result = await process_resume_document(
                    conn, resume_id, content, embed=embed, force=force,
                )
        else:
            # A cancelled forced reparse can leave a valid snapshot marked failed.
            # Readiness above verifies the current parser and requested embeddings.
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE candidate_resumes SET processing_status='READY', error_code=NULL "
                    "WHERE id=%s AND error_code IN ('CANCELLEDERROR', 'PROCESSING_CANCELLED') "
                    "AND processing_status IN ('FAILED', 'PENDING')",
                    (str(resume_id),),
                )
        span.set_output(cv_result or {"status": "ready", "reused": True})

    timings.update(_cv_processing_metrics(cv_result, perf_counter() - stage_started))
    jd_result = None
    stage_started = perf_counter()
    with trace_stage(
        "screening.prepare_jd",
        inputs={"application_id": application_id, "jd_id": jd_id, "embed": embed, "force": force},
    ) as span:
        if force or not _document_ready(conn, "jd", jd_id, require_embedding=embed):
            if not (embed and await embed_confirmed_jd_document(conn, jd_id)):
                jd_result = await process_jd_document(
                    conn, jd_id, embed=embed, force=force,
                )
        span.set_output(jd_result or {"status": "ready", "reused": True})

    timings["jd_processing"] = round(perf_counter() - stage_started, 3)
    stage_started = perf_counter()
    matching_timings: dict[str, float] = {}
    with conn.cursor() as cur:
        set_transaction_workspace(cur)
    with trace_stage(
        "screening.score_and_persist",
        inputs={
            "application_id": application_id,
            "run_key": run_key,
            "use_embeddings": use_embeddings,
            "enhance_with_llm": enhance_with_llm,
            "semantic_threshold": semantic_threshold,
        },
    ) as span:
        screening = await run_and_persist_application_match_ai(
            conn,
            application_id,
            semantic_threshold=semantic_threshold,
            use_embeddings=use_embeddings,
            enhance_with_llm=enhance_with_llm,
            document_embeddings=embed,
            run_key=run_key,
            timings=matching_timings,
        )
        span.set_output(screening)
    timings["matching"] = round(perf_counter() - stage_started, 3)
    timings["matching_breakdown"] = matching_timings
    timings["total"] = round(perf_counter() - started, 3)
    logger.info("Screening application=%s timings_seconds=%s", application_id, timings)
    response = _response(screening, cv=cv_result, jd=jd_result, reused=False)
    response["timings_seconds"] = timings
    return response


def _cv_processing_metrics(result: DocumentProcessingResponse | None, elapsed: float) -> dict:
    """Expose actual reparse state and measured substeps, not invented zero-time parser cache hits."""
    breakdown = dict(getattr(result, "timings_seconds", {}))
    if breakdown:
        breakdown["document_total"] = breakdown.pop("total")
        breakdown["readiness_storage_and_overhead"] = round(max(0.0, elapsed - breakdown["document_total"]), 6)
        breakdown["total"] = round(elapsed, 6)
    return {"cv_processing": round(elapsed, 3), "cv_snapshot_reparsed": result is not None,
            "cv_processing_breakdown": breakdown}


def _document_ready(conn, source_type: str, source_id, *, require_embedding: bool) -> bool:
    settings = get_settings()
    source_column = "resume_id" if source_type == "cv" else "jd_id"
    structured_table = "structured_cv" if source_type == "cv" else "structured_jd"
    chunk_column = "structured_cv_id" if source_type == "cv" else "structured_jd_id"
    with conn.cursor() as cur:
        set_transaction_workspace(cur)
        cur.execute(
            f"""
            SELECT s.id, s.parser_version, s.model,
                   EXISTS (SELECT 1 FROM document_chunks dc WHERE dc.{chunk_column}=s.id),
                   EXISTS (
                       SELECT 1 FROM document_chunks dc
                       JOIN chunk_embeddings ce ON ce.chunk_id=dc.id
                       JOIN embedding_models em ON em.id=ce.model_id
                       WHERE dc.{chunk_column}=s.id AND em.name=%s
                   ), coalesce(s.data->'security'->>'status', 'CLEAN')
            FROM {structured_table} s
            WHERE s.{source_column}=%s
            ORDER BY s.revision DESC LIMIT 1
            """,
            (settings.active_embedding_model, str(source_id)),
        )
        row = cur.fetchone()
    # Recruiter-confirmed criteria are already a structured JD snapshot. They
    # intentionally have no parser chunks; reparsing them for every CV wastes an
    # LLM call and can reject valid JDs that mention CV-like requirement labels.
    if source_type == "jd" and row and row[1] == "hr-confirmed-v1":
        return not require_embedding or bool(row[3] and row[4])
    if source_type == "cv":
        if row and row[1] == PARSER_VERSION and len(row) > 5 and row[5] == "INJECTION":
            return True  # Quarantined CVs intentionally have no chunks/vectors.
        return bool(row and row[1] == PARSER_VERSION and row[3] and (not require_embedding or row[4]))
    return bool(
        row
        and row[1] == PARSER_VERSION
        and row[2] == settings.active_model_name
        and row[3]
        and (not require_embedding or row[4])
    )


def _response(screening, *, cv, jd, reused: bool) -> dict:
    settings = get_settings()
    return {
        "status": "COMPLETED",
        "application_id": screening.application_id,
        "ai_mode": settings.ai_mode,
        "model": settings.active_model_name,
        "embedding_model": settings.active_embedding_model,
        "reused": reused,
        "cv_processing": cv.model_dump(mode="json") if cv is not None else None,
        "jd_processing": jd.model_dump(mode="json") if jd is not None else None,
        "screening": screening.model_dump(mode="json"),
    }
