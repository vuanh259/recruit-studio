from uuid import UUID

from fastapi import APIRouter, Depends, Query

from src.core.auth import get_current_user_optional, get_hr
from src.core.database import get_db
from src.models.schemas import (
    ApplicationListItemResponse,
    AttachResumeRequest,
    ForwardToManagerRequest,
    ManagerDecisionRequest,
    ManagerDecisionResponse,
    RecruiterDecisionRequest,
    RecruiterDecisionResponse,
)
from src.services import screening_service, talent_pool_service

router = APIRouter(tags=["Candidates & Pipeline"])


@router.get("/jobs/{job_id}/candidates", response_model=list[ApplicationListItemResponse])
def get_job_candidates(
    job_id: UUID,
    status: str | None = Query(None),
    search: str | None = Query(None),
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_current_user_optional),
):
    return screening_service.list_applications_for_job(job_id, status, search, conn, current_user)


@router.post("/applications/{application_id}/decision", response_model=RecruiterDecisionResponse)
def submit_recruiter_decision(
    application_id: UUID,
    payload: RecruiterDecisionRequest,
    conn=Depends(get_db, scope="function"),
    actor=Depends(get_hr, scope="function"),
):
    return screening_service.update_application_decision(application_id, payload, conn, actor)


@router.post("/applications/{application_id}/forward")
def forward_to_manager(
    application_id: UUID,
    payload: ForwardToManagerRequest,
    conn=Depends(get_db, scope="function"),
    actor=Depends(get_hr, scope="function"),
):
    """Recruiter chuyển tiếp hồ sơ ứng viên sang Hiring Manager."""
    return screening_service.forward_application_to_manager(application_id, payload, conn, actor)


@router.post("/applications/{application_id}/manager-decision", response_model=ManagerDecisionResponse)
def submit_manager_decision(
    application_id: UUID,
    payload: ManagerDecisionRequest,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_current_user_optional),
):
    """Hiring Manager gửi quyết định và nhận xét đánh giá ứng viên."""
    actor_id = current_user["id"] if current_user else "00000000-0000-0000-0000-000000000001"
    return screening_service.submit_manager_decision(application_id, payload, conn, actor_id)


@router.post("/jobs/{job_id}/applications")
def attach_existing_cv(job_id: UUID, payload: AttachResumeRequest, conn=Depends(get_db, scope="function")):
    return talent_pool_service.attach_resume(job_id, payload.resume_id, conn)
