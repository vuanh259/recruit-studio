from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import HTTPException
from psycopg2.extras import Json

from src.config import get_settings
from src.core.evidence_quality import manager_evidence_warnings
from src.models.schemas import WeightsConfig
from src.services.candidate_identity import injection_candidate_name
from src.services.db_utils import execute, one, rows
from src.services.document_engine import get_document_engine
from src.services.document_processing_pipeline import PARSER_VERSION
from src.services.screening_engine import get_screening_engine

LEGACY_GROUP_BY_CATEGORY = {
    "EXPERIENCE": "relevant_experience",
    "EDUCATION": "education",
    "CERTIFICATION": "certifications",
    "LANGUAGE": "certifications",
}


def tier(score):
    return (
        "unscored" if score is None else "tier-high" if score > 85 else "tier-potential" if score >= 70 else "tier-low"
    )


RECOMMENDATION_TIER = {
    "STRONG_MATCH": "tier-high",
    "INTERVIEW": "tier-interview",
    "REVIEW": "tier-potential",
    "NOT_RECOMMENDED": "tier-low",
}


def tier_for(recommendation, score):
    """Color follows the system's recommendation; older runs without one fall back to the score."""
    if recommendation == "STRONG_MATCH" and score < 85:
        recommendation = "INTERVIEW" if score >= 70 else "REVIEW" if score >= 55 else "NOT_RECOMMENDED"
    elif recommendation == "INTERVIEW" and score < 70:
        recommendation = "REVIEW" if score >= 55 else "NOT_RECOMMENDED"
    elif recommendation == "REVIEW" and score < 55:
        recommendation = "NOT_RECOMMENDED"
    return RECOMMENDATION_TIER.get(recommendation) or tier(score)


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


def weighted_review_policy(policy: str | None) -> bool:
    """Keep saved review rules; a missing policy safely falls back to legacy behavior."""
    return isinstance(policy, str) and (policy == "weighted-contribution" or policy.startswith((
        "hybrid-fit-v14-", "hybrid-fit-v15-", "hybrid-fit-v16-",
        "hybrid-fit-v17-", "hybrid-fit-v18-", "hybrid-fit-v19-", "hybrid-fit-v20-", "hybrid-fit-v21-", "hybrid-fit-v22-", "hybrid-fit-v23-",
    )))


def review_adjusted_score(score: float, criteria: list[dict], version: str | None) -> float:
    """New runs remove rejected contributions; historical runs keep the legacy policy."""
    rejected = [item for item in criteria if item.get("recruiter_review") == "rejected"]
    penalty = (sum(float(item["weight"]) * float(item["score"]) for item in rejected)
               if weighted_review_policy(version) else 6 * len(rejected))
    return round(max(0.0, score - penalty), 2)


