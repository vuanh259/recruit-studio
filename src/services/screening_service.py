from uuid import uuid4

from fastapi import HTTPException
from psycopg2.extras import Json

from src.config import get_settings
from src.services.db_utils import execute, one, rows
from src.services.document_engine import get_document_engine
from src.services.document_processing_pipeline import PARSER_VERSION
from src.services.screening_engine import get_screening_engine


def tier(score):
    return (
        "unscored" if score is None else "tier-high" if score > 85 else "tier-potential" if score >= 70 else "tier-low"
    )


def latest_run(application_id, conn):
    return one(
        conn,
        "SELECT * FROM screening_results WHERE application_id=%s AND status='COMPLETED' "
        "ORDER BY created_at DESC,id DESC LIMIT 1",
        (str(application_id),),
        "Application has no completed screening",
    )


def adjustments(run_id, conn):
    return rows(
        conn,
        "SELECT DISTINCT ON (r.criterion_result_id) r.* FROM criterion_reviews r "
        "JOIN criterion_results c ON c.id=r.criterion_result_id WHERE c.screening_result_id=%s "
        "ORDER BY r.criterion_result_id,r.created_at DESC,r.id DESC",
        (str(run_id),),
    )


def screening_is_stale(run, conn):
    current = one(conn, "SELECT weights FROM jobs WHERE id=%s", (run["job_id"],))
    jd = rows(
        conn,
        "SELECT s.id,s.parser_version,s.model FROM jds d LEFT JOIN LATERAL ("
        "SELECT id,parser_version,model FROM structured_jd WHERE jd_id=d.id "
        "ORDER BY revision DESC LIMIT 1) s ON true WHERE d.job_id=%s ORDER BY d.version DESC LIMIT 1",
        (run["job_id"],),
    )
    cv = rows(
        conn, "SELECT id,parser_version,model FROM structured_cv WHERE resume_id=%s ORDER BY revision DESC LIMIT 1", (run["resume_id"],)
    )
    common_stale = (
        not jd
        or str(jd[0]["id"]) != str(run["structured_jd_id"])
        or not cv
        or str(cv[0]["id"]) != str(run["structured_cv_id"])
        or current["weights"] != run["scoring_config"]
    )
    if common_stale:
        return True
    if run["scoring_version"].startswith("hybrid-fit-"):
        settings = get_settings()
        from src.services.matching_service import SCORING_VERSION

        return (
            run["scoring_version"] != SCORING_VERSION
            or
            jd[0]["parser_version"] != PARSER_VERSION
            or jd[0]["model"] != settings.active_model_name
            or cv[0]["parser_version"] != PARSER_VERSION
            or cv[0]["model"] != settings.active_model_name
        )
    engine = get_screening_engine()
    parser = get_document_engine()
    return (
        run["scoring_version"] != engine.version
        or run["analyzer_model"] != engine.model
        or run["prompt_version"] != engine.prompt_version
        or cv[0]["parser_version"] != parser.version
        or cv[0]["model"] != parser.model
    )


