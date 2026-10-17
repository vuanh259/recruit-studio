"""AI-assisted annotations must not masquerade as human signatures or recorded interviews."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from benchmark import module_reports, review_interviews


def question(flags: str = "PPPP") -> dict:
    """An explicit fixture is unrelated to the real benchmark's judgments."""
    return {"case_id": "fixture", "repetition": "1", "index": "1", "level": "1", "criterion": "Git",
        "question_sha256": "1" * 64, "question": "How would you verify a conflict resolution?", "source": "llm",
        **{field: "pass" if value == "P" else "fail" for field, value in zip(module_reports.REVIEW_FIELDS, flags, strict=True)},
        "reviewer": "Dat", "notes": review_interviews.ASSISTED + " Codex"}


def test_ai_review_is_not_counted_as_human() -> None:
    """The requested coordinator name cannot turn AI draft decisions into completed human review."""
    result = module_reports.question_review_summary([question(), question("FPPF")], 2)
    assert result["human_reviewed"] == 0 and result["human_pass_rate"] is None
    assert result["ai_assisted_reviewed"] == 2 and result["ai_assisted_pass_rate"] == .5
    assert result["review_coordinators"] == ["Dat"]
    assert result["ai_assisted_per_criterion"]["grounded"] == {"pass": 1, "fail": 1}


def test_existing_human_review_stays_distinct() -> None:
    """Real human review is retained; its metrics are not pooled with assisted drafts."""
    human = {**question(), "notes": "Checked directly by reviewer"}
    result = module_reports.question_review_summary([human, question("FPPF")], 2)
    assert result["human_reviewed"] == 1 and result["human_pass_rate"] == 1
    assert result["ai_assisted_pass_rate"] == 0


def test_missing_annotations_never_default_to_pass() -> None:
    """Uninspected questions must not inherit a blanket passing grade."""
    row = question()
    with pytest.raises(KeyError):
        review_interviews.resolve_assessment(row, {"cases": {}}, {module_reports.review_key(row)})


def test_changed_csv_text_cannot_inherit_assessment() -> None:
    """Keep the exact text/hash contract even when someone edited the CSV outside the runner."""
    with pytest.raises(ValueError, match="hash"):
        review_interviews.validate_review_text(question())


def test_question_adaptation_retains_original_and_pending_approval() -> None:
    """Fixing a draft workflow question must not rewrite its real part 3 source."""
    original = question("FPPF")
    output = review_interviews.draft_question([original], {module_reports.review_key(original): original})
    assert output["question"].startswith("Nếu được giao")
    assert output["provenance"]["original_question"] == original["question"]
    assert output["provenance"]["adapted_for_workflow"]
    assert output["synthetic_answers"] and not output["human_confirmed"]


def test_simulated_hr_roles_are_four_distinct_team_members() -> None:
    """Personality changes conversational style, not numeric scoring or schema permissions."""
    reviews = [{**question(), "index": str(level), "level": str(level), "question_sha256": str(level) * 64}
               for level in (1, 2, 3)]
    output = review_interviews.draft_context({"case_id": "fixture", "jd_id": "jd"}, reviews, 0)
    assert output["actors"] == {"recruiter": "Dat", "manager": "Duy", "other_recruiter": "Vuanh", "other_manager": "VietAnh"}
    assert all(not item["human_confirmed"] for item in output["questions"])


def test_review_tool_follows_short_function_style() -> None:
    """The helper performs no unbounded/model judge calls and follows the project function guide."""
    for node in ast.walk(ast.parse(Path(review_interviews.__file__).read_text(encoding="utf-8"))):
        if isinstance(node, ast.FunctionDef):
            assert node.end_lineno - node.lineno + 1 <= 30, node.name
            assert len(node.args.args) <= 3 and node.returns and ast.get_docstring(node), node.name
