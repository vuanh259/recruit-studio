from uuid import UUID

from fastapi import APIRouter, Depends

from src.core.database import get_db
from src.models.schemas import (
    JDAnalysisRequest,
    JDAnalysisResponse,
    JobCreate,
    JobResponse,
    JobStatusUpdate,
    WeightsConfig,
)
from src.services import job_service

router = APIRouter(prefix="/jobs", tags=["Jobs & JDs"])


def get_optional_db():
    try:
        gen = get_db()
        conn = next(gen)
    except Exception:
        yield None
        return
    try:
        yield conn
    finally:
        gen.close()


@router.get("", response_model=list[JobResponse])
def get_jobs(conn=Depends(get_optional_db)):
    """Lấy danh sách các vị trí tuyển dụng kèm số lượng ứng viên theo trạng thái."""
    return job_service.list_jobs(conn=conn)


@router.post("", response_model=JobResponse, status_code=201)
def create_job(payload: JobCreate, conn=Depends(get_optional_db)):
    """Tạo mới một Job và snapshot JD."""
    return job_service.create_job(payload=payload, conn=conn)


@router.get("/{job_id}", response_model=JobResponse)
def get_job_detail(job_id: UUID, conn=Depends(get_optional_db)):
    """Lấy thông tin chi tiết một Job."""
    return job_service.get_job(job_id=job_id, conn=conn)


@router.patch("/{job_id}/status", response_model=JobResponse)
def update_job_status(job_id: UUID, payload: JobStatusUpdate, conn=Depends(get_optional_db)):
    """Cập nhật trạng thái Job: DRAFT, OPEN, PAUSED, CLOSED."""
    return job_service.update_job_status(job_id=job_id, status=payload.status, conn=conn)


@router.put("/{job_id}/weights")
def update_job_weights(job_id: UUID, payload: WeightsConfig):
    """Cập nhật trọng số đánh giá ứng viên cho Job."""
    return job_service.update_job_weights(job_id=job_id, weights=payload)


@router.post("/{job_id}/analyze", response_model=JDAnalysisResponse)
def analyze_saved_job(job_id: UUID):
    """Phân tích nội dung JD của Job đã lưu bằng AI."""
    return job_service.analyze_jd(job_id=job_id)


@router.post("/analyze-draft", response_model=JDAnalysisResponse)
def analyze_draft_jd(payload: JDAnalysisRequest):
    """Phân tích văn bản JD nháp trước khi tạo Job."""
    return job_service.analyze_jd(job_id=None, body_text=payload.body)
