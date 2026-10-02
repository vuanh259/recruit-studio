from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from src.core.auth import get_hr
from src.core.database import get_db
from src.models.schemas import (
    ApplicationListItemResponse,
    AttachResumeRequest,
    RecruiterDecisionRequest,
    RecruiterDecisionResponse,
)
from src.services import screening_service, talent_pool_service

router = APIRouter(tags=["Candidates & Pipeline"])


@router.get("/results/applications", response_model=list[ApplicationListItemResponse])
def get_all_candidate_results(conn=Depends(get_db, scope="function")):
    return screening_service.list_applications_for_job(None, conn=conn)


@router.get("/jobs/{job_id}/candidates", response_model=list[ApplicationListItemResponse])
def get_job_candidates(
    job_id: UUID,
    status: str | None = Query(None),
    search: str | None = Query(None),
    conn=Depends(get_db, scope="function"),
):
    return screening_service.list_applications_for_job(job_id, status, search, conn)


@router.post("/applications/{application_id}/decision", response_model=RecruiterDecisionResponse)
def submit_recruiter_decision(
    application_id: UUID,
    payload: RecruiterDecisionRequest,
    conn=Depends(get_db, scope="function"),
    actor=Depends(get_hr, scope="function"),
):
    return screening_service.update_application_decision(application_id, payload, conn, actor)


@router.post("/jobs/{job_id}/applications")
def attach_existing_cv(job_id: UUID, payload: AttachResumeRequest, conn=Depends(get_db, scope="function")):
    return talent_pool_service.attach_resume(job_id, payload.resume_id, conn)


@router.delete("/applications/{application_id}", status_code=204)
def detach_candidate_from_job(
    application_id: UUID,
    conn=Depends(get_db, scope="function"),
    _actor=Depends(get_hr, scope="function"),
):
    """Hide one application from its job while retaining CV and audit history."""
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE job_applications SET recruiter_status='WITHDRAWN' "
            "WHERE id=%s AND recruiter_status <> 'WITHDRAWN' RETURNING id",
            (str(application_id),),
        )
        if cur.fetchone() is None:
            raise HTTPException(404, "Hồ sơ không còn trong đợt tuyển này.")
