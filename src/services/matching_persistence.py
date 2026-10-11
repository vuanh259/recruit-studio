from __future__ import annotations

import asyncio
import re
from contextlib import suppress
from time import perf_counter
from uuid import UUID, uuid4

from psycopg2.extras import Json

from src.config import get_settings
from src.models.common import SourceEvidence
from src.models.cv import StructuredCV
from src.models.jd import (
    BehavioralRequirement,
    CertificationRequirement,
    EducationRequirement,
    ExperienceRequirement,
    LanguageRequirement,
    SkillRequirement,
    StructuredJD,
)
from src.models.matching import MatchAnalysisRequest, MatchAnalysisResponse, MatchWeights, PersistedMatchResponse
from src.services.cv_skill_recovery import recover_explicit_cv_skills
from src.services.document_processing_pipeline import retrieve_screening_context
from src.services.evidence_validator import evidence_exists_in_source, inspect_cv_security, require_safe_jd
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.matching_service import _is_header_line, _role_matches, analyze_match


class ApplicationNotFoundError(LookupError):
    pass


class ParsedDocumentNotReadyError(RuntimeError):
    pass


class ScreeningRunConflictError(RuntimeError):
    pass


def matching_prompt_version(*, document_embeddings: bool, use_embeddings: bool, enhance_with_llm: bool) -> str:
    """Identify which optional AI stages produced a screening run."""
    version = "matching-v3-cv-evidence"
    if document_embeddings:
        version += "+document-embeddings"
    if use_embeddings:
        version += "+skill-embeddings"
    if enhance_with_llm:
        version += "+llm"
    if document_embeddings and enhance_with_llm:
        version += "+rag"
    return version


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
            cv = recover_explicit_cv_skills(cv, cv_text or "")
            jd = _apply_confirmed_jd_criteria(
                StructuredJD.model_validate(_adapt_legacy_jd(jd_data)),
                confirmed_jd_data,
            )
            effective_weights = weights or MatchWeights.model_validate(job_weights or {})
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
                ) RETURNING id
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
                    Json(effective_weights.model_dump(mode="json")),
                    analyzer_model,
                    prompt_version,
                    Json(result.model_dump(mode="json")),
                    Json([item.model_dump(mode="json") for item in result.interview_questions]),
                ),
            )
            screening_result_id = cur.fetchone()[0]
            _persist_criteria(cur, screening_result_id, structured_jd_id, result)
            cur.execute("UPDATE screening_results SET status='COMPLETED' WHERE id=%s", (screening_result_id,))
        conn.commit()
        if timings is not None:
            timings["db_persistence"] = round(perf_counter() - persist_started, 3)
    except Exception:
        conn.rollback()
        raise
    return PersistedMatchResponse(
        screening_result_id=str(screening_result_id),
        application_id=str(application_id),
        result=result,
    )


def _persist_criteria(cur, screening_result_id, structured_jd_id, result: MatchAnalysisResponse) -> None:
    for criterion in result.criteria:
        category = criterion.category.upper()
        if category not in {"SKILL", "EXPERIENCE", "EDUCATION", "OTHER", "CERTIFICATION", "LANGUAGE"}:
            category = "OTHER"
        cur.execute(
            "INSERT INTO jd_criteria(structured_jd_id,category,description,weight) "
            "VALUES (%s,%s,%s,%s) RETURNING id",
            (structured_jd_id, category, criterion.label, criterion.weight),
        )
        criterion_id = cur.fetchone()[0]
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
                "UNKNOWN" if criterion.state == "unknown" else "MATCHED" if criterion.state == "match" else "PARTIAL" if criterion.score else "MISSING",
                criterion.score,
                criterion.weight,
                Json(evidence),
                criterion.explanation,
            ),
        )


def _apply_confirmed_jd_criteria(jd: StructuredJD, confirmed: dict | None) -> StructuredJD:
    """Overlay recruiter-confirmed criteria on the AI extraction used for scoring."""
    if not isinstance(confirmed, dict):
        return jd
    required = confirmed.get("required_skills", [])
    preferred = confirmed.get("preferred_skills", [])
    experience = confirmed.get("experience_requirements", [])
    education = confirmed.get("education_requirements", [])
    certifications = confirmed.get("certification_requirements", [])
    languages = confirmed.get("language_requirements", [])
    behaviors = confirmed.get("behavioral_requirements", [])
    return jd.model_copy(
        update={
            "required_skills": [SkillRequirement(name=value) for value in required],
            "preferred_skills": [SkillRequirement(name=value) for value in preferred],
            "experience_requirements": [_confirmed_experience(value) for value in experience],
            "education_requirements": [
                EducationRequirement(minimum_level=value) for value in education
            ],
            "certification_requirements": [CertificationRequirement(name=value) for value in certifications],
            "language_requirements": [_confirmed_language(value) for value in languages],
            "seniority_level": confirmed.get("seniority_level"),
            "behavioral_requirements": [BehavioralRequirement.model_validate(item) for item in behaviors],
        }
    )


def _split_language(value: str) -> dict:
    # Recruiters confirm languages as "Tiếng Anh" or "Tiếng Anh: nâng cao".
    name, _, proficiency = value.partition(":")
    return {"name": name.strip(), "proficiency": proficiency.strip() or None}


def _confirmed_language(value: str) -> LanguageRequirement:
    return LanguageRequirement(**_split_language(value))


