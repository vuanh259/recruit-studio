from fastapi import HTTPException
from psycopg2.extras import Json

from src.models.schemas import JDAnalysisResponse, JobResponse, WeightsConfig
from src.services.competency_rubric import LEVEL_RUBRIC
from src.services.db_utils import execute, one, rows
from src.services.evidence_validator import require_safe_jd
from src.services.fast_jd_analyzer import quick_parse_jd
from src.services.jd_parser import JDParser

JOB_QUERY = """
SELECT j.*, d.id AS jd_id, d.version AS jd_version, coalesce(d.content, '') AS body,
 o.name AS org_name, hm.full_name AS hiring_manager_name, hm.email AS hiring_manager_email,
 recruiter.full_name AS recruiter_name, recruiter.email AS recruiter_email,
 (SELECT count(*) FROM job_applications a WHERE a.job_id=j.id AND a.recruiter_status <> 'WITHDRAWN') AS total_applications,
 (SELECT count(*) FROM job_applications a WHERE a.job_id=j.id AND a.recruiter_status IN ('PENDING','REVIEW')) AS pending_count,
 (SELECT count(*) FROM job_applications a WHERE a.job_id=j.id AND a.recruiter_status IN ('SHORTLIST','HIRED')) AS approved_count,
 (SELECT count(*) FROM job_applications a WHERE a.job_id=j.id AND a.recruiter_status='REJECT') AS rejected_count
FROM (SELECT * FROM jobs WHERE deleted_at IS NULL) j
LEFT JOIN organizations o ON o.id = j.org_id
LEFT JOIN users hm ON hm.id = j.hiring_manager_id
LEFT JOIN users recruiter ON recruiter.id = j.recruiter_id
LEFT JOIN LATERAL (SELECT * FROM jds WHERE job_id=j.id ORDER BY version DESC LIMIT 1) d ON true
"""


def job_query_for_user(current_user=None):
    if current_user and current_user.get("role") == "HIRING_MANAGER":
        return JOB_QUERY.replace(
            "WHERE a.job_id=j.id",
            "WHERE a.job_id=j.id AND a.forwarded_to_manager=true AND a.forwarded_to_user_id=%s",
        ), [str(current_user["id"])] * 4
    return JOB_QUERY, []


def list_jobs(conn, current_user=None):
    query, params = job_query_for_user(current_user)
    conditions = []
    if current_user and current_user.get("role") == "HIRING_MANAGER":
        conditions.append("EXISTS (SELECT 1 FROM job_applications a WHERE a.job_id=j.id "
                          "AND a.forwarded_to_manager=true AND a.forwarded_to_user_id=%s)")
        params.append(str(current_user["id"]))
    elif current_user and current_user.get("role") != "ADMIN":
        conditions.append("j.recruiter_id=%s")
        params.append(str(current_user["id"]))
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY j.created_at DESC, j.id"
    return [JobResponse(**row) for row in rows(conn, query, tuple(params) if params else ())]


def get_job(job_id, conn, org_id=None, current_user=None):
    query, params = job_query_for_user(current_user)
    query += " WHERE j.id=%s"
    params.append(str(job_id))
    if org_id:
        query += " AND (j.org_id=%s OR j.org_id IS NULL)"
        params.append(str(org_id))
    return JobResponse(**one(conn, query, tuple(params), "Job not found"))


def delete_job(job_id, conn):
    one(conn, "UPDATE jobs SET deleted_at=now(),status='CLOSED',updated_at=now() "
        "WHERE id=%s AND deleted_at IS NULL RETURNING id", (str(job_id),), "Job not found")
    return {"status": "deleted", "job_id": str(job_id)}


def resolve_hiring_manager_id(conn, raw_value):
    if not raw_value:
        return None
    val = str(raw_value).strip()
    if not val:
        return None
    import uuid
    try:
        u = uuid.UUID(val)
        row = one(
            conn,
            "SELECT id FROM users WHERE id=%s AND is_active=true AND role IN ('RECRUITER','HIRING_MANAGER')",
            (str(u),),
            "ID người nhận không hợp lệ hoặc tài khoản không hoạt động",
        )
        return str(row["id"])
    except ValueError:
        row = one(
            conn,
            "SELECT id FROM users WHERE LOWER(email)=LOWER(%s) AND is_active=true AND role IN ('RECRUITER','HIRING_MANAGER')",
            (val,),
            f"Không tìm thấy tài khoản với email '{val}'",
        )
        return str(row["id"])


