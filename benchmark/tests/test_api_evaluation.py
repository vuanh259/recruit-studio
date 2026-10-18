"""Offline contract tests only: no real HTTP server, DB, model, credentials or paid calls."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from uuid import UUID

import httpx
import pytest

from benchmark import api_evaluation as contract
from benchmark import run_api_evaluation as runner


@pytest.fixture
def reference() -> contract.Reference:
    """Load the new proposal without inheriting human approval from other benchmarks."""
    return contract.Reference.model_validate_json(contract.REFERENCE.read_text(encoding="utf-8"))


def response_for(case: contract.Case) -> dict:
    """Create a local HTTP fixture satisfying a frozen answer, not a claimed real output."""
    expected = case.expected
    return {"fit_score": expected.minimum, "score_maximum": expected.maximum,
            "score_status": "preliminary" if expected.conclusion == "insufficient_evidence" else "complete",
            "security_status": "CLEAN", "screening_stale": False, "narrative_status": "complete",
            "criteria": [{"key": str(UUID(int=index + 1)), "label": contract.CRITERION_GROUPS[key][0],
                          "category": "SKILL" if key in {"required_skills", "preferred_projects"}
                          else next(iter(contract.CRITERION_GROUPS[key][1])).upper(), "state": value}
                         for index, (key, value) in enumerate(expected.criteria.items())],
            "skill_assessments": [{"requirement": key, "matched": value} for key, value in expected.skills.items()]}


def test_ten_cases_are_balanced_and_not_auto_approved(reference: contract.Reference) -> None:
    """The sample includes positives and uncertainty; no result file selects cases or labels."""
    counts = {label: sum(case.expected.conclusion == label for case in reference.cases) for label in contract.LABELS.values()}
    assert counts == {"fit": 4, "not_fit": 4, "insufficient_evidence": 2}
    for case in reference.cases:
        source = contract.ROOT / case.source_dataset
        assert case.source_sha256 == contract.digest(source.read_bytes())
        original = next(item for item in json.loads(source.read_text(encoding="utf-8"))["cases"] if item["id"] == case.source_case_id)
        assert (case.cv_text, case.jd_text) == (original["cv_text"], original["jd_text"])
        assert case.expected.skills == original["expected_skill_matches"]


def test_every_proposed_answer_can_be_assessed(reference: contract.Reference) -> None:
    """All three labels are reachable using only point/interval evidence, not HR decisions."""
    for case in reference.cases:
        result = contract.grade(case, response_for(case), reference.threshold)
        assert result["pass"]
        assert result["actual"] == case.expected.conclusion


@pytest.mark.parametrize("group,label,category", [
    ("required_skills", "Kỹ năng bắt buộc", "SKILL"),
    ("preferred_projects", "Kỹ năng ưu tiên và dự án", "SKILL"),
    ("relevant_experience", "Kinh nghiệm liên quan", "EXPERIENCE"),
    ("education", "Học vấn", "EDUCATION"),
    ("certifications", "Chứng chỉ & ngoại ngữ", "CERTIFICATION"),
])
def test_group_identity_for_http_and_internal_contracts(group: str, label: str, category: str) -> None:
    """Map all five actual API labels, including two groups sharing the SKILL category."""
    item = {"key": str(UUID(int=1)), "label": label, "category": category}
    assert contract.criterion_group(item) == group
    assert contract.criterion_group({"key": group}) == group
    assert contract.criterion_group({**item, "category": "UNRECOGNIZED"}) is None
    assert contract.criterion_group({**item, "label": label + " khác"}) is None
    assert contract.criterion_group({"key": item["key"], "category": category}) is None


@pytest.mark.parametrize("change", ["missing", "duplicate", "wrong_state", "wrong_label", "conflicting_key", "missing_category"])
def test_uuid_mapping_cannot_hide_real_criterion_failures(reference: contract.Reference, change: str) -> None:
    """A known label is not a shortcut around missing, ambiguous or conflicting output."""
    case = reference.cases[0]
    detail = response_for(case)
    if change == "missing":
        detail["criteria"].pop(0)
    elif change == "duplicate":
        detail["criteria"].append(dict(detail["criteria"][0]))
    elif change == "wrong_state":
        detail["criteria"][0]["state"] = "match"
    elif change == "wrong_label":
        detail["criteria"][0]["label"] = "Không rõ tiêu chí"
    elif change == "conflicting_key":
        detail["criteria"][0]["key"] = "preferred_projects"
    else:
        detail["criteria"][0].pop("category")
    assert "criterion:required_skills" in contract.grade(case, detail, reference.threshold)["failures"]


def test_sanitized_http_evidence_can_be_regraded(reference: contract.Reference) -> None:
    """Preserve group metadata and keep identity mapping independent of response order."""
    case = reference.cases[0]
    detail = response_for(case)
    detail["criteria"].reverse()
    saved = runner.safe_detail(detail)
    assert contract.grade(case, saved, reference.threshold)["pass"]
    assert all(row.get("label") and row.get("category") for row in saved["criteria"])


def test_missing_negative_skill_and_conflicting_votes_are_not_silently_correct(reference: contract.Reference) -> None:
    """Absent or conflicting output is not equated with a false expectation."""
    case = reference.cases[0]
    detail = response_for(case)
    detail["skill_assessments"].pop()
    assert not contract.grade(case, detail, 70)["pass"]
    detail = response_for(case)
    detail["skill_assessments"].append({**detail["skill_assessments"][0], "matched": False})
    assert not contract.grade(case, detail, 70)["pass"]


@pytest.mark.parametrize("change", ["score", "criterion", "conclusion", "stale"])
def test_each_required_condition_can_fail(reference: contract.Reference, change: str) -> None:
    """A passing score or label alone cannot make a case pass."""
    case = reference.cases[3]
    detail = response_for(case)
    if change == "score":
        detail["fit_score"] = 90
    elif change == "criterion":
        detail["criteria"] = []
    elif change == "conclusion":
        detail.update(fit_score=0, score_maximum=0)
    else:
        detail["screening_stale"] = True
    assert not contract.grade(case, detail, 70)["pass"]


@pytest.mark.parametrize("score", [float("nan"), float("inf"), -1, 101])
def test_invalid_scores_are_not_classified_as_fit(score: float) -> None:
    """Reject nonfinite and out-of-range product values, including preliminary output."""
    with pytest.raises(ValueError):
        contract.actual_conclusion({"fit_score": score, "score_status": "preliminary"}, 70)


def test_profile_does_not_relabel_original_targets(reference: contract.Reference) -> None:
    """Eight good cases can meet the proposed MVP profile but cannot meet >80%."""
    rows = [{"case_id": case.id, "completed": True, "pass": index < 8,
             "elapsed_seconds": 20 + index, "full_case_elapsed_seconds": 30 + index}
            for index, case in enumerate(reference.cases)]
    stats = contract.summary(reference, rows)
    assert stats["accuracy"] == .8 and stats["fair_mvp_met"]
    assert not stats["original_accuracy_met"] and not stats["original_latency_met"]
    assert stats["p95_seconds"] == 29 and stats["full_case_p95_seconds"] == 39
    assert not contract.summary(reference, rows[:8])["fair_mvp_met"]


@pytest.mark.parametrize("slowest,passes", [(40, True), (40.01, False)])
def test_fair_latency_boundary(reference: contract.Reference, slowest: float, passes: bool) -> None:
    """For ten completed cases, nearest-rank P95 is the slowest case, capped at 40s."""
    assert reference.fair_p95_seconds == 40
    rows = [{"case_id": case.id, "completed": True, "pass": index < 7,
             "elapsed_seconds": slowest if index == 9 else 30, "full_case_elapsed_seconds": 50}
            for index, case in enumerate(reference.cases)]
    stats = contract.summary(reference, rows)
    assert stats["fair_mvp_met"] is passes
    assert stats["p95_seconds"] == slowest
    assert not stats["original_latency_met"]


def test_failures_stay_in_accuracy_not_in_fast_success_latency(reference: contract.Reference) -> None:
    """A fast error cannot artificially improve successful latency or count as a pass."""
    rows = [{"case_id": case.id, "completed": index > 0, "pass": index > 0,
             "elapsed_seconds": .01 if index == 0 else 30, "full_case_elapsed_seconds": 40}
            for index, case in enumerate(reference.cases)]
    stats = contract.summary(reference, rows)
    assert stats["accuracy"] == .9 and stats["completion_rate"] == .9
    assert stats["median_seconds"] == 30 and stats["latency_sample"] == 9
    with pytest.raises(ValueError, match="duplicate"):
        contract.summary(reference, [rows[0], rows[0]])


@pytest.mark.parametrize("url", ["https://example.com", "http://169.254.169.254", "http://localhost@evil.test",
                                     "http://127.0.0.1:8000/api", "http://localhost?token=secret"])
def test_client_cannot_write_to_remote_or_credential_bearing_urls(url: str) -> None:
    """This evaluation is intentionally local-only, even with an explicitly supplied token."""
    with pytest.raises(ValueError):
        runner.local_base_url(url)


def mocked_api(case: contract.Case) -> tuple[runner.Api, list[httpx.Request]]:
    """Use an in-process HTTP transport that records paths and payloads for offline checks."""
    requests = []

    def handle(request: httpx.Request) -> httpx.Response:
        """Return deterministic protocol fixtures, never an external HTTP response."""
        requests.append(request)
        path = request.url.path
        result = {"id": "job"} if path == "/api/v1/jobs" else {}
        if path.endswith("/analyze"):
            result = {"required_skills": ["actual-live-analysis"], "criteria_count": 1}
        if path.endswith("/upload"):
            result = {"application_id": "app"}
        if path.endswith("/pipeline"):
            result = {"status": "COMPLETED", "ai_mode": "live", "reused": False, "model": "fixture"}
        if path.endswith("/screening"):
            result = response_for(case)
        return httpx.Response(200, json=result)

    api = runner.Api("http://127.0.0.1:8000", 1)
    api.client.close()
    api.client = httpx.Client(base_url="http://127.0.0.1:8000", transport=httpx.MockTransport(handle))
    return api, requests


def test_http_flow_never_sends_golden_answers_to_parser(reference: contract.Reference) -> None:
    """The real runner confirms returned analysis, calls the pipeline, then reads persisted output."""
    case = reference.cases[3]
    api, requests = mocked_api(case)
    context = {"run": "offline-fixture", "reviewer": "test-reviewer", "threshold": 70, "content": b"fixture-docx"}
    row = runner.evaluate_one(api, case, context)
    assert row["completed"] and row["pass"] and row["elapsed_seconds"] > 0
    assert len(requests) == 8
    confirmation = next(request for request in requests if request.url.path.endswith("/criteria"))
    assert json.loads(confirmation.content) == {"required_skills": ["actual-live-analysis"]}
    pipeline = next(request for request in requests if request.url.path.endswith("/pipeline"))
    assert json.loads(pipeline.content) == {"embed": True, "use_embeddings": True, "enhance_with_llm": True, "force": True}
    assert requests[-1].url.path.endswith("/screening")
    api.client.close()


def test_ack_and_errors_are_not_success_or_secret_leaks(reference: contract.Reference) -> None:
    """A 202 acknowledgement is not a completed measurement; response bodies never enter errors."""
    case = reference.cases[0]
    api = runner.Api("http://127.0.0.1:8000", 1)
    api.client.close()
    api.client = httpx.Client(base_url="http://localhost", transport=httpx.MockTransport(
        lambda request: httpx.Response(202, json={"detail": "SECRET_TOKEN"})))
    row = runner.evaluate_one(api, case, {"run": "test", "reviewer": "test", "threshold": 70, "content": b"docx"})
    assert not row["completed"] and not row["pass"]
    assert row["error"] == "create_jd:HTTP_202" and "SECRET_TOKEN" not in str(row)
    assert row["elapsed_seconds"] is None and row["full_case_elapsed_seconds"] > 0
    api.client.close()


def test_draft_gate_precedes_http(reference: contract.Reference, monkeypatch: pytest.MonkeyPatch) -> None:
    """No login or network call is possible when the reference has not been approved."""
    draft = reference.model_copy(update={"status": "draft"})
    monkeypatch.setattr(runner, "Api", lambda *_: pytest.fail("Must not create HTTP client"))
    with pytest.raises(ValueError, match="approve"):
        runner.execute(draft, argparse.Namespace())


def test_approval_requires_named_reviewer_iso_date_and_all_cases(reference: contract.Reference) -> None:
    """An approved status alone is insufficient, and duplicate identities remain forbidden."""
    data = reference.model_dump()
    data.update(status="approved", reviewer="", reviewed_on="2026-10-18")
    with pytest.raises(ValueError):
        contract.Reference.model_validate(data)
    data["cases"][1]["id"] = data["cases"][0]["id"]
    with pytest.raises(ValueError, match="Duplicate"):
        contract.Reference.model_validate(data)


def test_safe_outputs_and_json_csv_report(reference: contract.Reference, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Reports keep raw evidence, all conditions and fixed goals, without publishing contacts."""
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    directory = tmp_path / "runs/test"
    runner.write_json(directory / "metadata.json", {"started_at": "test", "base_url": "http://localhost", "reference_sha256": "hash"})
    detail = {**response_for(reference.cases[0]), "candidate_email": "SECRET", "cv_text": "PRIVATE"}
    assert "SECRET" not in str(runner.safe_detail(detail)) and "PRIVATE" not in str(runner.safe_detail(detail))
    rows = [{"case_id": case.id, "pass": False, "completed": False, "error": "HTTP_503", "failures": []}
            for case in reference.cases]
    runner.export_report(reference, rows, directory)
    assert json.loads((directory / "summary.json").read_text())["accuracy"] == 0
    assert (directory / "results.csv").read_text(encoding="utf-8-sig").count("HTTP_503") == 10
    assert "P95 <3s" in (directory / "summary.md").read_text(encoding="utf-8")