def list_applications_for_job(job_id, status_filter=None, search_query=None, conn=None):
    if job_id is not None:
        one(conn, "SELECT id FROM jobs WHERE id=%s", (str(job_id),), "Job not found")
    data = rows(
        conn,
        """
        SELECT a.id AS application_id,a.resume_id,a.candidate_id,c.full_name AS candidate_name,c.email AS candidate_email,
               a.job_id,j.title AS job_title,r.cv_version,r.drive_file_id,r.file_name,r.processing_status AS cv_processing_status,
               r.error_code AS cv_error_code,a.recruiter_status,a.created_at AS applied_at,
               s.id AS screening_result_id,s.fit_score,s.scoring_version,coalesce(rv.rejected_reviews,0) AS rejected_reviews,
               sc.average_score AS interview_score,
               CASE WHEN sc.answered_questions=0 THEN NULL
                    WHEN sc.answered_questions=sc.total_questions THEN 'completed' ELSE 'in_progress' END AS interview_status
        FROM job_applications a JOIN candidates c ON c.id=a.candidate_id
        JOIN jobs j ON j.id=a.job_id JOIN candidate_resumes r ON r.id=a.resume_id
        LEFT JOIN LATERAL (SELECT id,fit_score,scoring_version FROM screening_results WHERE application_id=a.id AND status='COMPLETED'
                           ORDER BY created_at DESC,id DESC LIMIT 1) s ON true
        LEFT JOIN LATERAL (
            SELECT count(*) FILTER (WHERE latest.review='rejected') AS rejected_reviews
            FROM (
                SELECT DISTINCT ON (cr.criterion_result_id) cr.review
                FROM criterion_reviews cr
                JOIN criterion_results result ON result.id=cr.criterion_result_id
                WHERE result.screening_result_id=s.id
                ORDER BY cr.criterion_result_id,cr.created_at DESC,cr.id DESC
            ) latest
        ) rv ON true
        LEFT JOIN interview_scorecards sc ON sc.application_id=a.id
        WHERE a.recruiter_status <> 'WITHDRAWN'
          AND (%s::uuid IS NULL OR a.job_id=%s::uuid) AND (%s IS NULL OR a.recruiter_status=%s)
          AND (%s IS NULL OR c.full_name ILIKE %s OR c.email ILIKE %s)
        ORDER BY s.fit_score DESC NULLS LAST,a.created_at DESC,a.id
    """,
        (
            str(job_id) if job_id is not None else None,
            str(job_id) if job_id is not None else None,
            status_filter if status_filter != "ALL" else None,
            status_filter,
            search_query,
            f"%{search_query}%",
            f"%{search_query}%",
        ),
    )
    for item in data:
        score = float(item["fit_score"]) if item["fit_score"] is not None else None
        rejected = item.pop("rejected_reviews")
        item["adjusted_score"] = max(0, score - rejected * 6) if score is not None else None
        item["match_tier"] = tier(item["adjusted_score"])
        if item["interview_status"] is None:
            item["interview_score"] = None
    data.sort(
        key=lambda item: (item["adjusted_score"] is None, -(item["adjusted_score"] or 0), str(item["application_id"]))
    )
    return data


def run_screening(application_id, conn, run_key=None):
    app = one(
        conn, "SELECT * FROM job_applications WHERE id=%s FOR UPDATE", (str(application_id),), "Application not found"
    )
    run_key = str(run_key or uuid4())
    existing = rows(conn, "SELECT id,application_id,status FROM screening_results WHERE run_key=%s", (run_key,))
    if existing:
        if str(existing[0]["application_id"]) != str(application_id):
            raise HTTPException(409, "Run key belongs to another application")
        return {"screening_result_id": str(existing[0]["id"]), "status": existing[0]["status"]}
    job = one(conn, "SELECT * FROM jobs WHERE id=%s FOR SHARE", (app["job_id"],))
    if job["status"] != "OPEN":
        raise HTTPException(409, "Job is not open")
    cv = rows(
        conn,
        "SELECT s.* FROM structured_cv s JOIN candidate_resumes r ON r.id=s.resume_id "
        "WHERE s.resume_id=%s AND r.processing_status='READY' ORDER BY s.revision DESC LIMIT 1",
        (app["resume_id"],),
    )
    jd = rows(
        conn,
        "SELECT s.*,d.id AS source_jd_id FROM jds d JOIN structured_jd s ON s.jd_id=d.id "
        "WHERE d.job_id=%s AND d.version=(SELECT max(version) FROM jds WHERE job_id=%s) "
        "ORDER BY s.revision DESC LIMIT 1",
        (app["job_id"], app["job_id"]),
    )
    if not cv or not jd:
        raise HTTPException(409, "Process CV and confirm criteria for the latest JD before screening")
    cv, jd = cv[0], jd[0]
    criteria = rows(conn, "SELECT * FROM jd_criteria WHERE structured_jd_id=%s ORDER BY id", (jd["id"],))
    groups = {}
    for criterion in criteria:
        group = (
            "required_skills"
            if criterion["category"] == "SKILL" and criterion["required"]
            else (
                "preferred_projects"
                if criterion["category"] == "SKILL"
                else "relevant_experience"
                if criterion["category"] == "EXPERIENCE"
                else "education"
            )
        )
        groups.setdefault(group, []).append(criterion)
    weights = job["weights"]
    total = sum(weights[key] for key in groups)
    if total <= 0:
        raise HTTPException(409, "Confirmed criteria must have positive weights")
    engine = get_screening_engine()
    assessments = engine.assess_all(cv, jd, criteria, weights)
    if set(assessments) != {str(c["id"]) for c in criteria}:
        raise HTTPException(502, "Matching engine returned an incomplete criterion set")
    for assessment in assessments.values():
        assessment.validate()
    run = one(
        conn,
        "INSERT INTO screening_results(application_id,resume_id,job_id,jd_id,structured_cv_id,structured_jd_id,"
        "run_key,status,scoring_version,scoring_config,analyzer_model,prompt_version) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,'RUNNING',%s,%s,%s,%s) RETURNING id",
        (str(application_id), app["resume_id"], app["job_id"], jd["jd_id"], cv["id"], jd["id"], run_key, engine.version, Json(weights), engine.model, engine.prompt_version),
    )
    fit = 0
    for group, entries in groups.items():
        weight = weights[group] / total / len(entries)
        for criterion in entries:
            assessment = assessments[str(criterion["id"])]
            score = assessment.score
            fit += score * weight
            execute(
                conn,
                "INSERT INTO criterion_results(screening_result_id,structured_jd_id,criterion_id,outcome,score,weight,evidence,explanation) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    run["id"],
                    jd["id"],
                    criterion["id"],
                    assessment.outcome,
                    score,
                    weight,
                    Json(assessment.evidence),
                    assessment.explanation,
                ),
            )
    execute(
        conn,
        "UPDATE screening_results SET status='COMPLETED',fit_score=%s,completed_at=now(),explanation=%s WHERE id=%s",
        (
            round(fit, 2),
            Json({"method": engine.version, "model": engine.model}),
            run["id"],
        ),
    )
    return {"screening_result_id": str(run["id"]), "status": "COMPLETED", "fit_score": round(fit, 2)}


