from fastapi import APIRouter, Query

from src.models.schemas import (
    ReapplicationInsightResponse,
    TalentPoolCandidateResponse,
)
from src.services import talent_pool_service

router = APIRouter(prefix="/talent-pool", tags=["Talent Pool & Rediscovery"])


@router.get("", response_model=list[TalentPoolCandidateResponse])
def get_talent_pool_candidates(
    search: str | None = Query(None, description="Tìm kiếm theo tên, email hoặc kỹ năng"),
):
    """Lấy danh sách các ứng viên trong kho tài năng (Talent Pool) từ các đợt tuyển trước."""
    return talent_pool_service.list_talent_pool(search_query=search)


@router.get("/{candidate_id}/insight", response_model=ReapplicationInsightResponse)
def get_candidate_reapplication_insight(candidate_id: str):
    """Lấy chi tiết cải thiện năng lực và khắc phục gap khi ứng viên nộp lại cho vị trí mới."""
    return talent_pool_service.get_reapplication_insight(candidate_id=candidate_id)
