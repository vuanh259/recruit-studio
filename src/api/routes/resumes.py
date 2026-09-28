from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from src.core.database import get_db
from src.services.gdrive_service import drive_service

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload")
async def upload_cv(
    candidate_id: str = Form(...),
    candidate_name: str = Form(...),
    candidate_email: str = Form(...),
    job_id: str = Form(...),
    cv_version: str = Form("v1"),
    file: UploadFile = File(...),
    conn=Depends(get_db),
):
    content = await file.read()
    drive_file_id = drive_service.upload_pdf(content, file.filename or "resume.pdf")

    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO candidates (id, full_name, email)
            VALUES (%s, %s, %s)
            ON CONFLICT (email) DO UPDATE SET full_name = EXCLUDED.full_name
            RETURNING id;
            """,
            (candidate_id, candidate_name, candidate_email),
        )
        candidate_record_id = cur.fetchone()[0]

        cur.execute(
            """
            INSERT INTO candidate_resumes (candidate_id, drive_file_id, file_name, cv_version)
            VALUES (%s, %s, %s, %s)
            RETURNING id;
            """,
            (candidate_record_id, drive_file_id, file.filename or "resume.pdf", cv_version),
        )
        resume_id = cur.fetchone()[0]

        cur.execute(
            """
            INSERT INTO job_applications (candidate_id, resume_id, job_id, recruiter_status)
            VALUES (%s, %s, %s, 'REVIEW');
            """,
            (candidate_record_id, resume_id, job_id),
        )
        conn.commit()
    except Exception as exc:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        cur.close()

    return {
        "status": "SUCCESS",
        "candidate_id": candidate_record_id,
        "resume_id": str(resume_id),
        "drive_file_id": drive_file_id,
    }


@router.get("/stream/{drive_file_id}")
def stream_pdf(drive_file_id: str):
    """Stream file PDF về frontend mà không cần truy cập Drive trực tiếp."""
    file_stream = drive_service.download_bytes_stream(drive_file_id)
    return StreamingResponse(
        file_stream,
        media_type="application/pdf",
        headers={"Content-Disposition": "inline; filename=resume.pdf"},
    )
