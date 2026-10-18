"""Source fidelity and non-destructive follow-up planning; no external service calls."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path

import pytest

from benchmark import prepare_workflow_followup as followup
from benchmark import run_workflows, workflow_adapters
from benchmark.workflow_answer_bank import ANSWERS, CASE_INTENTS
from benchmark.workflow_dataset import DEFAULT_REFERENCE, validate_reference


@pytest.fixture(scope="module")
def reference() -> object:
    """Build once in memory; do not modify the checked-in approved reference."""
    return followup.build_reference(followup.SOURCE)


def options(part: int) -> argparse.Namespace:
    """Full plan only: source validation must never require DB credentials."""
    return argparse.Namespace(part=part, smoke=False, jd_batch=None)


def test_followup_is_complete_and_unapproved(reference: object) -> None:
    """Old approvals never transfer to the new 360 proposed replies."""
    assert reference.status == "draft" and not reference.reviewer and not reference.reviewed_on
    assert len(reference.contexts) == 40
    questions = [q for context in reference.contexts for q in context["questions"]]
    assert len(questions) == 120
    assert all(set(q["answers"]) == {"1", "3", "5"} and not q["human_confirmed"] for q in questions)
    assert all(len(set(q["answers"].values())) == 3 for q in questions)
    validate_reference(reference, followup.DATASET)


def test_original_questions_and_failed_reviews_are_preserved(reference: object) -> None:
    """No failed question is silently rewritten into a different easier question."""
    sources = followup.source_questions(followup.SOURCE)
    original = json.loads(DEFAULT_REFERENCE.read_text(encoding="utf-8"))
    restored = 0
    for old_context, context in zip(original["contexts"], reference.contexts, strict=True):
        assert context["case_id"] == old_context["case_id"]
        for old, question in zip(old_context["questions"], context["questions"], strict=True):
            source, review = followup.original_question(old, context, sources)
            assert question["question"] == source["question"] == old["provenance"]["original_question"]
            assert hashlib.sha256(question["question"].encode()).hexdigest() == source["question_sha256"]
            assert question["provenance"]["source"] == source["source"]
            assert question["provenance"]["assessment"] == {field: review[field] for field in followup.REVIEW_FIELDS}
            assert question["provenance"]["adapted_for_workflow"] is False
            restored += question["provenance"]["restored_from_adapted_fixture"]
    assert restored == 30


def test_provenance_distinguishes_byte_hash_and_canonical_hash(reference: object) -> None:
    """Source metadata must not label digest(question_rows) as a results.json byte hash."""
    source = reference.question_source
    assert source["results_sha256"] == followup.file_sha(followup.SOURCE / "results.json")
    assert source["reviews_sha256"] == followup.file_sha(followup.SOURCE / "question_review.csv")
    assert source["results_canonical_sha256"] == followup.RESULTS_DIGEST
    assert source["human_confirmed"] is False


def test_explicit_bindings_cover_all_questions_without_keyword_routing(reference: object) -> None:
    """Known Java/Vue/probability confusions have explicit and reviewable intent bindings."""
    assert set(CASE_INTENTS) == {context["case_id"] for context in reference.contexts}
    assert all(len(intents) == 3 and set(intents) <= set(ANSWERS) for intents in CASE_INTENTS.values())
    contexts = {context["case_id"]: context for context in reference.contexts}
    vue = contexts["vi-frontend-r00718-match"]["questions"][2]
    assert vue["answer_intent"] == "vue_apis"
    assert "Options API" in vue["answers"]["5"] and "Composition API" in vue["answers"]["5"]
    orm = contexts["vi-java-r00040-match-format-b"]["questions"][2]
    assert orm["answer_intent"] == "orm_sql" and "SQL" in orm["answers"]["5"]
    probability = contexts["vi-data-R_004343-match-format-b"]["questions"][1]
    assert probability["answer_intent"] == "probability_visual"
    assert "Canva" in probability["answers"]["5"] and "Sheets" in probability["answers"]["5"]


def test_followup_has_no_claims_of_real_employment(reference: object) -> None:
    """Simulated replies cannot be used as additional CV facts or actual field evidence."""
    for context in reference.contexts:
        for question in context["questions"]:
            for score in ("3", "5"):
                assert question["answers"][score].startswith("[Bài tập giả lập, không phải lời khai/bằng chứng CV]")
            assert set(question["recruiter_comments"]) == {"1", "3", "5"}
            assert question["review_checks"] in question["recruiter_comments"]["5"]


def test_new_score_notes_keep_answer_and_observation_separate(reference: object) -> None:
    """The product still receives notes; the benchmark review retains both distinct fields."""
    question = reference.contexts[0]["questions"][0]
    answer = question["answers"]["3"]
    evidence = workflow_adapters.interview_evidence(question, 3, answer)
    assert evidence["answer"] == answer
    assert evidence["comment"] == question["recruiter_comments"]["3"]
    assert evidence["comment"] != answer
    assert answer in evidence["notes"] and evidence["comment"] in evidence["notes"]
    saved = [{"notes": evidence["notes"], "interviewer_id": "recruiter-id", "score": 3}]
    assert workflow_adapters.saved_score_checks(saved, [evidence], {"recruiter": {"id": "recruiter-id"}})["notes_saved"]


def test_old_fixture_notes_are_backward_compatible() -> None:
    """Existing answers remain the complete notes when no new comment field exists."""
    question = {"question": "Q", "criterion": "A"}
    assert workflow_adapters.score_notes(question, 3, "Original answer") == "Original answer"
    evidence = workflow_adapters.interview_evidence(question, 3, "Original answer")
    assert evidence["comment"] == evidence["notes"] == "Original answer"


def test_part6_uses_same_questions_and_case_bound_reason(reference: object) -> None:
    """Part 6 constructs its own scorecard from the same fixture, not a previous run's rows."""
    five = run_workflows.plan(reference, options(5))
    six = run_workflows.plan(reference, options(6))
    assert len(five) == 280 and len(six) == 400
    assert five[0]["context"]["questions"] == six[0]["context"]["questions"]
    assert six[0]["value"]["notes"] == six[0]["context"]["manager_notes"]["ACCEPTED"]
    assert six[0]["value"]["notes"] != six[10]["value"]["notes"]
    absent = next(task for task in six if task["profile"] == "reject_without_reason")
    assert absent["value"]["notes"] == ""
    assert reference.manager_profiles["reject_without_reason"]["notes"] == ""


