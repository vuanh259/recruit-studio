from types import SimpleNamespace
from uuid import UUID

import pytest

from src.services import application_pipeline

APPLICATION_ID = UUID("00000000-0000-0000-0000-000000000001")


def test_cv_breakdown_accounts_for_outer_overhead_without_faking_cached_parse_times() -> None:
    """Document subtotal plus outer readiness/storage overhead explains the measured CV wall time."""
    result = SimpleNamespace(timings_seconds={"llm_parse_and_validation": 2.0, "other_seconds": .5, "total": 2.5})
    stats = application_pipeline._cv_processing_metrics(result, 3.0)
    assert stats["cv_snapshot_reparsed"] is True
    assert stats["cv_processing_breakdown"]["document_total"] == 2.5
    assert stats["cv_processing_breakdown"]["readiness_storage_and_overhead"] == .5
    assert stats["cv_processing_breakdown"]["total"] == 3.0
    cached = application_pipeline._cv_processing_metrics(None, .2)
    assert cached == {"cv_processing": .2, "cv_snapshot_reparsed": False, "cv_processing_breakdown": {}}


def test_quarantined_cv_is_ready_without_chunks_or_embeddings():
    from src.services.document_processing_pipeline import PARSER_VERSION

    class Cursor:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, *args):
            pass

        def fetchone(self):
            return ("blocked-cv", PARSER_VERSION, "security-guard", False, False, "INJECTION")

    class Connection:
        def cursor(self):
            return Cursor()

    assert application_pipeline._document_ready(Connection(), "cv", "resume", require_embedding=True)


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

    def commit(self):
        pass

    def rollback(self):
        pass


class Dumpable:
    def __init__(self, value):
        self.value = value

    def model_dump(self, mode="python"):
        assert mode == "json"
        return self.value


@pytest.mark.asyncio
@pytest.mark.parametrize("ready", [True, False])
async def test_only_ready_cached_cv_repairs_cancelled_status(monkeypatch, ready):
    statements = []
    class Cursor(FakeCursor):
        def execute(self, statement, params=None):
            statements.append((statement, params))
            super().execute(statement, params)
    class Connection(FakeConnection):
        def cursor(self):
            return Cursor()
    monkeypatch.setattr(application_pipeline, "get_persisted_match_by_run_key", lambda *a: None)
    monkeypatch.setattr(application_pipeline, "_document_ready", lambda conn, kind, *a, **k: ready if kind == "cv" else True)
    async def process(*a, **k):
        return Dumpable({})
    async def match(*a, **k):
        return SimpleNamespace(application_id=str(APPLICATION_ID), model_dump=lambda mode: {})
    monkeypatch.setattr(application_pipeline, "process_resume_document", process)
    monkeypatch.setattr(application_pipeline, "take_upload", lambda *a: b"cv")
    monkeypatch.setattr(application_pipeline, "run_and_persist_application_match_ai", match)
    await application_pipeline.run_application_pipeline(Connection(), APPLICATION_ID, embed=False)
    repairs = [(sql, params) for sql, params in statements if "UPDATE candidate_resumes" in sql]
    assert bool(repairs) is ready
    if ready:
        assert "error_code IN ('CANCELLEDERROR', 'PROCESSING_CANCELLED')" in repairs[0][0]
        assert repairs[0][1] == ("resume-1",)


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
    async def no_confirmed_jd(*_args):
        return False
    monkeypatch.setattr(application_pipeline, "embed_confirmed_jd_document", no_confirmed_jd)
    monkeypatch.setattr(application_pipeline, "embed_parsed_cv_document", no_confirmed_jd)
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
    assert set(result["timings_seconds"]) == {
        "cv_processing", "cv_snapshot_reparsed", "cv_processing_breakdown", "jd_processing", "matching", "matching_breakdown", "total",
    }
    assert all(value >= 0 for value in result["timings_seconds"].values() if type(value) in (int, float))
    assert result["timings_seconds"]["cv_snapshot_reparsed"] is True
    assert result["timings_seconds"]["cv_processing_breakdown"] == {}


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
        embedded = False

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, *_args):
            pass

        def fetchone(self):
            return ("confirmed-jd", "hr-confirmed-v1", "human", self.embedded, self.embedded)

    class ConfirmedConnection:
        def cursor(self):
            return ConfirmedCursor()

    monkeypatch.setattr(application_pipeline, "get_settings", lambda: SimpleNamespace(
        active_embedding_model="test-embedding", active_model_name="test-model",
    ))

    conn = ConfirmedConnection()
    assert application_pipeline._document_ready(conn, "jd", "jd-1", require_embedding=False)
    assert not application_pipeline._document_ready(conn, "jd", "jd-1", require_embedding=True)
    ConfirmedCursor.embedded = True
    assert application_pipeline._document_ready(conn, "jd", "jd-1", require_embedding=True)


