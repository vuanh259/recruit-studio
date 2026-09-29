from uuid import UUID

from fastapi import APIRouter, Query

from src.models.schemas import (
    ApplicationListItemResponse,
    RecruiterDecisionRequest,
    RecruiterDecisionResponse,
)
from src.services import screening_service

router = APIRouter(tags=["Candidates & Pipeline"])


@router.get("/jobs/{job_id}/candidates", response_model=list[ApplicationListItemResponse])
def get_job_candidates(
    job_id: UUID,
    status: str | None = Query(None, description="Lọc theo trạng thái: ALL, PENDING, REVIEW, SHORTLIST, REJECT"),
    search: str | None = Query(None, description="Tìm kiếm theo tên hoặc email hoặc kỹ năng"),
):
    """Lấy danh sách hồ sơ ứng viên của Job phục vụ Candidates Hub / Pipeline."""
    return screening_service.list_applications_for_job(
        job_id=job_id,
        status_filter=status,
        search_query=search,
    )


@router.post("/applications/{application_id}/decision", response_model=RecruiterDecisionResponse)
def submit_recruiter_decision(
    application_id: UUID,
    payload: RecruiterDecisionRequest,
):
    """Cập nhật quyết định của Recruiter (SHORTLIST, REJECT, REVIEW, HIRED...) kèm lý do và danh mục phân loại."""
    return screening_service.update_application_decision(
        application_id=application_id,
        payload=payload,
    )
