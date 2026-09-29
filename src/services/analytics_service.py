from src.services.db_utils import one, rows


def get_campaign_analytics(job_id, conn):
    funnel = one(conn, "SELECT * FROM campaign_funnel_metrics WHERE job_id=%s", (str(job_id),), "Job not found")
    reasons = rows(
        conn,
        """
        SELECT coalesce(h.reason_category,'OTHER') AS category,count(*)::int AS count
        FROM job_applications a
        JOIN LATERAL (SELECT reason_category FROM application_status_history
                      WHERE application_id=a.id AND new_status='REJECT' ORDER BY created_at DESC,id DESC LIMIT 1) h ON true
        WHERE a.job_id=%s AND a.recruiter_status='REJECT'
        GROUP BY coalesce(h.reason_category,'OTHER') ORDER BY count(*) DESC
    """,
        (str(job_id),),
    )
    total = sum(row["count"] for row in reasons)
    for row in reasons:
        row["percentage"] = round(row["count"] * 100 / total, 2)
    return {"job_id": str(job_id), "job_title": funnel["job_title"], "funnel": funnel, "rejection_reasons": reasons}
