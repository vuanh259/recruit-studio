"""Offline tests for part 1: no real model, credentials, DB or embeddings."""
from __future__ import annotations

import argparse
import ast
import asyncio
import csv
import json
from pathlib import Path

import pytest

from benchmark import jd_parsing_metrics as metrics
from benchmark import run_jd_parsing as runner
from benchmark.reliability import ProviderPacer
from benchmark.run_benchmark import Dataset
from benchmark.session import read_records
from src.config import Settings
from src.models.jd import StructuredJD


@pytest.fixture
def dataset() -> Dataset:
    """Use the approved on-disk source contract without regenerating gold."""
    return Dataset.model_validate_json(runner.DATASET.read_text(encoding="utf-8"))


@pytest.fixture
def args(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> argparse.Namespace:
    """CLI options and isolated settings cannot accidentally call configured real providers."""
    settings = Settings(_env_file=None, ai_provider="google", model_name="fixture", google_api_key="test-key")
    monkeypatch.setattr("src.config.get_settings", lambda: settings)
    return argparse.Namespace(dataset=runner.DATASET, jd_batch=None, repetitions=3, operator="Dat",
        session_dir=tmp_path / "results", report_dir=tmp_path / "reports", workers=2, rpm=14,
        tpm=200_000, max_retries=0, timeout=120, max_output_tokens=4096,
        live=False, retry_failed=False, allow_provisional=False)


def test_unique_jds_and_snapshot_excludes_cvs(dataset: Dataset, args: argparse.Namespace) -> None:
    """Forty pairs yield eight source JDs, rather than forty repeated JD model calls."""
    inputs = runner.inputs_from_dataset(dataset, args)
    assert len(inputs) == 8
    assert len({item.text for item in inputs}) == 8
    assert len(dataset.cases) == 40
    snapshot = json.dumps([item.model_dump() for item in inputs])
    assert "cv_text" not in snapshot and "structured_cv" not in snapshot
    args.jd_batch = 7
    selected = runner.inputs_from_dataset(dataset, args)
    assert len(selected) == 1 and selected[0].jd_id == "en-data"


def test_selection_and_only_jd_approval_are_enforced(dataset: Dataset, args: argparse.Namespace) -> None:
    """Parse-only approvals are per JD, not inherited from other JDs or CV answers."""
    args.jd_batch = 1
    dataset.reference_jds["vi-java"].review.status = "pending"
    with pytest.raises(ValueError, match="approval"):
        runner.inputs_from_dataset(dataset, args)
    args.allow_provisional = True
    assert len(runner.inputs_from_dataset(dataset, args)) == 1
    args.jd_batch = 0
    with pytest.raises(ValueError, match="between"):
        runner.inputs_from_dataset(dataset, args)


def test_jd_hash_mismatch_is_rejected(dataset: Dataset, args: argparse.Namespace) -> None:
    """Changing one copy of a JD must not silently pair an unrelated reference."""
    dataset.cases[0].jd_text += " Changed"
    with pytest.raises(ValueError, match="mismatch"):
        runner.inputs_from_dataset(dataset, args)


def test_order_aliases_and_evidence_do_not_change_metrics() -> None:
    """Only reviewed identity aliases are equivalent; prose evidence is not compared."""
    gold = StructuredJD(job_title="Engineer", required_skills=[{"name": "VueJS"},
        {"name": "SQL choice", "alternatives": ["PostgreSQL", "MySQL"], "minimum_years": 3}])
    parsed = StructuredJD(job_title="ENGINEER", required_skills=[{
        "name": "different group label", "alternatives": ["MySQL", "PostgreSQL"], "minimum_years": 3.0},
        {"name": "Vue.js", "evidence": [{"text": "Vue.js required"}]}])
    result = metrics.compare_jd(gold, parsed)
    assert result["skill_identity"]["f1"] == 1
    assert result["skill_conditions"]["f1"] == 1
    assert result["field_correct"] == result["field_count"] == 2


@pytest.mark.parametrize("items", [[{"name": "A"}, {"name": "B Testing"}],
                                  [{"name": "A / B Testing", "alternatives": ["A", "B Testing"]}]])
def test_broken_atomic_names_are_not_normalized_away(items: list[dict]) -> None:
    """The benchmark must detect the historical slash bug independently of product rules."""
    gold = StructuredJD(required_skills=[{"name": "A/B Testing"}])
    result = metrics.compare_jd(gold, StructuredJD(required_skills=items))
    assert result["skill_identity"]["tp"] == 0
    assert result["skill_identity"]["fn"] == 1
    assert result["skill_identity"]["f1"] == 0


def test_missing_duplicate_and_preference_reclassification_are_penalized() -> None:
    """A duplicate is a false positive, not a second correct skill."""
    gold = StructuredJD(required_skills=[{"name": "Python"}, {"name": "SQL"}])
    actual = StructuredJD(required_skills=[{"name": "Python"}, {"name": "Python"}],
                          preferred_skills=[{"name": "SQL"}])
    score = metrics.compare_jd(gold, actual)["skill_identity"]
    assert (score["tp"], score["fp"], score["fn"]) == (1, 2, 1)
    assert score["precision"] == pytest.approx(1 / 3)
    assert score["recall"] == .5


def test_qualifications_and_empty_fields_have_honest_denominators() -> None:
    """Name coverage cannot hide missing years/levels; empty pairs are N/A."""
    gold = StructuredJD(required_skills=[{"name": "Python", "minimum_years": 3, "proficiency": "Strong"}])
    actual = StructuredJD(required_skills=[{"name": "Python"}])
    result = metrics.compare_jd(gold, actual)
    assert result["skill_identity"]["f1"] == 1
    assert result["skill_conditions"]["f1"] == 0
    assert result["field_count"] == 1 and result["field_correct"] == 0
    assert metrics.compare_jd(StructuredJD(), StructuredJD())["skill_identity"]["f1"] is None


@pytest.mark.parametrize("field,expected,actual", [
    ("experience_requirements", [{"minimum_years_relevant": 7}], [{"minimum_years_relevant": 3}]),
    ("experience_requirements", [{}], [{"relevant_domains": ["Logistics"]}]),
    ("education_requirements", [{"minimum_level": "Bachelor", "required": False}], [{"minimum_level": "Bachelor"}]),
    ("certification_requirements", [{"name": "CKA"}], [{"name": "CKAD"}]),
    ("language_requirements", [{"name": "English", "proficiency": "B2"}], [{"name": "English"}]),
])
def test_other_criterion_fields_detect_constraints(field: str, expected: list, actual: list) -> None:
    """Explicit experience, education, certificate and language conditions remain strict."""
    result = metrics.compare_jd(StructuredJD(**{field: expected}), StructuredJD(**{field: actual}))
    assert result["fields"][field]["exact"] is False
    assert result["fields"][field]["fn"] == result["fields"][field]["fp"] == 1


class OfflineProvider:
    """Exercise the real JDParser without contacting a model."""

    def __init__(self) -> None:
        """Capture requests to prove golden answers never enter model messages."""
        self.messages: list = []

    def with_structured_output(self, schema: type) -> OfflineProvider:
        """Require exactly the product's structured JD contract."""
        assert schema is StructuredJD
        return self

    async def ainvoke(self, messages: list) -> StructuredJD:
        """Return a synthetic, source-supported parse for an offline integration test."""
        self.messages = messages
        return StructuredJD(job_title="Data Engineer", required_skills=[{"name": "Python",
            "evidence": [{"text": "Python"}]}])


@pytest.mark.asyncio
async def test_real_parser_receives_source_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """No CV, golden answer, matching scorer or embedding provider is invoked."""
    provider = OfflineProvider()
    monkeypatch.setattr(runner, "get_llm", lambda **kwargs: provider)
    item = runner.JDInput(jd_id="independent", text="Job title: Data Engineer\nRequired skills: Python\n"
        "Responsibilities:\nBuild reliable backend APIs for the engineering team.",
        reference=StructuredJD(job_title="SECRET_GOLD_TITLE", required_skills=[{"name": "GoldenOnlySkill"}]), review={})
    row = await runner.evaluate_jd((item, 1), ProviderPacer())
    assert row["schema_valid"]
    assert row["metrics"]["skill_identity"]["f1"] == 0
    prompt = str([message.content for message in provider.messages])
    assert "Data Engineer" in prompt and "SECRET_GOLD_TITLE" not in prompt and "GoldenOnlySkill" not in prompt
    assert row["parsed_jd"]["job_title"] == "Data Engineer"


def synthetic_row(item: runner.JDInput, rep: int) -> dict:
    """A deterministic synthetic output, never a claimed live result."""
    return {"case_id": item.jd_id, "method": "jd_parser", "repetition": rep, "schema_valid": True,
            "error_type": None, "error_code": None, "parsed_jd": item.reference.model_dump(mode="json"),
            "metrics": metrics.compare_jd(item.reference, item.reference), "provider_events": [],
            "recorded_at": "2026-10-17T00:00:00+00:00", "latency_seconds": 1}


@pytest.mark.asyncio
async def test_checkpoint_resume_report_and_config_guard(dataset: Dataset, args: argparse.Namespace,
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    """Resume avoids repeat charges; changed code/model/config cannot mix into the same run."""
    args.jd_batch, args.repetitions = 1, 2
    inputs = runner.inputs_from_dataset(dataset, args)
    spec = runner.specification(dataset, inputs, args)
    calls = []

    async def fake(task: tuple, pacer: ProviderPacer) -> dict:
        calls.append(task)
        return synthetic_row(*task)

    monkeypatch.setattr(runner, "evaluate_jd", fake)
    await runner.execute(inputs, spec, args)
    await runner.execute(inputs, spec, args)
    assert len(calls) == 2 and len(read_records(args.session_dir)) == 2
    snapshot = (args.session_dir / "dataset_snapshot.json").read_text(encoding="utf-8")
    assert "cv_text" not in snapshot
    report = next(args.report_dir.glob("*.md")).read_text(encoding="utf-8")
    assert "người chạy: Dat" in report and "duyệt golden: Dat" in report
    assert "(Việt Nam)" in report and "vi-java | 2/2" in report
    assert len(report.splitlines()) < 50
    assert (args.session_dir / "results.csv").exists()
    with pytest.raises(ValueError, match="NEW"):
        await runner.execute(inputs, spec.model_copy(update={"model": "another"}), args)


@pytest.mark.asyncio
async def test_only_explicit_failed_retry_is_appended(dataset: Dataset, args: argparse.Namespace,
                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    """A failed original remains in the journal and is never silently erased or scored zero."""
    args.jd_batch, args.repetitions = 1, 1
    inputs = runner.inputs_from_dataset(dataset, args)
    spec = runner.specification(dataset, inputs, args)
    calls = []

    async def fake(task: tuple, pacer: ProviderPacer) -> dict:
        row = synthetic_row(*task)
        if not calls:
            row.update(schema_valid=False, metrics=None, parsed_jd=None, error_type="JDParsingError")
        calls.append(task)
        return row

    monkeypatch.setattr(runner, "evaluate_jd", fake)
    for _ in range(2):
        with pytest.raises(ValueError, match="failed"):
            await runner.execute(inputs, spec, args)
    assert len(calls) == 1
    args.retry_failed = True
    await runner.execute(inputs, spec, args)
    assert len(calls) == 2
    journal = read_records(args.session_dir)
    assert [row["schema_valid"] for row in journal] == [False, True]
    assert journal[1]["attempt_number"] == 2


def test_failed_csv_and_summary_do_not_invent_scores(tmp_path: Path) -> None:
    """Failed results have blank fields; one successful result cannot establish stability."""
    failed = {"case_id": "failure", "repetition": 1, "schema_valid": False, "metrics": None,
              "error_type": "TimeoutError", "latency_seconds": 2}
    runner.write_csv(tmp_path / "results.csv", [failed])
    with (tmp_path / "results.csv").open(encoding="utf-8-sig", newline="") as stream:
        row = next(csv.DictReader(stream))
    assert row["skill_f1"] == row["field_count"] == ""
    summary = metrics.jd_summary([failed])
    assert summary["successful"] == 0 and summary["skill_identity"]["f1"] is None
    assert summary["stable_scored_fields"] is None


def test_stability_ignores_order_but_not_different_invented_skills() -> None:
    """Equivalent order variations remain stable, while two different wrong outputs do not."""
    gold = StructuredJD(required_skills=[{"name": "Python"}])
    first = metrics.compare_jd(gold, StructuredJD(required_skills=[{"name": "SQL"}, {"name": "Git"}]))
    reordered = metrics.compare_jd(gold, StructuredJD(required_skills=[{"name": "Git"}, {"name": "SQL"}]))
    changed = metrics.compare_jd(gold, StructuredJD(required_skills=[{"name": "Java"}, {"name": "SQL"}]))
    base = {"schema_valid": True, "latency_seconds": 1}
    assert metrics.jd_summary([{**base, "metrics": first}, {**base, "metrics": reordered}])["stable_scored_fields"]
    assert not metrics.jd_summary([{**base, "metrics": first}, {**base, "metrics": changed}])["stable_scored_fields"]


def test_dry_run_never_writes_or_calls(dataset: Dataset, args: argparse.Namespace,
                                      monkeypatch: pytest.MonkeyPatch) -> None:
    """A plan needs no provider access or result directory."""
    monkeypatch.setattr(runner, "arguments", lambda: args)
    monkeypatch.setattr(runner, "get_llm", lambda **kwargs: pytest.fail("No live access"))
    runner.main()
    assert not args.session_dir.exists() and not args.report_dir.exists()


@pytest.mark.parametrize("provider", ["google", "openai"])
def test_live_requires_chat_key_only(provider: str, args: argparse.Namespace,
                                    monkeypatch: pytest.MonkeyPatch) -> None:
    """The unused embedding provider must not require credentials or API initialization."""
    settings = Settings(_env_file=None, ai_provider=provider, model_name="fixture",
        embedding_provider="openai" if provider == "google" else "google",
        openai_api_key="test-key" if provider == "openai" else "",
        google_api_key="test-key" if provider == "google" else "")
    monkeypatch.setattr("src.config.get_settings", lambda: settings)
    dataset = Dataset.model_validate_json(runner.DATASET.read_text(encoding="utf-8"))
    inputs = runner.inputs_from_dataset(dataset, args)
    spec = runner.specification(dataset, inputs, args)
    runner.validate_live(spec)
    setattr(settings, "openai_api_key" if provider == "openai" else "google_api_key", "")
    with pytest.raises(ValueError, match="key"):
        runner.validate_live(spec)
    assert not args.session_dir.exists()


@pytest.mark.asyncio
async def test_bounded_workers_and_terminal_failure_stop(dataset: Dataset, args: argparse.Namespace,
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    """Workers are bounded and a terminal quota failure does not schedule the entire dataset."""
    args.workers = 1
    inputs = runner.inputs_from_dataset(dataset, args)
    spec = runner.specification(dataset, inputs, args)
    calls = []

    async def fake(task: tuple, pacer: ProviderPacer) -> dict:
        calls.append(task)
        row = synthetic_row(*task)
        row.update(schema_valid=False, parsed_jd=None, metrics=None, error_type="JDParsingError",
                   provider_events=[{"terminal": True, "status_code": 429}])
        return row

    monkeypatch.setattr(runner, "evaluate_jd", fake)
    with pytest.raises(ValueError, match="Incomplete"):
        await runner.execute(inputs, spec, args)
    assert len(calls) == 1 and len(read_records(args.session_dir)) == 1
    assert next(args.report_dir.glob("*.md")).exists()


@pytest.mark.asyncio
async def test_cancellation_exports_saved_results_and_releases_lock(dataset: Dataset, args: argparse.Namespace,
                                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    """Interruptions retain already-saved work and produce a clearly partial report."""
    args.jd_batch, args.workers, args.repetitions = 1, 1, 2
    inputs = runner.inputs_from_dataset(dataset, args)
    spec = runner.specification(dataset, inputs, args)
    calls = []

    async def fake(task: tuple, pacer: ProviderPacer) -> dict:
        calls.append(task)
        if len(calls) == 2:
            raise asyncio.CancelledError()
        return synthetic_row(*task)

    monkeypatch.setattr(runner, "evaluate_jd", fake)
    with pytest.raises(asyncio.CancelledError):
        await runner.execute(inputs, spec, args)
    assert len(read_records(args.session_dir)) == 1
    assert not (args.session_dir / ".running.lock").exists()
    assert "Tiến độ: 1/2" in next(args.report_dir.glob("*.md")).read_text(encoding="utf-8")


def test_new_functions_follow_project_style() -> None:
    """New code has docstrings, annotations, <=30 lines and <=3 explicit parameters."""
    for module in (metrics, runner):
        tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            assert node.end_lineno - node.lineno + 1 <= 30, node.name
            assert ast.get_docstring(node) and node.returns, node.name
            params = [item for item in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
                      if item.arg != "self"]
            assert len(params) <= 3 and all(item.annotation for item in params), node.name


def test_aggregate_tn_is_defined_only_for_closed_field_presence() -> None:
    """Do not manufacture true negatives for open-vocabulary extraction."""
    gold = StructuredJD(required_skills=[{"name": "Python"}])
    actual = StructuredJD(required_skills=[{"name": "SQL"}])
    row = {"schema_valid": True, "metrics": metrics.compare_jd(gold, actual)}
    result = metrics.aggregate_jd_metrics([row])
    assert "tn" not in result["skills"]
    assert result["skills"]["fp"] == result["skills"]["fn"] == 1
    assert result["field_presence"]["tn"] == 6
    assert result["field_presence"]["tp"] == 1


def test_append_report_is_idempotent_and_does_not_rewrite_history(tmp_path: Path) -> None:
    """Saved reports can be enriched offline without changing model runs or old timestamps."""
    run = tmp_path / "run"
    run.mkdir()
    runner.write_json(run / "results.json", [])
    report = tmp_path / "BAO_CAO_JD_PARSE_run.md"
    original = "# Existing\nTime: original\n"
    report.write_text(original, encoding="utf-8")
    runner.append_existing_summary(run, tmp_path)
    runner.append_existing_summary(run, tmp_path)
    text = report.read_text(encoding="utf-8")
    assert text.startswith(original) and text.count("## Kết quả tổng hợp") == 1
