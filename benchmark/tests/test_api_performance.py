"""Offline HTTP protocol, fixed-reference, streaming and timing tests; no paid provider calls."""
from __future__ import annotations

import ast
import json
from collections.abc import Callable
from pathlib import Path
from uuid import UUID

import httpx
import pytest

from benchmark import api_evaluation as contract
from benchmark import run_api_performance as runner
from benchmark.run_api_evaluation import Api, cv_timing_table
from benchmark.tests.test_api_evaluation import response_for


@pytest.fixture
def reference() -> contract.Reference:
    """Use the frozen reference without importing any historical run's actual labels."""
    return contract.Reference.model_validate_json(contract.REFERENCE.read_text(encoding="utf-8"))


def source_for(reference: contract.Reference) -> dict[str, dict]:
    """Create fake source identities, not claimed benchmark outputs."""
    return {case.id: {"case_id": case.id, "completed": True, "pass": index != 9, "runtime": {
        "job_id": str(UUID(int=index + 1)), "application_id": str(UUID(int=index + 101)),
        "model": "fixture", "embedding_model": "fixture-embedding"}}
        for index, case in enumerate(reference.cases)}


def fake_api(handler: Callable[[httpx.Request], httpx.Response]) -> Api:
    """Use the actual runner client over in-process HTTP transport, never the local server."""
    api = Api("http://127.0.0.1:8000", 1)
    api.client.close()
    api.client = httpx.Client(base_url="http://127.0.0.1:8000", transport=httpx.MockTransport(handler))
    return api


def test_source_allows_nonpassing_completed_cases_and_rejects_missing_or_changed_gold(
    reference: contract.Reference, tmp_path: Path,
) -> None:
    """No selection of source passes or relabelling from outputs is allowed."""
    frozen = reference.model_copy(update={"status": "approved", "reviewer": "test", "reviewed_on": "2026-10-18",
                                         "cases": [case.model_copy(update={"reviewed": True}) for case in reference.cases]})
    rows = list(source_for(frozen).values())
    (tmp_path / "reference.json").write_text(frozen.model_dump_json(), encoding="utf-8")
    raw = tmp_path / "raw_outputs.jsonl"
    raw.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    assert len(runner.load_source(tmp_path, frozen)) == 10
    with pytest.raises(ValueError, match="match exactly"):
        runner.load_source(tmp_path, frozen.model_copy(update={"fair_p95_seconds": 41}))
    raw.write_text("\n".join(json.dumps(row) for row in rows[:9]), encoding="utf-8")
    with pytest.raises(ValueError, match="exactly one"):
        runner.load_source(tmp_path, frozen)


def test_groups_keep_jd_weights_and_source_ownership(reference: contract.Reference) -> None:
    """Different jobs/weights cannot be batched together just to obtain a larger concurrency number."""
    groups = runner.group_cases(reference.cases)
    assert sum(map(len, groups)) == 10 and len(groups) > 1
    for group in groups:
        assert all(case.jd_text == group[0].jd_text and case.weights == group[0].weights for case in group)
    left = reference.cases[1]
    right = left.model_copy(update={"id": "modified-weights", "weights": {"required_skills": 1}})
    assert len(runner.group_cases([left, right])) == 2
    source = source_for(reference)
    assert len(runner.source_groups(reference.cases, source)) == 10


@pytest.mark.parametrize("reparsed", [False, True, None])
def test_warm_reuses_snapshots_not_whole_results_and_marks_misses(reference: contract.Reference, reparsed: bool | None) -> None:
    """Warm means a new matching result with force false, not force true or a fast ACK/cache miss."""
    case, requests = reference.cases[0], []
    def handle(request: httpx.Request) -> httpx.Response:
        """Return protocol fixtures and record the requested pipeline options."""
        requests.append(request)
        if request.url.path.endswith("/pipeline"):
            return httpx.Response(200, json={"status": "COMPLETED", "ai_mode": "live", "reused": False,
                                            "timings_seconds": {"cv_snapshot_reparsed": reparsed}})
        return httpx.Response(200, json=response_for(case))
    api = fake_api(handle)
    row = runner.warm_one(api, case, {"source": source_for(reference), "reference": reference})
    assert row["completed"] and row["pass"] is (reparsed is False)
    assert row["mode_verified"] is (reparsed is False)
    assert json.loads(requests[0].content) == {"embed": True, "use_embeddings": True, "enhance_with_llm": True, "force": False}
    assert requests[0].headers.get("Idempotency-Key")
    assert len(requests) == 2 and requests[-1].url.path.endswith("/screening")
    api.client.close()


