import pytest

from src.models.common import SourceEvidence
from src.models.cv import CVSkill, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD
from src.models.matching import MatchAnalysisRequest, MatchMethod
from src.services.cv_skill_recovery import recover_explicit_cv_skills
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.matching_service import analyze_match
from src.services.semantic_matching import EmbeddingSkillMatcher
from src.services.skill_matching_policy import canonical_term

MLOPS_LINE = "Full MLOps Stack: Kubeflow, MLflow, Wandb, DVC, Terraform, K8s"


def mlops_jd(*extra):
    return StructuredJD(required_skills=[SkillRequirement(name=name) for name in ("MLOps", *extra)])


def test_stored_source_recovers_heading_tools_and_verbatim_evidence():
    original = StructuredCV(skills=[CVSkill(name="Terraform")])
    recovered = recover_explicit_cv_skills(original, MLOPS_LINE)
    assert {canonical_term(skill.name) for skill in recovered.skills} == {
        "mlops", "kubeflow", "mlflow", "wandb", "dvc", "terraform", "kubernetes",
    }
    assert [skill.name for skill in original.skills] == ["Terraform"]
    assert original.skills[0].evidence == []
    result = analyze_match(recovered, mlops_jd("MLflow", "Terraform", "Kubernetes"))
    assert result.required_skills_coverage == 100
    assert all(skill.matched for skill in result.skill_assessments)
    assert all(skill.evidence[0].text == MLOPS_LINE for skill in result.skill_assessments)
    assert recover_explicit_cv_skills(recovered, MLOPS_LINE) is recovered


@pytest.mark.parametrize("line", [MLOPS_LINE, f"**{MLOPS_LINE}**", f"- {MLOPS_LINE}"])
def test_grouped_structured_skill_matches_mlops_without_a_model(line):
    quote = SourceEvidence(text=line)
    cv = StructuredCV(skills=[CVSkill(name=line, evidence=[quote])])
    skill = analyze_match(cv, mlops_jd()).skill_assessments[0]
    assert skill.matched and skill.method == MatchMethod.EXACT
    assert skill.candidate_skill == "mlops"
    assert skill.evidence == [quote]
    assert len(cv.skills) == 1  # Scoring does not rewrite the caller's snapshot.


def test_expansion_of_structured_label_does_not_fabricate_quotes():
    skill = analyze_match(StructuredCV(skills=[CVSkill(name=MLOPS_LINE)]), mlops_jd()).skill_assessments[0]
    assert skill.matched
    assert skill.evidence == []


@pytest.mark.parametrize("alias", [
    "Machine Learning Operations", "ML Ops", "ML-Ops", "Full MLOps Stack", "MLOps Stack",
])
def test_explicit_mlops_aliases_match(alias):
    skill = analyze_match(StructuredCV(skills=[CVSkill(name=alias)]), mlops_jd()).skill_assessments[0]
    assert skill.matched
    assert skill.method == MatchMethod.ALIAS


@pytest.mark.parametrize("line", [
    "Full MLOps Stack: no experience with Kubeflow, MLflow",
    "MLOps: chưa có kinh nghiệm",
    "Không có kỹ năng MLOps: Kubeflow, MLflow",
    "Required skills: MLOps, Kubeflow",
    "Desired role: MLOps",
    "Skills: not MLOps, Terraform",
    "I want to learn MLOps and MLflow in the future.",
])
def test_negative_or_non_skill_declarations_cannot_create_mlops(line):
    cv = recover_explicit_cv_skills(StructuredCV(), line)
    assert not cv.skills
    assert not analyze_match(cv, mlops_jd()).skill_assessments[0].matched


def test_skill_recovery_uses_only_cv_source_not_jd_evidence():
    cv = recover_explicit_cv_skills(StructuredCV(), "Skills: Terraform, K8s")
    jd = mlops_jd()
    jd.required_skills[0].evidence = [SourceEvidence(text=MLOPS_LINE)]
    assert not analyze_match(cv, jd).skill_assessments[0].matched


@pytest.mark.asyncio
async def test_mlops_is_not_inferred_from_related_tools_even_with_identical_vectors():
    class OverconfidentEmbeddings:
        async def aembed_documents(self, values):
            return [[1.0, 0.0] for _ in values]

    result = await run_match_analysis(MatchAnalysisRequest(
        cv=StructuredCV(skills=[CVSkill(name=name) for name in ("MLflow", "Kubeflow", "Terraform", "K8s")]),
        jd=mlops_jd(),
        use_embeddings=True,
    ), embedding_matcher=EmbeddingSkillMatcher(OverconfidentEmbeddings()))
    assert not result.skill_assessments[0].matched
    assert result.fit_score == 0


@pytest.mark.asyncio
async def test_enabled_embedding_pipeline_sees_the_same_recovered_skills():
    class InspectMatcher:
        async def best_matches(self, requirements, candidates, threshold):
            assert requirements == ["Unreviewed skill"]
            assert "mlops" not in candidates  # It is already reserved by an exact match.
            assert {"kubeflow", "mlflow", "wandb", "dvc", "terraform", "kubernetes"} <= set(candidates)
            return {}

    result = await run_match_analysis(MatchAnalysisRequest(
        cv=StructuredCV(skills=[CVSkill(name=MLOPS_LINE, evidence=[SourceEvidence(text=MLOPS_LINE)])]),
        jd=mlops_jd("Unreviewed skill"),
        use_embeddings=True,
    ), embedding_matcher=InspectMatcher())
    assert result.skill_assessments[0].matched
    assert result.skill_assessments[0].evidence[0].text == MLOPS_LINE
    assert not result.skill_assessments[1].matched
