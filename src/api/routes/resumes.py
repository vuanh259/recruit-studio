import hashlib
import io
import logging
import re
import zipfile
from pathlib import PurePosixPath
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from psycopg2 import IntegrityError
from pydantic import BaseModel
from starlette.datastructures import Headers

from src.core.access import require_job
from src.core.auth import get_authenticated_user
from src.core.database import get_db
from src.models.classification import DocumentCategory
from src.models.schemas import DriveResumeImport
from src.services.candidate_identity import UNKNOWN_NAME, injection_candidate_name, resolve_candidate_name
from src.services.db_utils import rows
from src.services.document_cache import cached_extract, remember_upload
from src.services.document_classifier import classify_document
from src.services.document_extractor import DocumentExtractionError, has_pdf_signature
from src.services.document_processing import process_resume
from src.services.drive_import import fetch_drive_document
from src.services.storage_service import storage_service as drive_service
from src.services.upload_cleanup import cleanup_upload

router = APIRouter(prefix="/resumes", tags=["Resumes"])
logger = logging.getLogger(__name__)
MAX_BYTES = 10 * 1024 * 1024
PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class ResumeHashCheck(BaseModel):
    job_id: UUID
    hashes: list[str]


def validate_document(file: UploadFile) -> tuple[bytes, str, str]:
    """Validate bounded upload bytes using the same PDF header rule as extraction."""
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "CV must not exceed 10 MiB")
    if not content:
        raise HTTPException(422, "CV is empty")
    name = PurePosixPath((file.filename or "").replace("\\", "/")).name
    extension = PurePosixPath(name).suffix.lower()
    mime = {".pdf": PDF_MIME, ".docx": DOCX_MIME}.get(extension)
    if mime is None or file.content_type not in (mime, "application/octet-stream"):
        raise HTTPException(415, "Only PDF and DOCX files with matching MIME types are accepted")
    if extension == ".pdf" and not has_pdf_signature(content):
        raise HTTPException(422, "Invalid PDF signature")
    if extension == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                names = set(archive.namelist())
                if not {"[Content_Types].xml", "word/document.xml"}.issubset(names):
                    raise ValueError("Missing DOCX entries")
                if any(info.flag_bits & 1 for info in archive.infolist()):
                    raise ValueError("Encrypted DOCX")
        except (zipfile.BadZipFile, ValueError) as exc:
            raise HTTPException(422, "Invalid or encrypted DOCX") from exc
    return content, name, mime


@router.post("/preflight")
def preflight_cv(file: UploadFile = File(...)) -> dict:
    """Reject a non-CV before the browser adds it to an upload batch."""
    content, name, _mime = validate_document(file)
    try:
        extracted = cached_extract(content, name)
    except DocumentExtractionError as exc:
        raise HTTPException(422, exc.message) from exc
    if extracted.security.status == "INJECTION":
        return {"valid": True, "file_name": name, "security": extracted.security.model_dump(mode="json"),
                "warning": "INJECTION: CV sẽ nhận 0 điểm và không được gửi đến LLM."}
    classification = classify_document(extracted.text)
    if classification.category != DocumentCategory.CV:
        message = "Tệp này là JD, hãy chọn CV ứng viên." if classification.category == DocumentCategory.JD else "Không nhận diện được nội dung CV trong tệp này."
        raise HTTPException(422, message)
    return {"valid": True, "file_name": name, "warnings": extracted.warnings}


