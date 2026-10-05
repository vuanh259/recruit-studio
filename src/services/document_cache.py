"""Short-lived, in-process caches for the CV intake path.

A CV used to be sent to the server twice (preflight, upload) and read three
times (preflight, upload metadata, pipeline after re-downloading it from
storage). These bounded caches let the later steps reuse earlier work when they
run in the same worker process. A cache miss always falls back to the original
behaviour, so multiple workers or a restart only lose the speed-up.
"""

from __future__ import annotations

import hashlib
from collections import OrderedDict
from pathlib import Path
from threading import Lock

from src.models.document import ExtractedDocument
from src.services.document_extractor import extract_document

_EXTRACT_LIMIT = 128
_UPLOAD_LIMIT = 32
_UPLOAD_MAX_BYTES = 128 * 1024 * 1024

_lock = Lock()
_extracted: OrderedDict[tuple[str, str], ExtractedDocument] = OrderedDict()
_uploads: OrderedDict[str, bytes] = OrderedDict()
_upload_bytes = 0


def _extract_key(content: bytes, filename: str) -> tuple[str, str]:
    return hashlib.sha256(content).hexdigest(), Path(filename).suffix.lower()


def cached_extract(content: bytes, filename: str) -> ExtractedDocument:
    """``extract_document`` with reuse for identical bytes of the same file type.

    Only successful extractions are cached; errors are raised every time.
    """
    key = _extract_key(content, filename)
    with _lock:
        found = _extracted.get(key)
        if found is not None:
            _extracted.move_to_end(key)
    if found is not None:
        return found.model_copy(update={"filename": filename}) if found.filename != filename else found
    result = extract_document(content, filename)
    with _lock:
        _extracted[key] = result
        _extracted.move_to_end(key)
        while len(_extracted) > _EXTRACT_LIMIT:
            _extracted.popitem(last=False)
    return result


def remember_upload(file_id: str, content: bytes) -> None:
    """Keep freshly uploaded bytes so the pipeline can skip a storage download."""
    global _upload_bytes
    if not file_id or not content or len(content) > _UPLOAD_MAX_BYTES:
        return
    with _lock:
        previous = _uploads.pop(file_id, None)
        if previous is not None:
            _upload_bytes -= len(previous)
        _uploads[file_id] = content
        _upload_bytes += len(content)
        while _uploads and (len(_uploads) > _UPLOAD_LIMIT or _upload_bytes > _UPLOAD_MAX_BYTES):
            _, dropped = _uploads.popitem(last=False)
            _upload_bytes -= len(dropped)


def take_upload(file_id: str) -> bytes | None:
    """Return and forget cached bytes for ``file_id``; ``None`` on a miss."""
    global _upload_bytes
    with _lock:
        content = _uploads.pop(file_id, None)
        if content is not None:
            _upload_bytes -= len(content)
    return content


def clear() -> None:
    global _upload_bytes
    with _lock:
        _extracted.clear()
        _uploads.clear()
        _upload_bytes = 0
