"""Offline contracts for new smoke boundary inputs; no production scorer or provider calls."""
from __future__ import annotations

import ast
import hashlib
import sys
from pathlib import Path

import pytest

from benchmark import build_smoke_boundary, run_session
from benchmark.reference import skill_group_score
from benchmark.run_benchmark import Dataset
from benchmark.session import SessionSpec, jobs


@pytest.fixture(scope="module")
def proposal() -> Dataset:
    """Validate the independently declared references without accessing AI or the DB."""
    return build_smoke_boundary.build_dataset()


def test_third_smoke_is_new_but_keeps_protocol_size(proposal: Dataset) -> None:
    """New sources and IDs differ from both prior smoke datasets while keeping nine evaluations."""
    for name in ("mvp40_8jd_40cv_v3_smoke.json", "matching_followup_smoke_20261016.json"):
        prior = Dataset.model_validate_json((Path("benchmark/datasets") / name).read_text(encoding="utf-8"))
        assert len(proposal.cases) == len(prior.cases) == 3
        assert len(proposal.reference_jds) == len(prior.reference_jds) == 2
        for field in ("id", "cv_text", "jd_text"):
            assert not {getattr(c, field) for c in proposal.cases} & {getattr(c, field) for c in prior.cases}
    ids = run_session.smoke_ids(proposal)
    assert set(ids) == {case.id for case in proposal.cases}
    assert len(jobs(SessionSpec(dataset_sha256="fixture", case_ids=ids, repetitions=1))) == 9


def test_boundary_proposal_stays_pending_with_frozen_provenance(proposal: Dataset) -> None:
    """Generation stays pending; human approval changes metadata, not inputs or answer targets."""
    saved = Dataset.model_validate_json(build_smoke_boundary.OUTPUT.read_text(encoding="utf-8"))
    assert proposal.reference_metadata.source_sha256 == hashlib.sha256(build_smoke_boundary.SOURCE.read_bytes()).hexdigest()
    assert proposal.label_status == "provisional" and not proposal.label_reviewers
    assert all(jd.review.status == "pending" for jd in proposal.reference_jds.values())
    assert all(case.reference.review.status == "pending" for case in proposal.cases)
    assert saved.label_status == "reviewed" and saved.label_reviewers
    assert "16/10/2026" in saved.label_review_notes
    review = Path("benchmark/datasets/MATCHING_BOUNDARY_SMOKE_20261016_REVIEW.md").read_text(encoding="utf-8")
    assert review.count("- [x]") == 10 and "- [ ]" not in review
    expected, actual = proposal.model_dump(), saved.model_dump()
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


def test_boundary_targets_include_expired_certificate_and_unknown_duration(proposal: Dataset) -> None:
    """Independent scores separate technical threshold, certificate failure and uncertain tenure."""
    first, expired, partial = proposal.cases
    assert first.reference.expected_score.fit_score == 100 and first.expected_relevant is True
    assert expired.reference.expected_score.fit_score == 85 and expired.expected_relevant is True
    cert = next(c for c in expired.reference.criterion_expectations if c.key == "certifications")
    assert cert.score == 0 and expired.reference.structured_cv.certifications[0].expiration_date == "2024-01"
    target = partial.reference.expected_score
    assert target.fit_score is None and (target.minimum, target.maximum) == (30, 55)
    assert partial.expected_relevant is False
    assert partial.expected_criterion_states["relevant_experience"] == "unknown"
    assert all(not job.start_date and not job.end_date for job in partial.reference.structured_cv.work_experience)
    assert partial.reference.structured_cv.total_experience_years is None


def test_boundary_references_keep_overlapping_jobs_and_explicit_or(proposal: Dataset) -> None:
    """Reference facts retain both overlapping jobs; Jenkins alone fulfills one OR unit."""
    data, devops, partial = proposal.cases
    work = data.reference.structured_cv.work_experience
    assert [(item.start_date, item.end_date) for item in work] == [("01/2019", "01/2022"), ("01/2021", "01/2025")]
    assert data.reference.structured_cv.total_experience_years is None
    assert "6 năm" in next(c.reason for c in data.reference.criterion_expectations if c.key == "relevant_experience")
    jd = proposal.reference_jds["en-boundary-devops"]
    group = next(g for g in jd.skill_groups if len(g.alternatives) > 1)
    assert group.alternatives == ["GitHub Actions", "Jenkins"]
    assert devops.expected_skill_matches[group.name] is True
    assert partial.expected_skill_matches[group.name] is False
    required = [g for g in jd.skill_groups if g.required]
    assert skill_group_score(required, partial.reference.skill_expectations, 1) == 50


def test_boundary_generator_refuses_overwrite(monkeypatch: pytest.MonkeyPatch) -> None:
    """A second generation cannot erase pending or approved reference material."""
    monkeypatch.setattr(sys, "argv", ["build_smoke_boundary", "--write-new"])
    original = build_smoke_boundary.OUTPUT.read_bytes()
    with pytest.raises(SystemExit, match="already exists"):
        build_smoke_boundary.main()
    assert build_smoke_boundary.OUTPUT.read_bytes() == original


def test_boundary_builder_follows_style_without_product_service_imports() -> None:
    """Keep authoring helpers <=30 lines, <=3 typed arguments and separate from product code."""
    tree = ast.parse(build_smoke_boundary.SOURCE.read_text(encoding="utf-8"))
    imports = [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    assert not any(module.startswith("src.services") for module in imports)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
            assert node.end_lineno - node.lineno + 1 <= 30, node.name
            assert len(args) <= 3 and ast.get_docstring(node) and node.returns is not None, node.name
            assert all(arg.annotation is not None for arg in args), node.name