def test_stream_requires_terminal_complete_and_does_not_log_worker_secrets(tmp_path: Path) -> None:
    """HTTP 200/started does not equal completion; safe progress strips arbitrary strings."""
    payload = [{"type": "started", "total": 1}, {"type": "item", "status": "failed",
               "application_id": str(UUID(int=1)), "error": "SECRET_PROVIDER_TRACE"},
               {"type": "complete", "total": 1, "failed": 1}]
    api = fake_api(lambda request: httpx.Response(200, text="\n".join(json.dumps(item) for item in payload)))
    context = {"concurrency": 3, "batch_started": runner.time.perf_counter(), "directory": tmp_path}
    batch = {"job_id": str(UUID(int=2)), "application_ids": [str(UUID(int=1))]}
    events = runner.stream_batch(api, batch, context)
    assert events[-1]["type"] == "complete" and "SECRET" not in json.dumps(events)
    assert "SECRET" not in (tmp_path / "batch_events.jsonl").read_text()
    api.client.close()
    api = fake_api(lambda request: httpx.Response(200, text=json.dumps(payload[0])))
    with pytest.raises(ValueError, match="did not complete"):
        runner.stream_batch(api, batch, context)
    api.client.close()


def test_batch_timing_events_retain_only_numeric_allowlisted_fields() -> None:
    """Timings are not an unrestricted channel for model payloads or accidental PII."""
    result = runner.safe_batch_event({"type": "item", "status": "completed", "timings_seconds": {
        "cv_processing": 2.0, "cv_snapshot_reparsed": True, "password": "SECRET",
        "matching_breakdown": {"llm_explanation": .5, "input": "SECRET"},
        "cv_processing_breakdown": {"llm_parse_and_validation": 1.5, "token": "SECRET"}}})
    assert "SECRET" not in json.dumps(result)
    assert result["timings_seconds"]["cv_snapshot_reparsed"] is True
    assert result["timings_seconds"]["cv_processing_breakdown"] == {"llm_parse_and_validation": 1.5}


@pytest.mark.parametrize("mode,status,reparsed,valid", [
    ("batch", "completed", True, True), ("batch", "completed", False, False),
    ("batch-cache", "skipped", None, True), ("batch-cache", "completed", True, False),
])
def test_batch_modes_cannot_claim_a_cache_hit_or_new_input_without_proof(
    reference: contract.Reference, mode: str, status: str, reparsed: bool | None, valid: bool,
) -> None:
    """Real skipped/cache and newly parsed completion are different outcomes even if both get the same score."""
    case = reference.cases[0]
    binding = source_for(reference)[case.id]["runtime"]
    events = [{"type": "item", "application_id": binding["application_id"], "status": status,
               "timings_seconds": {"cv_snapshot_reparsed": reparsed}}]
    api = fake_api(lambda request: httpx.Response(200, json=response_for(case)))
    row = runner.batch_result(api, case, {"reference": reference, "mode": mode, "bindings": {case.id: binding},
        "events": events, "batch_started": runner.time.perf_counter() - 2})
    assert row["completed"] and row["mode_verified"] is valid and row["pass"] is valid
    assert row["elapsed_seconds"] >= 2
    assert row["cache_hit"] is (status == "skipped")
    api.client.close()


