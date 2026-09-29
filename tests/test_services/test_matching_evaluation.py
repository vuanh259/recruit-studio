from src.models.cv import CVSkill, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD
from src.services.matching_evaluation import (
    LabeledCandidate,
    MatchingEvaluationDataset,
    evaluate_matching,
)


def test_matching_evaluation_reports_classification_and_ranking_metrics():
    dataset = MatchingEvaluationDataset(
        name="smoke",
        jd=StructuredJD(
            required_skills=[SkillRequirement(name="Python"), SkillRequirement(name="PostgreSQL")],
        ),
        candidates=[
            LabeledCandidate(
                candidate_id="strong",
                relevant=True,
                cv=StructuredCV(skills=[CVSkill(name="Python"), CVSkill(name="Postgres")]),
            ),
            LabeledCandidate(
                candidate_id="weak",
                relevant=False,
                cv=StructuredCV(skills=[CVSkill(name="Photoshop")]),
            ),
        ],
    )

    report = evaluate_matching(dataset)

    assert report.accuracy == 1.0
    assert report.precision == 1.0
    assert report.recall == 1.0
    assert report.f1 == 1.0
    assert report.mean_reciprocal_rank == 1.0
    assert report.ndcg == 1.0
    assert report.candidates[0].candidate_id == "strong"
