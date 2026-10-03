from __future__ import annotations

import os
from pathlib import Path

import pytest

from src.services.matching_evaluation import (
    MatchingEvaluationDataset,
    evaluate_matching,
)

pytestmark = [pytest.mark.live, pytest.mark.live_evaluation]


def _metric_floor(name: str, default: float) -> float:
    raw = os.getenv(name, str(default))
    try:
        value = float(raw)
    except ValueError:
        pytest.fail(f"{name} must be a number between 0 and 1")
    if not 0 <= value <= 1:
        pytest.fail(f"{name} must be between 0 and 1")
    return value


def test_matching_quality_meets_hr_labelled_dataset_thresholds(
    live_enabled: None,
) -> None:
    dataset_path_raw = os.getenv("LIVE_EVALUATION_DATASET", "").strip()
    if not dataset_path_raw:
        pytest.skip("LIVE_EVALUATION_DATASET must point to an HR-labelled JSON file")

    dataset_path = Path(dataset_path_raw).expanduser().resolve()
    if not dataset_path.is_file():
        pytest.fail(f"Evaluation dataset does not exist: {dataset_path}")

    dataset = MatchingEvaluationDataset.model_validate_json(dataset_path.read_text(encoding="utf-8"))
    relevant = sum(candidate.relevant for candidate in dataset.candidates)
    if relevant == 0 or relevant == len(dataset.candidates):
        pytest.fail("HR-labelled dataset must contain both relevant and non-relevant candidates")

    report = evaluate_matching(dataset)
    expected = {
        "precision": _metric_floor("EVAL_MIN_PRECISION", 0.70),
        "recall": _metric_floor("EVAL_MIN_RECALL", 0.70),
        "f1": _metric_floor("EVAL_MIN_F1", 0.70),
        "mrr": _metric_floor("EVAL_MIN_MRR", 0.80),
        "ndcg": _metric_floor("EVAL_MIN_NDCG", 0.75),
    }
    actual = {
        "precision": report.precision,
        "recall": report.recall,
        "f1": report.f1,
        "mrr": report.mean_reciprocal_rank,
        "ndcg": report.ndcg,
    }

    failures = [f"{name}={actual[name]:.3f} < {floor:.3f}" for name, floor in expected.items() if actual[name] < floor]
    assert not failures, f"Dataset {dataset.name!r} failed quality gates: " + ", ".join(failures)
