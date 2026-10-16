"""Offline checks for new smoke inputs and independent, pending-review answers."""
from __future__ import annotations

import ast
import hashlib
import sys
from pathlib import Path

import pytest

from benchmark import build_smoke_followup, run_session
from benchmark.run_benchmark import Dataset
from benchmark.session import SessionSpec, jobs


@pytest.fixture(scope="module")
def proposal() -> Dataset:
    """Build reference material without invoking providers or production scoring."""
    return build_smoke_followup.build_dataset()


def test_followup_preserves_smoke_scale_with_new_sources(proposal: Dataset) -> None:
    """Keep three pairs/two JDs/nine evaluations while replacing all source texts."""
    old = Dataset.model_validate_json(Path("benchmark/datasets/mvp40_8jd_40cv_v3_smoke.json").read_text(encoding="utf-8"))
    assert len(proposal.cases) == len(old.cases) == 3
    assert len(proposal.reference_jds) == len(old.reference_jds) == 2
    assert set(run_session.smoke_ids(proposal)) == {case.id for case in proposal.cases}
    spec = SessionSpec(dataset_sha256="fixture", case_ids=run_session.smoke_ids(proposal), repetitions=1)
    assert len(jobs(spec)) == 9
    assert not {c.id for c in proposal.cases} & {c.id for c in old.cases}
    assert not {c.cv_text for c in proposal.cases} & {c.cv_text for c in old.cases}
    assert not {c.jd_text for c in proposal.cases} & {c.jd_text for c in old.cases}


def test_builder_stays_unapproved_and_saved_review_preserves_answers(proposal: Dataset) -> None:
    """Human approval changes metadata, never the authored inputs or answer targets."""
    saved = Dataset.model_validate_json(build_smoke_followup.OUTPUT.read_text(encoding="utf-8"))
    assert proposal.reference_metadata.source_sha256 == hashlib.sha256(build_smoke_followup.SOURCE.read_bytes()).hexdigest()
    assert proposal.label_status == "provisional" and not proposal.label_reviewers
    assert all(jd.review.status == "pending" for jd in proposal.reference_jds.values())
    assert all(c.reference.review.status == "pending" for c in proposal.cases)
    assert saved.label_status == "reviewed" and saved.label_reviewers
    assert "16/10/2026" in saved.label_review_notes
    review_text = Path("benchmark/datasets/MATCHING_FOLLOWUP_SMOKE_20261016_REVIEW.md").read_text(encoding="utf-8")
    assert review_text.count("- [x]") == 10 and "- [ ]" not in review_text
    expected = proposal.model_dump()
    actual = saved.model_dump()
    for key in ("label_status", "label_reviewers", "label_review_notes"):
        expected[key] = actual[key]
    expected["reference_metadata"]["author"] = actual["reference_metadata"]["author"]
    for jd_id, jd in actual["reference_jds"].items():
        assert jd["review"]["status"] == "approved" and jd["review"]["reviewer"] in saved.label_reviewers
        expected["reference_jds"][jd_id]["review"] = jd["review"]
    for source, reviewed in zip(expected["cases"], actual["cases"], strict=True):
        assert reviewed["reference"]["review"]["status"] == "approved"
        assert reviewed["reference"]["review"]["reviewer"] in saved.label_reviewers
        source["reference"]["review"] = reviewed["reference"]["review"]
        source["reference"]["notes"][0] = reviewed["reference"]["notes"][0]
    assert actual == expected


def test_independent_targets_keep_uncertain_experience_as_interval(proposal: Dataset) -> None:
    """Two fully supported positives and one uncertain-specialty negative are explicit."""
    for case in proposal.cases[:2]:
        assert case.reference.expected_score.fit_score == 100
        assert case.expected_relevant is True
        assert all(item.score == 100 for item in case.reference.criterion_expectations)
    negative = proposal.cases[2]
    target = negative.reference.expected_score
    assert target.fit_score is None
    assert target.minimum == pytest.approx(36.67)
    assert target.maximum == pytest.approx(61.67)
    assert negative.expected_relevant is False
    experience = next(c for c in negative.reference.criterion_expectations if c.key == "relevant_experience")
    assert experience.score is None and (experience.minimum, experience.maximum) == (0, 100)
    assert negative.expected_criterion_states["relevant_experience"] == "unknown"
    assert len(negative.reference.criterion_expectations) == 5


def test_and_or_and_parenthesized_tools_have_explicit_answers(proposal: Dataset) -> None:
    """Do not split OR into AND or drop Jenkins from the grouped CV declaration."""
    backend = proposal.reference_jds["vi-followup-backend"]
    assert len([group for group in backend.skill_groups if group.required]) == 7
    assert {"PostgreSQL", "MySQL"} <= {group.name for group in backend.skill_groups}
    ai = proposal.reference_jds["en-followup-ai"]
    group = next(group for group in ai.skill_groups if group.name == "FastAPI / Flask")
    assert group.alternatives == ["FastAPI", "Flask"]
    positive = {s.requirement: s for s in proposal.cases[1].reference.skill_expectations}
    assert positive["Flask"].method == "exact" and positive["FastAPI"].method == "none"
    assert proposal.cases[1].expected_skill_matches[group.name] is True
    jenkins = next(s for s in proposal.cases[0].reference.skill_expectations if s.requirement == "Jenkins")
    assert jenkins.method == "exact" and "CI/CD (GitLab, Jenkins)" in jenkins.cv_quotes[0]


def test_builder_never_overwrites_existing_dataset(monkeypatch: pytest.MonkeyPatch) -> None:
    """Running generation twice must not replace answers that may have been reviewed."""
    monkeypatch.setattr(sys, "argv", ["build_smoke_followup", "--write-new"])
    original = build_smoke_followup.OUTPUT.read_bytes()
    with pytest.raises(SystemExit, match="already exists"):
        build_smoke_followup.main()
    assert build_smoke_followup.OUTPUT.read_bytes() == original


def test_builder_follows_style_without_production_service_imports() -> None:
    """Reference authoring stays small, typed and separate from the tested services."""
    tree = ast.parse(build_smoke_followup.SOURCE.read_text(encoding="utf-8"))
    imports = [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    assert not any(module.startswith("src.services") for module in imports)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
            assert node.end_lineno - node.lineno + 1 <= 30, node.name
            assert len(args) <= 3, node.name
            assert ast.get_docstring(node) and node.returns is not None, node.name
            assert all(arg.annotation is not None for arg in args), node.name
