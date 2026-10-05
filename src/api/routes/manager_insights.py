"""Authorized HM feedback and explicit private export refresh."""
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from src.core.auth import get_authenticated_user
from src.core.database import get_db
from src.services import manager_decision_insights_service as insights

router = APIRouter(prefix="/manager-insights", tags=["manager-insights"])


@router.get("/summary")
def get_insights_summary(
    background_tasks: BackgroundTasks,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    summary = insights.load_decision_summary(conn, current_user)
    background_tasks.add_task(insights.refresh_summary_after_commit)
    return summary


@router.post("/sync")
def sync_insights_summary(
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    if current_user.get("role") not in ("ADMIN", "HR_MANAGER", "RECRUITER"):
        raise HTTPException(403, "Chỉ nhân sự và quản trị viên mới được đồng bộ bản tổng hợp")
    try:
        insights.sync_and_save_decisions()
    except Exception as exc:
        insights.logger.exception("Private HM export failed")
        raise HTTPException(503, "Chưa xuất được file tổng hợp; dữ liệu quyết định vẫn được lưu trong database") from exc
    return insights.load_decision_summary(conn, current_user)


@router.get("/jobs/{job_id}")
def get_job_guidelines(
    job_id: UUID,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    return insights.get_guidelines_for_job(job_id=job_id, conn=conn, current_user=current_user)
