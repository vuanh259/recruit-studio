"""Offline contracts for JD-group selection, per-group approval and strict resumable identities."""
from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from argparse import Namespace
from pathlib import Path

import pytest

from benchmark import run_session
from benchmark.reference import Review
from benchmark.run_benchmark import Dataset
from benchmark.session import SessionSpec, jd_batch_dataset, jobs, load_manifest
from benchmark.tests.test_single_session import FakeMethods


@pytest.fixture(scope="module")
def corpus() -> Dataset:
    """Reset approval in memory only so contracts do not depend on real human review progress."""
    dataset = Dataset.model_validate_json(run_session.DATASET.read_bytes())
    dataset.label_status, dataset.label_reviewers, dataset.label_review_notes = "provisional", [], None
    for jd in dataset.reference_jds.values():
        jd.review = Review()
    for case in dataset.cases:
        case.reference.review = Review()
    return dataset


def approved_group(corpus: Dataset, batch: int) -> Dataset:
    """Attach explicitly fictional approvals to a copy for isolated contract tests only."""
    copied = corpus.model_copy(deep=True)
    jd_id = list(copied.reference_jds)[batch - 1]
    copied.reference_jds[jd_id].review = Review(status="approved", reviewer="Fixture reviewer", notes="Offline test only")
    for case in copied.cases:
        if case.reference.jd_id == jd_id:
            case.reference.review = Review(status="approved", reviewer="Fixture reviewer", notes="Offline test only")
    return copied


def test_eight_batches_partition_all_forty_cases_without_changing_answers(corpus: Dataset) -> None:
    """Each group keeps five exact source cases and one JD; no duplicate or omitted case."""
    before = corpus.model_dump()
    selected_ids = []
    for index, jd_id in enumerate(corpus.reference_jds, 1):
        selected = jd_batch_dataset(corpus, index)
        assert list(selected.reference_jds) == [jd_id]
        expected = [case for case in corpus.cases if case.reference.jd_id == jd_id]
        assert len(selected.cases) == 5 and selected.cases == expected
        assert selected.weights == corpus.weights and selected.threshold == corpus.threshold
        spec = SessionSpec(dataset_sha256="fixture", case_ids=[case.id for case in selected.cases], repetitions=1)
        assert len(jobs(spec)) == 15
        selected_ids.extend(spec.case_ids)
    assert len(selected_ids) == len(set(selected_ids)) == 40
    assert set(selected_ids) == {case.id for case in corpus.cases}
    assert corpus.model_dump() == before


@pytest.mark.parametrize("index", [0, -1, 9])
def test_invalid_batch_is_rejected_before_runtime(corpus: Dataset, index: int) -> None:
    """Out-of-range IDs cannot select an empty batch or start providers."""
    with pytest.raises(ValueError, match="between 1 and 8"):
        jd_batch_dataset(corpus, index)


def test_approval_requires_selected_jd_and_every_selected_case(corpus: Dataset) -> None:
    """A partial approval cannot mark a batch reviewed; unrelated approvals do not count."""
    assert jd_batch_dataset(corpus, 1).label_status == "provisional"
    copied = approved_group(corpus, 1)
    ready = jd_batch_dataset(copied, 1)
    assert ready.label_status == "reviewed" and ready.label_reviewers == ["Fixture reviewer"]
    assert copied.label_status == "provisional"  # Never mark the entire source corpus approved.
    assert jd_batch_dataset(copied, 2).label_status == "provisional"
    selected_id = ready.cases[0].id
    next(c for c in copied.cases if c.id == selected_id).reference.review = Review()
    assert jd_batch_dataset(copied, 1).label_status == "provisional"
    copied = approved_group(corpus, 1)
    copied.reference_jds["vi-java"].review = Review()
    assert jd_batch_dataset(copied, 1).label_status == "provisional"


def test_batch_fingerprint_ignores_other_groups_but_detects_own_changes(corpus: Dataset) -> None:
    """Editing another group's review cannot break resume of the unchanged selected batch."""
    args = Namespace(jd_batch=1)
    first = jd_batch_dataset(corpus, 1)
    digest = run_session.dataset_fingerprint(first, args)
    changed = approved_group(corpus, 2)
    assert run_session.dataset_fingerprint(jd_batch_dataset(changed, 1), args) == digest
    assert run_session.dataset_fingerprint(jd_batch_dataset(corpus, 2), args) != digest
    own_approval = jd_batch_dataset(approved_group(corpus, 1), 1)
    assert run_session.dataset_fingerprint(own_approval, args) != digest
    own_change = first.model_copy(deep=True)
    own_change.cases[0].reference.notes.append("Fixture annotation change")
    assert run_session.dataset_fingerprint(own_change, args) != digest


