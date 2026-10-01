from fastapi import APIRouter, Depends

from src.core.auth import get_current_user_optional
from src.core.database import get_db
from src.models.schemas import TalentPoolCandidateResponse
from src.services.talent_pool_service import list_talent_pool

router = APIRouter(prefix="/talent-pool", tags=["Talent Pool"])


@router.get("", response_model=list[TalentPoolCandidateResponse])
def get_talent_pool_candidates(
    search: str | None = None,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_current_user_optional),
):
    return list_talent_pool(search, conn, current_user)