def extract_candidate_metadata(content: bytes, mime: str, file_name: str) -> tuple[str, str]:
    """Auto-extract candidate email and name from document content."""
    from src.services.document_processing import extract_text

    email = ""
    name = ""
    try:
        # Reuse the text read during preflight for these exact bytes.
        try:
            extracted = cached_extract(content, file_name)
            if extracted.security.status == "INJECTION":
                # Display-only, unverified name; never use suspect email for identity matching.
                return injection_candidate_name(extracted.text), ""
            text = extracted.text
        except Exception:
            text = extract_text(content, mime)
        emails = re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
        if emails:
            candidate_email = emails[0].strip().lower()
            generic_placeholders = {
                "example.cv@email.com",
                "your.email@example.com",
                "email@example.com",
                "candidate@email.com",
                "example@email.com",
                "example@example.com",
                "user@example.com",
                "name@email.com",
                "yourname@email.com",
                "sample@email.com",
            }
            if candidate_email not in generic_placeholders and not candidate_email.endswith("@example.com"):
                email = candidate_email

        name = resolve_candidate_name(text) or ""
    except Exception:
        pass

    # Uncertain names may be resolved by CVParser during screening.
    return name, email


@router.post("/upload")
def upload_cv(
    candidate_name: str = Form(""),
    candidate_email: str = Form(""),
    job_id: UUID = Form(...),
    file: UploadFile = File(...),
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    """HR upload: resolve by email and replace the library's current CV pointer."""
    if isinstance(current_user, dict):
        require_job(conn, job_id, current_user, write=True)
    content, name, mime = validate_document(file)
    extracted_name, extracted_email = extract_candidate_metadata(content, mime, name)

    full_name = (candidate_name or "").strip()
    if not full_name:
        full_name = extracted_name or UNKNOWN_NAME

    email = (candidate_email or "").strip().lower()
    if not email:
        email = extracted_email
    if not email:
        email = f"cv-{hashlib.sha256(content).hexdigest()}@candidate.local"

    if not full_name or email.count("@") != 1 or not all(email.split("@")) or any(c.isspace() for c in email):
        raise HTTPException(422, "Invalid candidate name or email")
    job_key = str(job_id)
    digest = hashlib.sha256(content).hexdigest()
    drive_id = None
    try:
        drive_id = drive_service.generate_file_id()
        with conn.cursor() as cur:
            cur.execute("INSERT INTO drive_uploads (drive_file_id) VALUES (%s)", (drive_id,))
        conn.commit()  # Durable BEFORE any external upload.
        with conn.cursor() as cur:
            cur.execute("SELECT state FROM drive_uploads WHERE drive_file_id = %s FOR UPDATE", (drive_id,))
            if cur.fetchone()[0] != "PENDING":
                raise HTTPException(409, "Upload expired; retry the request")
            cur.execute("SELECT status FROM jobs WHERE id = %s FOR SHARE", (job_key,))
            job = cur.fetchone()
            if job is None:
                raise HTTPException(404, "Job does not exist")
            if job[0] != "OPEN":
                raise HTTPException(409, "Job is not open for applications")
            # Serialize equal-byte uploads so two concurrent requests cannot both
            # miss the saved CV and send it to external storage.
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (digest,))
            # Exact bytes identify a stored CV even if the file was renamed or its
            # contact details cannot be extracted on a later upload.
            cur.execute(
                "SELECT c.id FROM candidate_resumes r JOIN candidates c ON c.id = r.candidate_id "
                "WHERE r.content_sha256 = %s ORDER BY r.created_at, r.id LIMIT 1 FOR UPDATE OF c",
                (digest,),
            )
            existing_content = cur.fetchall()
            if not existing_content:
                cur.execute(
                    "INSERT INTO candidates (id, full_name, email) VALUES (%s, %s, %s) "
                    "ON CONFLICT (email) DO UPDATE SET full_name = CASE WHEN EXCLUDED.full_name = %s "
                    "THEN candidates.full_name ELSE EXCLUDED.full_name END RETURNING id",
                    (str(uuid4()), full_name, email, UNKNOWN_NAME),
                )
            # Serializes CV version allocation and application creation per candidate.
            # UPSERT holds the candidate row lock until commit, including concurrent
            # first uploads with the same email. The client does not choose identity.
            candidate_key = str(existing_content[0][0] if existing_content else cur.fetchone()[0])
            cur.execute(
                "SELECT a.id, r.id, r.drive_file_id, r.cv_version, r.content_sha256 "
                "FROM job_applications a JOIN candidate_resumes r ON r.id = a.resume_id "
                "WHERE a.candidate_id = %s AND a.job_id = %s AND a.recruiter_status <> 'WITHDRAWN' AND r.content_sha256 = %s",
                (candidate_key, job_key, digest),
            )
            application = cur.fetchone()
            if application:
                cur.execute("UPDATE candidate_resumes SET last_uploaded_at = now() WHERE id = %s", (application[1],))
                set_current_resume(cur, candidate_key, application[1], application[3])
                cur.execute("UPDATE drive_uploads SET state = 'CLEANED' WHERE drive_file_id = %s", (drive_id,))
                conn.commit()
                return upload_response(candidate_key, application[:4], reused=True, already_applied=True)
            cur.execute(
                "SELECT id, drive_file_id, cv_version FROM candidate_resumes "
                "WHERE candidate_id = %s AND content_sha256 = %s",
                (candidate_key, digest),
            )
            resume = cur.fetchone()
            reused = resume is not None
            if resume is None:
                cur.execute(
                    "SELECT COALESCE(MAX(cv_version), 0) + 1 FROM candidate_resumes WHERE candidate_id = %s",
                    (candidate_key,),
                )
                version = cur.fetchone()[0]
                drive_service.upload_document(content, name, mime, drive_id)
                cur.execute(
                    "INSERT INTO candidate_resumes "
                    "(candidate_id, drive_file_id, file_name, mime_type, size_bytes, content_sha256, cv_version) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id, drive_file_id, cv_version",
                    (candidate_key, drive_id, name, mime, len(content), digest, version),
                )
                resume = cur.fetchone()
            cur.execute("UPDATE candidate_resumes SET last_uploaded_at = now() WHERE id = %s", (resume[0],))
            cur.execute(
                "INSERT INTO job_applications (candidate_id, resume_id, job_id) VALUES (%s, %s, %s) RETURNING id",
                (candidate_key, resume[0], job_key),
            )
            application_id = cur.fetchone()[0]
            set_current_resume(cur, candidate_key, resume[0], resume[2])
            cur.execute(
                "UPDATE drive_uploads SET state = %s WHERE drive_file_id = %s",
                ("CLEANED" if reused else "ATTACHED", drive_id),
            )
        conn.commit()
        if not reused:
            remember_upload(resume[1], content)
        return upload_response(candidate_key, (application_id, *resume), reused=reused)
    except Exception as exc:
        # COMMIT may have an unknown outcome. Recheck durable state before deletion.
        try:
            conn.rollback()
            if drive_id:
                cleanup_upload(conn, drive_id)
        except Exception:
            logger.exception("Upload cleanup deferred to reconciliation worker")
        if isinstance(exc, HTTPException):
            raise
        if isinstance(exc, IntegrityError):
            raise HTTPException(409, "Conflicting candidate or application data") from exc
        logger.exception("CV upload failed")
        raise HTTPException(503, "CV upload failed; please retry") from exc