def screening_is_stale(run, conn, *, evidence_only=False):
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
    if evidence_only:
        # An engine upgrade does not erase saved CV/JD evidence or HM precedent.
        return False
    if run["scoring_version"].startswith("hybrid-fit-"):
        settings = get_settings()
        from src.services.matching_service import SCORING_VERSION

        confirmed_jd = jd[0]["parser_version"] == "hr-confirmed-v1" and jd[0]["model"] == "human"
        saved = (run.get("explanation") or {}).get("execution_config")
        config_stale = False
        if saved:
            from src.services.matching_persistence import matching_execution_config

            config_stale = saved != matching_execution_config(**{
                key: saved[key] for key in ("document_embeddings", "use_embeddings", "enhance_with_llm", "semantic_threshold")
            })
        return (
            run["scoring_version"] != SCORING_VERSION
            or config_stale
            or (not confirmed_jd and jd[0]["parser_version"] != PARSER_VERSION)
            or (not confirmed_jd and jd[0]["model"] != settings.active_model_name)
            or cv[0]["parser_version"] != PARSER_VERSION
            # The pipeline reuses a current CV snapshot across provider/model
            # changes. Its snapshot ID and parser version determine freshness.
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


def _current_scoring_version():
    from src.services.matching_service import SCORING_VERSION

    return SCORING_VERSION


def hm_gaps_for_criterion(criterion, skill_assessments):
    """Use individual assessed requirements for grouped skill criteria."""
    review = criterion.get("recruiter_review")
    if review == "accepted" or (criterion.get("state") == "match" and review != "rejected"):
        return []
    label = criterion.get("label") or ""
    category = (criterion.get("category") or "").casefold()
    preferred = "ưu tiên" in label.casefold() or category == "preferred"
    required = "bắt buộc" in label.casefold() or category == "skills"
    gaps = [label] if label else []
    if preferred or required:
        for skill in skill_assessments or []:
            if not isinstance(skill, dict) or skill.get("matched") is not False:
                continue
            if (skill.get("required") is not False) == (not preferred) and skill.get("requirement"):
                gaps.append(skill["requirement"])
    return gaps


def hm_warning_labels(criteria, assessments, factors):
    from src.services.manager_decision_insights_service import canonical_skill_name

    risks = {canonical_skill_name(factor) for factor in factors}
    labels = []
    for criterion in criteria:
        group = criterion.get("label") or "Tiêu chí"
        for gap in hm_gaps_for_criterion(criterion, assessments):
            if canonical_skill_name(gap) in risks:
                group_label = group[0].lower() + group[1:]
                label = f"Thiếu {group_label}: {gap}" if gap != group else f"Cần xác minh {group}"
                if label not in labels:
                    labels.append(label)
    return labels


def list_applications_for_job(job_id, status_filter=None, search_query=None, conn=None, current_user=None):
    if job_id is not None:
        one(conn, "SELECT id FROM jobs WHERE id=%s AND deleted_at IS NULL", (str(job_id),), "Job not found")

    where_extra = []
    extra_params = []
    if current_user:
        if current_user.get("role") == "HIRING_MANAGER":
            where_extra.append("a.forwarded_to_manager = true AND a.forwarded_to_user_id=%s")
            extra_params.append(str(current_user["id"]))
        elif current_user.get("role") != "ADMIN":
            where_extra.append("j.recruiter_id=%s")
            extra_params.append(str(current_user["id"]))

    extra_sql = (" AND " + " AND ".join(where_extra)) if where_extra else ""

    data = rows(
        conn,
        f"""
        SELECT a.id AS application_id,a.resume_id,a.candidate_id,c.full_name AS candidate_name,c.email AS candidate_email,
               a.job_id,j.title AS job_title,r.cv_version,r.drive_file_id,r.file_name,r.processing_status AS cv_processing_status,
               r.error_code AS cv_error_code,a.recruiter_status,a.created_at AS applied_at,
               a.forwarded_to_manager,a.forwarded_to_user_id,a.forwarded_by_user_id,a.forwarded_at,
               sender.full_name AS sender_name, sender.email AS sender_email,
               recipient.full_name AS recipient_name, recipient.email AS recipient_email,
               (SELECT d.notes FROM application_deliveries d WHERE d.application_id=a.id
                AND d.recipient_id=a.forwarded_to_user_id ORDER BY d.sent_at DESC,d.id DESC LIMIT 1) AS forwarding_notes,
               (SELECT h.reason FROM application_status_history h WHERE h.application_id=a.id
                ORDER BY h.created_at DESC,h.id DESC LIMIT 1) AS decision_reason,
               a.manager_decision,a.manager_notes,a.manager_reviewed_at,
               feedback.id AS manager_feedback_notification_id,feedback.read_at AS manager_feedback_read_at,
               reviewer.full_name AS manager_reviewer_name,
               s.id AS screening_result_id,s.fit_score,s.scoring_version,s.security_status,coalesce(rv.rejected_reviews,0) AS rejected_reviews,
               coalesce(rv.rejected_contribution,0) AS rejected_contribution,
               latest_cv.security_status AS cv_security_status,
               CASE WHEN r.error_code='INJECTION' OR s.security_status='INJECTION'
                         OR latest_cv.security_status='INJECTION'
                    THEN latest_cv.extracted_text END AS injection_cv_text,
               (s.id IS NOT NULL AND (
                    s.scoring_version IS DISTINCT FROM %s
                    OR s.structured_cv_id IS DISTINCT FROM latest_cv.id
                    OR s.structured_jd_id IS DISTINCT FROM latest_jd.id
                    OR (coalesce(j.weights,'{{}}'::jsonb) <> '{{}}'::jsonb
                        AND ('{{"behavioral_competencies":0}}'::jsonb || s.scoring_config)
                            <> ('{{"behavioral_competencies":0}}'::jsonb || j.weights))
               )) AS screening_stale,
               (s.id IS NOT NULL AND (
                    s.structured_cv_id IS DISTINCT FROM latest_cv.id
                    OR s.structured_jd_id IS DISTINCT FROM latest_jd.id
                    OR (coalesce(j.weights,'{{}}'::jsonb) <> '{{}}'::jsonb
                        AND ('{{"behavioral_competencies":0}}'::jsonb || s.scoring_config)
                            <> ('{{"behavioral_competencies":0}}'::jsonb || j.weights))
               )) AS hm_evidence_stale,
               sc.average_score AS interview_score,
               CASE WHEN sc.answered_questions=0 THEN NULL
                    WHEN sc.answered_questions=sc.total_questions THEN 'completed' ELSE 'in_progress' END AS interview_status,
               cg.candidate_gaps,cg.gap_criteria,s.explanation AS screening_analysis
        FROM job_applications a JOIN candidates c ON c.id=a.candidate_id
        JOIN jobs j ON j.id=a.job_id JOIN candidate_resumes r ON r.id=a.resume_id
        LEFT JOIN users sender ON sender.id=a.forwarded_by_user_id
        LEFT JOIN users recipient ON recipient.id=a.forwarded_to_user_id
        LEFT JOIN manager_feedback_notifications feedback ON feedback.application_id=a.id
            AND feedback.recipient_id=%s AND feedback.reviewed_at=a.manager_reviewed_at
        LEFT JOIN users reviewer ON reviewer.id=feedback.actor_id
        LEFT JOIN LATERAL (SELECT id,fit_score,scoring_version,structured_cv_id,structured_jd_id,scoring_config,explanation,
                           coalesce(explanation->'security'->>'status','CLEAN') AS security_status
                           FROM screening_results WHERE application_id=a.id AND status='COMPLETED'
                           ORDER BY created_at DESC,id DESC LIMIT 1) s ON true
        LEFT JOIN LATERAL (SELECT id,extracted_text,data->'security'->>'status' AS security_status
                           FROM structured_cv WHERE resume_id=a.resume_id
                           ORDER BY revision DESC LIMIT 1) latest_cv ON true
        LEFT JOIN LATERAL (SELECT sj.id FROM jds d JOIN structured_jd sj ON sj.jd_id=d.id WHERE d.job_id=a.job_id
                           ORDER BY d.version DESC,sj.revision DESC LIMIT 1) latest_jd ON true
        LEFT JOIN LATERAL (
            SELECT count(*) FILTER (WHERE latest.review='rejected') AS rejected_reviews,
                   sum(latest.weight*latest.score) FILTER (WHERE latest.review='rejected') AS rejected_contribution
            FROM (
                SELECT DISTINCT ON (cr.criterion_result_id) cr.review,result.weight,result.score
                FROM criterion_reviews cr
                JOIN criterion_results result ON result.id=cr.criterion_result_id
                WHERE result.screening_result_id=s.id
                ORDER BY cr.criterion_result_id,cr.created_at DESC,cr.id DESC
            ) latest
        ) rv ON true
        LEFT JOIN LATERAL (
            SELECT array_agg(c.description) AS candidate_gaps,
                   jsonb_agg(jsonb_build_object('label', c.description, 'category', c.category,
                       'state', CASE WHEN r.outcome='MATCHED' THEN 'match' ELSE 'warn' END,
                       'recruiter_review', cr_rev.review)) AS gap_criteria
            FROM criterion_results r
            JOIN jd_criteria c ON c.id=r.criterion_id
            LEFT JOIN (
                SELECT DISTINCT ON (criterion_result_id) criterion_result_id, review
                FROM criterion_reviews
                ORDER BY criterion_result_id, created_at DESC, id DESC
            ) cr_rev ON cr_rev.criterion_result_id = r.id
            WHERE r.screening_result_id=s.id
              AND ((r.outcome <> 'MATCHED' AND COALESCE(cr_rev.review, '') <> 'accepted')
                   OR COALESCE(cr_rev.review, '') = 'rejected')
        ) cg ON true
        LEFT JOIN interview_scorecards sc ON sc.application_id=a.id
        WHERE a.recruiter_status <> 'WITHDRAWN' AND j.deleted_at IS NULL
          AND (%s::uuid IS NULL OR a.job_id=%s::uuid) AND (%s IS NULL OR a.recruiter_status=%s)
          AND (%s IS NULL OR c.full_name ILIKE %s OR c.email ILIKE %s)
          {extra_sql}
        ORDER BY s.fit_score DESC NULLS LAST,a.created_at DESC,a.id
    """,
        (
            _current_scoring_version(),
            str(current_user["id"]) if current_user else None,
            str(job_id) if job_id is not None else None,
            str(job_id) if job_id is not None else None,
            status_filter if status_filter != "ALL" else None,
            status_filter,
            search_query,
            f"%{search_query}%",
            f"%{search_query}%",
            *extra_params,
        ),
    )
    job_guidelines_cache = {}
    for item in data:
        # Old blocked CVs bypass upload on retry. Recover only the response label,
        # never change candidate identity, stored snapshots, or screening scores.
        cv_security_status = item.pop("cv_security_status", None)
        injection_text = item.pop("injection_cv_text", None)
        if "INJECTION" in (item.get("security_status"), item.get("cv_error_code"), cv_security_status):
            item["candidate_name"] = injection_candidate_name(injection_text or "", item.get("candidate_name"))
        score = float(item["fit_score"]) if item["fit_score"] is not None else None
        rejected = item.pop("rejected_reviews")
        contribution = float(item.pop("rejected_contribution", 0) or 0)
        analysis = item.get("screening_analysis") or {}
        policy = analysis.get("review_policy") if isinstance(analysis, dict) else None
        policy = policy or item.get("scoring_version") or ""
        item["adjusted_score"] = None
        if score is not None:
            penalty = contribution if weighted_review_policy(policy) else rejected * 6
            item["adjusted_score"] = round(max(0, score - penalty), 2)
        analysis = item.get("screening_analysis")
        recommendation = analysis.get("recommendation") if isinstance(analysis, dict) else None
        item["match_tier"] = "INJECTION" if item.get("security_status") == "INJECTION" else tier_for(recommendation, item["adjusted_score"])
        if item["interview_status"] is None:
            item["interview_score"] = None
        jid = str(item["job_id"])
        from src.services.manager_decision_insights_service import get_guidelines_for_job
        job_info = get_guidelines_for_job(
            job_id=jid, conn=conn, current_user=current_user,
            exclude_application_id=item["application_id"], decision_cache=job_guidelines_cache,
        ) if current_user else {"matched_by": "none", "guidelines": None}
        jg = job_info.get("guidelines") if job_info else None
        item["has_hm_rejection_history"] = bool(jg and jg.get("rejected_count", 0) > 0)
        item["hm_rejected_count"] = jg.get("rejected_count", 0) if jg else 0

        raw_gaps = item.pop("candidate_gaps", None)
        gap_criteria = item.pop("gap_criteria", None) or []
        screening_analysis = item.pop("screening_analysis", None)
        assessments = screening_analysis.get("skill_assessments") or [] if isinstance(screening_analysis, dict) else []
        raw_gaps = list(raw_gaps or []) + [
            gap for criterion in gap_criteria for gap in hm_gaps_for_criterion(criterion, assessments)
        ]
        evidence_stale = item.pop("hm_evidence_stale", item.get("screening_stale", False))
        candidate_gaps = [g for g in (raw_gaps or []) if g] if not evidence_stale else []
        from src.services.manager_decision_insights_service import evaluate_candidate_against_hm_history
        hm_risk = evaluate_candidate_against_hm_history(job_info=job_info, candidate_gaps=candidate_gaps)
        item["has_hm_rejection_risk"] = bool(hm_risk.get("has_rejection_risk"))
        item["hm_risk_factors"] = hm_risk.get("matched_risk_factors") or []
        item["hm_risk_labels"] = hm_warning_labels(gap_criteria, assessments, item["hm_risk_factors"])
        item["hm_risk_message"] = hm_risk.get("hr_warning_message") if hm_risk.get("has_rejection_risk") else None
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
        # Behavioral competencies are interview prompts, never part of the CV score.
        if criterion["category"] == "OTHER":
            continue
        if criterion["category"] == "SKILL":
            group = "required_skills" if criterion["required"] else "preferred_projects"
        else:
            group = LEGACY_GROUP_BY_CATEGORY[criterion["category"]]
        groups.setdefault(group, []).append(criterion)
    weights = WeightsConfig.model_validate(job["weights"]).model_dump()
    total = sum(weights[key] for key in groups)
    if total <= 0:
        raise HTTPException(409, "Confirmed criteria must have positive weights")
    from src.models.document import DocumentSecurity
    from src.services.evidence_validator import inspect_document_security
    from src.services.screening_engine import CriterionAssessment, TextEvidenceEngine

    security = inspect_document_security(cv["extracted_text"], prior=DocumentSecurity.model_validate(
        (cv.get("data") or {}).get("security") or {},
    ))
    if security.status == "INJECTION":
        engine = TextEvidenceEngine()  # Never instantiate a provider-backed adapter for blocked CVs.
        assessments = {str(c["id"]): CriterionAssessment(0, "MISSING", [], "INJECTION: CV bị chặn; không gọi LLM.") for c in criteria}
    else:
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
            Json({"method": engine.version, "model": engine.model, "security": security.model_dump(mode="json")}),
            run["id"],
        ),
    )
    return {"screening_result_id": str(run["id"]), "status": "COMPLETED", "fit_score": round(fit, 2),
            "security": security.model_dump(mode="json"), "scoring_mode": "legacy-adapter", "scoring_version": engine.version}