@pytest.mark.asyncio
async def test_batch_preparation_embeds_confirmed_jd_without_reparsing(monkeypatch):
    class Cursor:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, *_args):
            pass

        def fetchone(self):
            return ("jd-1",)

    class Connection:
        def cursor(self):
            return Cursor()

    calls = []
    monkeypatch.setattr(application_pipeline, "_document_ready", lambda *_args, **_kwargs: False)

    async def embed_jd(_conn, jd_id):
        calls.append(("embed", jd_id))
        return True

    async def parse_jd(*_args, **_kwargs):
        calls.append(("parse",))

    monkeypatch.setattr(application_pipeline, "embed_confirmed_jd_document", embed_jd)
    monkeypatch.setattr(application_pipeline, "process_jd_document", parse_jd)
    assert await application_pipeline.prepare_job_jd(Connection(), APPLICATION_ID, embed=True) == "jd-1"
    assert calls == [("embed", "jd-1")]


@pytest.mark.asyncio
async def test_batch_preparation_reuses_ready_confirmed_jd(monkeypatch):
    class Cursor:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, *_args):
            pass

        def fetchone(self):
            return ("jd-1",)

    class Connection:
        def cursor(self):
            return Cursor()

    monkeypatch.setattr(application_pipeline, "_document_ready", lambda *_args, **_kwargs: True)

    async def should_not_embed(*_args):
        raise AssertionError("Ready JD must be reused")

    monkeypatch.setattr(application_pipeline, "embed_confirmed_jd_document", should_not_embed)
    assert await application_pipeline.prepare_job_jd(Connection(), APPLICATION_ID, embed=True) == "jd-1"


@pytest.mark.asyncio
async def test_pipeline_embeds_existing_cv_without_downloading_or_reparsing(monkeypatch):
    calls = []
    monkeypatch.setattr(application_pipeline, "get_persisted_match_by_run_key", lambda *_args: None)
    monkeypatch.setattr(
        application_pipeline, "_document_ready",
        lambda _conn, source, _id, **_kwargs: source == "jd",
    )

    async def embed_cv(_conn, resume_id):
        calls.append(("embed", resume_id))
        return True

    async def parse_cv(*_args, **_kwargs):
        calls.append(("parse",))

    async def match(_conn, _application_id, **_options):
        return SimpleNamespace(
            application_id=str(APPLICATION_ID),
            model_dump=lambda mode: {"result": {"fit_score": 87}},
        )

    monkeypatch.setattr(application_pipeline, "embed_parsed_cv_document", embed_cv)
    monkeypatch.setattr(application_pipeline, "process_resume_document", parse_cv)
    monkeypatch.setattr(application_pipeline, "run_and_persist_application_match_ai", match)
    result = await application_pipeline.run_application_pipeline(
        FakeConnection(), APPLICATION_ID, embed=True,
    )
    assert result["status"] == "COMPLETED"
    assert calls == [("embed", "resume-1")]
