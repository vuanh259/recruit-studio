"""Offline contracts for the independently annotated MVP40 reference proposal."""
from __future__ import annotations

import ast
import asyncio
import hashlib
import json
from collections import defaultdict
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from benchmark.build_mvp40_v2 import OUTPUT, SOURCE, SOURCE_SHA256, build_dataset
from benchmark.reference import (
    CriterionExpectation,
    Review,
    SkillExpectation,
    SkillGroup,
    expected_score,
    reference_metrics,
    reference_summary,
    skill_group_score,
    technical_label,
)
from benchmark.run_benchmark import Case, Dataset, LiveMethods, measurements
from src.models.matching import MatchAnalysisResponse, MatchWeights


@pytest.fixture(scope="module")
def proposal() -> Dataset:
    """Build from authored annotations without any provider or product scorer."""
    return Dataset.model_validate(build_dataset())


def _case(proposal: Dataset, case_id: str) -> Case:
    return next(case for case in proposal.cases if case.id == case_id)


def test_v1_unchanged_and_all_original_sources_preserved(proposal: Dataset) -> None:
    original = SOURCE.read_bytes()
    assert hashlib.sha256(original).hexdigest() == SOURCE_SHA256
    previous = json.loads(original)["cases"]
    assert [case.id for case in proposal.cases] == [case["id"] for case in previous]
    for before, after in zip(previous, proposal.cases, strict=True):
        assert (before["cv_text"], before["jd_text"]) == (after.cv_text, after.jd_text)
        assert after.reference.legacy_expected_relevant == before["expected_relevant"]


def test_all_references_are_complete_pending_proposals(proposal: Dataset) -> None:
    assert proposal.label_status == "provisional"
    assert len(proposal.reference_jds) == 8
    assert len(proposal.cases) == 40
    assert sum(case.reference.expected_score.fit_score is not None for case in proposal.cases) == 27
    assert all(case.reference.review.status == "pending" for case in proposal.cases)
    assert all(jd.review.status == "pending" for jd in proposal.reference_jds.values())
    for case in proposal.cases:
        cv = case.reference.structured_cv
        assert cv.personal_info.full_name is None
        assert all(item.company is None and item.position is None and item.start_date is None
                   for item in cv.work_experience)
        assert not cv.languages and not cv.certifications


@pytest.mark.parametrize(("case_id", "expected"), [
    ("en-j_000003-R_008183-match-format-a", 100),
    ("en-j_000025-R_005403-match", 82.22),
    ("en-j_000033-R_001893-match", 86.67),
    ("en-j_000033-R_004286-mismatch", 60),
])
def test_independent_hand_calculated_points(proposal: Dataset, case_id: str, expected: float) -> None:
    target = _case(proposal, case_id).reference.expected_score
    assert target.fit_score == expected
    assert target.minimum == target.maximum == expected
    assert sum(target.normalized_weights.values()) == pytest.approx(1)


def test_unknown_education_is_not_zero_or_invented_midpoint(proposal: Dataset) -> None:
    case = _case(proposal, "vi-data-R_004984-hard-neighbor")
    reference = case.reference
    education = next(item for item in reference.criterion_expectations if item.key == "education")
    assert education.score is None
    assert reference.expected_score.fit_score is None
    assert reference.expected_score.minimum == 43.33
    assert reference.expected_score.maximum == 53.33
    assert "education" not in case.expected_criterion_states
    assert case.expected_relevant is False


def test_interval_crossing_threshold_has_no_binary_ground_truth(proposal: Dataset) -> None:
    case = _case(proposal, "en-j_000025-R_005658-mismatch")
    assert case.reference.expected_score.minimum < 50 <= case.reference.expected_score.maximum
    assert technical_label(case.reference.expected_score, 50) is None
    assert case.expected_relevant is False  # Entire interval is below the actual threshold of 70.


def test_format_variants_keep_identical_reference_answers(proposal: Dataset) -> None:
    groups = defaultdict(list)
    for case in proposal.cases:
        if case.equivalent_group:
            groups[case.equivalent_group].append(case)
    pairs = [items for items in groups.values() if len(items) == 2]
    assert len(pairs) == 3
    for left, right in pairs:
        assert left.cv_text != right.cv_text
        assert left.reference.structured_cv == right.reference.structured_cv
        assert left.reference.expected_score == right.reference.expected_score
        assert left.expected_skill_matches == right.expected_skill_matches


def test_or_units_do_not_double_count_alternatives() -> None:
    groups = [SkillGroup(name="DB", alternatives=["MySQL", "PostgreSQL"]),
              SkillGroup(name="Java", alternatives=["Java"])]
    labels = [SkillExpectation(requirement=name, required=True, candidate_skill=name,
                               method="exact", similarity=1, cv_quotes=[name], reason="Source says so")
              for name in ("MySQL", "PostgreSQL")]
    labels.append(SkillExpectation(requirement="Java", required=True, reason="Not stated"))
    assert skill_group_score(groups, labels) == 50


@pytest.mark.parametrize(("requirement", "candidate"), [("Java", "JavaScript"), ("Git", "Gitlab"), ("SQL", "MySQL")])
def test_undeclared_aliases_cannot_sneak_into_reference(requirement: str, candidate: str) -> None:
    with pytest.raises(ValidationError, match="allowlist"):
        SkillExpectation(requirement=requirement, required=True, candidate_skill=candidate,
                         method="alias", similarity=0.96, cv_quotes=[candidate], reason="Unsupported")