def get_screening_detail(application_id, conn):
    app = one(
        conn,
        "SELECT a.*,c.full_name,c.email,j.title FROM job_applications a JOIN candidates c ON c.id=a.candidate_id "
        "JOIN jobs j ON j.id=a.job_id WHERE a.id=%s",
        (str(application_id),),
        "Application not found",
    )
    run = latest_run(application_id, conn)
    reviews = {str(row["criterion_result_id"]): row for row in adjustments(run["id"], conn)}
    criteria = rows(
        conn,
        "SELECT r.*,c.description,c.category FROM criterion_results r JOIN jd_criteria c ON c.id=r.criterion_id "
        "WHERE r.screening_result_id=%s ORDER BY r.id",
        (run["id"],),
    )
    items = []
    for row in criteria:
        review = reviews.get(str(row["id"]), {})
        evidence = row["evidence"][0] if row["evidence"] else {}
        items.append(
            {
                "key": str(row["id"]),
                "label": row["description"],
                "category": row["category"],
                "state": "unknown" if row["outcome"] == "UNKNOWN" else "match" if row["outcome"] == "MATCHED" else "warn" if row["outcome"] == "PARTIAL" else "err",
                "weight": row["weight"],
                "score": row["score"],
                "quote": evidence.get("quote"),
                "locator": str(evidence.get("line") or evidence.get("page") or evidence.get("section") or ""),
                "recruiter_review": review.get("review"),
                "review_note": review.get("note"),
                "explanation": row.get("explanation"),
                "requirement": evidence.get("requirement"),
                "candidate_skill": evidence.get("candidate_skill"),
                "evidence": [
                    {
                        "quote": item.get("quote"),
                        "locator": str(item.get("line") or item.get("page") or item.get("section") or ""),
                        "page": item.get("page"),
                        "section": item.get("section"),
                        "confidence": item.get("confidence"),
                        "requirement": item.get("requirement"),
                        "candidate_skill": item.get("candidate_skill"),
                    }
                    for item in (row["evidence"] or [])
                    if isinstance(item, dict)
                ],
            }
        )
    adjusted = max(0, float(run["fit_score"]) - 6 * sum(row["review"] == "rejected" for row in reviews.values()))
    analysis = run["explanation"] if isinstance(run["explanation"], dict) else {}
    return {
        "application_id": str(application_id),
        "screening_result_id": str(run["id"]),
        "scoring_version": run["scoring_version"],
        "scoring_config": run["scoring_config"],
        "screening_stale": screening_is_stale(run, conn),
        "candidate_name": app["full_name"],
        "candidate_email": app["email"],
        "job_title": app["title"],
        "fit_score": run["fit_score"],
        "adjusted_score": adjusted,
        "match_tier": tier(adjusted),
        "recruiter_status": app["recruiter_status"],
        "criteria": items,
        "cv_text": one(conn, "SELECT extracted_text FROM structured_cv WHERE id=%s", (run["structured_cv_id"],))[
            "extracted_text"
        ],
        "jd_body": one(conn, "SELECT content FROM jds WHERE id=%s", (run["jd_id"],))["content"],
        "gaps": analysis.get("gaps") or [i["label"] for i in items if i["state"] != "match"],
        "strengths": analysis.get("strengths") or [i["label"] for i in items if i["state"] == "match"],
        "explanation": analysis.get("explanation") if isinstance(analysis.get("explanation"), str) else None,
        "recommendation": analysis.get("recommendation"),
        "required_skills_coverage": analysis.get("required_skills_coverage"),
        "skill_assessments": analysis.get("skill_assessments") or [],
        "seniority_level": analysis.get("seniority_level"),
        "behavioral_coverage": analysis.get("behavioral_coverage"),
        "overall_narrative": analysis.get("overall_narrative"),
    }


