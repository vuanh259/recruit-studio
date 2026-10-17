import math

import pytest

from src.models.common import SourceEvidence
from src.models.cv import CVSkill, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD
from src.models.matching import MatchAnalysisRequest, MatchMethod
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.matching_service import SemanticOverride, analyze_match, lexical_similarity
from src.services.semantic_matching import EmbeddingConfigurationError, EmbeddingSkillMatcher
from src.services.skill_matching_policy import compatible_skills, select_skill_pairs, skill_profile


class FixedEmbeddings:
    """Deliberately overconfident vectors exercise guards independently of a model."""

    def __init__(self, vectors=None):
        self.vectors = vectors
        self.calls = []

    async def aembed_documents(self, values):
        self.calls.append(values)
        return self.vectors if self.vectors is not None else [[1.0, 0.0] for _ in values]


@pytest.mark.parametrize("requirement,candidate", [
    ("Python", "Java"), ("FastAPI", "Spring Boot"), ("PostgreSQL", "MySQL"),
    ("Redis", "SQLite"), ("Java", "JavaScript"), ("R", "RAG"), ("C", "C++"),
    ("Python", "PostgreSQL"), ("React", "Vue"), ("Docker", "Kubernetes"),
    ("FastAPI", "Flask"), ("AWS", "GCP"), ("Python programming", "Java programming"),
    ("Airflow", "data orchestration"), ("Data orchestration", "Kafka"),
    ("CSS3", "CSS"), ("SCSS", "CSS"), ("HTML5", "HTML"),
    ("Probability", "Statistics"), ("xác suất", "thống kê"),
])
@pytest.mark.asyncio
async def test_incompatible_skills_fail_even_with_identical_embeddings(requirement, candidate):
    provider = FixedEmbeddings()
    matches = await EmbeddingSkillMatcher(provider).best_matches([requirement], [candidate], 0.5)
    assert matches == {}
    assert provider.calls  # Embeddings stay enabled; the policy rejects their interpretation.
    assert lexical_similarity(requirement, candidate) == 0


@pytest.mark.parametrize("label,group", [
    ("Python programming", "language"), ("Spring Boot", "framework"),
    ("Postgres", "database"), ("GCP", "cloud"), ("Docker", "devops"),
    ("Apache Airflow workflow orchestration", "data_engineering"),
    ("REST API development", "api"), ("Unreviewed skill", "unknown"),
])
def test_skill_types_use_aliases_and_token_boundaries(label, group):
    assert skill_profile(label).group == group


def test_directional_capability_support_is_reviewed():
    assert compatible_skills("Data orchestration", "Apache Airflow")
    assert not compatible_skills("Airflow", "Data orchestration")
    assert not compatible_skills("Data orchestration", "Kafka")


@pytest.mark.parametrize("candidate,expected", [("CSS", False), ("CSS3", True), ("SCSS", True)])
def test_web_standard_or_respects_versions_with_overconfident_scores(candidate: str, expected: bool) -> None:
    """Near-identical embeddings cannot turn unversioned CSS into CSS3/SCSS proof."""
    result = analyze_match(StructuredCV(skills=[CVSkill(name=candidate)]),
                           StructuredJD(required_skills=[SkillRequirement(name="CSS3 / SCSS")]),
                           semantic_overrides={"css3": SemanticOverride(candidate, .999),
                                               "scss": SemanticOverride(candidate, .999)})
    assert result.skill_assessments[0].matched is expected
    assert result.fit_score == (100 if expected else 0)


def test_forward_runner_up_margin_rejects_ambiguous_match():
    assert select_skill_pairs(["unreviewed alpha"], ["unreviewed beta", "unreviewed gamma"], [[0.99, 0.97]], 0.76) == {}


def test_reverse_runner_up_margin_rejects_shared_ambiguous_candidate():
    assert select_skill_pairs(
        ["unreviewed alpha", "unreviewed beta"], ["unreviewed gamma"], [[0.99], [0.97]], 0.76,
    ) == {}


def test_mutual_best_pair_is_required():
    matches = select_skill_pairs(
        ["unreviewed alpha", "unreviewed beta"], ["unreviewed gamma", "unreviewed delta"],
        [[0.90, 0.80], [0.99, 0.70]], 0.76,
    )
    assert 0 not in matches
    assert matches[1].candidate_index == 0


def test_unique_best_candidate_is_used_only_once():
    matches = select_skill_pairs(
        ["Data orchestration", "Workflow orchestration"], ["Airflow"], [[0.97], [0.80]], 0.76,
    )
    assert list(matches) == [0]


def test_threshold_floor_differs_by_group_and_cannot_be_lowered_by_request():
    assert select_skill_pairs(["Data orchestration"], ["Airflow"], [[0.88]], 0.5)
    assert not select_skill_pairs(["Python programming"], ["Python development"], [[0.88]], 0.5)
    assert not select_skill_pairs(["Data orchestration"], ["Airflow"], [[0.88]], 0.90)


def test_ties_are_rejected_independently_of_input_order():
    for candidates in (["unreviewed beta", "unreviewed gamma"], ["unreviewed gamma", "unreviewed beta"]):
        assert not select_skill_pairs(["unreviewed alpha"], candidates, [[0.99, 0.99]], 0.76)