def _confirmed_experience(value: str) -> ExperienceRequirement:
    years = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:năm|years?)", value, re.IGNORECASE)
    parts = [part.strip() for part in value.split(" · ") if part.strip()]
    context = [part for part in parts if not re.search(r"\d+(?:[.,]\d+)?\s*(?:năm|years?)", part, re.IGNORECASE)]
    if not context:
        remainder = value.replace(years.group(0), "", 1) if years else value
        remainder = re.sub(r"^(?:(?:tối thiểu|at least|of|kinh nghiệm|experience|liên quan)\s*)+", "", remainder.strip(), flags=re.IGNORECASE)
        if remainder.strip(" ·.:"):
            context = [remainder.strip(" ·.:")]
    context = [piece.strip() for part in context for piece in part.split(",") if piece.strip()]
    years_value = float(years.group(1).replace(",", ".")) if years else None
    relevant_years = bool(years and re.search(r"(?:liên quan|relevant)", value, re.IGNORECASE))
    return ExperienceRequirement(
        minimum_years_relevant=years_value if relevant_years else None,
        minimum_years_total=years_value if years and not relevant_years else None,
        relevant_roles=context,
    )


def run_and_persist_application_match(
    conn,
    application_id: UUID,
    weights: MatchWeights | None = None,
    semantic_threshold: float = 0.76,
) -> PersistedMatchResponse:
    """Score the latest parsed CV/JD snapshots and persist an immutable run."""
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT a.resume_id, a.job_id,
                       parsed_cv.id, parsed_cv.data, parsed_cv.extracted_text,
                       current_jd.id, parsed_jd.id,
                       parsed_jd.data || jsonb_build_object('_security_raw_jd', current_jd.content)
                FROM job_applications a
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
                WHERE a.id = %s
                """,
                (str(application_id),),
            )
            row = cur.fetchone()
            if row is None:
                raise ApplicationNotFoundError("Application does not exist")
            resume_id, job_id, structured_cv_id, cv_data, cv_text, jd_id, structured_jd_id, jd_data = row
            if structured_cv_id is None or structured_jd_id is None:
                raise ParsedDocumentNotReadyError("CV and JD must be parsed before matching")

            cv = StructuredCV.model_validate(_adapt_legacy_cv(cv_data))
            cv.security = inspect_cv_security(cv, cv_text or "")
            cv = recover_explicit_cv_skills(cv, cv_text or "")
            jd = StructuredJD.model_validate(_adapt_legacy_jd(jd_data))
            effective_weights = weights or MatchWeights()
            result = analyze_match(
                cv,
                jd,
                weights=effective_weights,
                semantic_threshold=semantic_threshold,
            )
            run_key = uuid4()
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
                ) RETURNING id
                """,
                (
                    str(application_id),
                    resume_id,
                    job_id,
                    jd_id,
                    structured_cv_id,
                    structured_jd_id,
                    str(run_key),
                    result.fit_score,
                    result.scoring_version,
                    Json(effective_weights.model_dump(mode="json")),
                    "hybrid-deterministic",
                    "matching-v1",
                    Json(result.model_dump(mode="json")),
                    Json([item.model_dump(mode="json") for item in result.interview_questions]),
                ),
            )
            screening_result_id = cur.fetchone()[0]
            # Persist evidence rows too: the frontend, recruiter reviews and
            # interview generator all read the common screening detail endpoint.
            for criterion in result.criteria:
                category = criterion.category.upper()
                if category not in {"SKILL", "EXPERIENCE", "EDUCATION", "OTHER", "CERTIFICATION", "LANGUAGE"}:
                    category = "OTHER"
                cur.execute(
                    "INSERT INTO jd_criteria(structured_jd_id,category,description,weight) "
                    "VALUES (%s,%s,%s,%s) RETURNING id",
                    (structured_jd_id, category, criterion.label, criterion.weight),
                )
                criterion_id = cur.fetchone()[0]
                cur.execute(
                    "INSERT INTO criterion_results(screening_result_id,structured_jd_id,criterion_id,"
                    "outcome,score,weight,evidence,explanation) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    (screening_result_id, structured_jd_id, criterion_id,
                     "UNKNOWN" if criterion.state == "unknown" else "MATCHED" if criterion.state == "match" else "PARTIAL" if criterion.score else "MISSING",
                     criterion.score, criterion.weight,
                     Json([{"quote": evidence.text, "page": evidence.page_number} for evidence in criterion.evidence]),
                     criterion.explanation),
                )
            cur.execute(
                "UPDATE screening_results SET status='COMPLETED' WHERE id=%s",
                (screening_result_id,),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return PersistedMatchResponse(
        screening_result_id=str(screening_result_id),
        application_id=str(application_id),
        result=result,
    )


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
    adapted = dict(data)
    for key in ("required_skills", "preferred_skills"):
        values = adapted.get(key, [])
        if isinstance(values, list):
            adapted[key] = [
                {"name": item} if isinstance(item, str) else item
                for item in values
            ]
    experience = adapted.get("experience_requirements", [])
    if isinstance(experience, list):
        adapted["experience_requirements"] = [
            {"relevant_roles": [item]} if isinstance(item, str) else item for item in experience
        ]
    education = adapted.get("education_requirements", [])
    if isinstance(education, list):
        adapted["education_requirements"] = [
            {"minimum_level": item} if isinstance(item, str) else item for item in education
        ]
    # Confirmed certifications and languages are stored as plain strings.
    certifications = adapted.get("certification_requirements", [])
    if isinstance(certifications, list):
        adapted["certification_requirements"] = [
            {"name": item} if isinstance(item, str) else item for item in certifications
        ]
    languages = adapted.get("language_requirements", [])
    if isinstance(languages, list):
        adapted["language_requirements"] = [
            _split_language(item) if isinstance(item, str) else item
            for item in languages
            if not isinstance(item, str) or item.split(":", 1)[0].strip()
        ]
    return adapted
