from uuid import UUID

from fastapi import APIRouter

from src.models.schemas import CampaignAnalyticsResponse
from src.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Campaign Analytics"])


@router.get("/campaign/{job_id}", response_model=CampaignAnalyticsResponse)
def get_job_campaign_analytics(job_id: UUID):
    """Lấy dữ liệu phễu tuyển dụng và phân tích lý do từ chối phục vụ trang Analytics."""
    return analytics_service.get_campaign_analytics(job_id=job_id)
