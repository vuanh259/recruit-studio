import io
import re
from time import monotonic
from typing import Any
from urllib.parse import ParseResult, parse_qs, urljoin, urlparse

import httpx
from fastapi import HTTPException

from src.services.document_extractor import has_pdf_signature
from src.services.gdrive_service import drive_service

MIMES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.google-apps.document",
}


def extract_drive_id(url: str) -> str:
    """Accept only HTTPS Google Drive links and return their validated file ID."""
    parsed = urlparse(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in ("drive.google.com", "docs.google.com")
        or parsed.username
        or parsed.password
        or parsed.netloc.endswith(":")
        or _invalid_port(parsed)
    ):
        raise HTTPException(422, "Use an HTTPS Google Drive file link")
    match = re.search(r"/d/([a-zA-Z0-9_-]+)(?:/|$)", parsed.path)
    file_id = match.group(1) if match else parse_qs(parsed.query).get("id", [""])[0]
    if not re.fullmatch(r"[a-zA-Z0-9_-]{5,200}", file_id):
        raise HTTPException(422, "Invalid Google Drive file ID")
    return file_id


def _invalid_port(parsed: ParseResult) -> bool:
    try:
        return parsed.port not in (None, 443)
    except ValueError:
        return True


def _safe_download_url(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return (
        parsed.scheme == "https"
        and not parsed.username
        and not parsed.password
        and not _invalid_port(parsed)
        and not parsed.netloc.endswith(":")
        and (
            host in {"drive.google.com", "docs.google.com", "drive.usercontent.google.com"}
            or host.endswith(".googleusercontent.com")
        )
    )


def _validate_download_headers(response: httpx.Response) -> None:
    if response.headers.get("content-encoding", "identity").lower() not in {"", "identity"}:
        raise HTTPException(422, "Compressed Drive transport is not supported")
    length = response.headers.get("content-length", "")
    if length.isdigit() and int(length) > 10 * 1024 * 1024:
        raise HTTPException(413, "Drive document exceeds 10 MiB")


def _read_download(response: httpx.Response, deadline: float) -> bytes:
    data = bytearray()
    for chunk in response.iter_bytes(chunk_size=64 * 1024):
        if monotonic() > deadline:
            raise HTTPException(504, "Drive download timeout")
        if len(data) + len(chunk) > 10 * 1024 * 1024:
            raise HTTPException(413, "Drive document exceeds 10 MiB")
        data.extend(chunk)
    return bytes(data)


def _stream_public_file(client: httpx.Client, url: str) -> tuple[bytes, str] | None:
    deadline = monotonic() + 30
    for _ in range(4):
        if not _safe_download_url(url):
            raise HTTPException(422, "Unsafe Drive download redirect")
        with client.stream("GET", url, headers={"Accept-Encoding": "identity"}) as response:
            if response.status_code in {301, 302, 303, 307, 308}:
                location = response.headers.get("location")
                if not location:
                    return None
                url = urljoin(url, location)
                continue
            if response.status_code != 200:
                return None
            _validate_download_headers(response)
            data = _read_download(response, deadline)
            return data, response.headers.get("content-disposition", "")
    raise HTTPException(422, "Too many Drive redirects")


def _public_file_info(file_id: str, data: bytes, disposition: str) -> tuple[str, str] | None:
    name = f"CV_GoogleDrive_{file_id[:8]}.pdf"
    match = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', disposition)
    if match:
        name = re.sub(r"[\x00-\x1f\x7f]", "", match.group(1)).replace("\\", "/").rsplit("/", 1)[-1][:200]
    if has_pdf_signature(data):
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
    return name, mime


def _download_public_drive_file(file_id: str) -> tuple[io.BytesIO, str, str] | None:
    """Fallback attempt to download public Google Drive file without credentials."""
    url = f"https://drive.usercontent.google.com/download?id={file_id}&export=download"
    try:
        with httpx.Client(timeout=15.0, follow_redirects=False, trust_env=False) as client:
            downloaded = _stream_public_file(client, url)
            if downloaded is None:
                downloaded = _stream_public_file(client, f"https://drive.google.com/uc?export=download&id={file_id}")
            if not downloaded or not downloaded[0]:
                return None

            data, cd = downloaded

            info = _public_file_info(file_id, data, cd)
            if info is None:
                return None
            name, mime = info
            return io.BytesIO(data), name, mime
    except HTTPException:
        raise
    except Exception:
        return None


def _fetch_document_bytes(file_id: str, metadata: dict[str, Any]) -> tuple[io.BytesIO, str, str]:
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


def fetch_drive_document(url: str) -> tuple[io.BytesIO, str, str]:
    """Read an allowed Drive document, retaining the existing public-link fallback."""
    file_id = extract_drive_id(url)
    try:
        metadata = drive_service.document_metadata(file_id)
        return _fetch_document_bytes(file_id, metadata)
    except HTTPException:
        raise
    except Exception as exc:
        public_doc = _download_public_drive_file(file_id)
        if public_doc:
            return public_doc
        raise HTTPException(
            502, "Không thể đọc tệp từ Google Drive. Kiểm tra quyền chia sẻ và cấu hình lưu trữ của máy chủ."
        ) from exc