def test_partial_empty_and_invalid_controls_are_not_removed(reference: object) -> None:
    """A cleaner fixture does not improve pass rate by changing denominators or removing controls."""
    assert reference.score_profiles["partial"] == [3, None, None]
    assert reference.score_profiles["empty"] == [None, None, None]
    assert reference.score_profiles["invalid_zero"] == [0, None, None]
    assert reference.score_profiles["invalid_six"] == [6, None, None]
    assert len(reference.manager_profiles) == 10


def test_source_changes_fail_closed(tmp_path: Path) -> None:
    """Changed source questions cannot silently inherit a curated answer intent."""
    (tmp_path / "results.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="changed"):
        followup.source_questions(tmp_path)


def test_regeneration_does_not_overwrite_approval(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Even --output must not replace a user's edited reference or review packet."""
    path = tmp_path / "reference.json"
    path.write_text('{"status": "approved"}', encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["prepare", "--output", str(path)])
    with pytest.raises(ValueError, match="exists"):
        followup.main()
    assert json.loads(path.read_text(encoding="utf-8"))["status"] == "approved"


def test_review_packet_does_not_claim_human_approval(reference: object) -> None:
    """An inspected draft remains a proposal until a human explicitly approves it."""
    text = followup.review_packet(reference)
    assert text.count("- [ ]") == 43 and "- [x]" not in text
    assert text.count("#### Câu ") == 120
    assert text.count("**Đáp án mức ") == 360
    assert "Tick Markdown không tự sửa JSON" in text


def test_new_helpers_follow_project_function_limits() -> None:
    """Preparation and regression helpers use short, typed, documented functions."""
    for path in [Path(followup.__file__), Path(__file__)]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                assert node.end_lineno - node.lineno + 1 <= 30, node.name
                assert len(node.args.args) <= 3 and node.returns and ast.get_docstring(node), node.name