def get_screening_detail(application_id, conn, current_user=None):
    app = one(
        conn,
        "SELECT a.*,c.full_name,c.email,j.title,r.error_code AS cv_error_code "
        "FROM job_applications a JOIN candidates c ON c.id=a.candidate_id "
        "JOIN jobs j ON j.id=a.job_id JOIN candidate_resumes r ON r.id=a.resume_id WHERE a.id=%s",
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
    analysis = run["explanation"] if isinstance(run["explanation"], dict) else {}
    ai_reasons = {
        item.get("label"): item.get("ai_reason")
        for item in analysis.get("criteria") or []
        if isinstance(item, dict) and item.get("ai_reason")
    }
    criterion_metadata = {item.get("label"): item for item in analysis.get("criteria") or [] if isinstance(item, dict)}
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
                "ai_reason": ai_reasons.get(row["description"]),
                "reason_source": criterion_metadata.get(row["description"], {}).get("reason_source"),
                "score_maximum": criterion_metadata.get(row["description"], {}).get("score_maximum"),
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
    adjusted = review_adjusted_score(float(run["fit_score"]), items, analysis.get("review_policy", run["scoring_version"]))
    from src.services.manager_decision_insights_service import (
        canonical_skill_name,
        evaluate_candidate_against_hm_history,
        get_guidelines_for_job,
    )
    hm_info = get_guidelines_for_job(
        job_id=app["job_id"], conn=conn, current_user=current_user, exclude_application_id=application_id,
    ) if current_user else {"matched_by": "none", "guidelines": None}
    # Use current criterion labels and recruiter confirmations, not generated prose.
    stale = screening_is_stale(run, conn)
    skill_assessments = analysis.get("skill_assessments") or []
    evidence_stale = screening_is_stale(run, conn, evidence_only=True) if stale else False
    hm_gaps = [gap for criterion in items for gap in hm_gaps_for_criterion(criterion, skill_assessments)] if not evidence_stale else []
    hm_risk = evaluate_candidate_against_hm_history(job_info=hm_info, candidate_gaps=hm_gaps)
    if evidence_stale:
        hm_risk["hr_warning_message"] = "Kết quả sàng lọc đã cũ. Cần sàng lọc lại trước khi đối chiếu tiền lệ HM."
    elif stale:
        hm_risk["hr_warning_message"] += " Cảnh báo dựa trên bằng chứng đã lưu; cần sàng lọc lại để cập nhật điểm."
    cv = one(conn, "SELECT extracted_text,data->'security'->>'status' AS security_status FROM structured_cv WHERE id=%s",
             (run["structured_cv_id"],))
    candidate_name = app["full_name"]
    if "INJECTION" in ((analysis.get("security") or {}).get("status"), app.get("cv_error_code"), cv.get("security_status")):
        candidate_name = injection_candidate_name(cv["extracted_text"] or "", candidate_name)
    risk_factors = set(hm_risk.get("matched_risk_factors") or [])
    canonical_risk_factors = {canonical_skill_name(f) for f in risk_factors if canonical_skill_name(f)}
    for item_crit in items:
        criterion_gaps = hm_gaps_for_criterion(item_crit, skill_assessments)
        is_risk = any(canonical_skill_name(gap) in canonical_risk_factors for gap in criterion_gaps)
        item_crit["is_hm_rejection_risk"] = is_risk
        item_crit["hm_risk_labels"] = hm_warning_labels([item_crit], skill_assessments, risk_factors)
    hm_risk["risk_labels"] = hm_warning_labels(items, skill_assessments, risk_factors)
    return {
        "application_id": str(application_id),
        "screening_result_id": str(run["id"]),
        "scoring_version": run["scoring_version"],
        "scoring_config": run["scoring_config"],
        "screening_stale": stale,
        "candidate_name": candidate_name,
        "candidate_email": app["email"],
        "job_title": app["title"],
        "fit_score": run["fit_score"],
        "score_maximum": analysis.get("score_maximum"),
        "score_status": analysis.get("score_status", "complete"),
        "narrative_status": analysis.get("narrative_status", "not_requested"),
        "narrative_warnings": analysis.get("narrative_warnings") or [],
        "review_policy": analysis.get("review_policy", "weighted-contribution" if weighted_review_policy(run["scoring_version"]) else "legacy-fixed-6"),
        "adjusted_score": adjusted,
        "match_tier": "INJECTION" if (analysis.get("security") or {}).get("status") == "INJECTION" else tier_for(analysis.get("recommendation"), adjusted),
        "security": analysis.get("security") or {"status": "CLEAN", "reasons": []},
        "security_status": (analysis.get("security") or {}).get("status", "CLEAN"),
        "recruiter_status": app["recruiter_status"],
        "decision_reason": (rows(
            conn,
            "SELECT reason FROM application_status_history WHERE application_id=%s ORDER BY created_at DESC, id DESC LIMIT 1",
            (str(application_id),),
        ) or [{}])[0].get("reason"),
        "forwarded_to_manager": app.get("forwarded_to_manager", False),
        "manager_decision": app.get("manager_decision", "PENDING"),
        "manager_notes": app.get("manager_notes"),
        "manager_reviewed_at": app.get("manager_reviewed_at"),
        "criteria": items,
        "cv_text": cv["extracted_text"],
        "jd_body": one(conn, "SELECT content FROM jds WHERE id=%s", (run["jd_id"],))["content"],
        "gaps": analysis.get("gaps") or [i["label"] for i in items if i["state"] != "match"],
        "strengths": analysis.get("strengths") or [i["label"] for i in items if i["state"] == "match"],
        "explanation": analysis.get("explanation") if isinstance(analysis.get("explanation"), str) else None,
        "recommendation": analysis.get("recommendation"),
        "required_skills_coverage": analysis.get("required_skills_coverage"),
        "skill_assessments": analysis.get("skill_assessments") or [],
        "seniority_level": analysis.get("seniority_level"),
        "overall_narrative": analysis.get("overall_narrative"),
        "hm_rejection_risk": hm_risk,
        "hm_learned_guidelines": hm_info,
        "manager_rejection_reasons": app.get("manager_rejection_reasons") or [],
        "manager_rationale": app.get('manager_rationale') or {},
        "manager_evidence_warnings": manager_evidence_warnings(app.get('manager_rationale')),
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
    reason = payload.reason.strip()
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
            reason,
            payload.reason_category,
        ),
    )
    return {
        "application_id": str(application_id),
        "old_status": app["recruiter_status"],
        "new_status": payload.status,
        "reason": reason,
        "reason_category": payload.reason_category,
        "updated_at": event["created_at"],
    }