def test_helpers_follow_function_length_guide() -> None:
    """New named helpers retain docstrings, return annotations and at most thirty lines."""
    for path in (Path(contract.__file__), Path(runner.__file__)):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                assert node.end_lineno - node.lineno + 1 <= 30, node.name
                assert node.returns is not None and ast.get_docstring(node), node.name


def test_validation_log_never_retains_input_or_arbitrary_messages(reference: contract.Reference) -> None:
    """Expose actionable field/type diagnostics without preserving response secrets."""
    api = runner.Api("http://127.0.0.1:8000", 1)
    api.client.close()
    payload = {"detail": [{"loc": ["body", "structured_jd", "SECRET_FIELD"], "type": "list_type",
                           "msg": "SECRET_MESSAGE", "input": "SECRET_INPUT", "ctx": {"error": "SECRET_CONTEXT"}}]}
    api.client = httpx.Client(base_url="http://localhost", transport=httpx.MockTransport(
        lambda request: httpx.Response(422, json=payload)))
    row = runner.evaluate_one(api, reference.cases[0], {"run": "test", "reviewer": "test", "threshold": 70})
    diagnostic = row["stages"][0]["error_detail"]
    assert diagnostic == {"category": "request_validation", "errors": [
        {"location": ["body", "structured_jd", "<field>"], "type": "list_type"}]}
    assert "SECRET" not in json.dumps(row)
    api.client.close()