def review_criterion(application_id, criterion_key, review, note, conn, actor_id):
    one(conn, "SELECT id FROM job_applications WHERE id=%s FOR UPDATE", (str(application_id),), "Application not found")
    run = latest_run(application_id, conn)
    criterion = one(
        conn,
        "SELECT id FROM criterion_results WHERE id::text=%s AND screening_result_id=%s",
        (criterion_key, run["id"]),
        "Criterion does not belong to the current screening",
    )
    if review not in ("accepted", "rejected"):
        raise HTTPException(422, "Invalid review")
    before = next((r for r in adjustments(run["id"], conn) if str(r["criterion_result_id"]) == criterion_key), {})
    event = one(
        conn,
        "INSERT INTO criterion_reviews(criterion_result_id,reviewer_id,review,note) VALUES (%s,%s,%s,%s) RETURNING created_at",
        (criterion["id"], actor_id, review, note),
    )
    execute(
        conn,
        "INSERT INTO verification_history(screening_result_id,reviewer_id,before_value,after_value,reason) VALUES (%s,%s,%s,%s,%s)",
        (
            run["id"],
            actor_id,
            Json({"criterion_key": criterion_key, "review": before.get("review")}),
            Json({"criterion_key": criterion_key, "review": review, "note": note}),
            note or review,
        ),
    )
    detail = get_screening_detail(application_id, conn)
    return {
        "application_id": str(application_id),
        "criterion_key": criterion_key,
        "review": review,
        "note": note,
        "original_score": run["fit_score"],
        "adjusted_score": detail["adjusted_score"],
        "updated_at": event["created_at"],
    }


def update_application_decision(application_id, payload, conn, actor_id):
    app = one(
        conn, "SELECT * FROM job_applications WHERE id=%s FOR UPDATE", (str(application_id),), "Application not found"
    )
    if not payload.reason.strip():
        raise HTTPException(422, "Reason cannot be blank")
    execute(conn, "UPDATE job_applications SET recruiter_status=%s WHERE id=%s", (payload.status, str(application_id)))
    event = one(
        conn,
        "INSERT INTO application_status_history(application_id,actor_id,old_status,new_status,reason,reason_category) "
        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING created_at",
        (
            str(application_id),
            actor_id,
            app["recruiter_status"],
            payload.status,
            payload.reason,
            payload.reason_category,
        ),
    )
    return {
        "application_id": str(application_id),
        "old_status": app["recruiter_status"],
        "new_status": payload.status,
        "reason": payload.reason,
        "reason_category": payload.reason_category,
        "updated_at": event["created_at"],
    }
