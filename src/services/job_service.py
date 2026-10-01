import re

from fastapi import HTTPException
from psycopg2.extras import Json

from src.models.schemas import JDAnalysisResponse, JobResponse, WeightsConfig
from src.services.db_utils import execute, one, rows

JOB_QUERY = """
SELECT j.*, d.id AS jd_id, d.version AS jd_version, coalesce(d.content, '') AS body,
 o.name AS org_name, hm.full_name AS hiring_manager_name,
 (SELECT count(*) FROM job_applications a WHERE a.job_id=j.id) AS total_applications,
 (SELECT count(*) FROM job_applications a WHERE a.job_id=j.id AND a.recruiter_status IN ('PENDING','REVIEW')) AS pending_count,
 (SELECT count(*) FROM job_applications a WHERE a.job_id=j.id AND a.recruiter_status IN ('SHORTLIST','HIRED')) AS approved_count,
 (SELECT count(*) FROM job_applications a WHERE a.job_id=j.id AND a.recruiter_status='REJECT') AS rejected_count
FROM (SELECT * FROM jobs WHERE deleted_at IS NULL) j
LEFT JOIN organizations o ON o.id = j.org_id
LEFT JOIN users hm ON hm.id = j.hiring_manager_id
LEFT JOIN LATERAL (SELECT * FROM jds WHERE job_id=j.id ORDER BY version DESC LIMIT 1) d ON true
"""


def list_jobs(conn, current_user=None):
    query = JOB_QUERY
    params = []
    conditions = []
    if current_user and current_user.get("org_id"):
        conditions.append("(j.org_id = %s OR j.org_id IS NULL)")
        params.append(str(current_user["org_id"]))
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY j.created_at DESC, j.id"
    return [JobResponse(**row) for row in rows(conn, query, tuple(params) if params else ())]


def get_job(job_id, conn, org_id=None):
    query = JOB_QUERY + " WHERE j.id=%s"
    params = [str(job_id)]
    if org_id:
        query += " AND (j.org_id=%s OR j.org_id IS NULL)"
        params.append(str(org_id))
    return JobResponse(**one(conn, query, tuple(params), "Job not found"))


def delete_job(job_id, conn):
    one(conn, "UPDATE jobs SET deleted_at=now(),status='CLOSED',updated_at=now() "
        "WHERE id=%s AND deleted_at IS NULL RETURNING id", (str(job_id),), "Job not found")
    return {"status": "deleted", "job_id": str(job_id)}


def create_job(payload, conn, actor_id, org_id=None, drive_file_id=None):
    if not payload.title.strip() or not payload.body.strip():
        raise HTTPException(422, "Job title and body cannot be blank")
    hm_id = str(payload.hiring_manager_id) if payload.hiring_manager_id else None
    row = one(
        conn,
        "INSERT INTO jobs(title,department,hiring_manager,hiring_manager_id,org_id,status,recruiter_id) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id",
        (payload.title.strip(), payload.department, payload.hiring_manager, hm_id, org_id, payload.status, actor_id),
    )
    execute(
        conn,
        "INSERT INTO jds(job_id,version,content,drive_file_id) VALUES (%s,1,%s,%s)",
        (row["id"], payload.body.strip(), drive_file_id),
    )
    return get_job(row["id"], conn)


def update_job(job_id, payload, conn):
    one(conn, "SELECT id FROM jobs WHERE id=%s AND deleted_at IS NULL FOR UPDATE", (str(job_id),), "Job not found")
    current = get_job(job_id, conn)
    if not payload.title.strip() or not payload.body.strip():
        raise HTTPException(422, "Job title and body cannot be blank")
    hm_id = str(payload.hiring_manager_id) if payload.hiring_manager_id else None
    execute(
        conn,
        "UPDATE jobs SET title=%s,department=%s,hiring_manager=%s,hiring_manager_id=%s,status=%s,updated_at=now() WHERE id=%s",
        (payload.title.strip(), payload.department, payload.hiring_manager, hm_id, payload.status, str(job_id)),
    )
    if payload.body.strip() != current.body:
        execute(
            conn,
            "INSERT INTO jds(job_id,version,content) VALUES (%s,%s,%s)",
            (str(job_id), current.jd_version + 1, payload.body.strip()),
        )
    return get_job(job_id, conn)


def update_job_status(job_id, status, conn):
    one(
        conn,
        "UPDATE jobs SET status=%s,updated_at=now() WHERE id=%s AND deleted_at IS NULL RETURNING id",
        (status, str(job_id)),
        "Job not found",
    )
    return get_job(job_id, conn)