def test_static_validator_reason_is_logged_without_echoing_arbitrary_details() -> None:
    """Only known application invariant messages may accompany validation locations."""
    response = httpx.Response(422, json={"detail": [{"loc": ["body"], "type": "value_error",
        "msg": "Value error, At least one confirmed criterion is required", "input": {"password": "SECRET"}}]})
    result = runner.safe_http_error(response)
    assert result["errors"][0]["reason"] == "At least one confirmed criterion is required"
    assert "SECRET" not in json.dumps(result)
    assert runner.safe_http_error(httpx.Response(500, text="PRIVATE_TRACE")) == {"category": "non_json_error"}


def test_diagnostic_session_runs_one_case_and_never_claims_full_pass(
    reference: contract.Reference, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A bounded live diagnostic has its own evidence and keeps the ten-case denominator."""
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    directory = tmp_path / "runs/one_case"
    runner.write_json(directory / "metadata.json", {"started_at": "test", "base_url": "http://localhost",
        "reference_sha256": "hash", "case_limit": 1})
    api, requests = mocked_api(reference.cases[0])
    runner.run_cases(api, reference, {"directory": directory, "pause": 0, "limit": 1})
    assert len(requests) == 8
    assert len((directory / "raw_outputs.jsonl").read_text(encoding="utf-8").splitlines()) == 1
    stats = json.loads((directory / "summary.json").read_text())
    assert stats["recorded"] == 1 and stats["planned"] == 10
    assert not stats["finished"] and not stats["fair_mvp_met"]
    api.client.close()