def test_real_http_batch_contract_is_used_instead_of_client_parallel_pipeline(reference: contract.Reference, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """One JD/group, uploads, NDJSON batch endpoint and persisted GETs are all exercised offline."""
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    cases, requests, job_id, apps = reference.cases[1:3], [], str(UUID(int=1)), [str(UUID(int=11)), str(UUID(int=12))]
    def handle(request: httpx.Request) -> httpx.Response:
        """Serve only expected real API protocol stages; individual pipeline calls fail the test."""
        requests.append(request)
        path = request.url.path
        if path.endswith("/pipeline"):
            pytest.fail("Must call the batch endpoint")
        if path == "/api/v1/jobs":
            return httpx.Response(201, json={"id": job_id})
        if path.endswith("/analyze"):
            return httpx.Response(200, json={"required_skills": ["live-extraction"]})
        if path.endswith("/upload"):
            return httpx.Response(200, json={"application_id": apps[sum(r.url.path.endswith('/upload') for r in requests) - 1]})
        if path.endswith("/batch"):
            body = json.loads(request.content)
            assert body["application_ids"] == apps and body["concurrency"] == 3
            events = [{"type": "item", "status": "completed", "application_id": app,
                       "timings_seconds": {"cv_snapshot_reparsed": True}} for app in apps] + [{"type": "complete"}]
            return httpx.Response(200, text="\n".join(json.dumps(e) for e in events))
        if path.endswith("/screening"):
            return httpx.Response(200, json=response_for(cases[apps.index(path.split('/')[-2])]))
        return httpx.Response(200, json={})
    api = fake_api(handle)
    context = {"reference": reference, "mode": "batch", "directory": tmp_path, "concurrency": 3, "backend": {"model": "fixture", "embedding_model": "fixture-embedding"}}
    rows, timing = runner.batch_group(api, cases, context)
    assert len(rows) == 2 and all(row["pass"] for row in rows) and timing["count"] == 2 and sum(r.url.path.endswith("/analyze") for r in requests) == 1
    api.client.close()


def test_performance_evidence_exports_preserve_missing_timings_and_fixed_denominator(
    reference: contract.Reference, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Generate reports offline, retaining missing-step markers and source provenance rather than inventing timings."""
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    directory = tmp_path / "run"
    directory.mkdir()
    (tmp_path / "benchmark").mkdir()
    context = {"mode": "warm", "directory": directory, "reference": reference, "source": source_for(reference),
               "source_dir": "fixture-source", "started_at": "fixture-time", "concurrency": 3}
    row = {**runner.initial_row(reference.cases[0], reference), "completed": True, "pass": True, "elapsed_seconds": 2}
    runner.record_rows(context, [row])
    stats = runner.performance_summary([row], [{"count": 1, "wall_seconds": 2}], 3)
    runner.export_performance(context, [row], stats)
    assert (directory / "results.csv").is_file()
    assert json.loads((directory / "summary.json").read_text())["accuracy"] == .1
    report = (directory / "summary.md").read_text(encoding="utf-8")
    assert "| llm_parse_and_validation | 0 | — | — | — |" in report
    assert (tmp_path / "benchmark" / "BAO_CAO_API_PERFORMANCE_run.md").is_file()


def test_latency_stats_missing_values_and_throughput_are_not_fake_zeroes() -> None:
    """Successful latency excludes errors, but accuracy still uses all ten cases."""
    stats = runner.performance_summary([{"pass": True, "completed": True, "elapsed_seconds": 2},
        {"pass": False, "completed": False, "elapsed_seconds": .001}], [{"wall_seconds": 10}], 30)
    assert stats["accuracy"] == .1 and stats["latency_seconds"]["count"] == 1
    assert stats["completed_per_minute"] == 6 and stats["completed_per_minute_total"] == 2
    assert contract.latency_statistics([]) == {"count": 0, "mean": None, "median": None, "p95": None}
    assert "| llm_parse_and_validation | 0 | — | — | — |" in cv_timing_table([{}])
    assert contract.latency_statistics([1, 2, 3, 4])["median"] == 2.5


def test_new_performance_helpers_follow_style() -> None:
    """Keep named runner helpers short and documented without hiding code in giant lambdas."""
    tree = ast.parse(Path(runner.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            assert node.end_lineno - node.lineno + 1 <= 30, node.name
            assert ast.get_docstring(node) and node.returns is not None, node.name
            assert len(node.args.args) + len(node.args.kwonlyargs) <= 3, node.name
