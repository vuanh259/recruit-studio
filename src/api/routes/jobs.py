import logging
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from src.api.routes.resumes import validate_document
from src.core.auth import get_authenticated_user, get_hr
from src.core.database import get_db
from src.models.schemas import (
    ConfirmedCriteria,
    JDAnalysisRequest,
    JobCreate,
    JobResponse,
    JobStatusUpdate,
    WeightsConfig,
)
from src.services import job_service
from src.services.async_worker import run_async_workflow
from src.services.ai_provider import AIProviderConfigurationError
from src.services.competency_rubric import LEVEL_RUBRIC
from src.services.document_processing import extract_text
from src.services.document_processing_pipeline import embed_confirmed_jd_document
from src.services.document_upload import upload_with_record
from src.services.evidence_validator import UnsafeDocumentError
from src.services.jd_parser import JDParsingError

router = APIRouter(prefix="/jobs", tags=["Jobs & JDs"])
logger = logging.getLogger(__name__)


@router.get("/level-rubric")
def get_level_rubric():
    return LEVEL_RUBRIC


@router.get("", response_model=list[JobResponse])
def get_jobs(conn=Depends(get_db, scope="function"), current_user=Depends(get_authenticated_user)):
    return job_service.list_jobs(conn, current_user)


@router.post("", response_model=JobResponse, status_code=201)
def create_job(
    payload: JobCreate,
    conn=Depends(get_db, scope="function"),
    actor=Depends(get_hr, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    org_id = current_user.get("org_id") if current_user else None
    return job_service.create_job(payload, conn, actor, org_id)


@router.post("/upload", response_model=JobResponse, status_code=201)
def upload_jd(
    title: str = Form(..., min_length=2, max_length=255),
    file: UploadFile = File(...),
    conn=Depends(get_db, scope="function"),
    actor=Depends(get_hr, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    content, name, mime = validate_document(file)
    security = []
    body = extract_text(content, mime, security_out=security)
    if security and security[0].status == "INJECTION":
        raise UnsafeDocumentError("INJECTION: uploaded JD rejected")
    payload = JobCreate(title=title, body=body)
    org_id = current_user.get("org_id") if current_user else None
    return upload_with_record(
        conn, content, name, mime, lambda file_id: job_service.create_job(payload, conn, actor, org_id, file_id)
    )


@router.post("/analyze-draft")
async def analyze_draft_jd(payload: JDAnalysisRequest):
    try:
        return await run_async_workflow(job_service.analyze_jd, body_text=payload.body)
    except AIProviderConfigurationError as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    except JDParsingError as exc:
        status = 422 if exc.code in {"JD_TEXT_TOO_SHORT", "JD_TEXT_TOO_LONG"} else 503
        raise HTTPException(status, detail={"code": exc.code, "message": exc.message}) from exc


@router.get("/{job_id}", response_model=JobResponse)
def get_job_detail(
    job_id: UUID,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    return job_service.get_job(job_id, conn, current_user=current_user)


@router.put("/{job_id}", response_model=JobResponse)
def update_job(job_id: UUID, payload: JobCreate, conn=Depends(get_db, scope="function")):
    return job_service.update_job(job_id, payload, conn)


@router.delete("/{job_id}")
def delete_job(job_id: UUID, conn=Depends(get_db, scope="function")):
    return job_service.delete_job(job_id, conn)


@router.patch("/{job_id}/status", response_model=JobResponse)
def update_job_status(job_id: UUID, payload: JobStatusUpdate, conn=Depends(get_db, scope="function")):
    return job_service.update_job_status(job_id, payload.status, conn)


@router.put("/{job_id}/weights")
def update_job_weights(job_id: UUID, payload: WeightsConfig, conn=Depends(get_db, scope="function")):
    return job_service.update_job_weights(job_id, payload, conn)


@router.post("/{job_id}/analyze")
async def analyze_saved_job(job_id: UUID, conn=Depends(get_db, scope="function")):
    try:
        return await run_async_workflow(job_service.analyze_jd, job_id=job_id, conn=conn)
    except AIProviderConfigurationError as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    except JDParsingError as exc:
        status = 422 if exc.code in {"JD_TEXT_TOO_SHORT", "JD_TEXT_TOO_LONG"} else 503
        raise HTTPException(status, detail={"code": exc.code, "message": exc.message}) from exc


@router.post("/{job_id}/criteria")
async def confirm_job_criteria(job_id: UUID, payload: ConfirmedCriteria, conn=Depends(get_db, scope="function")):
    result = await run_in_threadpool(job_service.confirm_criteria, job_id, payload, conn)
    # Make the confirmed snapshot visible before the provider call. A failed
    # embedding must not turn a successful confirmation into an ambiguous retry.
    await run_in_threadpool(conn.commit)
    try:
        ready = await run_async_workflow(embed_confirmed_jd_document, conn, result["jd_id"])
        result["embedding_status"] = "ready" if ready else "pending"
    except Exception as exc:
        await run_in_threadpool(conn.rollback)
        logger.warning("Could not precompute confirmed JD embedding job=%s error_type=%s", job_id, type(exc).__name__)
        result["embedding_status"] = "pending"
    return result


@router.get("/{job_id}/criteria")
def get_job_criteria(job_id: UUID, conn=Depends(get_db, scope="function")):
    return job_service.get_confirmed_criteria(job_id, conn)
