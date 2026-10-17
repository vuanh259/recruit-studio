import asyncio
import json
from contextlib import contextmanager
from types import SimpleNamespace
from uuid import UUID

import pytest

from src.models.matching import BatchScreeningRequest
from src.services import batch_screening


def _decode(chunks):
    return [json.loads(chunk.decode("utf-8")) for chunk in chunks]


@pytest.mark.asyncio
async def test_batch_stream_limits_concurrency_and_reports_each_result(monkeypatch):
    application_ids = [UUID(int=index) for index in range(1, 6)]
    request = BatchScreeningRequest(application_ids=application_ids, concurrency=3)
    active = 0
    maximum_active = 0
    all_workers_started = asyncio.Event()

    @contextmanager
    def connection_factory():
        yield object()

    monkeypatch.setattr(batch_screening, "plan_batch", lambda *_args: (application_ids, []))

    async def prepare(*_args, **_kwargs):
        return "jd-1"

    async def run(_conn, application_id, **_kwargs):
        nonlocal active, maximum_active
        active += 1
        maximum_active = max(maximum_active, active)
        if active == request.concurrency:
            all_workers_started.set()
        await asyncio.wait_for(all_workers_started.wait(), timeout=2)
        await asyncio.sleep(0.01)
        active -= 1
        if application_id == application_ids[-1]:
            raise RuntimeError("bad CV")
        return {"reused": False, "timings_seconds": {"total": 0.01}}

    monkeypatch.setattr(batch_screening, "prepare_job_jd", prepare)
    monkeypatch.setattr(batch_screening, "screening_run_key", lambda _conn, application_id, _request: application_id)
    monkeypatch.setattr(batch_screening, "run_application_pipeline", run)

    chunks = [chunk async for chunk in batch_screening.stream_batch_screening(
        UUID(int=99), request, connection_factory=connection_factory,
    )]
    events = _decode(chunks)
    terminal = [event for event in events if event.get("status") in {"completed", "failed"}]

    assert maximum_active == 3
    assert len(terminal) == 5
    assert events[-1] == {"type": "complete", "total": 5, "completed": 4, "skipped": 0, "failed": 1}


@pytest.mark.asyncio
async def test_batch_stream_reuses_fresh_results_without_starting_workers(monkeypatch):
    application_id = UUID(int=1)
    request = BatchScreeningRequest(application_ids=[application_id])

    @contextmanager
    def connection_factory():
        yield object()

    monkeypatch.setattr(batch_screening, "plan_batch", lambda *_args: ([], [{
        "type": "item", "application_id": str(application_id), "status": "skipped",
        "reason": "Kết quả hiện tại vẫn còn mới.",
    }]))

    events = _decode([chunk async for chunk in batch_screening.stream_batch_screening(
        UUID(int=99), request, connection_factory=connection_factory,
    )])

    assert [event["type"] for event in events] == ["started", "item", "complete"]
    assert events[-1]["skipped"] == 1


def test_batch_request_rejects_duplicate_applications():
    application_id = UUID(int=1)
    with pytest.raises(ValueError, match="must be unique"):
        BatchScreeningRequest(application_ids=[application_id, application_id])


def test_batch_rescreens_when_ai_mode_changes(monkeypatch):
    application_id = UUID(int=1)
    request = BatchScreeningRequest(
        application_ids=[application_id], embed=True,
        use_embeddings=True, enhance_with_llm=True,
    )
    run = {"prompt_version": "matching-v3-cv-evidence"}
    monkeypatch.setattr(batch_screening, "_latest_run", lambda *_args: run)
    monkeypatch.setattr(batch_screening, "screening_is_stale", lambda *_args: False)

    assert batch_screening.needs_screening(object(), application_id, request)
    run["prompt_version"] = batch_screening.matching_prompt_version(
        document_embeddings=True, use_embeddings=True, enhance_with_llm=True,
    )
    run["explanation"] = {"execution_config": batch_screening.matching_execution_config(
        document_embeddings=True, use_embeddings=True, enhance_with_llm=True, semantic_threshold=.76,
    )}
    assert not batch_screening.needs_screening(object(), application_id, request)


def test_batch_allows_failed_cv_with_reusable_parsed_snapshot(monkeypatch):
    application_id = UUID(int=1)

    class Cursor:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, statement, _params):
            self.statement = statement

        def fetchone(self):
            return ("OPEN",)

        def fetchall(self):
            return [(application_id, "FAILED", True)]

    class Connection:
        def cursor(self):
            return Cursor()

    monkeypatch.setattr(batch_screening, "needs_screening", lambda *_args: True)
    ready, skipped = batch_screening.plan_batch(
        Connection(), UUID(int=2),
        BatchScreeningRequest(application_ids=[application_id], embed=True),
    )
    assert ready == [application_id]
    assert skipped == []


def test_scoring_upgrade_changes_batch_idempotency_key(monkeypatch):
    application_id = UUID(int=1)

    class Cursor:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, *_args):
            pass

        def fetchone(self):
            return (application_id, "resume", "hash", 1, "job", "updated", {}, "jd", 1, "cv", "parsed-jd")

    class Connection:
        def cursor(self):
            return Cursor()

    monkeypatch.setattr(batch_screening, "get_settings", lambda: SimpleNamespace(
        active_model_name="model", active_embedding_model="embedding",
    ))
    request = BatchScreeningRequest(application_ids=[application_id])
    current = batch_screening.screening_run_key(Connection(), application_id, request)
    monkeypatch.setattr(batch_screening, "SCORING_VERSION", "hybrid-fit-v5-project-experience")
    old = batch_screening.screening_run_key(Connection(), application_id, request)
    assert current != old
