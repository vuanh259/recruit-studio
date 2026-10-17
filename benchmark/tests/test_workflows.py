"""Offline benchmark contracts plus opt-in real PostgreSQL service/view integration."""
from __future__ import annotations

import argparse
import ast
import csv
import json
import os
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from benchmark import (
    review_workflows,
    run_workflows,
    workflow_adapters,
    workflow_database,
    workflow_dataset,
    workflow_reports,
)
from benchmark.run_session import DATASET
from benchmark.session import append_record, read_records


@pytest.fixture
def reference(tmp_path: Path) -> workflow_dataset.WorkflowReference:
    """A workflow draft never inherits v3 matching gold approval."""
    return workflow_dataset.prepare_reference(DATASET, tmp_path / "reference.json")


def options(part: int = 5) -> argparse.Namespace:
    """Keep pure planning independent of .env provider keys and the database."""
    return argparse.Namespace(part=part, smoke=True, jd_batch=None, repetitions=1, operator="Dat")


def test_reference_is_draft_and_complete(reference: workflow_dataset.WorkflowReference) -> None:
    """The hypothetical answers and decisions are not claimed as approved gold."""
    workflow_dataset.validate_reference(reference, DATASET)
    assert reference.status == "draft" and not reference.reviewer
    assert len(reference.contexts) == 40
    assert len(run_workflows.plan(reference, options())) == 7
    assert len(run_workflows.plan(reference, options(6))) == 10
    assert all(len(item["questions"]) == 3 for item in reference.contexts)


def test_prepare_preserves_edits(tmp_path: Path) -> None:
    """A second prepare must not overwrite reference edits or human approvals."""
    path = tmp_path / "reference.json"
    workflow_dataset.prepare_reference(DATASET, path)
    original = path.read_bytes()
    with pytest.raises(ValueError, match="exists"):
        workflow_dataset.prepare_reference(DATASET, path)
    assert path.read_bytes() == original


def test_reference_rejects_stale_source_and_false_approval(reference: workflow_dataset.WorkflowReference) -> None:
    """Source identity and named approvals are mandatory, not inferred from earlier matching review."""
    reference.status = "approved"
    with pytest.raises(ValueError, match="reviewer"):
        workflow_dataset.validate_reference(reference, DATASET)
    reference.status = "draft"
    reference.source_sha256 = "0" * 64
    with pytest.raises(ValueError, match="changed"):
        workflow_dataset.validate_reference(reference, DATASET)


def test_context_linkage_is_verified(reference: workflow_dataset.WorkflowReference) -> None:
    """No duplicated case or mismatched JD may silently reuse an unrelated golden context."""
    reference.contexts[1] = reference.contexts[0]
    with pytest.raises(ValueError, match="exactly once"):
        workflow_dataset.validate_reference(reference, DATASET)


@pytest.mark.parametrize("scores, expected", [([5, 5, 5], (3, 15, 5)), ([5, 3, 1], (3, 9, 3)),
    ([3, None, None], (1, 3, 3)), ([None, None, None], (0, 0, 0)), ([1, 1, 2], (3, 4, 1.33))])
def test_independent_score_oracle(scores: list, expected: tuple) -> None:
    """Unanswered items do not enter the average; no matching weights or fake zero answers."""
    actual = workflow_adapters.expected_scorecard(scores)
    assert (actual["answered_questions"], actual["total_score"], actual["average_score"]) == expected


def test_postgres_rounding_is_not_bankers() -> None:
    """The numeric SQL mean rounds half up rather than using Python's default ties-to-even."""
    assert workflow_adapters.pg_average([1] * 7 + [2]) == 1.13


def test_isolation_has_no_production_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    """Even a configured production DATABASE_URL cannot authorize workflow DB writes."""
    monkeypatch.delenv("BENCHMARK_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://do-not-use")
    with pytest.raises(ValueError, match="BENCHMARK_DATABASE_URL"):
        with workflow_database.isolated_database():
            pytest.fail("Must not connect")


