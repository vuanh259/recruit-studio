from __future__ import annotations

import math

from pydantic import BaseModel, Field

from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import MatchWeights, RankingCandidate
from src.services.matching_service import rank_candidates


class LabeledCandidate(BaseModel):
    candidate_id: str
    display_name: str | None = None
    cv: StructuredCV
    relevant: bool


class MatchingEvaluationDataset(BaseModel):
    name: str
    jd: StructuredJD
    candidates: list[LabeledCandidate] = Field(min_length=1)
    relevance_threshold: float = Field(default=70.0, ge=0.0, le=100.0)
    weights: MatchWeights = Field(default_factory=MatchWeights)


class CandidateEvaluation(BaseModel):
    candidate_id: str
    rank: int
    fit_score: float
    expected_relevant: bool
    predicted_relevant: bool


class MatchingEvaluationReport(BaseModel):
    dataset: str
    total_candidates: int
    relevant_candidates: int
    threshold: float
    accuracy: float
    precision: float
    recall: float
    f1: float
    mean_reciprocal_rank: float
    ndcg: float
    candidates: list[CandidateEvaluation]


def evaluate_matching(dataset: MatchingEvaluationDataset) -> MatchingEvaluationReport:
    ranked = rank_candidates(
        [
            RankingCandidate(
                candidate_id=item.candidate_id,
                display_name=item.display_name,
                cv=item.cv,
            )
            for item in dataset.candidates
        ],
        dataset.jd,
        weights=dataset.weights,
    )
    labels = {item.candidate_id: item.relevant for item in dataset.candidates}
    rows = [
        CandidateEvaluation(
            candidate_id=item.candidate_id,
            rank=item.rank,
            fit_score=item.result.fit_score,
            expected_relevant=labels[item.candidate_id],
            predicted_relevant=item.result.fit_score >= dataset.relevance_threshold,
        )
        for item in ranked
    ]
    true_positive = sum(row.expected_relevant and row.predicted_relevant for row in rows)
    false_positive = sum(not row.expected_relevant and row.predicted_relevant for row in rows)
    false_negative = sum(row.expected_relevant and not row.predicted_relevant for row in rows)
    true_negative = len(rows) - true_positive - false_positive - false_negative
    precision = _safe_ratio(true_positive, true_positive + false_positive)
    recall = _safe_ratio(true_positive, true_positive + false_negative)
    f1 = _safe_ratio(2 * precision * recall, precision + recall)
    first_relevant_rank = next((row.rank for row in rows if row.expected_relevant), None)
    reciprocal_rank = 1 / first_relevant_rank if first_relevant_rank else 0.0
    dcg = sum(
        (1.0 if row.expected_relevant else 0.0) / math.log2(row.rank + 1)
        for row in rows
    )
    relevant_count = sum(labels.values())
    ideal_dcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, relevant_count + 1))
    return MatchingEvaluationReport(
        dataset=dataset.name,
        total_candidates=len(rows),
        relevant_candidates=relevant_count,
        threshold=dataset.relevance_threshold,
        accuracy=round(_safe_ratio(true_positive + true_negative, len(rows)), 4),
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        mean_reciprocal_rank=round(reciprocal_rank, 4),
        ndcg=round(_safe_ratio(dcg, ideal_dcg), 4),
        candidates=rows,
    )


def _safe_ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0
