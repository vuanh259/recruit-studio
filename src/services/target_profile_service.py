"""Versioned, human-approved criteria. Synthetic CV prose is never a scoring input."""
import hashlib
import json

from fastapi import HTTPException
from psycopg2.extras import Json

from src.models.schemas import ConfirmedCriteria
from src.services import job_service
from src.services.db_utils import execute, one, rows
from src.services.evidence_validator import require_safe_jd
from src.services.manager_decision_insights_service import get_guidelines_for_job

GROUPS = ("required_skills", "preferred_skills", "experience_requirements", "education_requirements")


def fingerprint(job, confirmed):
    value = {"jd": str(job.jd_id), "body": job.body, "weights": job.weights.model_dump(),
             "criteria": confirmed.get("criteria"), "revision": confirmed.get("revision")}
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def sample_cv(criteria):
    """Only approved requirement labels; no real candidate text, names or contacts."""
    headings = ("Kỹ năng bắt buộc", "Kỹ năng bổ trợ", "Kinh nghiệm minh họa", "Học vấn minh họa")
    lines = ["CV MẪU GIẢ LẬP — không phải ứng viên thật", "Hồ sơ năng lực mục tiêu",
             "Các nội dung dưới đây là ví dụ đáp ứng tiêu chí; cần bằng chứng thực tế khi đánh giá CV."]
    for group, heading in zip(GROUPS, headings):
        if criteria.get(group):
            lines += ["", heading, *[f"• {label}" for label in criteria[group]]]
    lines += ["", "Bằng chứng dự án cần trình bày: vai trò, công việc đã làm, kết quả và cách kiểm chứng.",
              "Không dùng độ giống CV mẫu để chấm điểm."]
    return "\n".join(lines)


def context(job_id, conn):
    job = job_service.get_job(job_id, conn)
    confirmed = job_service.get_confirmed_criteria(job_id, conn)
    return job, confirmed, fingerprint(job, confirmed)


def list_profiles(job_id, conn):
    _, _, current = context(job_id, conn)
    profiles = rows(conn, "SELECT * FROM job_target_profiles WHERE job_id=%s ORDER BY version DESC", (str(job_id),))
    for profile in profiles:
        profile["stale"] = profile["source_fingerprint"] != current
    return profiles


def create_profile(job_id, conn, user, criteria=None):
    one(conn, "SELECT id FROM jobs WHERE id=%s FOR UPDATE", (str(job_id),))
    job, confirmed, source = context(job_id, conn)
    if not confirmed["confirmed"]:
        raise HTTPException(409, "Hãy xác nhận tiêu chí JD trước khi tạo hồ sơ mục tiêu.")
    payload = criteria or ConfirmedCriteria.model_validate(confirmed["criteria"])
    require_safe_jd(payload)
    require_safe_jd(job.body)
    guidelines = get_guidelines_for_job(job_id=job_id, conn=conn, current_user=user)["guidelines"] or {}
    # Free-form notes and raw CV evidence never enter the synthetic document.
    feedback = [{"category": r["category"], "subject": r["subject"], "count": r["count"],
                 "resolved_skills": r.get("resolved_skills", [])}
                for r in guidelines.get("confirmed_reasons", [])]
    data = {"criteria": payload.model_dump(), "sample_cv": sample_cv(payload.model_dump()),
            "provenance": {"jd_id": str(job.jd_id), "criteria_revision": confirmed["revision"],
                           "confirmed_feedback": feedback, "reviews": guidelines.get("total_reviews", 0)},
            "policy": "Feedback là gợi ý kiểm chứng; chỉ tiêu chí được người duyệt xác nhận mới dùng để chấm."}
    version = one(conn, "SELECT coalesce(max(version),0)+1 AS n FROM job_target_profiles WHERE job_id=%s", (str(job_id),))["n"]
    return one(conn, "INSERT INTO job_target_profiles(job_id,version,source_fingerprint,data,created_by) "
               "VALUES (%s,%s,%s,%s,%s) RETURNING *", (str(job_id), version, source, Json(data), str(user["id"])))


def approve_profile(job_id, profile_id, conn, user):
    one(conn, "SELECT id FROM jobs WHERE id=%s FOR UPDATE", (str(job_id),))
    profile = one(conn, "SELECT * FROM job_target_profiles WHERE id=%s AND job_id=%s FOR UPDATE",
                  (str(profile_id), str(job_id)))
    _, _, source = context(job_id, conn)
    if profile["status"] != "DRAFT" or profile["source_fingerprint"] != source:
        raise HTTPException(409, "Bản nháp đã cũ hoặc đã duyệt. Hãy tạo phiên bản mới từ JD hiện tại.")
    result = job_service.confirm_criteria(job_id, ConfirmedCriteria.model_validate(profile["data"]["criteria"]), conn)
    _, _, applied = context(job_id, conn)
    execute(conn, "UPDATE job_target_profiles SET status='SUPERSEDED' WHERE job_id=%s AND status='APPROVED'", (str(job_id),))
    approved = one(conn, "UPDATE job_target_profiles SET status='APPROVED',reviewed_by=%s,reviewed_at=now(),"
                   "source_fingerprint=%s WHERE id=%s RETURNING *", (str(user["id"]), applied, str(profile_id)))
    return {"profile": approved, "criteria": result}
