from __future__ import annotations

from uuid import UUID, uuid4

from psycopg2.extras import Json

from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import MatchWeights, PersistedMatchResponse
from src.services.matching_service import analyze_match


class ApplicationNotFoundError(LookupError):
    pass


class ParsedDocumentNotReadyError(RuntimeError):
    pass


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
                       parsed_cv.id, parsed_cv.data,
                       current_jd.id, parsed_jd.id, parsed_jd.data
                FROM job_applications a
                LEFT JOIN LATERAL (
                    SELECT id, data FROM structured_cv
                    WHERE resume_id = a.resume_id ORDER BY revision DESC LIMIT 1
                ) parsed_cv ON true
                LEFT JOIN LATERAL (
                    SELECT id FROM jds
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
            resume_id, job_id, structured_cv_id, cv_data, jd_id, structured_jd_id, jd_data = row
            if structured_cv_id is None or structured_jd_id is None:
                raise ParsedDocumentNotReadyError("CV and JD must be parsed before matching")

            cv = StructuredCV.model_validate(_adapt_legacy_cv(cv_data))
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
                if category not in {"SKILL", "EXPERIENCE", "EDUCATION", "OTHER"}:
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
                     "MATCHED" if criterion.state == "match" else "PARTIAL" if criterion.score else "MISSING",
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
    return adapted
