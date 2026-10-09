"""Document storage routing; existing unprefixed IDs still refer to Drive."""

import io
import logging
from urllib.parse import quote
from uuid import uuid4

import httpx
from fastapi import HTTPException

from src.core.config import settings
from src.services.gdrive_service import drive_service

logger = logging.getLogger(__name__)

PREFIX = "supabase:"
MAX_BYTES = 10 * 1024 * 1024



class SupabaseStorageService:
    def _config(self):
        if not all((settings.SUPABASE_URL, settings.SUPABASE_KEY, settings.SUPABASE_BUCKET)):
            raise HTTPException(503, "SUPABASE_URL, SUPABASE_KEY and SUPABASE_BUCKET are required")
        url = settings.SUPABASE_URL.rstrip("/")
        if not url.startswith("https://"):
            raise HTTPException(503, "SUPABASE_URL must use HTTPS")
        headers = {"apikey": settings.SUPABASE_KEY}
        # New secret keys are not JWTs. Legacy service_role keys are.
        if not settings.SUPABASE_KEY.startswith("sb_secret_"):
            headers["Authorization"] = f"Bearer {settings.SUPABASE_KEY}"
        return url + "/storage/v1", headers

    def generate_file_id(self):
        self._config()
        return f"{PREFIX}{settings.SUPABASE_BUCKET}:{uuid4().hex}"

    def _location(self, file_id):
        parts = file_id.split(":")
        if len(parts) != 3 or parts[0] != "supabase" or not all(parts[1:]):
            raise HTTPException(422, "Invalid storage document ID")
        return quote(parts[1], safe=""), quote(parts[2], safe="")

    def _check(self, response):
        if response.is_success:
            return
        logger.error("Supabase Storage check failed: status=%s", response.status_code)
        # Do not leak provider error bodies or credentials to clients/logs.
        raise HTTPException(503, "Supabase Storage operation failed; check bucket and server credentials")

    def upload_document(self, file_bytes, file_name, mime_type, file_id):
        base, headers = self._config()
        bucket, key = self._location(file_id)
        headers.update({"Content-Type": mime_type, "x-upsert": "false"})
        try:
            response = httpx.post(f"{base}/object/{bucket}/{key}", headers=headers, content=file_bytes, timeout=60)
            self._check(response)
        except httpx.RequestError as exc:
            logger.error("Supabase Storage request error: %s", type(exc).__name__)
            raise HTTPException(503, "Supabase Storage is unavailable") from None
        return file_id

    def download_bytes_stream(self, file_id):
        base, headers = self._config()
        bucket, key = self._location(file_id)
        result = io.BytesIO()
        try:
            with httpx.stream(
                "GET", f"{base}/object/authenticated/{bucket}/{key}", headers=headers, timeout=60
            ) as response:
                self._check(response)
                for chunk in response.iter_bytes(chunk_size=64 * 1024):
                    result.write(chunk)
                    if result.tell() > MAX_BYTES:
                        raise HTTPException(413, "Document exceeds 10 MiB")
        except httpx.RequestError as exc:
            logger.error("Supabase Storage download request error: %s", type(exc).__name__)
            raise HTTPException(503, "Supabase Storage is unavailable") from None
        result.seek(0)
        return result

    def delete_file(self, file_id):
        base, headers = self._config()
        bucket, key = self._location(file_id)
        try:
            # Batch deletion also succeeds when a pending upload never created an object.
            response = httpx.request(
                "DELETE", f"{base}/object/{bucket}", headers=headers, json={"prefixes": [key]}, timeout=60
            )
            self._check(response)
        except httpx.RequestError as exc:
            logger.error("Supabase Storage delete request error: %s", type(exc).__name__)
            raise HTTPException(503, "Supabase Storage is unavailable") from None


class DocumentStorageService:
    def __init__(self):
        self.supabase = SupabaseStorageService()

    def generate_file_id(self):
        provider = settings.STORAGE_PROVIDER
        if provider == "supabase" or (provider == "auto" and settings.SUPABASE_URL):
            return self.supabase.generate_file_id()
        return drive_service.generate_file_id()

    def _backend(self, file_id):
        return self.supabase if file_id.startswith(PREFIX) else drive_service

    def upload_document(self, file_bytes, file_name, mime_type, file_id):
        return self._backend(file_id).upload_document(file_bytes, file_name, mime_type, file_id)

    def download_bytes_stream(self, file_id):
        return self._backend(file_id).download_bytes_stream(file_id)

    def delete_file(self, file_id):
        return self._backend(file_id).delete_file(file_id)


storage_service = DocumentStorageService()
