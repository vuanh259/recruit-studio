import re
from urllib.parse import parse_qs, urlparse

from fastapi import HTTPException

from src.services.gdrive_service import drive_service

MIMES = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


def extract_drive_id(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ("drive.google.com", "docs.google.com"):
        raise HTTPException(422, "Use an HTTPS Google Drive file link")
    match = re.search(r"/d/([a-zA-Z0-9_-]+)(?:/|$)", parsed.path)
    file_id = match.group(1) if match else parse_qs(parsed.query).get("id", [""])[0]
    if not re.fullmatch(r"[a-zA-Z0-9_-]{5,200}", file_id):
        raise HTTPException(422, "Invalid Google Drive file ID")
    return file_id


def fetch_drive_document(url):
    file_id = extract_drive_id(url)
    try:
        metadata = drive_service.document_metadata(file_id)
        if metadata.get("mimeType") not in MIMES:
            raise HTTPException(415, "Drive document must be a PDF or DOCX")
        if not 0 < int(metadata.get("size", 0)) <= 10 * 1024 * 1024:
            raise HTTPException(413, "Drive document is empty or exceeds 10 MiB")
        content = drive_service.download_bytes_stream(file_id)
        return content, metadata["name"], metadata["mimeType"]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, "Cannot read Drive document; share it with the configured service account") from exc
