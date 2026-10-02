from types import SimpleNamespace
from uuid import UUID

import pytest

from src.services import application_pipeline

APPLICATION_ID = UUID("00000000-0000-0000-0000-000000000001")


class FakeCursor:
    def __init__(self):
        self.row = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def execute(self, statement, params=None):
        if "FROM job_applications" in statement:
            self.row = ("resume-1", "storage-file-1", "jd-1", "OPEN")

    def fetchone(self):
        return self.row


class FakeConnection:
    def cursor(self):
        return FakeCursor()


class Dumpable:
    def __init__(self, value):
        self.value = value

    def model_dump(self, mode="python"):
        assert mode == "json"
        return self.value


@pytest.mark.asyncio
@pytest.mark.parametrize("embed", [False, True])
async def test_pipeline_processes_documents_then_runs_matching(monkeypatch, embed):
    calls = []

    monkeypatch.setattr(application_pipeline, "get_persisted_match_by_run_key", lambda *args: None)
    monkeypatch.setattr(application_pipeline, "_document_ready", lambda *args, **kwargs: False)
    monkeypatch.setattr(
        application_pipeline.storage_service,
        "download_bytes_stream",
        lambda file_id: SimpleNamespace(read=lambda: b"cv bytes"),
    )

    async def process_cv(conn, resume_id, content, **options):
        calls.append(("cv", resume_id, content, options))
        return Dumpable({"source_type": "cv"})

    async def process_jd(conn, jd_id, **options):
        calls.append(("jd", jd_id, options))
        return Dumpable({"source_type": "jd"})

    async def match(conn, application_id, **options):
        calls.append(("match", application_id, options))
        return SimpleNamespace(
            application_id=str(application_id),
            model_dump=lambda mode: {"result": {"fit_score": 87}},
        )

    monkeypatch.setattr(application_pipeline, "process_resume_document", process_cv)
    monkeypatch.setattr(application_pipeline, "process_jd_document", process_jd)
    monkeypatch.setattr(application_pipeline, "run_and_persist_application_match_ai", match)

    result = await application_pipeline.run_application_pipeline(
        FakeConnection(),
        APPLICATION_ID,
        run_key=APPLICATION_ID,
        embed=embed,
    )

    assert [call[0] for call in calls] == ["cv", "jd", "match"]
    assert result["status"] == "COMPLETED"
    assert result["screening"]["result"]["fit_score"] == 87
    assert result["reused"] is False
    assert calls[0][-1]["embed"] is embed
    assert calls[1][-1]["embed"] is embed
    assert calls[2][-1]["use_embeddings"] is True
    assert calls[2][-1]["enhance_with_llm"] is True
    assert set(result["timings_seconds"]) == {"cv_processing", "jd_processing", "matching", "total"}
    assert all(value >= 0 for value in result["timings_seconds"].values())


@pytest.mark.asyncio
async def test_pipeline_reuses_completed_idempotent_run(monkeypatch):
    persisted = SimpleNamespace(
        application_id=str(APPLICATION_ID),
        model_dump=lambda mode: {"result": {"fit_score": 91}},
    )
    monkeypatch.setattr(application_pipeline, "get_persisted_match_by_run_key", lambda *args: persisted)

    result = await application_pipeline.run_application_pipeline(
        FakeConnection(),
        APPLICATION_ID,
        run_key=APPLICATION_ID,
    )

    assert result["reused"] is True
    assert result["screening"]["result"]["fit_score"] == 91


def test_confirmed_jd_is_ready_without_reparsing(monkeypatch):
    class ConfirmedCursor:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, *_args):
            pass

        def fetchone(self):
            return ("confirmed-jd", "hr-confirmed-v1", "human", False, False)

    class ConfirmedConnection:
        def cursor(self):
            return ConfirmedCursor()

    monkeypatch.setattr(application_pipeline, "get_settings", lambda: SimpleNamespace(
        active_embedding_model="test-embedding", active_model_name="test-model",
    ))

    conn = ConfirmedConnection()
    assert application_pipeline._document_ready(conn, "jd", "jd-1", require_embedding=False)
    assert not application_pipeline._document_ready(conn, "jd", "jd-1", require_embedding=True)
