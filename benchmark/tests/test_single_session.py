"""Offline contracts only: fake providers, temporary state, no network or application DB."""
from __future__ import annotations

import ast
import asyncio
import csv
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from benchmark import build_mvp40_v3, run_session
from benchmark.pacing import RateGate, RateLimits, token_reservation
from benchmark.reliability import PacedLLM, ProviderPacer, transient_error
from benchmark.run_benchmark import Dataset
from benchmark.session import (
    SessionSpec,
    append_record,
    benchmark_runtime,
    jobs,
    load_manifest,
    read_records,
    safe_endpoint,
    selected_dataset,
    session_lock,
)
from benchmark.tests.test_runner import case, output
from src.config import Settings


@pytest.fixture(scope="module")
def proposal() -> Dataset:
    """Build the new independent proposal without asking any model for answers."""
    return Dataset.model_validate(build_mvp40_v3.build_dataset())


def spec_for(dataset: Dataset) -> SessionSpec:
    """Use a deterministic synthetic spec for isolated journal tests."""
    return SessionSpec(dataset_sha256="fixture", case_ids=[case.id for case in dataset.cases])


def test_v3_keeps_sources_and_requires_approval(proposal: Dataset) -> None:
    """The authored proposal preserves source texts and requires explicit human approval."""
    source = build_mvp40_v3.SOURCE.read_bytes()
    source_dataset = Dataset.model_validate_json(source)
    assert proposal.reference_metadata.source_sha256 == hashlib.sha256(source).hexdigest()
    assert proposal.label_status == "provisional" and not proposal.label_reviewers
    assert proposal.weights.scoring_weights() == build_mvp40_v3.WEIGHTS
    assert all(case.reference.review.status == "pending" for case in proposal.cases)
    assert all(jd.review.status == "pending" for jd in proposal.reference_jds.values())
    assert [(c.id, c.jd_text, c.cv_text) for c in proposal.cases] == [(c.id, c.jd_text, c.cv_text) for c in source_dataset.cases]
    for case_ in proposal.cases:
        assert "behavioral_competencies" not in {item.key for item in case_.reference.criterion_expectations}
    assert len(proposal.cases) == 40 and len(proposal.reference_jds) == 8
    assert sum(c.reference.expected_score.fit_score is not None for c in proposal.cases) == 6


def test_native_or_gold_and_smoke_are_consistent(proposal: Dataset) -> None:
    """Subset covers 3 pairs, while the full protocol keeps 3 repetitions/360 evaluations."""
    smoke = selected_dataset(proposal, run_session.smoke_ids(proposal))
    assert len(smoke.cases) == 3
    assert len(jobs(spec_for(proposal))) == len(set(jobs(spec_for(proposal)))) == 360
    assert len(jobs(spec_for(smoke).model_copy(update={"repetitions": 1}))) == 9
    for jd in proposal.reference_jds.values():
        skills = jd.structured_jd.required_skills + jd.structured_jd.preferred_skills
        assert len(skills) == len(jd.skill_groups)
    assert any(len(item.alternatives) > 1 for jd in smoke.reference_jds.values()
               for item in jd.structured_jd.required_skills)


def test_data_reference_keeps_approved_units_and_source_conditions(proposal: Dataset) -> None:
    """Data annotations retain seven conditional units, four preferences and an unresolved role."""
    jd = proposal.reference_jds["vi-data"].structured_jd
    requirements = {item.name: item for item in jd.required_skills}
    assert set(requirements) == {"Probability", "Statistics", "SQL", "Python", "Google Sheets", "Excel", "Canva"}
    assert requirements["Probability"].proficiency == requirements["Statistics"].proficiency == "vững"
    assert requirements["SQL"].proficiency == requirements["Python"].proficiency == "Thành thạo"
    assert all(requirements[name].proficiency == "thành thạo" for name in ("Google Sheets", "Excel", "Canva"))
    assert all(len(item.evidence[0].text) > len(item.name) for item in requirements.values())
    assert len(jd.preferred_skills) == 4
    preferences = {item.name: item for item in jd.preferred_skills}
    assert preferences["Power BI / Tableau / Looker / AppScript"].proficiency is None
    assert preferences["Mobile games / Casual games"].alternatives == ["Mobile games", "Casual games"]
    assert all(preferences[name].proficiency == "cơ bản" for name in ("Game monetization", "Game publishing"))
    experience = jd.experience_requirements[0]
    assert experience.required and experience.relevant_roles == []
    assert experience.minimum_years_total is None and experience.minimum_years_relevant is None


