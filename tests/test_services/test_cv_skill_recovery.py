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


@pytest.mark.parametrize("body", ["CI/CD (Gitlab, Jenkins), Docker", "CI/CD [Gitlab; Jenkins]; Docker",
                                  "Tools (CI/CD (Jenkins), Docker)", "CI/CD {Jenkins}|Docker"])
def test_parenthetical_tools_are_recovered_as_clean_literal_names(body: str) -> None:
    """List delimiters inside brackets must not leave a closing bracket on a skill name."""
    line = "Skills: " + body
    recovered = recover_explicit_cv_skills(StructuredCV(), line)
    names = {canonical_term(item.name) for item in recovered.skills}
    assert canonical_term("CI/CD") in names
    assert {"jenkins", "docker"} <= names
    assert all(not any(char in item.name for char in "()[]{}") for item in recovered.skills)
    assert all(item.evidence[0].text == line for item in recovered.skills)
    jd = StructuredJD(required_skills=[SkillRequirement(name=name) for name in ("CI/CD", "Jenkins", "Docker")])
    assert analyze_match(recovered, jd).required_skills_coverage == 100
    assert recover_explicit_cv_skills(recovered, line) is recovered


def test_source_repairs_legacy_jenkins_fragment_without_losing_qualifiers() -> None:
    """A previously persisted malformed identity is repaired only from a real CV declaration."""
    line = "Kỹ năng: CI/CD (Gitlab, Jenkins), Docker"
    original = StructuredCV(skills=[CVSkill(name="jenkins)", normalized_name="jenkins)",
                                           years_experience=2, proficiency="advanced")])
    recovered = recover_explicit_cv_skills(original, line)
    jenkins = next(item for item in recovered.skills if canonical_term(item.name) == "jenkins")
    assert jenkins.name == jenkins.normalized_name == "jenkins"
    assert jenkins.years_experience == 2 and jenkins.proficiency == "advanced"
    assert jenkins.evidence[0].text == line and jenkins.evidence_status == "supported"
    assert original.skills[0].name == "jenkins)" and original.skills[0].evidence == []
    assert analyze_match(recovered, StructuredJD(required_skills=[SkillRequirement(name="Jenkins")])).fit_score == 100


def test_structured_group_expands_without_inventing_tool_tenure_or_quotes() -> None:
    """A group's declared proficiency and duration do not automatically apply to its tools."""
    original = StructuredCV(skills=[CVSkill(name="CI/CD (Jenkins)", years_experience=7, proficiency="expert")])
    recovered = recover_explicit_cv_skills(original)
    jenkins = next(item for item in recovered.skills if item.name == "jenkins")
    assert jenkins.years_experience is None and jenkins.proficiency is None and jenkins.evidence == []
    assert original.skills[0].name == "CI/CD (Jenkins)" and len(original.skills) == 1


@pytest.mark.parametrize("line", ["Skills: CI/CD (Jenkins, Docker", "Skills: Jenkins), Docker",
                                  "Skills: CI/CD [Jenkins)", "Skills: not CI/CD (Jenkins)",
                                  "Skills: Interested in (Jenkins)", "Skills: Want to learn (Jenkins)",
                                  "Skills: " + "(" * 9 + "Jenkins" + ")" * 9])
def test_unsafe_or_ambiguous_groups_do_not_create_candidate_skills(line: str) -> None:
    """Malformed/negative/aspirational groups must not manufacture supported skills."""
    assert recover_explicit_cv_skills(StructuredCV(), line).skills == []


def test_related_tools_do_not_infer_a_capability_from_parentheses() -> None:
    """Listing Kubeflow or MLflow does not itself prove the broader MLOps competence."""
    recovered = recover_explicit_cv_skills(StructuredCV(), "Skills: Tools (Kubeflow, MLflow)")
    assert {item.name for item in recovered.skills} == {"kubeflow", "mlflow"}
    assert not analyze_match(recovered, mlops_jd()).skill_assessments[0].matched


