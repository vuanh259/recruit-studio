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

from benchmark.build_mvp40_v3 import OUTPUT, SOURCE, SOURCE_SHA256, build_dataset
from benchmark.reference import (
    CriterionExpectation,
    Review,
    SkillExpectation,
    SkillGroup,
    criterion_states,
    expected_score,
    reference_metrics,
    reference_summary,
    skill_group_interval,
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
    assert sum(case.reference.expected_score.fit_score is not None for case in proposal.cases) == 6
    assert all(case.reference.review.status == "pending" for case in proposal.cases)
    assert all(jd.review.status == "pending" for jd in proposal.reference_jds.values())
    for case in proposal.cases:
        cv = case.reference.structured_cv
        assert cv.personal_info.full_name is None
        assert all(item.company is None and item.position is None and item.start_date is None
                   for item in cv.work_experience)
        assert not cv.languages and not cv.certifications


def test_frontend_reference_covers_source_scope_and_qualified_skill_credit(proposal: Dataset) -> None:
    """Authored source scope includes browser, all preferences and explicit CI/CD qualification."""
    jd = proposal.reference_jds["vi-frontend"]
    assert len(jd.structured_jd.required_skills) == 14
    assert len(jd.structured_jd.preferred_skills) == 7
    assert next(item for item in jd.structured_jd.required_skills if item.name == "CI/CD").proficiency == "cơ bản"
    cases = [case for case in proposal.cases if case.reference.jd_id == "vi-frontend"]
    assert len(cases) == 5 and all(len(case.expected_skill_matches) == 21 for case in cases)
    for case in cases:
        ref = case.reference
        assert ref.review.status == "pending"
        experience = next(item for item in ref.criterion_expectations if item.key == "relevant_experience")
        assert experience.state == "unknown"
        if case.id in {"vi-frontend-r00718-match", "vi-frontend-r00069-match", "vi-frontend-r00727-hard-neighbor"}:
            assert (experience.score, experience.minimum, experience.maximum) == (None, 60, 100)
        ci = next(item for item in ref.skill_expectations if item.requirement == "CI/CD")
        if ci.method != "none":
            assert (ci.qualification_status, ci.credit_minimum, ci.credit_maximum) == ("unknown", 0, 1)
            assert case.expected_criterion_states["required_skills"] == "unknown"
            assert case.expected_skill_matches["CI/CD"] is True
    qa = _case(proposal, "vi-frontend-r00379-mismatch")
    assert qa.reference.expected_score.fit_score is None
    assert (qa.reference.expected_score.minimum, qa.reference.expected_score.maximum) == (3.81, 7.62)


def test_qualification_intervals_use_or_max_without_duplicate_credit() -> None:
    """An evidenced but unqualified skill supplies a bound, never automatic full credit."""
    groups = [SkillGroup(name="A / B", alternatives=["A", "B"]), SkillGroup(name="C", alternatives=["C"])]
    labels = [SkillExpectation(requirement="A", required=True, candidate_skill="A", method="exact", similarity=1,
                              cv_quotes=["A"], reason="No duration", qualification_status="unknown",
                              credit_minimum=0, credit_maximum=1),
              SkillExpectation(requirement="B", required=True, candidate_skill="B", method="exact", similarity=1,
                               cv_quotes=["B"], reason="Explicit evidence"),
              SkillExpectation(requirement="C", required=True, reason="Absent")]
    assert skill_group_interval(groups, labels, 1) == (50, 50)


@pytest.mark.parametrize("bounds", [(None, 1), (1, 0), (0, 0)])
def test_unknown_qualification_rejects_missing_reversed_or_fixed_bounds(bounds: tuple) -> None:
    """An uncertain annotation must contain an actual, finite uncertainty interval."""
    with pytest.raises(ValidationError):
        SkillExpectation(requirement="CI/CD", required=True, candidate_skill="CI/CD", method="exact", similarity=1,
                         cv_quotes=["CI/CD"], reason="Source contains no level", qualification_status="unknown",
                         credit_minimum=bounds[0], credit_maximum=bounds[1])


def test_qualification_tampering_cannot_add_credit_or_remove_jd_condition(proposal: Dataset) -> None:
    """Changing a qualified bound requires recalculating the independent reference, not just a flat label."""
    value = proposal.model_dump(mode="json")
    case = next(item for item in value["cases"] if item["id"] == "vi-frontend-r00718-match")
    label = next(item for item in case["reference"]["skill_expectations"] if item["requirement"] == "CI/CD")
    label.update(qualification_status="supported", credit_minimum=1, credit_maximum=1)
    with pytest.raises(ValidationError, match="group arithmetic"):
        Dataset.model_validate(value)
    value = proposal.model_dump(mode="json")
    jd = value["reference_jds"]["vi-frontend"]["structured_jd"]
    next(item for item in jd["required_skills"] if item["name"] == "CI/CD")["proficiency"] = None
    with pytest.raises(ValidationError, match="JD years/level condition"):
        Dataset.model_validate(value)


@pytest.mark.parametrize(("case_id", "expected"), [
    ("vi-java-r00040-match-format-a", 16.41),
    ("vi-java-r00904-match", 12.31),
    ("vi-java-r00703-mismatch", 8.20),
    ("vi-qa-r00150-mismatch", 20.95),
])
def test_independent_hand_calculated_points(proposal: Dataset, case_id: str, expected: float) -> None:
    target = _case(proposal, case_id).reference.expected_score
    assert target.fit_score == expected
    assert target.minimum == target.maximum == expected
    assert sum(target.normalized_weights.values()) == pytest.approx(1)


def test_java_reference_uses_confirmed_independent_database_requirements(proposal: Dataset) -> None:
    """The human-selected AND policy changes requirement units, not CV source facts or scoring weights."""
    jd = proposal.reference_jds["vi-java"]
    required = jd.structured_jd.required_skills
    assert len(required) == 13
    databases = [item for item in required if item.name in {"PostgreSQL", "MySQL"}]
    assert len(databases) == 2 and all(not item.alternatives for item in databases)
    case = _case(proposal, "vi-java-r00040-match-format-a")
    assert case.expected_skill_matches["PostgreSQL"] is False
    assert case.expected_skill_matches["MySQL"] is False
    assert "PostgreSQL / MySQL" not in case.expected_skill_matches
    assert case.reference.review.status == jd.review.status == "pending"
    from benchmark.build_mvp40_v3 import review_packet

    packet = review_packet(proposal.model_dump(mode="json"))
    assert "- [x] Ngày 16/10/2026, người dùng chốt PostgreSQL VÀ MySQL" in packet
    assert "- [ ] Đã duyệt structured_cv" in packet


@pytest.mark.parametrize("matched", [False, True])
def test_source_concept_alias_aligns_identity_without_correcting_predictions(proposal: Dataset, matched: bool) -> None:
    """A literal Vietnamese source label maps to the concept but retains the original model vote."""
    from src.models.matching import SkillAssessment

    case = _case(proposal, "vi-java-r00040-match-format-a")
    label = "Sử dụng hiệu quả các công cụ AI"
    assert label in case.jd_text and label in case.skill_label_aliases["AI-assisted development"]
    result = MatchAnalysisResponse(fit_score=0, match_tier="LOW_MATCH", recommendation="NOT_RECOMMENDED",
                                  required_skills_coverage=0, explanation="Synthetic alias test; no provider.",
                                  skill_assessments=[SkillAssessment(requirement=label, matched=matched)])
    measured = measurements(result, case, 70)
    assert measured["skill_predictions"]["ai-assisted development"] is matched
    assert measured["skill_correct_count"] == int(not matched)


def test_unknown_education_is_not_zero_or_invented_midpoint(proposal: Dataset) -> None:
    """Unknown education remains an interval under the approved Data proficiency rubric."""
    case = _case(proposal, "vi-data-R_004984-hard-neighbor")
    reference = case.reference
    education = next(item for item in reference.criterion_expectations if item.key == "education")
    assert education.score is None
    assert reference.expected_score.fit_score is None
    assert reference.expected_score.minimum == 2.5
    assert reference.expected_score.maximum == 63.93
    assert case.expected_criterion_states["education"] == "unknown"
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


@pytest.mark.parametrize("state", ["err", "unknown"])
def test_zero_credit_can_have_independent_verification_state(state: str) -> None:
    """Zero credited points alone do not determine whether qualification is known or uncertain."""
    item = CriterionExpectation(key="relevant_experience", score=0, minimum=0, maximum=0, state=state,
                                reason="Explicit noncompliance" if state == "err" else "Missing related timeline",
                                jd_quotes=["Three years of relevant experience"])
    assert criterion_states([item]) == {"relevant_experience": state}
    target = expected_score([item], MatchWeights())
    assert target.fit_score == target.minimum == target.maximum == 0


@pytest.mark.parametrize("point,state", [(0, "match"), (0, "warn"), (100, "err"), (None, "err")])
def test_explicit_verified_states_cannot_contradict_numeric_band(point: float | None, state: str) -> None:
    """The explicit uncertainty escape is not permission to falsify verified score labels."""
    with pytest.raises(ValidationError, match="numeric score band"):
        CriterionExpectation(key="education", score=point, minimum=point or 0, maximum=100 if point is None else point,
                             state=state, reason="Fixture", jd_quotes=["Bachelor"])


def test_unknown_state_requires_reason_and_legacy_intervals_remain_compatible() -> None:
    """Old snapshots keep their previous omission; newly labelled unknown intervals are evaluated."""
    with pytest.raises(ValidationError, match="uncertainty explanation"):
        CriterionExpectation(key="education", score=0, minimum=0, maximum=0, state="unknown", reason=" ", jd_quotes=["BA"])
    interval = CriterionExpectation(key="education", minimum=0, maximum=100, reason="Degree unclear", jd_quotes=["BA"])
    assert criterion_states([interval]) == {}
    interval.state = "unknown"
    assert criterion_states([interval]) == {"education": "unknown"}


def test_reference_state_and_flat_evaluator_labels_cannot_drift(proposal: Dataset) -> None:
    """Changing only the runner label must fail structured-reference validation."""
    payload = proposal.model_dump(mode="json")
    payload["cases"][0]["expected_criterion_states"]["relevant_experience"] = "err"
    with pytest.raises(ValidationError, match="Runner labels differ"):
        Dataset.model_validate(payload)


def test_java_missing_evidence_uses_unknown_without_changing_points(proposal: Dataset) -> None:
    """The source lacks job timelines; zero current credit is not verified zero ability."""
    for case in proposal.cases[:5]:
        item = next(c for c in case.reference.criterion_expectations if c.key == "relevant_experience")
        assert item.score == item.minimum == item.maximum == 0
        assert item.state == case.expected_criterion_states["relevant_experience"] == "unknown"
    assert [case.reference.expected_score.fit_score for case in proposal.cases[:5]] == [16.41, 16.41, 12.31, 12.31, 8.2]


def test_score_metrics_keep_unknown_intervals_separate(proposal: Dataset) -> None:
    """Report point-score error separately from membership in curated score intervals."""
    output = MatchAnalysisResponse(fit_score=14.41, match_tier="high", recommendation="review",
                                   required_skills_coverage=100, explanation="Fake output; no provider.")
    case = _case(proposal, "vi-java-r00040-match-format-a")
    point = measurements(output, case, 70)
    assert point["score_absolute_error"] == 2
    assert point["score_within_tolerance"] is True
    uncertain = _case(proposal, "vi-data-R_004984-hard-neighbor")
    interval = reference_metrics(output, uncertain.reference)
    assert interval["score_absolute_error"] is None
    assert interval["score_within_tolerance"] is None
    assert interval["score_in_reference_interval"] is True
    outside = output.model_copy(update={"fit_score": 70})
    assert reference_metrics(outside, uncertain.reference)["score_in_reference_interval"] is False
    summary = reference_summary([point, interval])
    assert summary["reference_point_count"] == summary["reference_interval_count"] == 1
    assert summary["score_mae"] == 2
    assert point["reference_criterion_assessed_count"] == 0


def test_references_are_not_sent_to_direct_llm(proposal: Dataset) -> None:
    messages_seen = []

    class FakeLLM:
        def with_structured_output(self, schema: type, **options: object) -> FakeLLM:
            """Constrain syntax only; curated answers remain outside the provider contract."""
            assert schema is MatchAnalysisResponse
            assert options == {"method": "json_schema", "include_raw": True}
            return self

        async def ainvoke(self, messages: list) -> dict:
            messages_seen.extend(messages)
            return {"raw": SimpleNamespace(content="{}", usage_metadata=None), "parsing_error": None}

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
    for filename in ("reference.py", "build_mvp40_v3.py"):
        tree = ast.parse((SOURCE.parents[1] / filename).read_text(encoding="utf-8"))
        imports = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        assert not any(name and name.startswith("src.services") for name in imports)
        assert not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                       and node.func.id in {"analyze_match", "run_match_analysis", "get_llm"}
                       for node in ast.walk(tree))


def test_new_reference_helpers_follow_function_limits() -> None:
    for filename in ("reference.py", "build_mvp40_v3.py"):
        tree = ast.parse((SOURCE.parents[1] / filename).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                assert node.end_lineno - node.lineno + 1 <= 30, node.name
                assert len(node.args.args) <= 3, node.name
                assert node.returns is not None, node.name
