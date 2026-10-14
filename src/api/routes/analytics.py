from uuid import UUID

from fastapi import APIRouter, Depends, Query

from src.core.auth import get_authenticated_user
from src.core.database import get_db
from src.models.schemas import CampaignAnalyticsResponse
from src.services.analytics_service import get_campaign_analytics
from src.services.db_utils import transaction
from src.services.product_usage import UsageEvent, record_event, usage_summary

router = APIRouter(prefix="/analytics", tags=["Campaign Analytics"])

@router.post('/usage/events', status_code=202)
def post_usage_event(event: UsageEvent, conn=Depends(get_db, scope='function'),
                     current_user=Depends(get_authenticated_user)):
    return record_event(conn, current_user, event)


@router.get('/usage/summary')
def get_usage_summary(days: int = Query(30, ge=1, le=90),
                      conn=Depends(get_db, scope='function'),
                      current_user=Depends(get_authenticated_user)):
    return usage_summary(conn, current_user, days)


@router.delete('/usage/events')
def delete_my_usage(conn=Depends(get_db, scope='function'),
                    current_user=Depends(get_authenticated_user)):
    with transaction(conn) as cur:
        cur.execute('DELETE FROM product_usage_events WHERE user_id=%s', (current_user['id'],))
    return {'deleted': True}


@router.get("/campaign/{job_id}", response_model=CampaignAnalyticsResponse)
def get_job_campaign_analytics(
    job_id: UUID,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    return get_campaign_analytics(job_id, conn, current_user)