def test_quarantined_cv_cannot_gain_recovered_skills() -> None:
    """Recovery does not alter a local injection verdict or attach new skill claims."""
    cv = StructuredCV(security={"status": "INJECTION"})
    assert recover_explicit_cv_skills(cv, "Skills: CI/CD (Jenkins)") is cv


def test_recovered_names_preserve_programming_punctuation_and_alias_identity() -> None:
    """C++, C# and .NET remain whole names; aliases do not create duplicate technologies."""
    recovered = recover_explicit_cv_skills(StructuredCV(), "Skills: C++, C#, .NET, Tools (Postgres, PostgreSQL)")
    assert {item.name for item in recovered.skills} == {"c++", "c#", ".net", "postgresql"}


@pytest.mark.asyncio
async def test_embedding_enabled_pipeline_matches_explicit_tools_before_semantic_fallback() -> None:
    """Clean literal tools must match exactly even when semantic matching is enabled."""
    class NoSemanticCalls:
        async def best_matches(self, *args, **kwargs):
            pytest.fail("All three explicitly named skills should already be reserved by exact matches")

    line = "CI/CD (Jenkins), Docker"
    cv = StructuredCV(skills=[CVSkill(name=line, evidence=[SourceEvidence(text=line)])])
    jd = StructuredJD(required_skills=[SkillRequirement(name=name) for name in ("CI/CD", "Jenkins", "Docker")])
    result = await run_match_analysis(MatchAnalysisRequest(cv=cv, jd=jd, use_embeddings=True),
                                      embedding_matcher=NoSemanticCalls())
    assert result.required_skills_coverage == result.fit_score == 100
    assert all(item.matched and item.method == MatchMethod.EXACT for item in result.skill_assessments)


def test_valid_literal_name_can_repair_only_a_stale_normalized_fragment() -> None:
    """Do not let an old normalized_name override the clean name already supported by the CV."""
    cv = StructuredCV(skills=[CVSkill(name="Jenkins", normalized_name="jenkins)")])
    recovered = recover_explicit_cv_skills(cv, "Skills: CI/CD (Jenkins)")
    jenkins = next(item for item in recovered.skills if canonical_term(item.name) == "jenkins")
    assert jenkins.normalized_name == "jenkins"
    assert cv.skills[0].normalized_name == "jenkins)"


@pytest.mark.parametrize("names", [("CI/CD (Gitlab, Jenkins)", "jenkins)"),
                                  ("jenkins)", "CI/CD (Gitlab, Jenkins)")])
def test_compound_label_cannot_hide_a_recovered_atomic_skill(names: tuple[str, str]) -> None:
    """Candidate deduplication must not prefer a compound label over the explicitly named tool."""
    line = "Skills: CI/CD (Gitlab, Jenkins), Docker"
    original = StructuredCV(skills=[CVSkill(name=name, evidence=[SourceEvidence(text=line)]) for name in names])
    recovered = recover_explicit_cv_skills(original, line)
    jd = StructuredJD(required_skills=[SkillRequirement(name=name) for name in ("CI/CD", "Jenkins", "Docker")])
    result = analyze_match(recovered, jd)
    assert result.fit_score == result.required_skills_coverage == 100
    assert all(item.matched and item.method == MatchMethod.EXACT for item in result.skill_assessments)
    assert len(original.skills) == 2 and original.skills[0].name == names[0]


def test_compound_qualifiers_do_not_leak_through_candidate_identity_deduplication() -> None:
    """A group's seven years/expert level cannot prove five years of its named tool."""
    cv = StructuredCV(skills=[CVSkill(name="CI/CD (Jenkins)", years_experience=7, proficiency="expert")])
    jd = StructuredJD(required_skills=[SkillRequirement(name="Jenkins", minimum_years=5, proficiency="advanced")])
    result = analyze_match(cv, jd)
    assert result.fit_score == 0
    assert result.skill_assessments[0].qualification_status == "unknown"
