"""Two-key checkpoints, shared request pacing and transport-only integration tests."""
from __future__ import annotations

import asyncio
import hashlib
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from benchmark.pacing import BenchmarkRateGate, RatePolicy
from benchmark.reliability import PacedEmbeddings, ProviderPacer, _retry_after
from benchmark.run_benchmark import Dataset, LiveMethods, write_reports
from benchmark.run_two_projects import _live, _metadata, _pending_jobs, execute_part
from benchmark.session import SessionSpec, SessionStore, record_id, session_lock, split_cases
from benchmark.tests.test_runner import case, output


def _dataset() -> Dataset:
    first = case()
    return Dataset(name="offline", cases=[first, first.model_copy(update={"id": "b"})])


def _spec(dataset: Dataset) -> SessionSpec:
    return SessionSpec(
        dataset_sha256="fixture", provider="google", model="gemini-fixture",
        embedding_provider="google", embedding_model="embedding-fixture", temperature=0,
        repetitions=2, provider_timeout=30, output_token_limit=4096, thinking_level="low",
        code_sha256={}, parts=split_cases(dataset),
    )


def _store(directory: Path) -> SessionStore:
    store = SessionStore(directory, _spec(_dataset()))
    store.open()
    return store


def _settings(directory: Path) -> SimpleNamespace:
    return SimpleNamespace(security_state_path=str(directory / "application.sqlite3"),
                           ai_calls_per_hour=300, ai_global_calls_per_hour=1500, ai_chars_per_hour=3_000_000)


def test_mvp40_splits_balanced_without_breaking_format_pairs() -> None:
    path = Path("benchmark/datasets/mvp40_8jd_40cv_v2.json")
    dataset = Dataset.model_validate_json(path.read_text(encoding="utf-8"))
    parts = split_cases(dataset)
    assert list(map(len, parts)) == [20, 20]
    assert set(parts[0]).isdisjoint(parts[1])
    assert set(parts[0] + parts[1]) == {item.id for item in dataset.cases}
    for part in parts:
        assert sum(name.startswith("vi-") for name in part) == 10
        assert len({item.reference.jd_id for item in dataset.cases if item.id in part}) == 8
    groups = {}
    for item in dataset.cases:
        if item.equivalent_group:
            groups.setdefault(item.equivalent_group, []).append(item.id)
    assert all(any(set(ids) <= set(part) for part in parts) for ids in groups.values())


def test_two_parts_append_without_recalling_or_losing_first_part(tmp_path: Path) -> None:
    store = _store(tmp_path / "session")
    seen = []

    async def invoke(method: str, item: object) -> dict:
        seen.append((item.id, method))
        return {"response": output().model_dump()}

    asyncio.run(execute_part(_dataset(), store, (1, invoke)))
    before = (store.directory / "raw_outputs.jsonl").read_bytes()
    reopened = _store(store.directory)
    asyncio.run(execute_part(_dataset(), reopened, (1, invoke)))
    assert len(seen) == 6
    asyncio.run(execute_part(_dataset(), reopened, (2, invoke)))
    assert (store.directory / "raw_outputs.jsonl").read_bytes().startswith(before)
    assert len(reopened.rows) == len({record_id(row) for row in reopened.rows}) == 12
    assert reopened.complete(1) and reopened.complete(2)
    write_reports(store.directory, _dataset(), reopened.rows, _metadata(reopened))
    assert len(json.loads((store.directory / "raw_outputs.json").read_text(encoding="utf-8"))) == 12
    assert _metadata(reopened)["complete"]


def test_resume_keeps_failed_attempts_visible_and_skips_them(tmp_path: Path) -> None:
    store = _store(tmp_path / "session")

    async def invalid(method: str, item: object) -> dict:
        return {"response": "invalid json"}

    asyncio.run(execute_part(_dataset(), store, (1, invalid)))
    reopened = _store(store.directory)
    assert all(not row["schema_valid"] and "fit_score" not in row for row in reopened.rows)
    assert _pending_jobs(reopened, 1) == []