def create_job(payload, conn, actor_id, org_id=None, drive_file_id=None):
    require_safe_jd(payload)
    if not payload.title.strip() or not payload.body.strip():
        raise HTTPException(422, "Job title and body cannot be blank")
    hm_target = payload.hiring_manager_id or (payload.hiring_manager if payload.hiring_manager and "@" in payload.hiring_manager else None)
    hm_id = resolve_hiring_manager_id(conn, hm_target)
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
    require_safe_jd(payload)
    one(conn, "SELECT id FROM jobs WHERE id=%s AND deleted_at IS NULL FOR UPDATE", (str(job_id),), "Job not found")
    current = get_job(job_id, conn)
    if not payload.title.strip() or not payload.body.strip():
        raise HTTPException(422, "Job title and body cannot be blank")
    if "hiring_manager_id" in payload.model_fields_set:
        hm_id = resolve_hiring_manager_id(conn, payload.hiring_manager_id)
    elif payload.hiring_manager and "@" in payload.hiring_manager:
        hm_id = resolve_hiring_manager_id(conn, payload.hiring_manager) or (str(current.hiring_manager_id) if current.hiring_manager_id else None)
    else:
        hm_id = str(current.hiring_manager_id) if current.hiring_manager_id else None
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


async def analyze_jd(job_id=None, body_text=None, conn=None):
    """Extract JD requirements with the configured live LLM; HR confirms the result."""
    job = get_job(job_id, conn) if job_id else None
    content = job.body if job else (body_text or "").strip()
    require_safe_jd(content)
    if not content:
        raise HTTPException(422, "JD text is required")
    parsed = await JDParser().parse(content)
    experience = []
    for item in parsed.experience_requirements:
        details = [*item.relevant_roles, *item.relevant_domains]
        years = item.minimum_years_relevant or item.minimum_years_total
        if years is not None:
            details.insert(0, f"Tối thiểu {years:g} năm kinh nghiệm {'liên quan' if item.minimum_years_relevant is not None else ''}".strip())
        if details:
            experience.append(" · ".join(details))
    education = [
        " · ".join(filter(None, [item.minimum_level, *item.fields_of_study]))
        for item in parsed.education_requirements
    ]
    education.extend(item.name for item in parsed.certification_requirements if item.required)
    criteria_count = (
        len(parsed.required_skills)
        + len(parsed.preferred_skills)
        + len(experience)
        + len(education)
    )
    return JDAnalysisResponse(
        title=job.title if job else (parsed.job_title or "JD nháp"),
        department=job.department if job else parsed.department,
        role_overview=parsed.summary or content,
        required_skills=[item.name for item in parsed.required_skills],
        preferred_skills=[item.name for item in parsed.preferred_skills],
        experience_years="; ".join(experience),
        experience_requirements=experience,
        seniority_level=parsed.seniority_level.lower() if parsed.seniority_level and parsed.seniority_level.lower() in LEVEL_RUBRIC else None,
        responsibilities=parsed.responsibilities,
        education_requirements=education,
        suggested_weights=job.weights if job else WeightsConfig(),
        criteria_count=criteria_count,
    )


def confirm_criteria(job_id, payload, conn):
    require_safe_jd(payload)
    one(conn, "SELECT id FROM jobs WHERE id=%s FOR UPDATE", (str(job_id),), "Job not found")
    job = get_job(job_id, conn)
    require_safe_jd(job.body)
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
    groups.append(("behavioral_requirements", "OTHER", False))
    mapping["behavioral_requirements"] = "behavioral_competencies"
    weights = job.weights.model_dump()
    active_total = sum(weights[mapping[key]] for key, _, _ in groups if getattr(payload, key))
    if active_total <= 0:
        raise HTTPException(422, "Populated criteria groups must have positive weights")
    scoreable_weight = sum(
        weights[mapping[key]]
        for key in ("required_skills", "preferred_skills", "experience_requirements", "education_requirements")
        if getattr(payload, key)
    )
    if scoreable_weight <= 0:
        raise HTTPException(422, "At least one skill, experience, or education group needs a positive weight")
    for key, category, required in groups:
        values = getattr(payload, key)
        if key == "behavioral_requirements":
            values = [item.label for item in values]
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
        "AND parser_version='hr-confirmed-v1' ORDER BY revision DESC LIMIT 1",
        (str(job.jd_id),),
    )
    if not found:
        return {"confirmed": False, "criteria": None, "rubric": LEVEL_RUBRIC}
    latest = found[0]
    return {"confirmed": True, "criteria": latest["data"], "revision": latest["revision"],
            "structured_jd_id": str(latest["id"]),
            "rubric": LEVEL_RUBRIC}
