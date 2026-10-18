import asyncio
import os
from contextlib import contextmanager
from uuid import uuid4

import psycopg2
import pytest

from src.models.processing import DocumentProcessingResponse
from src.services import document_processing_pipeline as pipeline


def test_processing_lock_blocks_concurrent_worker_and_releases_after_failure(monkeypatch):
    dsn = os.environ.get("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("TEST_DATABASE_URL required for PostgreSQL lock verification")
    monkeypatch.setattr(pipeline.database_settings, "DATABASE_URL", dsn)
    first, second = psycopg2.connect(dsn), psycopg2.connect(dsn)
    source_id = str(uuid4())
    try:
        with pytest.raises(RuntimeError, match="worker stopped"):
            with pipeline._resume_processing_lock(first, source_id):
                first.commit()
                with pytest.raises(pipeline.DocumentProcessingError) as error:
                    with pipeline._resume_processing_lock(second, source_id):
                        pytest.fail("Concurrent worker acquired the lock")
                assert error.value.code == "PROCESSING_IN_PROGRESS"
                raise RuntimeError("worker stopped")
        with pipeline._resume_processing_lock(second, source_id):
            pass
    finally:
        first.close()
        second.close()


@pytest.mark.asyncio
async def test_retry_recovers_stale_status_only_while_holding_lock(monkeypatch):
    events = []
    recovered = DocumentProcessingResponse(source_id="resume", source_type="cv", structured_id="snapshot", revision=1, chunk_count=0)

    @contextmanager
    def lock(conn, source_id):
        events.append("locked")
        try:
            yield
        finally:
            events.append("unlocked")

    async def process(conn, source_id, content, **kwargs):
        assert events == ["locked"]
        assert kwargs["force"] is True
        return recovered

    monkeypatch.setattr(pipeline, "_resume_processing_lock", lock)
    monkeypatch.setattr(pipeline, "_process_resume_document_locked", process)
    assert await pipeline.process_resume_document(None, "resume", b"cv") is recovered
    assert recovered.timings_seconds["total"] >= 0
    assert events == ["locked", "unlocked"]


@pytest.mark.asyncio
async def test_cancelled_parser_records_failure_before_reraising(monkeypatch):
    failures = []
    monkeypatch.setattr(pipeline, "_begin_resume_processing", lambda *a, **kw: "cv.docx")
    monkeypatch.setattr(pipeline, "_record_failure", lambda *a: failures.append(a))

    async def cancelled(*args, **kwargs):
        raise asyncio.CancelledError()

    monkeypatch.setattr(pipeline, "prepare_cv_document", cancelled)
    with pytest.raises(asyncio.CancelledError):
        await pipeline._process_resume_document_locked(None, "resume", b"cv")
    assert len(failures) == 1
    assert isinstance(failures[0][-1], asyncio.CancelledError)