def test_data_reference_separates_skill_presence_from_qualification(proposal: Dataset) -> None:
    """Listed tools do not prove proficiency or unstated probability/game knowledge."""
    for case_ in (item for item in proposal.cases if item.reference.jd_id == "vi-data"):
        labels = {item.requirement: item for item in case_.reference.skill_expectations}
        for label in labels.values():
            if label.required and label.method != "none":
                assert label.qualification_status == "unknown" and label.cv_quotes
                assert (label.credit_minimum, label.credit_maximum) == (0, 1)
        for name in ("Probability", "Game monetization", "Game publishing", "Mobile games", "Casual games"):
            label = labels[name]
            assert label.method == "none" and label.similarity == 0
            assert label.candidate_skill is None and not label.cv_quotes
            assert label.credit_minimum in (None, 0) and label.credit_maximum in (None, 0)


def test_data_reference_intervals_follow_approved_independent_arithmetic(proposal: Dataset) -> None:
    """Curated intervals follow 7/4 coverage, five fixed weights and documented unknowns."""
    cases = [item for item in proposal.cases if item.reference.jd_id == "vi-data"]
    for index, case_ in enumerate(cases):
        criteria = {item.key: item for item in case_.reference.criterion_expectations}
        required = criteria["required_skills"]
        assert required.state == "unknown" and required.score is None
        assert (required.minimum, required.maximum) == (0, 57.14 if index < 3 else 28.57)
        assert criteria["preferred_projects"].score == 25
        for key in ("relevant_experience", "education", "certifications"):
            criterion = criteria[key]
            assert criterion.state == "unknown" and criterion.score is None
            assert (criterion.minimum, criterion.maximum) == (0, 100)
        score = case_.reference.expected_score
        assert score.fit_score is None and score.tolerance == 2
        assert (score.minimum, score.maximum) == (2.50, 75.36 if index < 3 else 63.93)
        assert score.normalized_weights == build_mvp40_v3.WEIGHTS
        assert case_.expected_relevant is (None if index < 3 else False)


def test_saved_data_reference_matches_builder_annotations(proposal: Dataset) -> None:
    """Rebuilding the authored proposal cannot silently lose the synchronized Data answers."""
    saved = Dataset.model_validate_json(build_mvp40_v3.OUTPUT.read_bytes())
    expected_jd = proposal.reference_jds["vi-data"].model_dump(exclude={"review"})
    assert saved.reference_jds["vi-data"].model_dump(exclude={"review"}) == expected_jd
    expected = {item.id: item for item in proposal.cases if item.reference.jd_id == "vi-data"}
    for case_ in (item for item in saved.cases if item.id in expected):
        reference = case_.reference.model_dump(exclude={"review", "notes"})
        assert reference == expected[case_.id].reference.model_dump(exclude={"review", "notes"})
        assert case_.expected_skill_matches == expected[case_.id].expected_skill_matches
        assert case_.expected_criterion_states == expected[case_.id].expected_criterion_states
        assert case_.expected_relevant == expected[case_.id].expected_relevant


def test_saved_smoke_is_an_exact_subset_of_current_golden() -> None:
    """Derived smoke references share the current approvals, answers and source hashes."""
    full = Dataset.model_validate_json(build_mvp40_v3.OUTPUT.read_bytes())
    smoke_path = build_mvp40_v3.OUTPUT.with_name("mvp40_8jd_40cv_v3_smoke.json")
    smoke = Dataset.model_validate_json(smoke_path.read_bytes())
    assert smoke == selected_dataset(full, run_session.smoke_ids(full))


