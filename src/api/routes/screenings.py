from uuid import UUID

from fastapi import APIRouter

from src.models.schemas import (
    CriterionReviewRequest,
    CriterionReviewResponse,
    ScreeningDetailResponse,
)
from src.services import screening_service

router = APIRouter(prefix="/applications", tags=["Screening & Evidence Verification"])


@router.get("/{application_id}/screening", response_model=ScreeningDetailResponse)
def get_application_screening(application_id: UUID):
    """Lấy chi tiết kết quả sàng lọc CV vs JD, danh sách tiêu chí, bằng chứng và đánh giá reviewer."""
    return screening_service.get_screening_detail(application_id=application_id)


@router.post("/{application_id}/criteria/{criterion_key}/review", response_model=CriterionReviewResponse)
def review_ai_criterion(
    application_id: UUID,
    criterion_key: str,
    payload: CriterionReviewRequest,
):
    """Human-in-the-loop: Recruiter duyệt (accepted) hoặc bác bỏ (rejected) tiêu chí AI chấm."""
    return screening_service.review_criterion(
        application_id=application_id,
        criterion_key=criterion_key,
        review=payload.review,
        note=payload.note,
    )