def update_job_weights(job_id, weights, conn):
    one(
        conn,
        "UPDATE jobs SET weights=%s,updated_at=now() WHERE id=%s AND deleted_at IS NULL RETURNING id",
        (Json(weights.model_dump()), str(job_id)),
        "Job not found",
    )
    return {"status": "success", "job_id": str(job_id), "weights": weights.model_dump()}


def analyze_jd(job_id=None, body_text=None, conn=None):
    """Conservative suggestions only. HR explicitly confirms actual scoring criteria."""
    job = get_job(job_id, conn) if job_id else None
    content = job.body if job else (body_text or "").strip()
    if not content:
        raise HTTPException(422, "JD text is required")
    from src.config import get_settings

    if get_settings().ai_mode == "demo":
        from src.services.demo_ai import demo_skills

        skills = demo_skills(content) or [line.strip() for line in content.splitlines() if line.strip()]
        return JDAnalysisResponse(
            title=job.title if job else "JD demo",
            department=job.department if job else None,
            role_overview=content, required_skills=skills, preferred_skills=[],
            experience_years="", responsibilities=[],
            suggested_weights=job.weights if job else WeightsConfig(), criteria_count=len(skills),
        )
    required, preferred, experience = [], [], []
    for line in content.splitlines():
        line = line.strip().lstrip("-• ")
        if not line:
            continue
        if re.search(r"\d+\s*(?:năm|years?)", line, re.I):
            experience.append(line)
        elif re.search(r"ưu tiên|preferred|nice.to.have", line, re.I):
            preferred.append(line)
        else:
            required.append(line)
    return JDAnalysisResponse(
        title=job.title if job else "JD nháp",
        department=job.department if job else None,
        role_overview=content,
        required_skills=required,
        preferred_skills=preferred,
        experience_years="; ".join(experience),
        responsibilities=[],
        suggested_weights=job.weights if job else WeightsConfig(),
        criteria_count=len(required) + len(preferred) + len(experience),
    )


def confirm_criteria(job_id, payload, conn):
    one(conn, "SELECT id FROM jobs WHERE id=%s FOR UPDATE", (str(job_id),), "Job not found")
    job = get_job(job_id, conn)
    revision = one(
        conn, "SELECT coalesce(max(revision),0)+1 AS n FROM structured_jd WHERE jd_id=%s", (str(job.jd_id),)
    )["n"]
    parsed = one(
        conn,
        "INSERT INTO structured_jd(jd_id,revision,data,parser_version,model) "
        "VALUES (%s,%s,%s,'hr-confirmed-v1','human') RETURNING id",
        (str(job.jd_id), revision, Json(payload.model_dump())),
    )
    groups = [
        ("required_skills", "SKILL", True),
        ("preferred_skills", "SKILL", False),
        ("experience_requirements", "EXPERIENCE", True),
        ("education_requirements", "EDUCATION", True),
    ]
    mapping = {
        "required_skills": "required_skills",
        "preferred_skills": "preferred_projects",
        "experience_requirements": "relevant_experience",
        "education_requirements": "education",
    }
    weights = job.weights.model_dump()
    active_total = sum(weights[mapping[key]] for key, _, _ in groups if getattr(payload, key))
    if active_total <= 0:
        raise HTTPException(422, "Populated criteria groups must have positive weights")
    for key, category, required in groups:
        values = getattr(payload, key)
        for label in values:
            execute(
                conn,
                "INSERT INTO jd_criteria(structured_jd_id,category,description,required,weight) VALUES (%s,%s,%s,%s,%s)",
                (parsed["id"], category, label, required, weights[mapping[key]] / active_total / len(values)),
            )
    return {"jd_id": str(job.jd_id), "structured_jd_id": str(parsed["id"]), "revision": revision}


def get_confirmed_criteria(job_id, conn):
    job = get_job(job_id, conn)
    found = rows(
        conn,
        "SELECT id,data,revision,parser_version FROM structured_jd WHERE jd_id=%s "
        "ORDER BY revision DESC LIMIT 1",
        (str(job.jd_id),),
    )
    if not found or found[0]["parser_version"] != "hr-confirmed-v1":
        return {"confirmed": False, "criteria": None}
    latest = found[0]
    return {"confirmed": True, "criteria": latest["data"], "revision": latest["revision"],
            "structured_jd_id": str(latest["id"])}
