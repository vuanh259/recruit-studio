from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from src.core.access import require_application
from src.core.auth import get_authenticated_user, get_hr
from src.core.database import get_db
from src.models.schemas import (
    ApplicationListItemResponse,
    AttachResumeRequest,
    ForwardToManagerRequest,
    ManagerDecisionRequest,
    ManagerDecisionResponse,
    ManagerFeedbackReadRequest,
    RecruiterDecisionRequest,
    RecruiterDecisionResponse,
)
from src.services import screening_service, talent_pool_service
from src.services.db_utils import rows

router = APIRouter(tags=["Candidates & Pipeline"])


@router.get("/results/applications", response_model=list[ApplicationListItemResponse])
def get_all_candidate_results(
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    return screening_service.list_applications_for_job(None, conn=conn, current_user=current_user)


@router.get("/jobs/{job_id}/candidates", response_model=list[ApplicationListItemResponse])
def get_job_candidates(
    job_id: UUID,
    status: str | None = Query(None),
    search: str | None = Query(None),
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    return screening_service.list_applications_for_job(job_id, status, search, conn, current_user)


@router.post("/applications/{application_id}/decision", response_model=RecruiterDecisionResponse)
def submit_recruiter_decision(
    application_id: UUID,
    payload: RecruiterDecisionRequest,
    conn=Depends(get_db, scope="function"),
    actor=Depends(get_hr, scope="function"),
):
    return screening_service.update_application_decision(application_id, payload, conn, actor)


@router.post("/applications/{application_id}/forward")
def forward_to_manager(
    application_id: UUID,
    payload: ForwardToManagerRequest,
    conn=Depends(get_db, scope="function"),
    actor=Depends(get_hr, scope="function"),
):
    """Recruiter chuyển tiếp hồ sơ ứng viên sang Hiring Manager."""
    return screening_service.forward_application_to_manager(application_id, payload, conn, actor)


@router.post("/applications/{application_id}/manager-decision", response_model=ManagerDecisionResponse)
def submit_manager_decision(
    application_id: UUID,
    payload: ManagerDecisionRequest,
    background_tasks: BackgroundTasks,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    """Hiring Manager gửi quyết định và nhận xét đánh giá ứng viên."""
    actor_id = current_user["id"] if current_user else "00000000-0000-0000-0000-000000000001"
    result = screening_service.submit_manager_decision(application_id, payload, conn, actor_id)
    # Durable outbox is committed atomically with the authorized HM decision.
    if payload.decision == 'REJECTED':
        from src.services.db_utils import one
        from src.services.hm_reason_queue import enqueue
        job = one(conn, 'SELECT job_id FROM job_applications WHERE id=%s', (str(application_id),))
        enqueue(conn, job['job_id'], changed=True)
    from src.services.manager_decision_insights_service import refresh_summary_after_commit
    # get_db has function scope: its transaction commits before this task runs.
    background_tasks.add_task(refresh_summary_after_commit)
    from src.services.hm_reason_queue import wake_worker
    background_tasks.add_task(wake_worker)
    return result


@router.post("/applications/{application_id}/manager-feedback/read")
def read_manager_feedback(
    application_id: UUID,
    payload: ManagerFeedbackReadRequest,
    conn=Depends(get_db, scope="function"),
    actor_id=Depends(get_hr, scope="function"),
):
    return screening_service.mark_manager_feedback_read(application_id, payload.notification_id, conn, actor_id)


@router.post("/jobs/{job_id}/applications")
def attach_existing_cv(job_id: UUID, payload: AttachResumeRequest, conn=Depends(get_db, scope="function"), current_user=Depends(get_authenticated_user)):
    source_apps = rows(conn, "SELECT id FROM job_applications WHERE resume_id=%s", (str(payload.resume_id),))
    for source in source_apps:
        try:
            require_application(conn, source["id"], current_user, write=True)
            break
        except HTTPException:
            continue
    else:
        raise HTTPException(404, "Không có quyền sử dụng CV này")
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
