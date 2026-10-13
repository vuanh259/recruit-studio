"""Resource access is based on ownership or explicit delivery, never company-wide visibility."""
from fastapi import Depends, HTTPException, Request
from psycopg2 import sql

from src.core.auth import get_authenticated_user
from src.core.database import get_db
from src.services.db_utils import one, rows

ADMIN_ROLES = ("ADMIN",)


def require_job(conn, job_id, user, write=False):
    job = one(conn, "SELECT * FROM jobs WHERE id=%s AND deleted_at IS NULL", (str(job_id),), "JD không tồn tại")
    if user["role"] in ADMIN_ROLES:
        return job
    if user["role"] == "RECRUITER" and str(job["recruiter_id"]) == str(user["id"]):
        return job
    if not write and user["role"] == "HIRING_MANAGER" and rows(conn,
            "SELECT id FROM job_applications WHERE job_id=%s AND forwarded_to_user_id=%s AND forwarded_to_manager=true LIMIT 1",
            (str(job_id), user["id"])):
        return job
    raise HTTPException(404, "Không có quyền truy cập JD này")


def require_application(conn, application_id, user, write=False):
    app = one(conn, "SELECT a.*,j.recruiter_id FROM job_applications a JOIN jobs j ON j.id=a.job_id "
              "WHERE a.id=%s AND j.deleted_at IS NULL", (str(application_id),), "Hồ sơ không tồn tại")
    if user["role"] in ADMIN_ROLES:
        return app
    if user["role"] == "RECRUITER" and str(app["recruiter_id"]) == str(user["id"]):
        return app
    if not write and user["role"] == "HIRING_MANAGER" and app["forwarded_to_manager"] and str(app["forwarded_to_user_id"]) == str(user["id"]):
        return app
    raise HTTPException(404, "Không có quyền truy cập hồ sơ này")


def authorize_resource(request: Request, user=Depends(get_authenticated_user), conn=Depends(get_db, scope="function")):
    if user["role"] not in (*ADMIN_ROLES, "RECRUITER", "HIRING_MANAGER"):
        raise HTTPException(403, "This account cannot access recruitment resources")
    if user["role"] in ADMIN_ROLES:
        return user
    path = request.path_params
    write = request.method not in ("GET", "HEAD", "OPTIONS")
    manager_decision = request.url.path.endswith("/manager-decision")
    target_profile = "job_id" in path and request.method in ("GET", "POST") and (
        request.url.path == f"/api/v1/jobs/{path['job_id']}/target-profiles"
        or ("profile_id" in path and request.url.path ==
            f"/api/v1/jobs/{path['job_id']}/target-profiles/{path['profile_id']}/approve")
    )
    document_query = request.method == "POST" and request.url.path in (
        "/api/v1/documents/search", "/api/v1/documents/answer",
    )
    if request.url.path == "/api/v1/documents/knowledge" and user["role"] != "ADMIN":
        raise HTTPException(403, "Only admins can add shared knowledge documents")
    if user["role"] == "HIRING_MANAGER" and write and not manager_decision and not document_query and not target_profile:
        raise HTTPException(403, "Chuyển sang chế độ HR để quản lý hồ sơ của bạn")
    if manager_decision and user["role"] != "HIRING_MANAGER":
        raise HTTPException(403, "Chuyển sang chế độ Hiring Manager để đánh giá")
    if user["role"] == "HIRING_MANAGER" and not any(k in path for k in ("job_id", "application_id", "resume_id", "drive_file_id", "evaluation_id", "jd_id")):
        if (
            not document_query
            and request.url.path != "/api/v1/manager-insights/summary"
            and request.url.path not in ("/api/v1/jobs", "/api/v1/status", "/api/v1/talent-pool", "/api/v1/results/applications")
        ):
            raise HTTPException(403, "Only explicitly delivered resources are available")
    if request.url.path.startswith("/api/v1/resumes/library") and user["role"] not in ("ADMIN", "RECRUITER"):
        raise HTTPException(403, "Open CVs through your own JD instead")
    if "job_id" in path:
        require_job(conn, path["job_id"], user, write and not target_profile)
    if "application_id" in path:
        require_application(conn, path["application_id"], user, write and not manager_decision)
    if "evaluation_id" in path:
        row = one(conn, "SELECT application_id FROM interview_evaluations WHERE id=%s", (str(path["evaluation_id"]),))
        require_application(conn, row["application_id"], user, write)
    if "jd_id" in path:
        row = one(conn, "SELECT job_id FROM jds WHERE id=%s", (str(path["jd_id"]),))
        require_job(conn, row["job_id"], user, write)
    if "resume_id" in path or "drive_file_id" in path:
        column = "id" if "resume_id" in path else "drive_file_id"
        value = path.get("resume_id", path.get("drive_file_id"))
        apps = rows(conn, sql.SQL("SELECT a.id FROM job_applications a JOIN candidate_resumes r ON r.id=a.resume_id "
                                  "WHERE r.{column}=%s").format(column=sql.Identifier(column)), (str(value),))
        for app in apps:
            try:
                require_application(conn, app["id"], user, write)
                break
            except HTTPException:
                continue
        else:
            raise HTTPException(404, "Không có quyền truy cập CV này")
    return user
