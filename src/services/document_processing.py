import re
import unicodedata

from fastapi import HTTPException
from psycopg2.extras import Json

from src.models.document import DocumentSecurity, ExtractedDocument
from src.services.candidate_identity import resolve_candidate_name
from src.services.db_utils import execute, one, rows
from src.services.document_engine import get_document_engine
from src.services.evidence_validator import inspect_document_security
from src.services.storage_service import storage_service as drive_service


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def contains(text, phrase):
    return bool(re.search(r"(?<!\w)" + re.escape(normalize(phrase)) + r"(?!\w)", normalize(text)))


def _extract_upload(content: bytes, mime: str) -> ExtractedDocument:
    from src.config import get_settings
    from src.services.document_extractor import extract_document
    from src.services.document_isolation import isolated_extract, scan_malware

    filename = "document.pdf" if mime == "application/pdf" else "document.docx"
    if get_settings().parser_isolation_enabled:
        return isolated_extract(content, filename, minimum_characters=20)
    scan_malware(content)
    return extract_document(content, filename, minimum_characters=20)


def extract_text(content: bytes, mime: str, *, security_out: list[DocumentSecurity] | None = None) -> str:
    """Read upload text through the configured parser and expose its verdict."""
    try:
        extracted = _extract_upload(content, mime)
        text = extracted.text
        if security_out is not None:
            security_out.append(extracted.security)
        if len(text.strip()) < 20 and extracted.security.status != "INJECTION":
            raise HTTPException(422, "No usable text; upload a text PDF or DOCX (OCR is unsupported)")
        return text.strip()
    except ImportError as exc:
        raise HTTPException(503, "Install document processing dependencies") from exc
    except HTTPException:
        raise
    except Exception as exc:
        if getattr(exc, "code", "") == "NO_EXTRACTABLE_TEXT":
            raise HTTPException(422, "No usable text; upload a text PDF or DOCX (OCR is unsupported)") from exc
        raise HTTPException(422, "Invalid or unreadable document") from exc


def process_resume(resume_id, conn):
    resume = one(conn, "SELECT * FROM candidate_resumes WHERE id=%s FOR UPDATE", (str(resume_id),), "CV not found")
    existing = rows(
        conn, "SELECT id,parser_version,model FROM structured_cv WHERE resume_id=%s ORDER BY revision DESC LIMIT 1", (str(resume_id),)
    )
    engine = get_document_engine()
    if (resume["processing_status"] == "READY" and existing
            and existing[0]["parser_version"] == engine.version and existing[0]["model"] == engine.model):
        return {"resume_id": str(resume_id), "structured_cv_id": str(existing[0]["id"]), "status": "READY"}
    try:
        content = drive_service.download_bytes_stream(resume["drive_file_id"]).getvalue()
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(422, "CV exceeds upload size limit")
        text = engine.extract(content, resume["mime_type"])
    except HTTPException as exc:
        status = "NEEDS_TEXT" if "No usable text" in str(exc.detail) else "FAILED"
        execute(
            conn,
            "UPDATE candidate_resumes SET processing_status=%s,error_code=%s WHERE id=%s",
            (status, str(exc.detail), str(resume_id)),
        )
        return {"resume_id": str(resume_id), "status": status, "error": str(exc.detail)}
    except Exception:
        execute(
            conn,
            "UPDATE candidate_resumes SET processing_status='FAILED',error_code='DRIVE_DOWNLOAD_FAILED' WHERE id=%s",
            (str(resume_id),),
        )
        return {"resume_id": str(resume_id), "status": "FAILED", "error": "DRIVE_DOWNLOAD_FAILED"}
    terms = rows(conn, "SELECT DISTINCT description FROM jd_criteria WHERE category='SKILL'")
    security = inspect_document_security(text, prior=getattr(engine, "security", None))
    data = {} if security.status == "INJECTION" else engine.structure(text, [row["description"] for row in terms])
    data["security"] = security.model_dump(mode="json")
    personal_info = data.get("personal_info") or {}
    extracted_name = None if security.status == "INJECTION" else resolve_candidate_name(text, personal_info.get("full_name"))
    data["personal_info"] = {**personal_info, "full_name": extracted_name}
    if extracted_name:
        execute(
            conn,
            "UPDATE candidates c SET full_name=%s FROM candidate_resumes r "
            "WHERE r.id=%s AND c.id=r.candidate_id AND c.current_resume_id=r.id",
            (extracted_name, str(resume_id)),
        )
    revision = one(
        conn, "SELECT coalesce(max(revision),0)+1 AS n FROM structured_cv WHERE resume_id=%s", (str(resume_id),)
    )["n"]
    parsed = one(
        conn,
        "INSERT INTO structured_cv(resume_id,revision,data,extracted_text,parser_version,model) "
        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
        (str(resume_id), revision, Json(data), text, engine.version, engine.model),
    )
    execute(
        conn, "UPDATE candidate_resumes SET processing_status='READY',error_code=NULL WHERE id=%s", (str(resume_id),)
    )
    return {"resume_id": str(resume_id), "structured_cv_id": str(parsed["id"]), "status": "READY"}