def forward_application_to_manager(application_id, payload, conn, actor_id):
    app = one(
        conn, "SELECT * FROM job_applications WHERE id=%s FOR UPDATE", (str(application_id),), "Application not found"
    )
    job = one(conn, "SELECT recruiter_id,hiring_manager_id FROM jobs WHERE id=%s", (app["job_id"],))
    actor_user = one(conn, "SELECT role FROM users WHERE id=%s AND is_active=true", (str(actor_id),))
    if job["recruiter_id"] is None:
        execute(conn, "UPDATE jobs SET recruiter_id=%s WHERE id=%s", (str(actor_id), app["job_id"]))
    elif actor_user["role"] != "ADMIN" and str(job["recruiter_id"]) != str(actor_id):
        raise HTTPException(403, "Chỉ HR sở hữu JD được gửi hồ sơ")
    recipient = job["hiring_manager_id"]
    if not recipient:
        raise HTTPException(409, "Hãy cấu hình ID Hiring Manager trong JD trước khi gửi")
    recipient_user = one(
        conn,
        "SELECT id, full_name, email FROM users WHERE id=%s AND is_active=true AND role IN ('RECRUITER','HIRING_MANAGER','ADMIN')",
        (recipient,),
        "Người nhận không còn hoạt động",
    )
    note_text = (payload.notes or "").strip()
    same_recipient = app.get("forwarded_to_manager") and app.get("forwarded_to_user_id") == recipient
    execute(
        conn,
        "UPDATE job_applications SET forwarded_to_manager=true, forwarded_to_user_id=%s, "
        "forwarded_by_user_id=%s, forwarded_at=now(), "
        "manager_decision=CASE WHEN %s THEN manager_decision ELSE 'PENDING' END, "
        "manager_notes=CASE WHEN %s THEN manager_notes ELSE NULL END, "
        "manager_reviewed_at=CASE WHEN %s THEN manager_reviewed_at ELSE NULL END, "
        "manager_rejection_reasons=CASE WHEN %s THEN manager_rejection_reasons ELSE '[]'::jsonb END, "
        "manager_rationale=CASE WHEN %s THEN manager_rationale ELSE '{}'::jsonb END WHERE id=%s",
        (recipient, actor_id, same_recipient, same_recipient, same_recipient, same_recipient, same_recipient, str(application_id)),
    )
    execute(
        conn,
        "INSERT INTO application_deliveries(application_id,sender_id,recipient_id,notes) VALUES (%s,%s,%s,%s)",
        (str(application_id), actor_id, recipient, note_text or None),
    )
    event = one(
        conn,
        "INSERT INTO application_status_history(application_id,actor_id,old_status,new_status,reason,reason_category) "
        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING created_at",
        (
            str(application_id),
            actor_id,
            app["recruiter_status"],
            app["recruiter_status"],
            f"Đã chuyển tiếp cho Hiring Manager. Ghi chú: {note_text or 'Không có'}",
            "OTHER",
        ),
    )
    return {
        "application_id": str(application_id),
        "forwarded_to_manager": True,
        "forwarded_to_user_id": str(recipient),
        "recipient_name": recipient_user.get("full_name") or "",
        "recipient_email": recipient_user.get("email") or "",
        "forwarding_notes": note_text,
        "forwarded_by_user_id": str(actor_id),
        "forwarded_at": event["created_at"],
        "manager_notes": app.get("manager_notes") if same_recipient else None,
        "updated_at": event["created_at"],
    }


