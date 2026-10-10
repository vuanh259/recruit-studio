import asyncio
from contextlib import contextmanager, nullcontext

import psycopg2
import pytest
from fastapi import HTTPException

from src.core import database
from src.models.processing import ProcessingSourceType
from src.services import document_processing_pipeline as pipeline
from tests.test_services.test_document_processing_pipeline import FakeConnection


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["cv", "jd"])
async def test_cancelled_processing_can_retry_and_propagates_cancellation(monkeypatch, kind):
    conn = FakeConnection()

    async def cancelled(*args, **kwargs):
        raise asyncio.CancelledError()

    monkeypatch.setattr(pipeline, "_begin_resume_processing", lambda *a, **k: "cv.pdf")
    monkeypatch.setattr(pipeline, "_resume_processing_lock", lambda *a, **k: nullcontext())
    monkeypatch.setattr(pipeline, "_begin_jd_processing", lambda *a, **k: "JD text")
    monkeypatch.setattr(pipeline, "prepare_cv_document", cancelled)
    monkeypatch.setattr(pipeline, "prepare_jd_document", cancelled)
    with pytest.raises(asyncio.CancelledError):
        if kind == "cv":
            await pipeline.process_resume_document(conn, "source-id", b"cv")
        else:
            await pipeline.process_jd_document(conn, "source-id")
    assert conn.cursor_instance.calls[-1][1] == ("PENDING", "PROCESSING_CANCELLED", "source-id")
    assert conn.rollback_count >= 1


@pytest.mark.parametrize("exc,status", [(RuntimeError("parser failed"), "FAILED"),
    (pipeline.DocumentProcessingError("EMPTY_TEXT", "empty"), "NEEDS_TEXT")])
def test_real_failures_keep_their_status(exc, status):
    conn = FakeConnection()
    pipeline._record_failure(conn, ProcessingSourceType.CV, "id", exc)
    assert conn.cursor_instance.calls[-1][1][0] == status


@pytest.mark.parametrize("error", [psycopg2.OperationalError("secret host"), psycopg2.IntegrityError("secret SQL")])
def test_database_errors_logged_without_leaking_details(monkeypatch, caplog, error):
    @contextmanager
    def connection():
        yield object()
    monkeypatch.setattr(database, "workspace_connection", connection)
    monkeypatch.setattr(database.settings, "DATABASE_URL", "configured")
    dependency = database.get_db()
    next(dependency)
    with pytest.raises(HTTPException) as caught:
        dependency.throw(error)
    assert caught.value.status_code == 503
    assert "secret" not in caught.value.detail
    assert "secret" in caplog.text