def test_v3_gold_rejects_inactive_weights_and_unreviewed_approval(proposal: Dataset) -> None:
    """Reject weights outside the scoring contract and unchecked human approval."""
    value = proposal.model_dump(mode="json")
    value["weights"] = dict(required_skills=.4, relevant_experience=.25, education=.1,
                            preferred_projects=.1, certifications=0, behavioral_competencies=.15)
    with pytest.raises(ValidationError, match="five professional"):
        Dataset.model_validate(value)
    value = proposal.model_dump(mode="json")
    value.update(label_status="reviewed", label_reviewers=["Dat"], label_review_notes="Fixture only")
    with pytest.raises(ValidationError, match="every JD and case"):
        Dataset.model_validate(value)


def test_v3_builder_does_not_call_product_scoring() -> None:
    """Gold generation must not compute answers by running the implementation under test."""
    tree = ast.parse(Path(build_mvp40_v3.__file__).read_text(encoding="utf-8"))
    imports = [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    assert not any(name.startswith("src.services") for name in imports)


@pytest.mark.parametrize("name", ["pacing.py", "session.py", "run_session.py", "build_mvp40_v3.py"])
def test_new_helpers_follow_project_style(name: str) -> None:
    """New functions keep <=30 lines, <=3 arguments, docstrings and type annotations."""
    tree = ast.parse((Path("benchmark") / name).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
            assert node.end_lineno - node.lineno + 1 <= 30, node.name
            assert len(args) <= 3, node.name
            assert ast.get_docstring(node) and node.returns is not None, node.name
            assert all(arg.annotation is not None or arg.arg == "self" for arg in args), node.name


def test_rate_reservations_are_shared_persistent_and_rolling(tmp_path: Path) -> None:
    """Every attempt consumes minute capacity, including after reopening the gate."""
    path = tmp_path / "rate.sqlite3"
    gate = RateGate(path, RateLimits(rpm=3, tpm=1000, headroom=1, output_tokens=0))
    assert gate.reserve(200, 0) == 0
    assert gate.reserve(200, 1) == 19
    assert gate.reserve(200, 20) == 0
    assert RateGate(path, gate.limits).reserve(200, 40) == 0
    assert gate.reserve(200, 59) == 1
    assert gate.reserve(200, 60) == 0
    with pytest.raises(ValueError, match="Single request"):
        gate.reserve(1001, 120)


def test_token_budget_blocks_even_when_rpm_allows(tmp_path: Path) -> None:
    """A high request quota must not bypass an independent token quota."""
    gate = RateGate(tmp_path / "tokens.sqlite3", RateLimits(rpm=60, tpm=1000, headroom=1))
    assert gate.reserve(600, 0) == 0
    assert gate.reserve(600, 10) == 50
    assert gate.reserve(600, 60) == 0
    assert token_reservation("Tiếng Việt", 10) > len("Tiếng Việt") + 10


def test_structured_schema_accounted_but_not_injected_into_messages() -> None:
    """Pacing sees schema size; the bound provider still receives the original messages."""
    received, accounted = [], []
    class Gate:
        async def acquire(self, value: object) -> None:
            accounted.append(value)
    class Provider:
        def with_structured_output(self, schema: object) -> Provider:
            return self
        async def ainvoke(self, messages: object) -> str:
            received.append(messages)
            return "ok"
    provider = PacedLLM(Provider(), ProviderPacer(gate=Gate())).with_structured_output(Settings)
    assert asyncio.run(provider.ainvoke(["hello"])) == "ok"
    assert received == [["hello"]]
    assert accounted[0]["schema"] == Settings.model_json_schema()


def test_billing_quota_is_not_retried_and_long_retry_after_is_deferred() -> None:
    """Do not spend retries on hard billing errors or retry earlier than a server hint."""
    class LimitedError(Exception):
        status_code = 429
        body = {"error": {"code": "insufficient_quota"}}
    assert not transient_error(LimitedError())
    class SlowError(Exception):
        status_code = 429
        headers = {"Retry-After": "200"}
    async def call(value: object) -> None:
        raise SlowError()
    pacer = ProviderPacer(retries=3, max_backoff=120)
    with pytest.raises(SlowError):
        asyncio.run(pacer.invoke(call, []))
    assert len(pacer.events) == 1 and pacer.events[0]["terminal"]


def test_safe_endpoint_rejects_secret_locations() -> None:
    """Manifests may contain a gateway endpoint but never inline URL credentials."""
    assert safe_endpoint("https://gateway.example/v1/") == "https://gateway.example/v1"
    for value in ("https://key:secret@example/v1", "https://example/v1?key=secret", "file:///secret"):
        with pytest.raises(ValueError):
            safe_endpoint(value)


def test_manifest_lock_and_changed_config_are_rejected(tmp_path: Path) -> None:
    """No two live processes or incompatible experiments can append to one session."""
    spec = SessionSpec(dataset_sha256="fixture", case_ids=["a"])
    with session_lock(tmp_path):
        first = load_manifest(tmp_path, spec)
        assert load_manifest(tmp_path, spec) == first
        with pytest.raises(ValueError, match="locked"):
            with session_lock(tmp_path):
                pytest.fail("Must not acquire twice")
    assert not (tmp_path / ".running.lock").exists()
    with pytest.raises(ValueError, match="changed"):
        load_manifest(tmp_path, spec.model_copy(update={"temperature": .7}))
    (tmp_path / "raw_outputs.jsonl").write_text('{"partial":', encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):
        read_records(tmp_path)


def test_runtime_overrides_restore_and_http_cannot_bypass(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Neither app hourly quotas nor settings nor .env are altered permanently."""
    from src.services import security_controls as controls
    settings = Settings(_env_file=None, ai_calls_per_hour=1, ai_global_calls_per_hour=1)
    monkeypatch.setattr("src.config.get_settings", lambda: settings)
    monkeypatch.setattr(controls, "get_settings", lambda: settings)
    before = settings.model_dump()
    with benchmark_runtime(tmp_path, SessionSpec(dataset_sha256="fixture", case_ids=["a"])):
        for _ in range(4):
            lease = controls.acquire_lease("ai", 3, 10, chars=10)
            controls.release_lease(lease)
        token = controls.request_budget.set(controls.RequestBudget("http"))
        try:
            with pytest.raises(ValueError, match="HTTP"):
                with controls.benchmark_hourly_exemption():
                    pytest.fail("HTTP must not bypass")
        finally:
            controls.request_budget.reset(token)
    assert settings.model_dump() == before
    assert not (tmp_path / ".env").exists()


class FakeMethods:
    """Independent per-evaluation event buffers and counters for worker tests."""

    active = 0
    maximum = 0

    def __init__(self, *args: object, **kwargs: object) -> None:
        self.pacer = SimpleNamespace(events=[])

    async def __call__(self, method: str, item: object) -> dict:
        type(self).active += 1
        type(self).maximum = max(type(self).maximum, type(self).active)
        self.pacer.events.append({"attempt": 1, "error_type": None, "backoff_seconds": 0})
        await asyncio.sleep(.001)
        type(self).active -= 1
        return {"response": output().model_dump()}


def test_workers_resume_only_missing_and_keep_events_separate(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """One saved result stays unchanged; parallel execution never exceeds three jobs."""
    dataset = Dataset(name="fixture", cases=[case()])
    spec = spec_for(dataset)
    saved = {"case_id": "a", "method": "rule_based", "repetition": 1, "schema_valid": False}
    append_record(tmp_path, saved)
    monkeypatch.setattr(run_session, "LiveMethods", FakeMethods)
    FakeMethods.active = FakeMethods.maximum = 0
    runner = run_session.SessionRunner(tmp_path, spec)
    rows = asyncio.run(runner.run(dataset, False))
    assert len(rows) == 9 and rows[0] == saved
    assert 1 < FakeMethods.maximum <= 3
    assert all(len(row["provider_events"]) == 1 for row in rows[1:])
    assert len(asyncio.run(runner.run(dataset, False))) == 9
    assert len(asyncio.run(runner.run(dataset, True))) == 10
    assert read_records(tmp_path)[0] == saved
    assert read_records(tmp_path)[-1]["attempt_number"] == 2


def test_export_preserves_human_reviews(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Regenerating a checkpoint must not erase a reviewer's work."""
    dataset = Dataset(name="fixture", cases=[case()])
    runner = run_session.SessionRunner(tmp_path, spec_for(dataset))
    monkeypatch.setattr(run_session, "LiveMethods", FakeMethods)
    asyncio.run(runner.run(dataset, False))
    state = {"expected_evaluations": 9, "enhance_with_llm": True}
    run_session.export_reports(tmp_path, dataset, state)
    path = tmp_path / "narrative_review.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns, rows = reader.fieldnames, list(reader)
    rows[0].update(grounded="true", reviewer_notes="Human checked this")
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    run_session.export_reports(tmp_path, dataset, state)
    assert "Human checked this" in path.read_text(encoding="utf-8-sig")
    assert json.loads((tmp_path / "metadata.json").read_text())["complete"]


def test_preflight_does_not_construct_provider_or_write_env(monkeypatch: pytest.MonkeyPatch, capsys: object, tmp_path: Path) -> None:
    """A command without --live only validates/plans, even with real keys present."""
    env = Path(".env")
    before = env.read_bytes() if env.exists() else None
    monkeypatch.setattr(sys, "argv", ["benchmark.run_session", "--smoke", "--session-dir", str(tmp_path / "no-writes")])
    monkeypatch.setattr(run_session, "LiveMethods", lambda *a, **kw: pytest.fail("No provider in preflight"))
    run_session.main()
    assert "9 evaluations" in capsys.readouterr().out
    assert (env.read_bytes() if env.exists() else None) == before
    assert not (tmp_path / "no-writes").exists()


@pytest.mark.parametrize("effort,temp,expected", [("none", 1, {"reasoning_effort": "none", "temperature": 1}),
                                                 ("low", 1, {"reasoning_effort": "low"}),
                                                 ("", .7, {"temperature": .7})])
def test_sampling_for_luna_and_legacy_models(effort: str, temp: float, expected: dict) -> None:
    """Luna's explicit none keeps temp=1; other reasoning omits unsupported sampling."""
    from src.services.llm import _openai_sampling
    assert _openai_sampling(effort, temp) == expected


def test_provider_failure_stops_new_jobs_and_flushes_reports(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A terminal error pauses the queue; the first error and partial reports survive."""
    class FailedMethods(FakeMethods):
        async def __call__(self, method: str, item: object) -> None:
            self.pacer.events.append({"status_code": 401, "terminal": True, "backoff_seconds": 0})
            raise ValueError("Fixture provider authentication failure")
    dataset = Dataset(name="fixture", cases=[case()])
    spec = spec_for(dataset).model_copy(update={"workers": 1})
    settings = Settings(_env_file=None)
    monkeypatch.setattr("src.config.get_settings", lambda: settings)
    monkeypatch.setattr(run_session, "LiveMethods", FailedMethods)
    monkeypatch.setattr(run_session, "make_spec", lambda *_: spec)
    with pytest.raises(ValueError, match="paused"):
        asyncio.run(run_session.execute(tmp_path, dataset, SimpleNamespace(retry_failed=False)))
    assert len(read_records(tmp_path)) == 1
    metadata = json.loads((tmp_path / "metadata.json").read_text())
    assert metadata["recorded_evaluations"] == 1 and not metadata["complete"]
    assert not (tmp_path / ".running.lock").exists()


def test_cancellation_keeps_completed_record_and_releases_lock(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Ctrl+C-style cancellation leaves only completed identities to skip on resume."""
    class CancelledMethods(FakeMethods):
        calls = 0
        async def __call__(self, method: str, item: object) -> dict:
            self.calls = type(self).calls = type(self).calls + 1
            if self.calls > 1:
                raise asyncio.CancelledError()
            return {"response": output().model_dump()}
    dataset = Dataset(name="fixture", cases=[case()])
    spec = spec_for(dataset).model_copy(update={"workers": 1})
    monkeypatch.setattr("src.config.get_settings", lambda: Settings(_env_file=None))
    monkeypatch.setattr(run_session, "LiveMethods", CancelledMethods)
    monkeypatch.setattr(run_session, "make_spec", lambda *_: spec)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(run_session.execute(tmp_path, dataset, SimpleNamespace(retry_failed=False)))
    assert len(read_records(tmp_path)) == 1
    assert (tmp_path / "summary.md").exists() and not (tmp_path / ".running.lock").exists()


def test_benchmark_jd_deadline_excludes_admission_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only benchmark opts out; the app keeps its total 120-second parser deadline."""
    from src.models.jd import StructuredJD
    from src.services.jd_parser import JDParser
    async def parse(value: object) -> StructuredJD:
        await asyncio.sleep(.01)
        return StructuredJD(required_skills=[{"name": "Python"}])
    provider = SimpleNamespace(with_structured_output=lambda _: SimpleNamespace(ainvoke=parse))
    monkeypatch.setattr("src.services.jd_parser.get_settings", lambda: SimpleNamespace(llm_timeout_seconds=.001))
    text = "The role requires Python development and building production web services. " * 2
    with pytest.raises(ValueError, match="Quét JD quá thời gian"):
        asyncio.run(JDParser(provider).parse(text))
    assert asyncio.run(JDParser(provider, enforce_total_timeout=False).parse(text)).required_skills


def test_reference_live_command_requires_session_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    """Reference runs use the resumable provider-aware session entry point."""
    from benchmark import run_benchmark
    monkeypatch.setattr(sys, "argv", ["benchmark.run_benchmark", str(build_mvp40_v3.OUTPUT), "--live"])
    monkeypatch.setattr(run_benchmark, "LiveMethods", lambda *a, **kw: pytest.fail("No provider should be created"))
    with pytest.raises(SystemExit) as result:
        run_benchmark.main()
    assert result.value.code == 2


def test_historical_dataset_is_readable_but_not_runnable_as_v3() -> None:
    """Historic answers stay intact and cannot be passed to the current live protocol."""
    path = Path("benchmark/datasets/mvp40_8jd_40cv_v2.json")
    original = Dataset.model_validate_json(path.read_bytes())
    assert original.reference_metadata.schema_version == "2.0" and original.label_status == "reviewed"
    assert len(original.cases) == 40
    with pytest.raises(ValueError, match="v3 reference dataset"):
        run_session.validate_setup(original, spec_for(original))


@pytest.mark.parametrize("error,accepted", [(2.000000000000001, True), (2.00001, False), (None, None)])
def test_decimal_tolerance_boundary_is_not_changed_by_float_noise(error: float | None, accepted: bool | None) -> None:
    """Machine epsilon is tolerated, not genuine deviations beyond the declared range."""
    from benchmark.reference import _within_tolerance

    assert _within_tolerance(error, 2) is accepted


def test_actual_luna_sdk_payload_has_temperature_one_and_reasoning_none() -> None:
    """Inspect serialization only; this fake-key client never sends a network request."""
    from langchain_core.messages import HumanMessage

    from src.services.llm import _build_llm

    settings = Settings(_env_file=None, ai_provider="openai", model_name="gpt-6-luna",
                        openai_api_key="fixture-not-a-real-key", llm_temperature=1,
                        openai_reasoning_effort="none", openai_use_responses_api=False)
    client = _build_llm(settings, 120, 0, 1)._provider
    payload = client._get_request_payload([HumanMessage(content="Local serialization check")])
    assert payload["model"] == "gpt-6-luna" and payload["temperature"] == 1
    assert payload["reasoning_effort"] == "none" and payload["max_completion_tokens"] == 4096
    assert client.max_retries == 0 and not client.use_responses_api


@pytest.mark.parametrize("matched", [False, True])
def test_group_alias_preserves_the_model_vote_not_the_expected_answer(matched: bool) -> None:
    """Whole-group identity changes cannot turn an incorrect judgment into a correct one."""
    from benchmark.run_benchmark import Case, measurements
    text = "Preferred tools: Github Copilot, Gemini, Claude, Chat GPT. " * 2
    case_ = Case(id="alias", jd_text=text, cv_text="A candidate who develops reliable Python services. " * 2,
                 expected_skill_matches={"AI-assisted development": False},
                 skill_label_aliases={"AI-assisted development": ["Github Copilot / Gemini / Claude / Chat GPT"]})
    result = output()
    from src.models.matching import SkillAssessment
    result.skill_assessments = [SkillAssessment(requirement="Claude / ChatGPT / Gemini / Github Copilot", matched=matched)]
    measured = measurements(result, case_, 70)
    assert measured["skill_assessed_count"] == 1 and measured["skill_missing_count"] == 0
    assert measured["skill_correct_count"] == (0 if matched else 1)
    assert result.skill_assessments[0].requirement == "Claude / ChatGPT / Gemini / Github Copilot"


def test_alias_does_not_match_subset_or_superset_and_retains_conflicting_votes() -> None:
    """Do not count a partial tool list as the complete declared assessment."""
    from benchmark.run_benchmark import Case, measurements
    from src.models.matching import SkillAssessment
    case_ = Case(id="tools", jd_text="Required tools: Python or Java. " * 4, cv_text="Python developer. " * 8,
                 expected_skill_matches={"Languages": True}, skill_label_aliases={"Languages": ["Python / Java"]})
    for requirement in ("Python", "Python / Java / JavaScript"):
        result = output().model_copy(update={"skill_assessments": [SkillAssessment(requirement=requirement, matched=True)]})
        assert measurements(result, case_, 70)["skill_missing_count"] == 1
    result.skill_assessments = [SkillAssessment(requirement="Python / Java", matched=True),
                                SkillAssessment(requirement="Java / Python", matched=False)]
    measured = measurements(result, case_, 70)
    assert measured["skill_conflict_count"] == 1 and measured["skill_assessed_count"] == 0


def test_atomic_slash_skill_is_not_an_or_group() -> None:
    """CI/CD must not accidentally match a CD-or-CI assessment."""
    from benchmark.metrics import assessment_key
    assert assessment_key("CI / CD") == assessment_key("CI/CD")
    assert assessment_key("CI/CD") != assessment_key("CD / CI")
    assert assessment_key("Python / CI/CD") == assessment_key("CI/CD OR Python")


def test_aliases_require_source_support_and_unique_targets() -> None:
    """Review metadata cannot silently introduce nonexistent tools or ambiguous mappings."""
    from benchmark.run_benchmark import Case
    fields = dict(id="invalid", jd_text="Required tools: Python or Java. " * 4, cv_text="Python developer. " * 8,
                  expected_skill_matches={"Languages": True})
    with pytest.raises(ValueError, match="source"):
        Case(**fields, skill_label_aliases={"Languages": ["Python / JavaScript"]})
    fields["expected_skill_matches"]["Python / Java"] = False
    with pytest.raises(ValueError, match="multiple"):
        Case(**fields, skill_label_aliases={"Languages": ["Java / Python"]})


@pytest.mark.parametrize("selection", [
    ("openai", "gpt-6-luna", 60), ("google", "gemini-test-model", 14),
])
def test_session_reads_env_provider_model_and_limits(
    monkeypatch: pytest.MonkeyPatch, selection: tuple[str, str, int],
) -> None:
    """Changing only env selects the chat and embedding lanes; no SDK is created."""
    provider, model, rpm = selection
    embedding = "text-embedding-3-small" if provider == "openai" else "models/gemini-embedding-001"
    for name, value in {"AI_PROVIDER": provider, "MODEL_NAME": model, "EMBEDDING_PROVIDER": provider,
                        "EMBEDDING_MODEL": embedding}.items():
        monkeypatch.setenv(name, value)
    settings = Settings(_env_file=None, llm_temperature=1, openai_reasoning_effort="none")
    monkeypatch.setattr("src.config.get_settings", lambda: settings)
    monkeypatch.setattr(sys, "argv", ["benchmark.run_session"])
    spec = run_session.make_spec(Dataset(name="fixture", cases=[case()]), run_session.arguments())
    assert (spec.provider, spec.model, spec.temperature) == (provider, model, 1)
    assert spec.embedding_provider == provider and spec.chat_limits.rpm == rpm
    assert spec.chat_limits.output_tokens == 16384
    assert spec.reasoning_effort == ("none" if provider == "openai" else "")
    assert spec.embedding_model == ("text-embedding-3-small" if provider == "openai" else "models/gemini-embedding-001")


@pytest.mark.parametrize("provider", ["openai", "google"])
def test_runtime_honors_provider_and_restores_settings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, provider: str,
) -> None:
    """Runtime provider, model and sampling never silently switch to another vendor."""
    settings = Settings(_env_file=None, ai_provider="openai", model_name="before")
    monkeypatch.setattr("src.config.get_settings", lambda: settings)
    before = settings.model_dump()
    spec = SessionSpec(dataset_sha256="fixture", case_ids=["a"], provider=provider, model="selected-model",
                       temperature=.9, reasoning_effort="none", embedding_provider=provider,
                       embedding_model="selected-embedding", chat_limits=RateLimits(output_tokens=16384))
    with benchmark_runtime(tmp_path, spec):
        assert (settings.ai_provider, settings.model_name, settings.llm_temperature) == (provider, "selected-model", .9)
        assert (settings.embedding_provider, settings.embedding_model) == (provider, "selected-embedding")
        assert settings.llm_max_output_tokens == 16384 and not settings.ai_quota_fallback_enabled
    assert settings.model_dump() == before


@pytest.mark.parametrize("provider", ["openai", "google"])
def test_live_validation_requires_only_active_keys(monkeypatch: pytest.MonkeyPatch, provider: str) -> None:
    """Unused vendor keys may be absent; mixed chat/embedding requires both keys."""
    key_field = "google_api_key" if provider == "google" else "openai_api_key"
    keys = {"google_api_key": "", "openai_api_key": "", key_field: "fixture-not-a-real-key"}
    settings = Settings(_env_file=None, **keys)
    monkeypatch.setattr("src.config.get_settings", lambda: settings)
    spec = SessionSpec(dataset_sha256="fixture", case_ids=["a"], provider=provider, model="selected",
                       embedding_provider=provider)
    run_session._require_credentials(spec)
    other = "openai" if provider == "google" else "google"
    with pytest.raises(ValueError, match="API_KEY"):
        run_session._require_credentials(spec.model_copy(update={"embedding_provider": other}))


def test_session_identity_separates_provider_model_and_output_budget(tmp_path: Path) -> None:
    """Different experiments cannot append together even with the same dataset."""
    spec = SessionSpec(dataset_sha256="fixture", case_ids=["a"], model="first-model")
    load_manifest(tmp_path, spec)
    for change in ({"provider": "google"}, {"model": "second-model"},
                   {"chat_limits": RateLimits(output_tokens=16384)}):
        changed = spec.model_copy(update=change)
        assert run_session.default_directory(spec, True) != run_session.default_directory(changed, True)
        with pytest.raises(ValueError, match="changed"):
            load_manifest(tmp_path, changed)


def test_provider_metadata_is_accurate_and_secret_free() -> None:
    """A Google run is never labelled OpenAI, and credentials are not manifest fields."""
    dataset = Dataset(name="fixture", cases=[case()])
    spec = spec_for(dataset).model_copy(update={"provider": "google", "model": "gemini-test-model"})
    metadata = run_session.report_metadata(dataset, {"spec": spec.model_dump(mode="json"),
                                                    "started_at": "fixture", "commit": "fixture"})
    assert metadata["provider"] == "google" and metadata["model"] == "gemini-test-model"
    assert metadata["openai_reasoning_effort"] is None and metadata["openai_base_url"] == ""
    assert not any("key" in key.casefold() for key in spec.model_dump())


def test_cli_can_override_embedding_lane_and_output_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    """Overrides are explicit and do not modify the env-backed app settings."""
    settings = Settings(_env_file=None, ai_provider="google", model_name="gemini-test-model")
    monkeypatch.setattr("src.config.get_settings", lambda: settings)
    monkeypatch.setattr(sys, "argv", ["benchmark.run_session", "--embedding-provider", "openai",
                                      "--rpm", "10", "--embedding-rpm", "30", "--max-output-tokens", "8192"])
    spec = run_session.make_spec(Dataset(name="fixture", cases=[case()]), run_session.arguments())
    assert spec.provider == "google" and spec.embedding_provider == "openai"
    assert spec.embedding_model == "text-embedding-3-small" and spec.embedding_limits.rpm == 30
    assert spec.chat_limits.rpm == 10 and spec.chat_limits.output_tokens == 8192
    assert settings.ai_provider == "google" and settings.llm_max_output_tokens == 4096
