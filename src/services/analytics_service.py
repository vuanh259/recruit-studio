from src.services.db_utils import one, rows


def get_campaign_analytics(job_id, conn, current_user=None):
    manager_scope = current_user and current_user.get("role") == "HIRING_MANAGER"
    application_scope = (
        " AND a.forwarded_to_manager=true AND a.forwarded_to_user_id=%s" if manager_scope else ""
    )
    scope_params = (str(current_user["id"]),) if manager_scope else ()
    funnel = one(
        conn,
        f"""
        SELECT j.id AS job_id, j.title AS job_title,
               count(DISTINCT a.id)::int AS total_applications,
               count(DISTINCT a.id) FILTER (WHERE a.recruiter_status <> 'PENDING')::int AS screened_count,
               count(DISTINCT a.id) FILTER (WHERE a.recruiter_status = 'SHORTLIST')::int AS approved_count,
               count(DISTINCT a.id) FILTER (WHERE e.score IS NOT NULL)::int AS interviewed_count,
               count(DISTINCT a.id) FILTER (
                   WHERE a.recruiter_status = 'SHORTLIST'
                     AND sc.average_score >= 4.0 AND sc.answered_questions > 0
                     AND sc.answered_questions = (
                         SELECT count(*) FROM interview_evaluations completed
                         WHERE completed.application_id = a.id
                     )
               )::int AS offer_ready_count
        FROM jobs j
        LEFT JOIN job_applications a ON a.job_id=j.id{application_scope}
        LEFT JOIN interview_evaluations e ON e.application_id=a.id
        LEFT JOIN interview_scorecards sc ON sc.application_id=a.id
        WHERE j.id=%s
        GROUP BY j.id,j.title
        """,
        (*scope_params, str(job_id)),
        "Job not found",
    )
    reason_scope = " AND a.forwarded_to_manager=true AND a.forwarded_to_user_id=%s" if manager_scope else ""
    reasons = rows(
        conn,
        """
        SELECT coalesce(h.reason_category,'OTHER') AS category,count(*)::int AS count
        FROM job_applications a
        JOIN LATERAL (SELECT reason_category FROM application_status_history
                      WHERE application_id=a.id AND new_status='REJECT' ORDER BY created_at DESC,id DESC LIMIT 1) h ON true
        WHERE a.job_id=%s AND a.recruiter_status='REJECT'""" + reason_scope + """
        GROUP BY coalesce(h.reason_category,'OTHER') ORDER BY count(*) DESC
    """,
        (str(job_id), str(current_user["id"])) if manager_scope else (str(job_id),),
    )
    total = sum(row["count"] for row in reasons)
    for row in reasons:
        row["percentage"] = round(row["count"] * 100 / total, 2)
    return {"job_id": str(job_id), "job_title": funnel["job_title"], "funnel": funnel, "rejection_reasons": reasons}
