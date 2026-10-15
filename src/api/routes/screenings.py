from uuid import UUID

from fastapi import APIRouter, Depends, Header

from src.core.auth import get_authenticated_user, get_hr
from src.core.database import get_db
from src.models.schemas import CriterionReviewRequest, CriterionReviewResponse, ScreeningDetailResponse
from src.services import screening_service

router = APIRouter(prefix="/applications", tags=["Screening & Evidence Verification"])


@router.post("/{application_id}/screening", deprecated=True)
def run_application_screening(
    application_id: UUID, idempotency_key: UUID | None = Header(None), conn=Depends(get_db, scope="function")
):
    return screening_service.run_screening(application_id, conn, idempotency_key)


@router.get("/{application_id}/screening", response_model=ScreeningDetailResponse)
def get_application_screening(application_id: UUID, conn=Depends(get_db, scope="function"), current_user=Depends(get_authenticated_user)):
    return screening_service.get_screening_detail(application_id, conn, current_user=current_user)


@router.post("/{application_id}/criteria/{criterion_key}/review", response_model=CriterionReviewResponse)
def review_ai_criterion(
    application_id: UUID,
    criterion_key: str,
    payload: CriterionReviewRequest,
    conn=Depends(get_db, scope="function"),
    actor=Depends(get_hr, scope="function"),
):
    return screening_service.review_criterion(application_id, criterion_key, payload.review, payload.note, conn, actor)