@pytest.mark.parametrize("interrupt", [False, True])
def test_database_always_rolls_back_and_closes(monkeypatch: pytest.MonkeyPatch, interrupt: bool) -> None:
    """No benchmark schema/data commit survives normal completion or user interruption."""
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value.fetchone.return_value = (1,)
    monkeypatch.setenv("BENCHMARK_DATABASE_URL", "postgresql://dedicated-test")
    monkeypatch.setattr(workflow_database.psycopg2, "connect", lambda *args, **kwargs: connection)
    monkeypatch.setattr(workflow_database, "install_schema", lambda cursor: None)
    try:
        with workflow_database.isolated_database() as conn:
            assert conn is connection
            if interrupt:
                raise KeyboardInterrupt
    except KeyboardInterrupt:
        assert interrupt
    connection.rollback.assert_called_once()
    connection.close.assert_called_once()
    connection.commit.assert_not_called()


def test_database_closes_even_when_rollback_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    """A broken test DB connection must not leak when transaction rollback itself fails."""
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value.fetchone.return_value = (1,)
    connection.rollback.side_effect = RuntimeError("test rollback failure")
    monkeypatch.setenv("BENCHMARK_DATABASE_URL", "postgresql://dedicated-test")
    monkeypatch.setattr(workflow_database.psycopg2, "connect", lambda *args, **kwargs: connection)
    monkeypatch.setattr(workflow_database, "install_schema", lambda cursor: None)
    with pytest.raises(RuntimeError, match="rollback"):
        with workflow_database.isolated_database():
            pass
    connection.close.assert_called_once()


def sample_row(part: int = 5) -> dict:
    """Explicit report fixture, not a recorded real run or a manufactured benchmark result."""
    return {"case_id": "fixture::strong", "profile": "strong", "method": f"part_{part}", "repetition": 1,
        "success": True, "error_type": None, "recorded_at": "2026-10-17T00:00:00+00:00",
        "result": {"actual_status": 200, "expected_status": 200, "checks": {"status": True},
            "evidence": [{"question": "Verify the method", "answer": "Show a test", "score": 5}],
            "scorecard": {"average_score": 5}}}


def write_human_review(path: Path, values: list[dict]) -> None:
    """Persist manual edits using a reordered header, just like an external spreadsheet editor."""
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(reversed(values[0])))
        writer.writeheader()
        writer.writerows(values)


def test_human_reviews_are_preserved_and_hash_bound(tmp_path: Path) -> None:
    """No automatic pass; changed answer/score gets a new blank review rather than inherited approval."""
    row = sample_row()
    assert workflow_reports.human_summary(tmp_path, [row], 5)["pass_rate"] is None
    path = tmp_path / "human_review.csv"
    old = workflow_reports.read_review(path)
    old[0].update({field: "pass" for field in workflow_reports.REVIEW_FIELDS[5]})
    old[0]["reviewer"] = "Dat"
    write_human_review(path, old)
    assert workflow_reports.human_summary(tmp_path, [row], 5)["reviewed"] == 1
    row["result"]["evidence"][0]["answer"] = "A different answer"
    assert workflow_reports.human_summary(tmp_path, [row], 5)["reviewed"] == 0
    assert len(workflow_reports.read_review(path)) == 2


def test_report_coverage_and_confusion_do_not_claim_hiring_quality() -> None:
    """An allowed request is the positive class; infrastructure errors never become true negatives."""
    failed = {**sample_row(), "case_id": "error", "result": None, "success": False, "error_type": "OperationalError"}
    summary = workflow_reports.summarize([sample_row(), failed], {"case_ids": ["a", "b", "c"], "repetitions": 1})
    assert summary["completed"] == 2 and summary["planned"] == 3
    assert summary["request_acceptance"]["tp"] == 1 and summary["request_acceptance"]["tn"] == 0
    assert summary["infrastructure_errors"] == 1


def test_saved_report_does_not_need_db_or_ai(tmp_path: Path) -> None:
    """Report-only reads stored evidence, keeps journal intact and pending quality N/A."""
    row = sample_row()
    append_record(tmp_path, row)
    manifest = {"started_at": row["recorded_at"], "spec": {"part": 5, "operator": "Dat", "repetitions": 1,
                "reference_review": {"status": "draft"}, "case_ids": [row["case_id"]]}}
    report = workflow_reports.export_results(tmp_path, manifest, tmp_path / "reports")
    content = report.read_text(encoding="utf-8")
    assert "N/A" in content and "không phải E2E" in content
    assert read_records(tmp_path) == [row]
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert summary["human"]["reviewed"] == 0


