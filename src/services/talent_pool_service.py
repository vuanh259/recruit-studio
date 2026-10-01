from src.services.db_utils import one, rows


def list_talent_pool(search_query=None, conn=None, current_user=None):
    where_clauses = ["(%s IS NULL OR c.full_name ILIKE %s OR c.email ILIKE %s)"]
    params = [search_query, f"%{search_query}%", f"%{search_query}%"]
    if current_user and current_user.get("org_id"):
        where_clauses.append("(c.org_id = %s OR c.org_id IS NULL)")
        params.append(str(current_user["org_id"]))
    where_sql = " AND ".join(where_clauses)
    data = rows(
        conn,
        f"""
        SELECT c.id,c.full_name,c.email,r.id AS resume_id,r.last_uploaded_at,j.title,
               coalesce(s.data->'skills','[]'::jsonb) AS skills
        FROM candidates c JOIN candidate_resumes r ON r.id=c.current_resume_id
        JOIN LATERAL (SELECT job_id FROM job_applications WHERE candidate_id=c.id AND recruiter_status='REJECT'
                      ORDER BY created_at DESC,id DESC LIMIT 1) a ON true
        JOIN jobs j ON j.id=a.job_id
        LEFT JOIN LATERAL (SELECT data FROM structured_cv WHERE resume_id=r.id ORDER BY revision DESC LIMIT 1) s ON true
        WHERE {where_sql}
        ORDER BY r.last_uploaded_at DESC,c.id
    """,
        tuple(params),
    )
    return [
        {
            "id": str(row["id"]),
            "candidate_id": row["id"],
            "resume_id": row["resume_id"],
            "name": row["full_name"],
            "email": row["email"],
            "skills": ", ".join(skill if isinstance(skill, str) else skill.get("name", "") for skill in row["skills"]),
            "previous_role": row["title"],
            "last_applied": row["last_uploaded_at"].isoformat(),
            "outcome": "REJECT",
        }
        for row in data
    ]


def attach_resume(job_id, resume_id, conn):
    job = one(conn, "SELECT status, org_id FROM jobs WHERE id=%s FOR SHARE", (str(job_id),), "Job not found")
    from fastapi import HTTPException

    if job["status"] != "OPEN":
        raise HTTPException(409, "Job is not open")
    resume = one(conn, "SELECT candidate_id FROM candidate_resumes WHERE id=%s", (str(resume_id),), "CV not found")
    one(conn, "SELECT id FROM candidates WHERE id=%s FOR UPDATE", (resume["candidate_id"],))
    existing = rows(
        conn,
        "SELECT id FROM job_applications WHERE candidate_id=%s AND job_id=%s AND resume_id=%s",
        (resume["candidate_id"], str(job_id), str(resume_id)),
    )
    if existing:
        return {"application_id": str(existing[0]["id"]), "reused": True}
    app = one(
        conn,
        "INSERT INTO job_applications(candidate_id,job_id,resume_id,org_id) VALUES (%s,%s,%s,%s) RETURNING id",
        (resume["candidate_id"], str(job_id), str(resume_id), job.get("org_id")),
    )
    return {"application_id": str(app["id"]), "reused": False}
