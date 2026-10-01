import io
import re
from urllib.parse import parse_qs, urlparse

import httpx
from fastapi import HTTPException

from src.services.gdrive_service import drive_service

MIMES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.google-apps.document",
}


def extract_drive_id(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ("drive.google.com", "docs.google.com"):
        raise HTTPException(422, "Use an HTTPS Google Drive file link")
    match = re.search(r"/d/([a-zA-Z0-9_-]+)(?:/|$)", parsed.path)
    file_id = match.group(1) if match else parse_qs(parsed.query).get("id", [""])[0]
    if not re.fullmatch(r"[a-zA-Z0-9_-]{5,200}", file_id):
        raise HTTPException(422, "Invalid Google Drive file ID")
    return file_id


def _download_public_drive_file(file_id: str):
    """Fallback attempt to download public Google Drive file without credentials."""
    url = f"https://drive.usercontent.google.com/download?id={file_id}&export=download"
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                resp = client.get(f"https://drive.google.com/uc?export=download&id={file_id}")
            if resp.status_code != 200 or not resp.content:
                return None

            data = resp.content
            if len(data) > 10 * 1024 * 1024:
                raise HTTPException(413, "Drive document is empty or exceeds 10 MiB")

            name = f"CV_GoogleDrive_{file_id[:8]}.pdf"
            cd = resp.headers.get("content-disposition", "")
            match = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', cd)
            if match:
                name = match.group(1).strip()

            if data.startswith(b"%PDF-"):
                mime = "application/pdf"
                if not name.lower().endswith(".pdf"):
                    name += ".pdf"
            elif data.startswith(b"PK\x03\x04"):
                mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                if not name.lower().endswith(".docx"):
                    name += ".docx"
            elif data.startswith(b"<!DOCTYPE") or b"<html" in data[:200].lower():
                return None
            else:
                return None

            return io.BytesIO(data), name, mime
    except HTTPException:
        raise
    except Exception:
        return None


def fetch_drive_document(url):
    file_id = extract_drive_id(url)
    try:
        metadata = drive_service.document_metadata(file_id)
        mime = metadata.get("mimeType")
        if mime not in MIMES:
            raise HTTPException(415, "Drive document must be a PDF or DOCX")

        name = metadata.get("name", f"CV_{file_id[:8]}")
        if mime == "application/vnd.google-apps.document":
            content = drive_service.export_bytes_stream(file_id, "application/pdf")
            if not name.lower().endswith(".pdf"):
                name += ".pdf"
            mime = "application/pdf"
        else:
            if not 0 < int(metadata.get("size", 0)) <= 10 * 1024 * 1024:
                raise HTTPException(413, "Drive document is empty or exceeds 10 MiB")
            content = drive_service.download_bytes_stream(file_id)
        return content, name, mime
    except HTTPException:
        raise
    except Exception as exc:
        public_doc = _download_public_drive_file(file_id)
        if public_doc:
            return public_doc
        account = getattr(drive_service, "client_email", "")
        hint = f" hoặc chia sẻ với {account}" if account else ""
        raise HTTPException(
            502,
            f"Không thể đọc tệp từ Google Drive ({str(exc)}). Vui lòng đảm bảo tệp được chia sẻ công khai ('Bất kỳ ai có đường liên kết đều có thể xem'){hint}."
        ) from exc
