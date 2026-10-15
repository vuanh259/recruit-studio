from __future__ import annotations

import asyncio
import hashlib
import logging
from collections.abc import Awaitable, Callable
from contextlib import suppress
from contextvars import ContextVar
from functools import wraps
from time import perf_counter
from typing import Any
from uuid import UUID, uuid4, uuid5

from fastapi import HTTPException
from psycopg2.extensions import connection, cursor
from psycopg2.extras import Json

from src.config import get_settings
from src.models.common import SourceEvidence
from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import MatchAnalysisRequest, MatchAnalysisResponse, MatchWeights, PersistedMatchResponse
from src.services.cv_skill_recovery import recover_explicit_cv_skills
from src.services.db_utils import rollback_quietly, set_transaction_workspace
from src.services.document_processing_pipeline import retrieve_screening_context
from src.services.evidence_validator import (
    evidence_exists_in_source,
    inspect_cv_security,
    require_safe_jd,
    validate_cv_evidence,
)
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.matching_service import _is_header_line, _role_matches
from src.services.security_controls import acquire_lease, release_lease


class ApplicationNotFoundError(LookupError):
    pass


class ParsedDocumentNotReadyError(RuntimeError):
    pass


class ScreeningRunConflictError(RuntimeError):
    pass


_held_runs: ContextVar[frozenset[tuple[int, str]]] = ContextVar("held_screening_runs", default=frozenset())
logger = logging.getLogger(__name__)


def _claim_run(run_key: UUID) -> str:
    """Claim a same-host run using the existing shared security store, without SQL DDL."""
    scope = f"{get_settings().DATABASE_SCHEMA}:{run_key}"
    kind = "screening-run:" + hashlib.sha256(scope.encode()).hexdigest()
    try:
        return acquire_lease(kind, 1, 30 * 60)
    except HTTPException as exc:
        if exc.status_code != 429:
            raise
        raise ScreeningRunConflictError("Screening run is already in progress; retry later with the same key") from exc


def _release_run(owner: str) -> None:
    """Release only this invocation's lease; stale owners cannot release a successor."""
    release_lease(owner)


