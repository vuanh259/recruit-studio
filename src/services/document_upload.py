import logging

from fastapi import HTTPException

from src.services.db_utils import execute, one
from src.services.storage_service import storage_service as drive_service
from src.services.upload_cleanup import cleanup_upload

logger = logging.getLogger(__name__)


def upload_with_record(conn, content, name, mime, create_record):
    file_id = None
    try:
        file_id = drive_service.generate_file_id()
        execute(conn, "INSERT INTO drive_uploads(drive_file_id) VALUES (%s)", (file_id,))
        conn.commit()
        row = one(conn, "SELECT state FROM drive_uploads WHERE drive_file_id=%s FOR UPDATE", (file_id,))
        if row["state"] != "PENDING":
            raise HTTPException(409, "Upload expired; retry")
        drive_service.upload_document(content, name, mime, file_id)
        result = create_record(file_id)
        execute(conn, "UPDATE drive_uploads SET state='ATTACHED' WHERE drive_file_id=%s", (file_id,))
        conn.commit()
        return result
    except Exception as exc:
        try:
            conn.rollback()
            if file_id:
                cleanup_upload(conn, file_id)
        except Exception:
            logger.exception("Document cleanup deferred")
        if isinstance(exc, HTTPException):
            raise
        logger.exception("Document upload failed")
        raise HTTPException(503, "Document upload failed; retry") from exc