def test_workflow_code_style() -> None:
    """New public/private helpers follow ≤30 lines, ≤3 arguments, annotations and docstrings."""
    modules = (run_workflows, workflow_adapters, workflow_database, workflow_dataset, workflow_reports, review_workflows)
    for module in modules:
        for node in ast.walk(ast.parse(Path(module.__file__).read_text(encoding="utf-8"))):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                assert node.end_lineno - node.lineno + 1 <= 30, (module.__name__, node.name)
                assert len(node.args.args) <= 3 and node.returns and ast.get_docstring(node), node.name
                assert all(arg.annotation for arg in node.args.args), node.name


def test_draft_acceptance_never_flips_a_failed_label() -> None:
    """Human acceptance confirms the verdict, not an automatic passing grade for the scenario."""
    row = {"reviewer": "Dat", "review_status": "draft", "notes": "[draft; AI-assisted by Codex]",
           "score_supported": "fail", "evidence_complete": "pass", "comment_useful": "pass"}
    draft = workflow_reports.workflow_review_summary([row], 1, 5)
    assert draft["reviewed"] == 0 and draft["draft_reviewed"] == 1 and draft["draft_pass_rate"] == 0
    confirmed = workflow_reports.workflow_review_summary([{**row, "review_status": "accept"}], 1, 5)
    assert confirmed["reviewed"] == 1 and confirmed["draft_reviewed"] == 0 and confirmed["pass_rate"] == 0
    assert confirmed["confirmed_per_criterion"]["score_supported"] == {"pass": 0, "fail": 1}


def test_blank_explicit_status_needs_confirmation() -> None:
    """Legacy manual files remain supported; a new empty approval field cannot masquerade as accepted."""
    assert workflow_reports.review_phase({"notes": "Manual assessment"}) == "accept"
    assert workflow_reports.review_phase({"notes": "", "review_status": ""}) == "unconfirmed"


def test_score_quality_does_not_follow_the_strong_profile_name() -> None:
    """A full score can be numerically correct yet unsupported by the actual semantic assessment."""
    content = {"evidence": [{"score": 5}, {"score": 5}, {"score": 5}]}
    values, note = review_workflows.score_judgment(content,
        {"five": "PFP", "three": "PPP", "useful": "PPP", "reason": "The answer omits the requested tradeoff."})
    assert not values["score_supported"] and not values["evidence_complete"]
    assert values["comment_useful"] and "tradeoff" in note


def test_partial_answer_is_not_complete_evidence() -> None:
    """One justified medium score does not establish evidence for the other two unscored questions."""
    verdict, _ = review_workflows.score_judgment({"evidence": [{"score": 3}]},
        {"five": "PPP", "three": "PPP", "useful": "PPP", "reason": "Relevant basic steps."})
    assert verdict["score_supported"] and not verdict["evidence_complete"]


def test_admin_cannot_make_unsupported_business_reason_valid() -> None:
    """Authorization success is independent of substantive HR decision quality."""
    content = {"profile": {"decision": "ACCEPTED", "actor": "admin"},
               "recruiter_evidence": [{"score": 5}] * 3}
    values, _ = review_workflows.manager_judgment(content, {"five": "PFP", "reason": "Missing requested example."})
    assert not values["decision_supported"] and not values["reason_grounded"] and values["followup_clear"]


def test_uninspected_answer_profile_is_rejected() -> None:
    """There is no default success for a new answer/score distribution absent from the inspected cases."""
    with pytest.raises(ValueError, match="No explicit"):
        review_workflows.score_judgment({"evidence": [{"score": 4}]}, {})
    with pytest.raises(ValueError, match="explicit"):
        review_workflows.verify_annotation({"five": "PP", "three": "PPP", "useful": "PPP", "reason": "Missing grade"})


@pytest.mark.live_db
@pytest.mark.parametrize("part", [5, 6])
def test_real_postgres_workflow_contracts(reference: workflow_dataset.WorkflowReference, part: int) -> None:
    """Opt-in real services + current migrations/views; no external AI calls or app data commits."""
    if not os.environ.get("BENCHMARK_DATABASE_URL"):
        pytest.skip("Set BENCHMARK_DATABASE_URL to a disposable PostgreSQL/pgvector DB")
    tasks = run_workflows.plan(reference, options(part))
    spec = run_workflows.specification(reference, tasks, options(part))
    with workflow_database.isolated_database() as conn:
        users = workflow_database.seed_users(conn)
        for task in tasks:
            row = run_workflows.evaluate(conn, task, (spec, 1, users))
            assert row["success"], row