@pytest.mark.asyncio
async def test_valid_semantic_match_retains_candidate_evidence_and_reason():
    evidence = SourceEvidence(text="Built Airflow workflows")
    request = MatchAnalysisRequest(
        cv=StructuredCV(skills=[CVSkill(name="Apache Airflow", evidence=[evidence])]),
        jd=StructuredJD(required_skills=[SkillRequirement(name="Data orchestration")]),
        use_embeddings=True,
    )
    result = await run_match_analysis(request, embedding_matcher=EmbeddingSkillMatcher(FixedEmbeddings()))
    assessment = result.skill_assessments[0]
    assert assessment.matched
    assert assessment.method == MatchMethod.SEMANTIC
    assert assessment.evidence == [evidence]
    assert "quan hệ đã khai báo" in assessment.match_reason


@pytest.mark.asyncio
async def test_pipeline_reserves_exact_matches_before_embedding_assignment():
    class Matcher:
        async def best_matches(self, requirements, candidates, threshold):
            assert requirements == ["Data orchestration"]
            assert candidates == ["Airflow", "Prefect"]
            # Approved tool/capability support can retain the exact tool's evidence.
            return {"data orchestration": SemanticOverride("Airflow", 0.99)}

    result = await run_match_analysis(MatchAnalysisRequest(
        cv=StructuredCV(skills=[CVSkill(name="Airflow"), CVSkill(name="Prefect")]),
        jd=StructuredJD(required_skills=[SkillRequirement(name="Airflow"), SkillRequirement(name="Data orchestration")]),
        use_embeddings=True,
    ), embedding_matcher=Matcher())
    assert result.skill_assessments[0].matched
    assert result.skill_assessments[1].matched


def test_duplicate_aliases_do_not_inflate_coverage_or_allow_skill_reuse():
    result = analyze_match(
        StructuredCV(skills=[CVSkill(name="Postgres"), CVSkill(name="PostgreSQL")]),
        StructuredJD(required_skills=[SkillRequirement(name="PostgreSQL"), SkillRequirement(name="Postgres")],
                     preferred_skills=[SkillRequirement(name="PostgreSQL")]),
    )
    assert len(result.skill_assessments) == 1


def test_unknown_override_candidate_cannot_create_a_skill():
    result = analyze_match(
        StructuredCV(skills=[CVSkill(name="Java")]),
        StructuredJD(required_skills=[SkillRequirement(name="Python")]),
        semantic_overrides={"python": SemanticOverride("Python", 1.0)},
    )
    assert result.required_skills_coverage == 0


@pytest.mark.asyncio
async def test_wrong_stack_stays_unmatched_through_enabled_embedding_pipeline():
    result = await run_match_analysis(MatchAnalysisRequest(
        cv=StructuredCV(skills=[CVSkill(name=name) for name in ("Java", "Spring Boot", "MySQL", "SQLite")]),
        jd=StructuredJD(required_skills=[SkillRequirement(name=name) for name in ("Python", "FastAPI", "PostgreSQL")],
                        preferred_skills=[SkillRequirement(name="Redis")]),
        use_embeddings=True,
    ), embedding_matcher=EmbeddingSkillMatcher(FixedEmbeddings()))
    assert result.required_skills_coverage == 0
    assert result.fit_score == 0
    assert not any(item.matched for item in result.skill_assessments)


def test_keyword_scoring_cannot_bypass_skill_policy():
    result = analyze_match(
        StructuredCV(skills=[CVSkill(name="JavaScript")]),
        StructuredJD(required_skills=[SkillRequirement(name="Docker")], keywords=["Java"]),
    )
    assert result.fit_score == 0


def test_semantic_override_cannot_reuse_a_skill_for_preferred_requirement():
    result = analyze_match(
        StructuredCV(skills=[CVSkill(name="Airflow")]),
        StructuredJD(required_skills=[SkillRequirement(name="Data orchestration")],
                     preferred_skills=[SkillRequirement(name="Workflow orchestration")]),
        semantic_overrides={"data orchestration": SemanticOverride("Airflow", 0.98),
                            "workflow orchestration": SemanticOverride("Airflow", 0.90)},
    )
    assert result.skill_assessments[0].matched
    assert not result.skill_assessments[1].matched


@pytest.mark.parametrize("vectors", [
    [[float("nan"), 0], [1, 0]], [[float("inf"), 0], [1, 0]],
    [[0, 0], [1, 0]], [[1, 0], [1]], [[1, 0]],
])
@pytest.mark.asyncio
async def test_invalid_embedding_output_fails_without_scoring(vectors):
    with pytest.raises(EmbeddingConfigurationError):
        await EmbeddingSkillMatcher(FixedEmbeddings(vectors)).best_matches(["Data orchestration"], ["Airflow"], 0.76)


def test_policy_rejects_non_finite_similarities():
    with pytest.raises(ValueError):
        select_skill_pairs(["Data orchestration"], ["Airflow"], [[math.nan]], 0.76)


@pytest.mark.asyncio
async def test_descriptions_of_same_technology_do_not_create_artificial_ambiguity():
    provider = FixedEmbeddings()
    matches = await EmbeddingSkillMatcher(provider).best_matches(
        ["Data orchestration"], ["Airflow", "Apache Airflow workflow orchestration"], 0.76,
    )
    assert matches["data orchestration"].candidate_skill == "Airflow"
    assert provider.calls == [["Data orchestration", "Airflow"]]
