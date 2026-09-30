import io
from unittest.mock import Mock

import httpx
import pytest
from fastapi import HTTPException

from src.core.config import settings
from src.services import storage_service as module


@pytest.fixture
def storage(monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_PROVIDER", "auto")
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_KEY", "sb_secret_test")
    monkeypatch.setattr(settings, "SUPABASE_BUCKET", "documents")
    return module.DocumentStorageService()


def test_new_upload_and_cleanup_use_supabase(storage, monkeypatch):
    post = Mock(return_value=httpx.Response(200))
    delete = Mock(return_value=httpx.Response(200))
    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(httpx, "request", delete)
    file_id = storage.generate_file_id()
    assert file_id.startswith("supabase:documents:")
    assert storage.upload_document(b"pdf", "CV.pdf", "application/pdf", file_id) == file_id
    assert post.call_args.kwargs["headers"]["apikey"] == "sb_secret_test"
    assert "Authorization" not in post.call_args.kwargs["headers"]
    assert post.call_args.kwargs["headers"]["x-upsert"] == "false"
    storage.delete_file(file_id)
    assert delete.call_args.kwargs["json"] == {"prefixes": [file_id.split(":")[2]]}


def test_legacy_files_still_read_from_drive(storage, monkeypatch):
    download = Mock(return_value=io.BytesIO(b"old CV"))
    monkeypatch.setattr(module.drive_service, "download_bytes_stream", download)
    assert storage.download_bytes_stream("old-drive-id").read() == b"old CV"
    download.assert_called_once_with("old-drive-id")


def test_supabase_download_is_seekable_and_uses_original_bucket(storage, monkeypatch):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=b"new CV"))
    with httpx.Client(transport=transport) as client:
        monkeypatch.setattr(httpx, "stream", client.stream)
        stream = storage.download_bytes_stream("supabase:original:abc")
        assert stream.tell() == 0
        assert stream.read() == b"new CV"


def test_download_size_limit(storage, monkeypatch):
    monkeypatch.setattr(module, "MAX_BYTES", 2)
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=b"large"))
    with httpx.Client(transport=transport) as client:
        monkeypatch.setattr(httpx, "stream", client.stream)
        with pytest.raises(HTTPException) as exc:
            storage.download_bytes_stream("supabase:documents:abc")
        assert exc.value.status_code == 413


def test_incomplete_supabase_config_does_not_fall_back_to_drive(storage, monkeypatch):
    monkeypatch.setattr(settings, "SUPABASE_KEY", "")
    with pytest.raises(HTTPException) as exc:
        storage.generate_file_id()
    assert exc.value.status_code == 503


def test_legacy_service_role_auth(storage, monkeypatch):
    monkeypatch.setattr(settings, "SUPABASE_KEY", "legacy-jwt")
    assert storage.supabase._config()[1]["Authorization"] == "Bearer legacy-jwt"


def test_failed_upload_is_not_reported_as_success(storage, monkeypatch):
    monkeypatch.setattr(httpx, "post", Mock(return_value=httpx.Response(403, text="secret provider error")))
    with pytest.raises(HTTPException) as exc:
        storage.upload_document(b"pdf", "CV.pdf", "application/pdf", "supabase:documents:abc")
    assert exc.value.status_code == 503
    assert "secret provider error" not in exc.value.detail
