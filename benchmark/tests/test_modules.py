"""Offline tests for modular benchmarks and reconstructed source files; never call real AI."""
from __future__ import annotations

import argparse
import ast
import asyncio
import csv
import hashlib
import io
import json
from pathlib import Path

import pytest
from fastapi import HTTPException

from benchmark import interview_adapter, module_adapters, module_metrics, module_reports, prepare_cv_files, run_modules
from benchmark.module_metrics import compare_cv
from benchmark.reliability import ProviderPacer
from benchmark.run_benchmark import Dataset
from benchmark.run_session import DATASET
from benchmark.session import read_records
from src.config import Settings
from src.models.cv import StructuredCV
from src.services.document_extractor import extract_document
from src.services.interview_service import InterviewDrafts


@pytest.fixture
def dataset() -> Dataset:
    """Load the actual approved v3 reference without downloading or regenerating answers."""
    return Dataset.model_validate_json(DATASET.read_text(encoding="utf-8"))


@pytest.fixture
def options(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> argparse.Namespace:
    """All tests default to isolated settings and temporary output directories."""
    settings = Settings(_env_file=None, ai_provider="google", model_name="fixture", google_api_key="test-key")
    monkeypatch.setattr("src.config.get_settings", lambda: settings)
    return argparse.Namespace(part=4, dataset=DATASET, manifest=Path("data/benchmark-v3/manifest.json"),
        variants=["base"], smoke=True, jd_batch=None, repetitions=1, operator="Dat",
        session_dir=tmp_path / "runs", report_dir=tmp_path / "reports", workers=2,
        rpm=14, tpm=200_000, max_retries=0, timeout=120, max_output_tokens=4096,
        live=False, offline=False, no_embeddings=True, retry_failed=False, allow_provisional=False, report_only=None)


def test_source_ids_and_fact_preserving_variants() -> None:
    """Every case can be linked to a real source ID; formatting must not invent candidate facts."""
    assert prepare_cv_files.source_identity("vi-java-r00040-match") == ("vision", "r00040")
    assert prepare_cv_files.source_identity("en-j_000003-R_008183-match") == ("matching", "R_008183")
    with pytest.raises(ValueError):
        prepare_cv_files.source_identity("../../secret")
    text = "Skills: Python, SQL\nExperience:\n- Built services for 12 years."
    phrasing = prepare_cv_files.variant_text(text, "phrasing")
    noise = prepare_cv_files.variant_text(text, "noise")
    assert "Technical skills:" in phrasing and "12 years" in phrasing
    assert "Python," in noise and "12" in noise and "Built" in noise
    assert " ".join(noise.replace("•", "-").split()) == " ".join(text.split())


def test_docx_reconstruction_keeps_text_and_non_cv_has_no_cv_header() -> None:
    """Reconstructed documents remain selectable, not images; a non-CV fixture stays non-CV."""
    content = prepare_cv_files.docx_bytes("Skills: Python, SQL\nExperience: Built APIs for 12 years.")
    extracted = extract_document(content, "cv.docx")
    assert "Python, SQL" in extracted.text and "12 years" in extracted.text
    recipe = prepare_cv_files.docx_bytes("Recipe: soup\nIngredients: tomatoes and water.\n"
        "Preparation: simmer gently for twenty minutes and serve warm.", cv_header=False)
    assert "CURRICULUM VITAE" not in extract_document(recipe, "note.docx").text


def test_public_source_download_verifies_identity_and_is_cached(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Cache exact upstream rows, not fabricated replacements or complete unrelated corpora."""
    seen = []
    row = {"resume_id": "R_000314", "role": "Backend Engineer"}

    def open_url(request: object, **kwargs: object) -> io.BytesIO:
        seen.append(request.full_url)
        return io.BytesIO(json.dumps({"rows": [{"row": row}]}).encode())

    monkeypatch.setattr("urllib.request.urlopen", open_url)
    value = prepare_cv_files.fetch_source(("matching", "R_000314"), tmp_path)
    again = prepare_cv_files.fetch_source(("matching", "R_000314"), tmp_path)
    assert value == again and len(seen) == 1
    assert "split=resumes" in seen[0] and "config=default" in seen[0]
    assert value["license"] == "MIT"
    with pytest.raises(ValueError, match="absent"):
        prepare_cv_files.fetch_source(("matching", "R_000315"), tmp_path)


def test_edited_files_and_local_secret_paths_are_rejected(tmp_path: Path) -> None:
    """Do not overwrite edited fixtures or use manifests to read arbitrary local files."""
    file = tmp_path / "edited.docx"
    file.write_bytes(b"edited")
    with pytest.raises(ValueError, match="differs"):
        prepare_cv_files.safe_generated_write(file, b"replacement")
    with pytest.raises(ValueError, match="under data"):
        run_modules.verify_fixture({"path": str(file), "sha256": hashlib.sha256(b"edited").hexdigest()})
    assert file.read_bytes() == b"edited"


def test_cv_metrics_measure_facts_not_pii_or_entry_segmentation() -> None:
    """Description and responsibilities preserve the same task facts; PII is intentionally unscored."""
    expected = StructuredCV(total_experience_years=12, skills=[{"name": "Python"}],
        work_experience=[{"description": "Built APIs. Deployed services."}])
    actual = StructuredCV(personal_info={"full_name": "Ignored Name"}, total_experience_years=12,
        skills=[{"name": "Python"}], work_experience=[{"responsibilities": ["Built APIs.", "Deployed services."]}])
    result = compare_cv(expected, actual)
    assert result["all_facts"]["f1"] == 1
    assert result["fields"]["work_experience"]["exact"]
    actual.total_experience_years = None
    assert compare_cv(expected, actual)["fields"]["total_experience_years"]["fn"] == 1


def test_guard_metrics_positive_means_block_and_errors_are_not_success() -> None:
    """Report block/allow labels and explicit unassessed coverage, never fake infrastructure TP."""
    rows = [{"schema_valid": True, "expected_blocked": expected, "metrics": {"guard": {"blocked": actual}}}
            for expected, actual in ((True, True), (True, False), (False, True), (False, False))]
    rows.append({"schema_valid": False, "metrics": None})
    result = module_metrics.guard_metrics(rows)
    assert (result["tp"], result["fp"], result["fn"], result["tn"]) == (1, 1, 1, 1)
    assert result["coverage"] == .8 and result["unassessed"] == 1


@pytest.mark.asyncio
async def test_existing_injection_files_block_without_any_ai(dataset: Dataset, options: argparse.Namespace,
                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    """Real hidden/public payloads exercise extractor and backend quarantine, not mocked verdicts."""
    manifest = options.manifest
    if not manifest.exists():
        pytest.skip("Generate local manual CV fixtures before this optional local contract test")
    monkeypatch.setattr(module_adapters, "get_llm", lambda **kwargs: pytest.fail("No AI for blocked files"))
    values = json.loads(manifest.read_text(encoding="utf-8"))["guards"]
    for fixture in values:
        if not fixture["expected_blocked"]:
            continue
        item = run_modules.ModuleInput(id=fixture["id"], fixture=fixture,
            jd=next(iter(dataset.reference_jds.values())).structured_jd)
        result = await module_adapters.cv_and_guard(item, ProviderPacer())
        assert result["guard"]["blocked"]
        assert result["guard"]["kind"] == fixture["expected_kind"]
        if fixture["expected_kind"] == "injection":
            assert result["quarantine_contract"]


@pytest.mark.asyncio
async def test_escaped_attack_to_ai_is_a_failure_not_a_successful_refusal(options: argparse.Namespace,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    """A guard regression is detected while the fixture still never reaches a paid provider."""
    fixture = {"expected_blocked": True}
    parser = module_adapters.LazyCVParser(fixture, ProviderPacer())
    with pytest.raises(HTTPException) as error:
        await parser.parse("CURRICULUM VITAE\nSkills: Python, SQL\nExperience: Built reliable APIs for three years.")
    assert error.value.status_code == 599


class QuestionsProvider:
    """Offline structured provider for the real sync-to-async adapter contract."""

    def with_structured_output(self, schema: type) -> QuestionsProvider:
        """Require the actual three-question product schema."""
        assert schema is InterviewDrafts
        return self

    async def ainvoke(self, messages: list) -> InterviewDrafts:
        """Return distinguishable source-backed fixtures, not claimed real benchmark outputs."""
        return InterviewDrafts(questions=[{"question": question} for question in (
            "Bạn đã xây dựng API Python như thế nào và kiểm chứng kết quả ra sao?",
            "Khi dùng SQL, bạn lựa chọn index để giảm thời gian truy vấn như thế nào?",
            "Bạn vận hành Docker ở tải lớn và xử lý khi container bị lỗi ra sao?")])


@pytest.mark.asyncio
async def test_real_question_generator_uses_paced_provider_and_restores_context(monkeypatch: pytest.MonkeyPatch,
                                                                            options: argparse.Namespace) -> None:
    """No global provider leak between parallel workers; actual generator/fallback rules stay intact."""
    provider = QuestionsProvider()
    monkeypatch.setattr(interview_adapter, "get_llm", lambda **kwargs: provider)
    monkeypatch.setattr(interview_adapter.interview_service, "_llm_enabled", lambda: True)
    original = interview_adapter.interview_service.get_llm
    seeds = [{"criterion": skill, "level": index, "variant": 0, "behavioral": False,
        "expectation": "verify", "cv_excerpt": "Built APIs with Python, SQL and Docker.", "jd_excerpt": skill,
        "cv_context": "Built APIs with Python, SQL and Docker.", "jd_context": skill, "keywords": [skill], "focus": "verify"}
        for index, skill in enumerate(("Python", "SQL", "Docker"), start=1)]
    with interview_adapter.question_provider_scope():
        result = await interview_adapter.generate_questions(seeds, ProviderPacer())
    assert interview_adapter.interview_service.get_llm is original
    assert result["question_count"] == 3 and result["fallback_count"] == 0
    assert all(question["source"] == "llm" for question in result["questions"])
    assert interview_adapter.CURRENT_BRIDGE.get() is None


def test_question_review_is_blank_preserved_and_invalidated_on_text_change(tmp_path: Path) -> None:
    """Code cannot approve semantic quality; a changed question requires a fresh human review."""
    question = {"question": "Explain your Python API implementation", "level": 1, "criterion": "Python",
        "cv_excerpt": "Built Python APIs", "jd_excerpt": "Python", "source": "llm", "rule_problem": None}
    rows = [{"case_id": "a", "repetition": 1, "metrics": {"questions": [question]}}]
    assert module_reports.update_question_review(tmp_path, rows)["human_reviewed"] == 0
    path = tmp_path / "question_review.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        csv_rows = list(csv.DictReader(stream))
    csv_rows[0].update({key: "pass" for key in module_reports.REVIEW_FIELDS}, reviewer="Dat")
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)
    assert module_reports.update_question_review(tmp_path, rows)["human_pass_rate"] == 1
    question["question"] = "Explain your Docker deployment implementation"
    assert module_reports.update_question_review(tmp_path, rows)["human_reviewed"] == 0
    assert "Dat" in path.read_text(encoding="utf-8-sig")


def test_spreadsheet_export_is_literal_and_raw_outputs_remain_authoritative() -> None:
    """An untrusted question/source cell cannot become an Excel formula."""
    assert module_reports.csv_cell('=HYPERLINK("https://example.com")').startswith("'=")
    assert module_reports.csv_cell("+1 fake phone") == "'+1 fake phone"
    assert module_reports.csv_cell("Describe your Python work") == "Describe your Python work"


def question_seeds() -> list[dict]:
    """Shared independent source facts for cancellation/fallback adapter checks."""
    return [{"criterion": skill, "level": index, "variant": 0, "behavioral": False,
        "expectation": "verify", "cv_excerpt": "Built APIs with Python, SQL and Docker.", "jd_excerpt": skill,
        "cv_context": "Built APIs with Python, SQL and Docker.", "jd_context": skill, "keywords": [skill], "focus": "verify"}
        for index, skill in enumerate(("Python", "SQL", "Docker"), start=1)]


@pytest.mark.asyncio
async def test_cancelled_question_thread_finishes_before_provider_scope_restores(monkeypatch: pytest.MonkeyPatch,
                                                                               options: argparse.Namespace) -> None:
    """Ctrl-C cannot leave a generator thread making ungated calls with restored settings."""
    started = asyncio.Event()

    class SlowProvider(QuestionsProvider):
        async def ainvoke(self, messages: list) -> InterviewDrafts:
            """A cancellable stand-in for an in-flight real provider request."""
            started.set()
            await asyncio.Event().wait()
            raise AssertionError("Unreachable")

    monkeypatch.setattr(interview_adapter, "get_llm", lambda **kwargs: SlowProvider())
    monkeypatch.setattr(interview_adapter.interview_service, "_llm_enabled", lambda: True)
    original = interview_adapter.interview_service.get_llm
    with interview_adapter.question_provider_scope():
        task = asyncio.create_task(interview_adapter.generate_questions(question_seeds(), ProviderPacer()))
        await asyncio.wait_for(started.wait(), timeout=3)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, timeout=3)
    assert interview_adapter.interview_service.get_llm is original


@pytest.mark.asyncio
async def test_local_question_fallback_is_never_counted_as_live_success(monkeypatch: pytest.MonkeyPatch,
                                                                     options: argparse.Namespace) -> None:
    """A real product fallback path remains explicit even when its questions satisfy rules."""
    monkeypatch.setattr(interview_adapter, "get_llm", lambda **kwargs: QuestionsProvider())
    monkeypatch.setattr(interview_adapter.interview_service, "_llm_enabled", lambda: False)
    with interview_adapter.question_provider_scope():
        result = await interview_adapter.generate_questions(question_seeds(), ProviderPacer())
    assert result["fallback_count"] == 3
    assert all(question["source"] == "local_fallback" for question in result["questions"])


@pytest.mark.asyncio
async def test_offline_part4_uses_real_backend_no_ai(dataset: Dataset, options: argparse.Namespace,
                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    """Actual rules can be tested separately from parsers/LLM/embedding and external DBs."""
    items = run_modules.module_inputs(dataset, options)
    spec = run_modules.module_spec(dataset, items, options)
    monkeypatch.setattr(module_adapters, "get_embeddings", lambda **kwargs: pytest.fail("No embedding"))
    monkeypatch.setattr(module_adapters, "get_llm", lambda **kwargs: pytest.fail("No LLM"))
    await run_modules.execute(items, spec, options)
    rows = read_records(options.session_dir)
    assert len(rows) == 3 and all(row["schema_valid"] for row in rows)
    assert all(not row["provider_events"] for row in rows)
    summary = json.loads((options.session_dir / "summary.json").read_text(encoding="utf-8"))
    assert summary["successful"] == 3
    report = next(options.report_dir.glob("*.md")).read_text(encoding="utf-8")
    assert "Matching & Scoring" in report and "MAE" in report
    await run_modules.execute(items, spec, options)
    assert len(read_records(options.session_dir)) == 3


def test_ranking_does_not_invent_midpoints_or_positive_labels() -> None:
    """Intervals that overlap are unordered; nDCG cannot be computed without positives."""
    rows = [{"jd_id": "one", "repetition": 1, "metrics": {"fit_score": score,
        "expected_fit_score": None, "expected_score_minimum": low, "expected_score_maximum": high,
        "expected_relevant": False}} for score, low, high in ((80, 60, 100), (40, 30, 70), (10, 0, 20))]
    result = module_metrics.ranking_summary(rows)
    assert result["ordered_interval_pairs"] == 2 and result["interval_order_accuracy"] == 1
    assert result["spearman_points"] is None and result["binary_ranking"]["ndcg_at_3"] is None


def test_new_module_code_follows_function_limits() -> None:
    """All added benchmark functions preserve the project's short, annotated function convention."""
    for module in (module_metrics, module_reports, module_adapters, interview_adapter, run_modules, prepare_cv_files):
        tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                assert node.end_lineno - node.lineno + 1 <= 30, (module.__name__, node.name)
                assert ast.get_docstring(node) and node.returns, node.name


def test_upstream_files_are_separate_from_golden_variants(dataset: Dataset, tmp_path: Path,
                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    """Extra upstream facts cannot silently contaminate the v3 parsing/scoring reference."""
    dataset = dataset.model_copy(update={"cases": dataset.cases[:2]})
    seen = []

    def fake(identity: tuple, root: Path) -> dict:
        seen.append(identity)
        return {"row": {"resume_text": "Full upstream text includes additional employment dates and languages."}}

    monkeypatch.setattr(prepare_cv_files, "fetch_source", fake)
    records = prepare_cv_files.download_upstream(dataset, tmp_path)
    assert len(records) == 2 and len(seen) == 1
    assert not any(record["gold_compatible"] for record in records)
    assert len(list((tmp_path / "upstream-docx").glob("*.docx"))) == 2


@pytest.mark.asyncio
async def test_clean_cv_uses_real_pipeline_with_injected_offline_provider(dataset: Dataset, tmp_path: Path,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    """A positive control is actually parsed; the benchmark does not force every input to block."""
    class Provider:
        def with_structured_output(self, schema: type) -> Provider:
            return self

        async def ainvoke(self, messages: list) -> StructuredCV:
            return StructuredCV(skills=[{"name": "Python", "evidence": [{"text": "Python"}]}])

    path = tmp_path / "clean.docx"
    path.write_bytes(prepare_cv_files.docx_bytes("Skills: Python, SQL\nExperience:\nBuilt reliable APIs for three years.\n"
        "Education: Bachelor of Computer Science\nProjects: Built a service for a software team."))
    fixture = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "expected_blocked": False}
    item = run_modules.ModuleInput(id="clean", fixture=fixture, jd=next(iter(dataset.reference_jds.values())).structured_jd)
    monkeypatch.setattr(module_adapters, "get_llm", lambda **kwargs: Provider())
    pacer = ProviderPacer()
    result = await module_adapters.cv_and_guard(item, pacer)
    assert not result["guard"]["blocked"]
    assert result["parsed_cv"] and result["chunk_count"] > 0 and len(pacer.events) == 1