def set_current_resume(cur, candidate_id, resume_id, version):
    """Reusing an older CV must never move the library pointer backwards."""
    cur.execute(
        "UPDATE candidates SET current_resume_id = %s WHERE id = %s AND "
        "(current_resume_id IS NULL OR EXISTS ("
        "SELECT 1 FROM candidate_resumes current WHERE current.id = candidates.current_resume_id "
        "AND current.cv_version <= %s))",
        (resume_id, candidate_id, version),
    )


def upload_response(candidate_id, record, *, reused, already_applied=False):
    application_id, resume_id, drive_file_id, version = record
    return {
        "status": "SUCCESS",
        "candidate_id": str(candidate_id),
        "application_id": str(application_id),
        "resume_id": str(resume_id),
        "drive_file_id": drive_file_id,
        "cv_version": version,
        "reused": reused,
        "already_applied": already_applied,
    }


@router.post("/check")
def check_stored_cvs(
    payload: ResumeHashCheck,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    """Check selected local files against saved bytes before starting a batch."""
    hashes = list(dict.fromkeys(payload.hashes))
    if len(hashes) > 50 or any(not re.fullmatch(r"[0-9a-f]{64}", value) for value in hashes):
        raise HTTPException(422, "Check at most 50 valid SHA-256 hashes")
    if not hashes:
        return {"items": []}

    user_filter = ""
    user_param = []
    if isinstance(current_user, dict) and current_user.get("role") != "ADMIN":
        user_filter = (
            "AND EXISTS ("
            "  SELECT 1 FROM job_applications ja "
            "  JOIN jobs jj ON jj.id = ja.job_id "
            "  WHERE ja.resume_id = r.id AND jj.deleted_at IS NULL AND jj.recruiter_id = %s"
            ")"
        )
        user_param.append(str(current_user["id"]))

    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT DISTINCT ON (r.content_sha256) r.content_sha256, r.id, r.file_name,
            r.cv_version, c.full_name, a.id
            FROM candidate_resumes r JOIN candidates c ON c.id = r.candidate_id
            LEFT JOIN LATERAL (SELECT id FROM job_applications
            WHERE resume_id = r.id AND job_id = %s AND recruiter_status <> 'WITHDRAWN' ORDER BY created_at DESC LIMIT 1) a ON true
            WHERE r.content_sha256 = ANY(%s) {user_filter}
            ORDER BY r.content_sha256, r.created_at, r.id
            """,
            (str(payload.job_id), hashes, *user_param),
        )
        return {"items": [
            {"hash": row[0], "resume_id": str(row[1]), "file_name": row[2],
             "cv_version": row[3], "candidate_name": row[4],
             "application_id": str(row[5]) if row[5] else None}
            for row in cur.fetchall()
        ]}


@router.get("/stream/{drive_file_id}")
def stream_document(drive_file_id: str, conn=Depends(get_db, scope="function")):
    with conn.cursor() as cur:
        cur.execute("SELECT mime_type FROM candidate_resumes WHERE drive_file_id = %s", (drive_file_id,))
        row = cur.fetchone()
    if row is None:
        raise HTTPException(404, "CV does not exist")
    return StreamingResponse(drive_service.download_bytes_stream(drive_file_id), media_type=row[0])


@router.get("/library")
def list_current_cvs(
    limit: int = 50,
    offset: int = 0,
    conn=Depends(get_db, scope="function"),
    current_user=Depends(get_authenticated_user),
):
    """One current CV per candidate, with every past application and its original CV."""
    if not 1 <= limit <= 100 or offset < 0:
        raise HTTPException(422, "limit must be 1–100 and offset must be nonnegative")

    is_admin = current_user.get("role") == "ADMIN"
    user_id = str(current_user["id"])

    with conn.cursor() as cur:
        if is_admin:
            cur.execute(
                "SELECT candidate_id, full_name, email, resume_id, drive_file_id, file_name, "
                "mime_type, cv_version, processing_status, resume_created_at FROM candidate_library "
                "ORDER BY resume_created_at DESC, candidate_id LIMIT %s OFFSET %s",
                (limit, offset),
            )
        else:
            cur.execute(
                "SELECT c.id AS candidate_id, c.full_name, c.email, "
                "r.id AS resume_id, r.drive_file_id, r.file_name, r.mime_type, "
                "r.cv_version, r.processing_status, r.created_at AS resume_created_at "
                "FROM candidates c "
                "JOIN candidate_resumes r ON r.id = c.current_resume_id "
                "WHERE EXISTS ("
                "    SELECT 1 FROM job_applications a "
                "    JOIN jobs j ON j.id = a.job_id "
                "    WHERE a.candidate_id = c.id AND j.recruiter_id = %s"
                ") "
                "ORDER BY r.created_at DESC, c.id LIMIT %s OFFSET %s",
                (user_id, limit, offset),
            )
        columns = [column[0] for column in cur.description]
        items = [dict(zip(columns, row, strict=True)) for row in cur.fetchall()]
    if not items:
        return {"items": []}

    extra_app_condition = ""
    app_params = [[item["candidate_id"] for item in items]]
    if not is_admin:
        extra_app_condition = "AND j.recruiter_id = %s"
        app_params.append(user_id)

    applications = rows(
        conn,
        f"""
        SELECT a.candidate_id,a.id AS application_id,a.job_id,j.title AS job_title,
               a.recruiter_status,a.created_at AS applied_at,
               r.id AS resume_id,r.drive_file_id,r.file_name,r.cv_version,
               s.id AS screening_result_id,s.fit_score,d.reason AS decision_reason,
               rj.reason AS rejection_reason,
               (a.recruiter_status='REJECT' OR rj.reason IS NOT NULL) AS ever_rejected
        FROM job_applications a
        JOIN jobs j ON j.id=a.job_id
        JOIN candidate_resumes r ON r.id=a.resume_id
        LEFT JOIN LATERAL (
            SELECT id,fit_score FROM screening_results
            WHERE application_id=a.id AND status='COMPLETED'
            ORDER BY created_at DESC,id DESC LIMIT 1
        ) s ON true
        LEFT JOIN LATERAL (
            SELECT reason FROM application_status_history
            WHERE application_id=a.id ORDER BY created_at DESC,id DESC LIMIT 1
        ) d ON true
        LEFT JOIN LATERAL (
            SELECT reason FROM application_status_history
            WHERE application_id=a.id AND new_status='REJECT'
            ORDER BY created_at DESC,id DESC LIMIT 1
        ) rj ON true
        WHERE a.candidate_id = ANY(%s::uuid[]) {extra_app_condition}
        ORDER BY a.created_at DESC,a.id DESC
        """,
        tuple(app_params),
    )
    by_candidate = {item["candidate_id"]: [] for item in items}
    for application in applications:
        by_candidate[application.pop("candidate_id")].append(application)
    for item in items:
        item["applications"] = by_candidate[item["candidate_id"]]
    return {"items": items}


@router.delete("/library/{candidate_id}", status_code=204)
def remove_candidate_from_library(
    candidate_id: UUID,
    conn=Depends(get_db, scope="function"),
    _actor=Depends(get_authenticated_user, scope="function"),
):
    """Remove the current CV from the library while retaining recruitment history."""
    with conn.cursor() as cur:
        if _actor.get("role") != "ADMIN":
            cur.execute(
                "SELECT 1 FROM job_applications a JOIN jobs j ON j.id = a.job_id "
                "WHERE a.candidate_id = %s AND j.recruiter_id = %s LIMIT 1",
                (str(candidate_id), str(_actor["id"])),
            )
            if not cur.fetchone():
                raise HTTPException(404, "Candidate is not in the library")
        cur.execute(
            "UPDATE candidates SET current_resume_id=NULL "
            "WHERE id=%s AND current_resume_id IS NOT NULL RETURNING id",
            (str(candidate_id),),
        )
        if cur.fetchone() is None:
            raise HTTPException(404, "Candidate is not in the library")
    conn.commit()


@router.post("/{resume_id}/process")
def process_uploaded_cv(resume_id: UUID, conn=Depends(get_db, scope="function")):
    return process_resume(resume_id, conn)


@router.post("/import-drive")
def import_drive_cv(payload: DriveResumeImport, conn=Depends(get_db, scope="function"), current_user=Depends(get_authenticated_user)):
    content, name, mime = fetch_drive_document(payload.url)
    file = UploadFile(file=content, filename=name, headers=Headers({"content-type": mime}))
    try:
        return upload_cv(payload.candidate_name, payload.candidate_email, payload.job_id, file, conn, current_user)
    finally:
        content.close()
