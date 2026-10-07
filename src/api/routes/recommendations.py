from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from src.core.auth import get_authenticated_user
from src.core.database import get_db
from src.services.document_processing import contains
from src.services.evidence_validator import inspect_cv_security
from src.services.rediscovery import match_skills

router = APIRouter(prefix="/jds", tags=["Talent rediscovery"])


@router.get("/{jd_id}/recommendations")
def recommend_candidates(
    jd_id: UUID,
    min_score: float = Query(85, ge=85, le=100, allow_inf_nan=False),
    limit: int = Query(50, ge=1, le=100),
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    """Re-evaluate recent rejected CVs on demand for the selected JD version."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT j.job_id, jobs.status, s.id, s.data, jobs.recruiter_id "
            "FROM jds j JOIN jobs ON jobs.id = j.job_id "
            "LEFT JOIN LATERAL (SELECT id, data FROM structured_jd WHERE jd_id = j.id "
            "ORDER BY revision DESC LIMIT 1) s ON true WHERE j.id = %s",
            (str(jd_id),),
        )
        target = cur.fetchone()
        if target is None:
            raise HTTPException(404, "JD does not exist")
        job_id, status, parsed_jd_id, jd_data, recruiter_id = target
        if status != "OPEN":
            raise HTTPException(409, "Job is not open")
        if parsed_jd_id is None:
            raise HTTPException(409, "JD must be parsed before recommending candidates")
        if current_user["role"] == "HIRING_MANAGER":
            source_access = "a.forwarded_to_manager=true AND a.forwarded_to_user_id=%s"
            scope_params = (str(current_user["id"]),)
        elif current_user["role"] == "ADMIN":
            source_access = "TRUE"
            scope_params = ()
        else:
            source_access = "j.recruiter_id=%s"
            scope_params = (str(current_user["id"]),)
        target_access = (
            current_user["role"] == "ADMIN"
            or (current_user["role"] == "RECRUITER" and str(recruiter_id) == str(current_user["id"]))
        )
        if not target_access:
            # Hiring managers may view recommendations only for an explicitly delivered JD.
            cur.execute(
                "SELECT 1 FROM job_applications WHERE job_id=%s AND forwarded_to_manager=true "
                "AND forwarded_to_user_id=%s LIMIT 1",
                (job_id, str(current_user["id"])),
            )
            if current_user["role"] != "HIRING_MANAGER" or cur.fetchone() is None:
                raise HTTPException(404, "JD does not exist")
        try:
            match_skills({"skills": []}, jd_data)
        except ValueError as exc:
            raise HTTPException(409, "JD needs valid required_skills/preferred_skills arrays") from exc
        cur.execute(
            "SELECT p.candidate_id, p.full_name, p.email, p.resume_id, p.last_uploaded_at, "
            "s.id, CASE WHEN p.processing_status = 'READY' THEN s.data || jsonb_build_object('extracted_text',s.extracted_text) END FROM recent_rejected_cvs p "
            "LEFT JOIN LATERAL (SELECT id, data, extracted_text FROM structured_cv WHERE resume_id = p.resume_id "
            "ORDER BY revision DESC LIMIT 1) s ON true "
            "WHERE EXISTS (SELECT 1 FROM job_applications a JOIN jobs j ON j.id=a.job_id "
            "WHERE a.resume_id = p.resume_id AND a.recruiter_status = 'REJECT' "
            "AND a.job_id <> %s AND " + source_access + ") "
            "AND NOT EXISTS (SELECT 1 FROM job_applications a WHERE a.candidate_id = p.candidate_id "
            "AND a.job_id = %s) "
            "AND NOT EXISTS (SELECT 1 FROM job_applications a WHERE a.candidate_id = p.candidate_id "
            "AND a.recruiter_status = 'HIRED')",
            (job_id, *scope_params, job_id),
        )
        pool = cur.fetchall()
    items = []
    unscorable = 0
    blocked = 0
    for candidate_id, name, email, resume_id, uploaded_at, parsed_cv_id, cv_data in pool:
        try:
            if isinstance(cv_data, dict) and inspect_cv_security(cv_data).status == "INJECTION":
                blocked += 1
                continue
            if isinstance(cv_data, dict) and cv_data.get("extracted_text"):
                terms = jd_data.get("required_skills", []) + jd_data.get("preferred_skills", [])
                cv_data = {**cv_data, "skills": [term for term in terms if contains(cv_data["extracted_text"], term)]}
            match = match_skills(cv_data, jd_data)
        except ValueError:
            unscorable += 1
            continue
        # Strict threshold: exactly 85 is excluded; callers cannot lower the floor.
        if match["score"] > max(85, min_score):
            items.append(
                {
                    "candidate_id": str(candidate_id),
                    "full_name": name,
                    "email": email,
                    "resume_id": str(resume_id),
                    "structured_cv_id": str(parsed_cv_id),
                    "last_uploaded_at": uploaded_at,
                    **match,
                }
            )
    items.sort(key=lambda item: (-item["score"], item["candidate_id"]))
    return {
        "jd_id": str(jd_id),
        "structured_jd_id": str(parsed_jd_id),
        "min_score": min_score,
        "score_comparison": ">",
        "window": "1 calendar month UTC",
        "eligible_count": len(pool),
        "unscorable_count": unscorable,
        "blocked_count": blocked,
        "total_matches": len(items),
        "items": items[:limit],
        "matching_scope": "skill coverage only; HR review required",
    }
