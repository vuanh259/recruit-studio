from uuid import UUID

from fastapi import APIRouter, Depends

from src.core.auth import get_authenticated_user
from src.core.database import get_db
from src.models.schemas import CampaignAnalyticsResponse
from src.services.analytics_service import get_campaign_analytics

router = APIRouter(prefix="/analytics", tags=["Campaign Analytics"])


@router.get("/campaign/{job_id}", response_model=CampaignAnalyticsResponse)
def get_job_campaign_analytics(
    job_id: UUID,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    return get_campaign_analytics(job_id, conn, current_user)