def serialize_screening_run(function: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Deduplicate same-host workers sharing SECURITY_STATE_PATH, including nested calls."""
    @wraps(function)
    async def guarded(conn: connection, application_id: UUID, **kwargs: Any) -> Any:
        """Bound a run below its lease duration and release it even after cancellation."""
        run_key = kwargs.get("run_key")
        marker = (id(conn), str(run_key))
        if run_key is None or marker in _held_runs.get():
            return await function(conn, application_id, **kwargs)
        owner = _claim_run(run_key)
        token = _held_runs.set(_held_runs.get() | {marker})
        try:
            # Bound execution below the lease duration, so an expired lease is only recovery.
            async with asyncio.timeout(25 * 60):
                return await function(conn, application_id, **kwargs)
        finally:
            _held_runs.reset(token)
            rollback_quietly(conn)
            try:
                _release_run(owner)
            except Exception:
                # Preserve the scoring/cancellation error; the shared lease expires.
                logger.warning("Could not release screening run lease; it will expire", exc_info=False)
    return guarded


def matching_prompt_version(*, document_embeddings: bool, use_embeddings: bool, enhance_with_llm: bool) -> str:
    """Identify which optional AI stages produced a screening run."""
    version = "matching-v4-grounded-contract"
    if document_embeddings:
        version += "+document-embeddings"
    if use_embeddings:
        version += "+skill-embeddings"
    if enhance_with_llm:
        version += "+llm"
    if document_embeddings and enhance_with_llm:
        version += "+rag"
    return version


def matching_execution_config(*, document_embeddings: bool, use_embeddings: bool,
                              enhance_with_llm: bool, semantic_threshold: float) -> dict:
    """Persist effective execution settings, without credentials or rate-limit state."""
    settings = get_settings()
    return {
        "document_embeddings": document_embeddings, "use_embeddings": use_embeddings,
        "enhance_with_llm": enhance_with_llm, "semantic_threshold": semantic_threshold,
        "provider": getattr(settings, "ai_provider", None) if enhance_with_llm else None,
        "model": settings.active_model_name if enhance_with_llm else None,
        "temperature": getattr(settings, "llm_temperature", None) if enhance_with_llm else None,
        "reasoning_effort": getattr(settings, "openai_reasoning_effort", None) if enhance_with_llm else None,
        "thinking_level": getattr(settings, "llm_thinking_level", None) if enhance_with_llm else None,
        "quota_fallback": bool(getattr(settings, "ai_quota_fallback_enabled", False)) if enhance_with_llm else False,
        "fallback_model": getattr(settings, "openai_fallback_model", None) if enhance_with_llm else None,
        "embedding_provider": getattr(settings, "active_embedding_provider", None) if use_embeddings or document_embeddings else None,
        "embedding_model": getattr(settings, "active_embedding_model", None) if use_embeddings or document_embeddings else None,
    }


def _ground_experience_evidence(cv: StructuredCV, source_text: str) -> StructuredCV:
    """Recover missing work quotes only from verbatim lines in the stored CV."""
    if not source_text:
        return cv
    grounded = cv.model_copy(deep=True)
    lines = [line.strip() for line in source_text.splitlines() if line.strip()]
    for item in grounded.work_experience:
        position = (item.position or "").strip()
        if item.evidence:
            # Title-only evidence is replaced by a description of the role, which may be a
            # summary sentence outside the work block (e.g. "Kỹ sư AI/ML với 3 năm …").
            if all(_is_header_line(source.text) for source in item.evidence):
                description = next((line for line in lines if len(line) <= 300 and not _is_header_line(line)
                                    and _role_matches(position, line)), None)
                if description:
                    item.evidence = [SourceEvidence(text=description, section="work_experience")]
            continue
        company = (item.company or "").strip()
        # Only a line naming the position is evidence of the role; the employer's
        # name on its own is a header and must never be cited as experience.
        def names(value, line):
            return bool(value and len(value) >= 4 and evidence_exists_in_source(value, line))

        # Prefer a description of the role (e.g. a summary sentence) over a title line;
        # a title that also names the employer is still better than nothing.
        candidates = []
        for line in lines:
            if len(line) > 300 or not _role_matches(position, line):
                continue
            score = (1 if _is_header_line(line) else 2) + int(names(company, line))
            candidates.append((score, line))
        if candidates:
            strength, line = max(candidates, key=lambda candidate: candidate[0])
            if strength:
                item.evidence = [SourceEvidence(text=line, section="work_experience")]
    return grounded


def get_persisted_match_by_run_key(
    conn,
    application_id: UUID,
    run_key: UUID | None,
) -> PersistedMatchResponse | None:
    if run_key is None:
        return None
    with conn.cursor() as cur:
        set_transaction_workspace(cur)
        cur.execute(
            "SELECT application_id,status,explanation,id FROM screening_results WHERE run_key=%s",
            (str(run_key),),
        )
        existing = cur.fetchone()
    if existing is None:
        return None
    if str(existing[0]) != str(application_id):
        raise ScreeningRunConflictError("Run key belongs to another application")
    if existing[1] != "COMPLETED" or not isinstance(existing[2], dict):
        raise ScreeningRunConflictError("Screening run is not complete; retry later")
    return PersistedMatchResponse(
        screening_result_id=str(existing[3]),
        application_id=str(application_id),
        result=MatchAnalysisResponse.model_validate(existing[2]),
    )


@serialize_screening_run
async def run_and_persist_application_match_ai(
    conn,
    application_id: UUID,
    *,
    weights: MatchWeights | None = None,
    semantic_threshold: float = 0.76,
    use_embeddings: bool = True,
    enhance_with_llm: bool = True,
    document_embeddings: bool = False,
    run_key: UUID | None = None,
    timings: dict[str, float] | None = None,
) -> PersistedMatchResponse:
    """Run the connected matcher and persist one immutable, idempotent result."""
    existing = get_persisted_match_by_run_key(conn, application_id, run_key)
    if existing is not None:
        return existing

    try:
        with conn.cursor() as cur:
            set_transaction_workspace(cur)
            cur.execute(
                """
                SELECT a.resume_id, a.job_id,
                       parsed_cv.id, parsed_cv.data, parsed_cv.extracted_text,
                       current_jd.id, parsed_jd.id,
                       parsed_jd.data || jsonb_build_object('_security_raw_jd', current_jd.content),
                       confirmed_jd.data,
                       j.weights
                FROM job_applications a
                JOIN jobs j ON j.id = a.job_id
                LEFT JOIN LATERAL (
                    SELECT id, data, extracted_text FROM structured_cv
                    WHERE resume_id = a.resume_id ORDER BY revision DESC LIMIT 1
                ) parsed_cv ON true
                LEFT JOIN LATERAL (
                    SELECT id, content FROM jds
                    WHERE job_id = a.job_id ORDER BY version DESC LIMIT 1
                ) current_jd ON true
                LEFT JOIN LATERAL (
                    SELECT id, data FROM structured_jd
                    WHERE jd_id = current_jd.id ORDER BY revision DESC LIMIT 1
                ) parsed_jd ON true
                LEFT JOIN LATERAL (
                    SELECT data FROM structured_jd
                    WHERE jd_id = current_jd.id AND parser_version = 'hr-confirmed-v1'
                    ORDER BY revision DESC LIMIT 1
                ) confirmed_jd ON true
                WHERE a.id = %s
                """,
                (str(application_id),),
            )
            row = cur.fetchone()
            if row is None:
                raise ApplicationNotFoundError("Application does not exist")
            (
                resume_id,
                job_id,
                structured_cv_id,
                cv_data,
                cv_text,
                jd_id,
                structured_jd_id,
                jd_data,
                confirmed_jd_data,
                job_weights,
            ) = row
            if structured_cv_id is None or structured_jd_id is None:
                raise ParsedDocumentNotReadyError("CV and JD must be parsed before matching")

            cv = StructuredCV.model_validate(_adapt_legacy_cv(cv_data))
            cv.security = inspect_cv_security(cv, cv_text or "")
            if cv.security.status != "INJECTION":
                require_safe_jd(jd_data)
                require_safe_jd(confirmed_jd_data)
            cv = _ground_experience_evidence(cv, cv_text or "")
            if cv_text and cv.security.status != "INJECTION":
                cv, _issues = validate_cv_evidence(cv, cv_text)
            cv = recover_explicit_cv_skills(cv, cv_text or "")
            jd = _apply_confirmed_jd_criteria(
                StructuredJD.model_validate(_adapt_legacy_jd(jd_data)),
                confirmed_jd_data,
            )
            effective_weights = weights or MatchWeights.model_validate(job_weights or {})
            scoring_config = effective_weights.scoring_weights()
            # Preserve the original job config for freshness checks, including legacy
            # keys. Criterion rows record the effective weights actually used.
            if job_weights and scoring_config == MatchWeights.model_validate(job_weights).scoring_weights():
                scoring_config = job_weights
            retrieved_passages = None
            if document_embeddings and enhance_with_llm and cv.security.status != "INJECTION":
                query = " ".join([
                    jd.job_title or "",
                    *(item.name for item in jd.required_skills),
                    *(item.name for item in jd.preferred_skills),
                ]).strip()[:2000] or "Yêu cầu công việc và kinh nghiệm ứng viên"
                async def retrieve_with_timing():
                    stage_started = perf_counter()
                    try:
                        return await retrieve_screening_context(
                            conn, structured_cv_id, structured_jd_id, query,
                        )
                    finally:
                        if timings is not None:
                            timings["rag_retrieval"] = round(perf_counter() - stage_started, 3)

                # Retrieval is the only task touching this DB connection while
                # the independent skill matcher waits for its embedding provider.
                retrieved_passages = asyncio.create_task(retrieve_with_timing())
            try:
                result = await run_match_analysis(
                    MatchAnalysisRequest(
                        cv=cv,
                        jd=jd,
                        weights=effective_weights,
                        semantic_threshold=semantic_threshold,
                        use_embeddings=use_embeddings,
                        enhance_with_llm=enhance_with_llm,
                    ),
                    retrieved_passages=retrieved_passages,
                    timings=timings,
                )
            finally:
                if isinstance(retrieved_passages, asyncio.Task):
                    if not retrieved_passages.done():
                        retrieved_passages.cancel()
                    with suppress(asyncio.CancelledError, Exception):
                        await retrieved_passages
            settings = get_settings()
            result.execution_config = matching_execution_config(
                document_embeddings=document_embeddings, use_embeddings=use_embeddings,
                enhance_with_llm=enhance_with_llm, semantic_threshold=semantic_threshold,
            )
            actual_run_key = run_key or uuid4()
            analyzer_model = ("security-guard" if result.security.status == "INJECTION" else
                              settings.active_model_name if enhance_with_llm else "hybrid-deterministic")
            prompt_version = matching_prompt_version(
                document_embeddings=document_embeddings,
                use_embeddings=use_embeddings,
                enhance_with_llm=enhance_with_llm,
            )
            persist_started = perf_counter()
            cur.execute(
                """
                INSERT INTO screening_results (
                    application_id, resume_id, job_id, jd_id,
                    structured_cv_id, structured_jd_id, run_key, status,
                    fit_score, scoring_version, scoring_config, analyzer_model,
                    prompt_version, explanation, interview_questions, completed_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, 'RUNNING',
                    %s, %s, %s, %s, %s, %s, %s, now()
                ) ON CONFLICT (run_key) DO NOTHING RETURNING id
                """,
                (
                    str(application_id),
                    resume_id,
                    job_id,
                    jd_id,
                    structured_cv_id,
                    structured_jd_id,
                    str(actual_run_key),
                    result.fit_score,
                    result.scoring_version,
                    Json(scoring_config),
                    analyzer_model,
                    prompt_version,
                    Json(result.model_dump(mode="json")),
                    Json([item.model_dump(mode="json") for item in result.interview_questions]),
                ),
            )
            inserted = cur.fetchone()
            if inserted is None:
                conn.rollback()
                existing = get_persisted_match_by_run_key(conn, application_id, actual_run_key)
                if existing is None:
                    raise ScreeningRunConflictError("Concurrent screening result is unavailable; retry with the same key")
                return existing
            screening_result_id = inserted[0]
            _persist_criteria(cur, screening_result_id, structured_jd_id, result)
            cur.execute("UPDATE screening_results SET status='COMPLETED' WHERE id=%s", (screening_result_id,))
        conn.commit()
        if timings is not None:
            timings["db_persistence"] = round(perf_counter() - persist_started, 3)
    except BaseException:
        conn.rollback()
        raise
    return PersistedMatchResponse(
        screening_result_id=str(screening_result_id),
        application_id=str(application_id),
        result=result,
    )


def _persist_criteria(cur, screening_result_id, structured_jd_id, result: MatchAnalysisResponse) -> None:
    for criterion in result.criteria:
        category = {"skills": "SKILL", "preferred": "SKILL"}.get(criterion.category, criterion.category.upper())
        if category not in {"SKILL", "EXPERIENCE", "EDUCATION", "OTHER", "CERTIFICATION", "LANGUAGE"}:
            category = "OTHER"
        criterion_id = _persist_criterion_identity(cur, structured_jd_id, (category, criterion))
        evidence = [
            {
                "quote": item.text,
                "page": item.page_number,
                "section": item.section,
                "confidence": item.confidence,
                "requirement": getattr(item, "requirement", None),
                "candidate_skill": getattr(item, "candidate_skill", None),
            }
            for item in criterion.evidence
        ]
        cur.execute(
            "INSERT INTO criterion_results(screening_result_id,structured_jd_id,criterion_id,"
            "outcome,score,weight,evidence,explanation) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                screening_result_id,
                structured_jd_id,
                criterion_id,
                {"unknown": "UNKNOWN", "match": "MATCHED", "warn": "PARTIAL", "err": "MISSING"}[criterion.state],
                criterion.score,
                criterion.weight,
                Json(evidence),
                criterion.explanation,
            ),
        )


def _persist_criterion_identity(cur: cursor, structured_jd_id: UUID | str, definition: tuple) -> str:
    """Use the existing primary key for stable identities; never alter immutable criteria."""
    category, criterion = definition
    identity = str(uuid5(UUID(str(structured_jd_id)), "matching:" + criterion.key))
    cur.execute(
        "INSERT INTO jd_criteria(id,structured_jd_id,category,description,weight,required) "
        "VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING RETURNING id",
        (identity, structured_jd_id, category, criterion.label, criterion.weight, criterion.key != "preferred_projects"),
    )
    row = cur.fetchone()
    if row is None:
        cur.execute("SELECT id FROM jd_criteria WHERE id=%s AND structured_jd_id=%s AND category=%s",
                    (identity, structured_jd_id, category))
        row = cur.fetchone()
    if row is None:
        raise RuntimeError("Could not resolve the immutable criterion identity")
    return str(row[0])


def _apply_confirmed_jd_criteria(jd: StructuredJD, confirmed: dict | None) -> StructuredJD:
    """Overlay recruiter-confirmed criteria on the AI extraction used for scoring."""
    from src.services.jd_contract import apply_confirmed_criteria

    return apply_confirmed_criteria(jd, confirmed)


def run_and_persist_application_match(
    conn, application_id: UUID, weights: MatchWeights | None = None, semantic_threshold: float = 0.76,
) -> PersistedMatchResponse:
    """Synchronous adapter for the common snapshot-scoring and persistence contract."""
    from src.services.async_worker import run_workflow_coroutine

    return run_workflow_coroutine(run_and_persist_application_match_ai(
        conn, application_id, weights=weights, semantic_threshold=semantic_threshold,
        use_embeddings=False, enhance_with_llm=False, document_embeddings=False,
    ))

def _adapt_legacy_cv(data: dict) -> dict:
    adapted = dict(data)
    skills = adapted.get("skills", [])
    if isinstance(skills, list):
        adapted["skills"] = [
            {"name": item} if isinstance(item, str) else item
            for item in skills
        ]
    return adapted


def _adapt_legacy_jd(data: dict) -> dict:
    """Prefer the lossless human snapshot; adapt older string labels explicitly."""
    from src.services.jd_contract import GROUP_MODELS, parse_requirement

    if data.get("structured_jd"):
        return StructuredJD.model_validate(data["structured_jd"]).model_dump()
    adapted = dict(data)
    for group in GROUP_MODELS:
        values = adapted.get(group, [])
        if isinstance(values, list):
            adapted[group] = [parse_requirement(group, item).model_dump() if isinstance(item, str) else item
                              for item in values if not isinstance(item, str) or item.strip()]
    return adapted