def test_changed_configuration_and_unrelated_old_directory_are_rejected(tmp_path: Path) -> None:
    store = _store(tmp_path / "session")
    before = (store.directory / "session.json").read_bytes()
    changed = store.spec.model_copy(update={"model": "different-model"})
    with pytest.raises(ValueError, match="changed"):
        SessionStore(store.directory, changed).open()
    assert (store.directory / "session.json").read_bytes() == before
    unrelated = tmp_path / "old-run"
    unrelated.mkdir()
    (unrelated / "results.csv").write_text("keep me", encoding="utf-8")
    with pytest.raises(ValueError, match="refusing overwrite"):
        SessionStore(unrelated, store.spec).open()
    assert (unrelated / "results.csv").read_text(encoding="utf-8") == "keep me"


def test_truncated_and_duplicate_checkpoints_fail_closed(tmp_path: Path) -> None:
    store = _store(tmp_path / "session")
    checkpoint = store.directory / "raw_outputs.jsonl"
    checkpoint.write_text('{"unfinished":', encoding="utf-8")
    with pytest.raises(ValueError, match="damaged"):
        _store(store.directory)
    row = {"case_id": store.spec.parts[0][0], "method": "llm_only", "repetition": 1, "part": 1}
    checkpoint.write_text((json.dumps(row) + "\n") * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        _store(store.directory)


def test_concurrent_writers_are_rejected_and_owned_lock_released(tmp_path: Path) -> None:
    with session_lock(tmp_path):
        with pytest.raises(ValueError, match="locked"), session_lock(tmp_path):
            pass
    assert not (tmp_path / ".running.lock").exists()


def test_part_two_cannot_start_early(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    args = SimpleNamespace(session_dir=tmp_path / "session", part=2)
    monkeypatch.setattr("benchmark.run_two_projects._gemini_settings", lambda: None)
    monkeypatch.setattr("benchmark.run_two_projects._spec", lambda *_: _spec(_dataset()))
    with pytest.raises(ValueError, match="part 1"):
        _live(args, _dataset())


class Clock:
    """Advance virtual time instead of sleeping or making billable API requests."""

    def __init__(self) -> None:
        self.now = 100.0

    async def sleep(self, seconds: float) -> None:
        self.now += seconds


def test_pacing_survives_restart_and_applies_to_embedding_retry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clock, calls = Clock(), []
    monkeypatch.setattr("benchmark.pacing.time", lambda: clock.now)
    monkeypatch.setattr("benchmark.reliability.asyncio.sleep", clock.sleep)
    policy = RatePolicy(state_path=tmp_path / "pacing.sqlite3")
    gate = BenchmarkRateGate(policy, _settings(tmp_path))

    async def provider(value: object) -> str:
        calls.append(clock.now)
        return "ok"

    async def exercise() -> None:
        first = ProviderPacer(gate=gate)
        await first.invoke(provider, "llm")
        second = ProviderPacer(gate=BenchmarkRateGate(policy, _settings(tmp_path)))
        await second.invoke(provider, ["embedding"])
        await second.invoke(provider, "retry-slot")

    asyncio.run(exercise())
    assert calls == [100, 120, 140]


def test_gate_waits_for_existing_application_quota_without_reset(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clock = Clock()
    monkeypatch.setattr("benchmark.pacing.time", lambda: clock.now)
    monkeypatch.setattr("benchmark.pacing.asyncio.sleep", clock.sleep)
    settings = _settings(tmp_path)
    key = hashlib.sha256(b"ai-calls:background").hexdigest()
    with sqlite3.connect(settings.security_state_path) as conn:
        conn.execute("CREATE TABLE counters(key TEXT, window INTEGER, used INTEGER)")
        conn.execute("INSERT INTO counters VALUES (?, 0, 300)", (key,))
    gate = BenchmarkRateGate(RatePolicy(state_path=tmp_path / "pacing.sqlite3"), settings)
    asyncio.run(gate.acquire("prompt"))
    assert clock.now == 3601
    with sqlite3.connect(settings.security_state_path) as conn:
        assert conn.execute("SELECT used FROM counters").fetchone()[0] == 300


def test_rolling_minute_and_hour_windows_are_enforced(tmp_path: Path) -> None:
    policy = RatePolicy(state_path=tmp_path / "pacing.sqlite3", per_minute=2, per_hour=3)
    gate = BenchmarkRateGate(policy, _settings(tmp_path))
    assert gate._own_delay([100, 120], 140) == 20
    assert gate._own_delay([100, 120, 160], 180) == 3520


def test_embedding_retry_override_does_not_change_application_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    from src.services import embeddings

    settings = SimpleNamespace(llm_max_retries=2, active_embedding_provider="google",
                               active_embedding_model="fixture", openai_api_key="", openai_base_url="",
                               openai_embedding_base_url="", google_api_key="fixture-not-a-real-key",
                               llm_timeout_seconds=30)
    settings.model_copy = lambda *, update: SimpleNamespace(**{**vars(settings), **update})
    seen = []
    monkeypatch.setattr(embeddings, "get_settings", lambda: settings)
    monkeypatch.setattr(embeddings, "_build_embeddings", lambda value: seen.append(value.llm_max_retries) or object())
    monkeypatch.setattr(embeddings, "_embeddings_cache", {})
    embeddings.get_embeddings(max_retries=0)
    embeddings.get_embeddings()
    assert seen == [0, 2] and settings.llm_max_retries == 2


def test_retry_after_is_respected_and_each_attempt_reenters_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    visits, sleeps = [], []

    class Gate:
        async def acquire(self, value: object) -> None:
            visits.append(value)

    async def sleep(seconds: float) -> None:
        sleeps.append(seconds)

    async def provider(value: object) -> str:
        if len(visits) == 1:
            raise HTTPException(429, headers={"Retry-After": "75"})
        return "ok"

    monkeypatch.setattr("benchmark.reliability.asyncio.sleep", sleep)
    pacer = ProviderPacer(gate=Gate(), retries=1, backoff=60, jitter=0)
    assert asyncio.run(pacer.invoke(provider, "input")) == "ok"
    assert len(visits) == 2 and sleeps == [75]
    wrapped = HTTPException(429, headers={"Retry-After": "60"})
    wrapped.__cause__ = HTTPException(429, headers={"Retry-After": "120"})
    assert _retry_after(wrapped) == 120


def test_embedding_batches_all_pass_through_the_same_pacer() -> None:
    calls = []

    class Embeddings:
        async def aembed_documents(self, values: list[str]) -> list[list[float]]:
            calls.append(values)
            return [[1.0] for _ in values]

    pacer = ProviderPacer()
    vectors = asyncio.run(PacedEmbeddings(Embeddings(), pacer).aembed_documents(["Python"] * 205))
    assert list(map(len, calls)) == [100, 100, 5]
    assert len(pacer.events) == 3 and len(vectors) == 205


def test_safe_transport_disables_sdk_retry_and_keeps_vector_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    from src.services.semantic_matching import _vector_cache

    retries, vectors = [], []

    class Embeddings:
        async def aembed_documents(self, values: list[str]) -> list[list[float]]:
            vectors.append(values)
            return [[1.0, 0.0] for _ in values]

    def llm(**options: object) -> object:
        retries.append(options)
        return object()

    def embeddings(**options: object) -> Embeddings:
        retries.append(options)
        return Embeddings()

    _vector_cache.clear()
    monkeypatch.setattr("src.services.llm.get_llm", llm)
    monkeypatch.setattr("src.services.embeddings.get_embeddings", embeddings)
    live = LiveMethods(_dataset().weights, safe_transport=True, embeddings=True)
    matcher = live._paced_matcher()
    asyncio.run(matcher.best_matches(["Docker"], ["Python"], 0.76))
    asyncio.run(matcher.best_matches(["Docker"], ["Python"], 0.76))
    assert retries == [{"max_retries": 0}, {"max_retries": 0}]
    assert len(vectors) == 1 and len(live.pacer.events) == 1