def test_batch_resume_refuses_changed_selection(corpus: Dataset, tmp_path: Path) -> None:
    """Same folder cannot mix two batches or a changed reference approval."""
    selected = jd_batch_dataset(corpus, 1)
    spec = SessionSpec(dataset_sha256=run_session.dataset_fingerprint(selected, Namespace(jd_batch=1)),
                       case_ids=[case.id for case in selected.cases], repetitions=1)
    load_manifest(tmp_path, spec)
    assert load_manifest(tmp_path, spec)["spec"] == spec.model_dump(mode="json")
    with pytest.raises(ValueError, match="changed"):
        load_manifest(tmp_path, spec.model_copy(update={"case_ids": ["other-case"]}))


@pytest.mark.parametrize("index", range(1, 9))
def test_cli_batch_preflight_is_fifteen_evaluations_and_no_writes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture, index: int,
) -> None:
    """The real CLI defaults to one repetition per JD and never initializes an AI provider."""
    source = run_session.DATASET.read_bytes()
    monkeypatch.setattr(sys, "argv", ["benchmark.run_session", "--jd-batch", str(index)])
    monkeypatch.setattr(run_session, "LiveMethods", lambda *a, **kw: pytest.fail("No AI in preflight"))
    run_session.main()
    captured = capsys.readouterr().out
    assert "5 pairs x 3 methods x 1 = 15 evaluations" in captured
    assert f"jd_batch_{index:02d}" in captured and "NO API calls or output writes" in captured
    assert run_session.DATASET.read_bytes() == source


def test_cli_batch_blocks_live_until_approval(
    monkeypatch: pytest.MonkeyPatch, corpus: Dataset, tmp_path: Path,
) -> None:
    """Without explicit exploration opt-in, pending selected references cannot invoke AI."""
    source = tmp_path / "pending.json"
    source.write_text(corpus.model_dump_json(), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["benchmark.run_session", str(source), "--jd-batch", "1", "--live"])
    monkeypatch.setattr(run_session, "validate_setup", lambda *a: None)
    monkeypatch.setattr(run_session, "execute", lambda *a: pytest.fail("Must not execute pending batch"))
    with pytest.raises(SystemExit, match="pending review"):
        run_session.main()


def test_smoke_and_jd_batch_are_mutually_exclusive(monkeypatch: pytest.MonkeyPatch) -> None:
    """Never silently shrink a requested five-case group to the three-case smoke selector."""
    monkeypatch.setattr(sys, "argv", ["benchmark.run_session", "--smoke", "--jd-batch", "1"])
    with pytest.raises(SystemExit):
        run_session.arguments()


def test_old_full_and_smoke_fingerprints_stay_byte_based(corpus: Dataset) -> None:
    """Existing non-batch command identities stay compatible with their file-based protocol."""
    args = Namespace(jd_batch=None, dataset=run_session.DATASET)
    assert run_session.dataset_fingerprint(corpus, args) == hashlib.sha256(args.dataset.read_bytes()).hexdigest()
    spec = SessionSpec(dataset_sha256="fixture", case_ids=["a"], model="fixture")
    assert "_smoke_" in run_session.default_directory(spec, True).name
    assert "_full_" in run_session.default_directory(spec, False).name
    assert "_jd_batch_01_" in run_session.default_directory(spec, False, 1).name


def test_batch_execution_writes_only_its_five_cases_with_fake_provider(
    corpus: Dataset, monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """Exercise journal/snapshot/report integration for 15 jobs without any real AI call."""
    selected = jd_batch_dataset(approved_group(corpus, 1), 1)
    spec = SessionSpec(dataset_sha256="fixture", case_ids=[case.id for case in selected.cases], repetitions=1)
    monkeypatch.setattr(run_session, "make_spec", lambda *a: spec)
    monkeypatch.setattr(run_session, "LiveMethods", FakeMethods)
    asyncio.run(run_session.execute(tmp_path, selected, Namespace(retry_failed=False)))
    metadata = json.loads((tmp_path / "metadata.json").read_text(encoding="utf-8"))
    snapshot = Dataset.model_validate_json((tmp_path / "dataset_snapshot.json").read_bytes())
    assert snapshot == selected
    assert metadata["expected_evaluations"] == metadata["recorded_evaluations"] == 15
    assert metadata["complete"] is True
    rows = [json.loads(line) for line in (tmp_path / "raw_outputs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 15 and {row["case_id"] for row in rows} == set(spec.case_ids)