def submit_manager_decision(application_id, payload, conn, actor_id):
    app = one(
        conn, "SELECT * FROM job_applications WHERE id=%s FOR UPDATE", (str(application_id),), "Application not found"
    )
    actor = one(conn, "SELECT role FROM users WHERE id=%s AND is_active=true", (str(actor_id),))
    if (
        (actor["role"] != "HIRING_MANAGER" and actor["role"] != "ADMIN")
        or not app["forwarded_to_manager"]
        or (actor["role"] != "ADMIN" and str(app.get("forwarded_to_user_id")) != str(actor_id))
    ):
        raise HTTPException(403, "Hồ sơ này chưa được gửi cho bạn")
    from src.services.decision_evidence import verified_manager_rationale

    rationale = verified_manager_rationale(application_id, app, getattr(payload, 'rationale', None), conn)
    evidence_warnings = manager_evidence_warnings(rationale)
    now_ts = datetime.now(UTC)
    note_text = (payload.notes or rationale.get('assessment') or "").strip()
    new_recruiter_status = (
        "SHORTLIST"
        if payload.decision == "ACCEPTED"
        else ("REJECT" if payload.decision == "REJECTED" else app["recruiter_status"])
    )
    from src.models.schemas import ManagerRejectionReason
    from src.services.evidence_validator import evidence_exists_in_source

    rejection_reasons = []
    for raw in getattr(payload, "rejection_reasons", None) or []:
        r = ManagerRejectionReason.model_validate(raw.model_dump() if hasattr(raw, "model_dump") else raw)
        if not r.confirmed or r.evidence_source == "LEGACY":
            raise HTTPException(422, "HM cần chọn nguồn bằng chứng và xác nhận đã đối chiếu tiêu chí")
        r.evidence_verified = False
        r.source_cv_id = None
        if r.evidence_source == "CV":
            run = latest_run(application_id, conn)
            source = one(conn, "SELECT extracted_text FROM structured_cv WHERE id=%s AND resume_id=%s",
                         (run["structured_cv_id"], app["resume_id"]), "Không tìm thấy nguồn CV của hồ sơ")
            if not evidence_exists_in_source(r.evidence, source["extracted_text"]):
                raise HTTPException(422, "Trích dẫn không xuất hiện trong CV hiện tại. Hãy lấy lại nguyên văn từ CV.")
            r.evidence_verified = True
            r.source_cv_id = UUID(str(run["structured_cv_id"]))
        rejection_reasons.append(r)
    reason_audit = "; ".join(f"{r.subject} [{r.evidence_source}]: {r.evidence}" for r in rejection_reasons)

    execute(
        conn,
        "UPDATE job_applications SET manager_decision=%s, manager_notes=%s, manager_reviewed_at=%s, recruiter_status=%s, "
        "manager_rationale=%s,manager_rejection_reasons=%s WHERE id=%s",
        (payload.decision, note_text if note_text else None, now_ts, new_recruiter_status,
         Json(rationale), Json([r.model_dump(mode="json") for r in rejection_reasons]), str(application_id)),
    )
    event = one(
        conn,
        "INSERT INTO application_status_history(application_id,actor_id,old_status,new_status,reason,reason_category,decision_context) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING created_at",
        (
            str(application_id),
            actor_id,
            app["recruiter_status"],
            new_recruiter_status,
            f"Hiring Manager quyết định: {payload.decision}. Ghi chú: {note_text or 'Không có'}"
            + (f". Lý do đã xác minh: {reason_audit}" if reason_audit else ""),
            "INTERVIEW_SCORE" if payload.decision == "ACCEPTED" else "OTHER",
            Json({'rationale': rationale, 'evidence_warnings': evidence_warnings}),
        ),
    )
    if payload.decision in ("ACCEPTED", "REJECTED") and app.get("job_id"):
        execute(
            conn,
            "INSERT INTO manager_feedback_notifications(application_id,reviewed_at,recipient_id,actor_id) "
            "SELECT %s,%s,u.id,%s FROM users u JOIN jobs j ON j.id=%s "
            "WHERE u.account_status='ACTIVE' AND (u.role = 'ADMIN' OR u.id=j.recruiter_id) "
            "AND u.id<>%s ON CONFLICT (application_id,reviewed_at,recipient_id) DO NOTHING",
            (str(application_id), now_ts, str(actor_id), str(app["job_id"]), str(actor_id)),
        )
    return {
        "application_id": str(application_id),
        "decision": payload.decision,
        "manager_decision": payload.decision,
        "notes": note_text or None,
        "manager_notes": note_text or None,
        "reviewed_at": event["created_at"],
        "manager_reviewed_at": event["created_at"],
        "recruiter_status": new_recruiter_status,
        "manager_rationale": rationale,
        "evidence_warnings": evidence_warnings,
    }


def mark_manager_feedback_read(application_id, notification_id, conn, user_id):
    feedback = one(
        conn,
        "SELECT n.id,n.read_at,n.reviewed_at,a.manager_reviewed_at,a.manager_decision "
        "FROM manager_feedback_notifications n JOIN job_applications a ON a.id=n.application_id "
        "WHERE n.id=%s AND n.application_id=%s AND n.recipient_id=%s FOR UPDATE OF n",
        (str(notification_id), str(application_id), str(user_id)),
        "Không tìm thấy thông báo này.",
    )
    if feedback["reviewed_at"] != feedback["manager_reviewed_at"] or feedback["manager_decision"] not in ("ACCEPTED", "REJECTED"):
        raise HTTPException(409, "Phản hồi đã thay đổi. Hãy tải lại danh sách hồ sơ.")
    if feedback["read_at"] is None:
        feedback["read_at"] = one(
            conn,
            "UPDATE manager_feedback_notifications SET read_at=now() WHERE id=%s RETURNING read_at",
            (str(notification_id),),
        )["read_at"]
    return {"application_id": str(application_id), "notification_id": str(notification_id), "read_at": feedback["read_at"]}
