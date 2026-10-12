from uuid import UUID

from fastapi import APIRouter, Depends

from src.core.auth import get_authenticated_user
from src.core.database import get_db
from src.models.schemas import ConfirmedCriteria
from src.services import target_profile_service as service

router = APIRouter(prefix="/jobs/{job_id}/target-profiles", tags=["Target profiles"])


@router.get("")
def list_profiles(job_id: UUID, conn=Depends(get_db, scope="function")):
    return service.list_profiles(job_id, conn)


@router.post("")
def create_profile(job_id: UUID, criteria: ConfirmedCriteria | None = None,
                   conn=Depends(get_db, scope="function"), user=Depends(get_authenticated_user)):
    result = service.create_profile(job_id, conn, user, criteria)
    conn.commit()
    return result


@router.post("/{profile_id}/approve")
def approve_profile(job_id: UUID, profile_id: UUID, conn=Depends(get_db, scope="function"),
                    user=Depends(get_authenticated_user)):
    result = service.approve_profile(job_id, profile_id, conn, user)
    conn.commit()
    return result
