from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from starlette.concurrency import run_in_threadpool

from src.core.auth import get_authenticated_user
from src.core.database import get_db
from src.models.processing import (
    DocumentProcessingResponse,
    KnowledgeIngestRequest,
    ProcessDocumentRequest,
    RAGAnswerResponse,
    RAGSearchRequest,
    RAGSearchResponse,
)
from src.services.document_processing_pipeline import (
    DocumentProcessingError,
    answer_document_question,
    ingest_knowledge_document,
    process_jd_document,
    process_resume_document,
    search_document_knowledge,
)
from src.services.storage_service import storage_service as drive_service

router = APIRouter(prefix="/documents", tags=["Document Processing & RAG"])


@router.post(
    "/resumes/{resume_id}/process",
    response_model=DocumentProcessingResponse,
)
async def process_resume(
    resume_id: UUID,
    payload: ProcessDocumentRequest,
    conn=Depends(get_db),
):
    """Extract, classify, parse, chunk and optionally embed an uploaded CV."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT drive_file_id FROM candidate_resumes WHERE id = %s",
            (str(resume_id),),
        )
        row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "RESUME_NOT_FOUND", "message": "CV không tồn tại."})

    try:
        stream = await run_in_threadpool(drive_service.download_bytes_stream, row[0])
        return await process_resume_document(
            conn,
            resume_id,
            stream.read(),
            embed=payload.embed,
            force=payload.force,
        )
    except DocumentProcessingError as exc:
        raise _processing_http_error(exc) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Không thể tải CV từ kho lưu trữ.") from exc


@router.post(
    "/jds/{jd_id}/process",
    response_model=DocumentProcessingResponse,
)
async def process_jd(
    jd_id: UUID,
    payload: ProcessDocumentRequest,
    conn=Depends(get_db),
):
    """Parse, chunk and optionally embed a stored JD snapshot."""
    try:
        return await process_jd_document(
            conn,
            jd_id,
            embed=payload.embed,
            force=payload.force,
        )
    except DocumentProcessingError as exc:
        raise _processing_http_error(exc) from exc


@router.post(
    "/jobs/{job_id}/jd/process",
    response_model=DocumentProcessingResponse,
)
async def process_latest_job_jd(
    job_id: UUID,
    payload: ProcessDocumentRequest,
    conn=Depends(get_db),
):
    """Process the latest immutable JD snapshot belonging to a job."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM jds WHERE job_id = %s ORDER BY version DESC LIMIT 1",
            (str(job_id),),
        )
        row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "JD_NOT_FOUND", "message": "Job chưa có JD."})
    try:
        return await process_jd_document(
            conn,
            row[0],
            embed=payload.embed,
            force=payload.force,
        )
    except DocumentProcessingError as exc:
        raise _processing_http_error(exc) from exc


@router.post(
    "/knowledge",
    response_model=DocumentProcessingResponse,
    status_code=201,
)
async def ingest_knowledge(
    payload: KnowledgeIngestRequest,
    conn=Depends(get_db),
):
    """Version, chunk and optionally embed an HR-approved knowledge document."""
    try:
        return await ingest_knowledge_document(
            conn,
            payload.source_uri,
            payload.content,
            embed=payload.embed,
        )
    except DocumentProcessingError as exc:
        raise _processing_http_error(exc) from exc


@router.post("/search", response_model=RAGSearchResponse)
async def search_documents(
    payload: RAGSearchRequest,
    conn=Depends(get_db),
    current_user=Depends(get_authenticated_user),
):
    """Retrieve embedded CV/JD/knowledge chunks using cosine similarity."""
    try:
        return await search_document_knowledge(conn, payload, current_user=current_user)
    except DocumentProcessingError as exc:
        raise _processing_http_error(exc) from exc


@router.post("/answer", response_model=RAGAnswerResponse)
async def answer_from_documents(
    payload: RAGSearchRequest,
    conn=Depends(get_db),
    current_user=Depends(get_authenticated_user),
):
    """Retrieve relevant chunks and generate a grounded answer with sources."""
    try:
        return await answer_document_question(conn, payload, current_user=current_user)
    except DocumentProcessingError as exc:
        raise _processing_http_error(exc) from exc


@router.get("/resumes/{resume_id}/status")
def resume_processing_status(resume_id: UUID, conn=Depends(get_db)):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT r.processing_status, r.error_code, parsed.id::text, parsed.revision
            FROM candidate_resumes r
            LEFT JOIN LATERAL (
                SELECT id, revision FROM structured_cv
                WHERE resume_id = r.id ORDER BY revision DESC LIMIT 1
            ) parsed ON TRUE
            WHERE r.id = %s
            """,
            (str(resume_id),),
        )
        row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="CV không tồn tại.")
    return {"status": row[0], "error_code": row[1], "structured_id": row[2], "revision": row[3]}


@router.get("/jds/{jd_id}/status")
def jd_processing_status(jd_id: UUID, conn=Depends(get_db)):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT j.processing_status, j.error_code, parsed.id::text, parsed.revision
            FROM jds j
            LEFT JOIN LATERAL (
                SELECT id, revision FROM structured_jd
                WHERE jd_id = j.id ORDER BY revision DESC LIMIT 1
            ) parsed ON TRUE
            WHERE j.id = %s
            """,
            (str(jd_id),),
        )
        row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="JD không tồn tại.")
    return {"status": row[0], "error_code": row[1], "structured_id": row[2], "revision": row[3]}


def _processing_http_error(exc: DocumentProcessingError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={"code": exc.code, "message": exc.message},
        headers=exc.headers,
    )