def test_reviewed_requires_humans_for_every_jd_and_case(proposal: Dataset) -> None:
    value = proposal.model_dump(mode="json")
    value.update(label_status="reviewed", label_reviewers=["Example HR"], label_review_notes="Reviewed")
    with pytest.raises(ValidationError, match="every JD and case"):
        Dataset.model_validate(value)
    with pytest.raises(ValidationError, match="human reviewer"):
        Review(status="approved")


def test_explicit_human_review_records_are_accepted(proposal: Dataset) -> None:
    value = proposal.model_dump(mode="json")
    value.update(label_status="reviewed", label_reviewers=["Fixture reviewer"], label_review_notes="Test only")
    approval = {"status": "approved", "reviewer": "Fixture reviewer", "notes": "Test fixture, not real approval"}
    for case in value["cases"]:
        case["reference"]["review"] = approval
    for jd in value["reference_jds"].values():
        jd["review"] = approval
    assert Dataset.model_validate(value).label_status == "reviewed"
    assert proposal.label_status == "provisional"


@pytest.mark.parametrize("change", ["quote", "cv_hash", "jd_hash", "score", "labels", "reuse", "missing"])
def test_reference_tampering_fails_validation(proposal: Dataset, change: str) -> None:
    value = proposal.model_dump(mode="json")
    case = value["cases"][20]
    reference = case["reference"]
    if change == "quote":
        reference["structured_cv"]["skills"][0]["evidence"][0]["text"] = "INVENTED EVIDENCE"
    elif change == "cv_hash":
        case["cv_text"] += " changed"
    elif change == "jd_hash":
        case["jd_text"] += " changed"
    elif change == "score":
        reference["expected_score"]["fit_score"] = 99
    elif change == "labels":
        case["expected_relevant"] = False
    elif change == "reuse":
        reference["skill_expectations"][0].update(candidate_skill="Java", method="documented")
    else:
        case["reference"] = None
    with pytest.raises(ValidationError):
        Dataset.model_validate(value)


def test_duplicate_criterion_and_zero_active_weight_rejected() -> None:
    item = CriterionExpectation(key="education", score=100, minimum=100, maximum=100,
                                reason="Test", jd_quotes=["Bachelor"])
    with pytest.raises(ValueError, match="Duplicate"):
        expected_score([item, item], MatchWeights())
    with pytest.raises(ValueError, match="positive"):
        expected_score([item], MatchWeights(required_skills=1, education=0, relevant_experience=0,
                                           preferred_projects=0, certifications=0))


def test_score_metrics_keep_unknown_intervals_separate(proposal: Dataset) -> None:
    output = MatchAnalysisResponse(fit_score=98, match_tier="high", recommendation="review",
                                   required_skills_coverage=100, explanation="Fake output; no provider.")
    case = _case(proposal, "en-j_000003-R_008183-match-format-a")
    point = measurements(output, case, 70)
    assert point["score_absolute_error"] == 2
    assert point["score_within_tolerance"] is True
    uncertain = _case(proposal, "vi-data-R_004984-hard-neighbor")
    interval = reference_metrics(output, uncertain.reference)
    assert interval["score_absolute_error"] is None
    assert interval["score_within_tolerance"] is None
    assert interval["score_in_reference_interval"] is False
    summary = reference_summary([point, interval])
    assert summary["reference_point_count"] == summary["reference_interval_count"] == 1
    assert summary["score_mae"] == 2
    assert point["reference_criterion_assessed_count"] == 0


def test_references_are_not_sent_to_direct_llm(proposal: Dataset) -> None:
    messages_seen = []

    class FakeLLM:
        async def ainvoke(self, messages: list) -> SimpleNamespace:
            messages_seen.extend(messages)
            return SimpleNamespace(content="{}", usage_metadata=None)

    live = object.__new__(LiveMethods)
    live.weights = proposal.weights
    live.llm = FakeLLM()
    asyncio.run(live("llm_only", proposal.cases[0]))
    payload = json.loads(messages_seen[1].content)
    assert set(payload) == {"jd", "cv"}
    assert "reference_metadata" not in messages_seen[0].content
    assert "skill_expectations" not in messages_seen[0].content
    assert "expected_fit_score" not in messages_seen[0].content


def test_artifact_accepts_human_edits_and_generator_remains_independent(proposal: Dataset) -> None:
    artifact = Dataset.model_validate_json(OUTPUT.read_text(encoding="utf-8"))
    assert [case.id for case in artifact.cases] == [case.id for case in proposal.cases]
    assert artifact.reference_metadata.source_sha256 == SOURCE_SHA256
    assert build_dataset() == build_dataset()  # Reproducible seed, not a lock on reviewed answers.
    for filename in ("reference.py", "build_mvp40_v2.py"):
        tree = ast.parse((SOURCE.parents[1] / filename).read_text(encoding="utf-8"))
        imports = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        assert not any(name and name.startswith("src.services") for name in imports)
        assert not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                       and node.func.id in {"analyze_match", "run_match_analysis", "get_llm"}
                       for node in ast.walk(tree))


def test_new_reference_helpers_follow_function_limits() -> None:
    for filename in ("reference.py", "build_mvp40_v2.py"):
        tree = ast.parse((SOURCE.parents[1] / filename).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                assert node.end_lineno - node.lineno + 1 <= 30, node.name
                assert len(node.args.args) <= 3, node.name
                assert node.returns is not None, node.name
