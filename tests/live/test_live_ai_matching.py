from __future__ import annotations

import pytest

from src.config import Settings
from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import MatchAnalysisRequest
from src.services.cv_parser import CVParser
from src.services.jd_parser import JDParser
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.semantic_matching import EmbeddingSkillMatcher

pytestmark = [pytest.mark.live, pytest.mark.live_ai]


@pytest.mark.asyncio
async def test_real_llm_parses_cv_and_jd_into_matching_contracts(
    live_ai_settings: Settings,
) -> None:
    assert live_ai_settings.google_api_key
    cv_text = """
    NGUYEN VAN A
    TECHNICAL SKILLS
    Python, FastAPI, PostgreSQL and Docker.
    WORK EXPERIENCE
    Backend Engineer at Example Company from January 2021 to present.
    Built and operated production APIs serving internal recruiting workflows.
    EDUCATION
    Bachelor of Computer Science from Example University.
    """
    jd_text = """
    JOB DESCRIPTION
    We are hiring a Backend Python Engineer to develop recruiting services.
    RESPONSIBILITIES
    Design reliable APIs, maintain PostgreSQL data models and review code.
    JOB REQUIREMENTS
    Python and FastAPI are required. PostgreSQL experience is required.
    Candidates need at least three years of backend engineering experience.
    Docker experience is preferred.
    """

    cv = await CVParser().parse(cv_text)
    jd = await JDParser().parse(jd_text)

    assert cv.skills
    assert jd.required_skills
    assert any(skill.name.lower() == "python" for skill in cv.skills)
    assert any(skill.name.lower() == "python" for skill in jd.required_skills)


@pytest.mark.asyncio
async def test_real_embedding_provider_returns_semantic_match(
    live_ai_settings: Settings,
) -> None:
    assert live_ai_settings.google_api_key
    matcher = EmbeddingSkillMatcher()
    matches = await matcher.best_matches(
        ["data orchestration platform"],
        ["Apache Airflow workflow orchestration"],
        threshold=0.76,
    )

    match = matches["data orchestration platform"]
    assert match.candidate_skill == "Apache Airflow workflow orchestration"
    assert 0 < match.similarity <= 1


@pytest.mark.asyncio
async def test_real_embedding_provider_rejects_related_but_wrong_technologies(live_ai_settings: Settings) -> None:
    matcher = EmbeddingSkillMatcher()
    matches = await matcher.best_matches(
        ["Python", "FastAPI", "PostgreSQL", "Redis", "MLOps"],
        ["Java", "Spring Boot", "MySQL", "SQLite", "MLflow", "Kubeflow", "Terraform"],
        threshold=0.76,
    )
    assert matches == {}
    result = await run_match_analysis(
        MatchAnalysisRequest(
            cv=StructuredCV.model_validate({"skills": [{"name": name} for name in ("Java", "Spring Boot", "MySQL", "SQLite")]}),
            jd=StructuredJD.model_validate({
                "required_skills": [{"name": name} for name in ("Python", "FastAPI", "PostgreSQL")],
                "preferred_skills": [{"name": "Redis"}],
            }),
            use_embeddings=True,
        ),
        embedding_matcher=matcher,
    )
    assert result.required_skills_coverage == 0
    assert result.fit_score == 0


@pytest.mark.asyncio
async def test_real_llm_preserves_explicit_mlops_stack_for_scoring(live_ai_settings: Settings) -> None:
    line = "Full MLOps Stack: Kubeflow, MLflow, Wandb, DVC, Terraform, K8s"
    cv_text = "SAMPLE APPLICANT\nTechnical skills used to deploy production machine learning systems.\n" + line
    cv = await CVParser().parse(cv_text)
    result = await run_match_analysis(MatchAnalysisRequest(
        cv=cv,
        jd=StructuredJD.model_validate({
            "required_skills": [{"name": name} for name in ("MLOps", "MLflow", "Kubeflow", "Kubernetes")],
        }),
        use_embeddings=True,
    ))
    assert all(skill.matched for skill in result.skill_assessments)
    mlops = result.skill_assessments[0]
    assert any(evidence.text == line for evidence in mlops.evidence)
    assert result.required_skills_coverage == 100


@pytest.mark.asyncio
async def test_real_llm_enriches_analysis_without_changing_score(
    live_ai_settings: Settings,
) -> None:
    request = MatchAnalysisRequest(
        cv=StructuredCV.model_validate(
            {
                "personal_info": {"full_name": "Live AI Candidate"},
                "total_experience_years": 5,
                "skills": [
                    {"name": "Python", "years_experience": 5},
                    {"name": "FastAPI", "years_experience": 3},
                ],
            }
        ),
        jd=StructuredJD.model_validate(
            {
                "job_title": "Senior Python Engineer",
                "summary": "Build production APIs.",
                "experience_requirements": [{"minimum_years_total": 4}],
                "required_skills": [{"name": "Python"}, {"name": "FastAPI"}],
                "preferred_skills": [{"name": "Docker"}],
            }
        ),
        use_embeddings=False,
        enhance_with_llm=False,
    )
    assert live_ai_settings.google_api_key
    baseline = await run_match_analysis(request)

    enriched = await run_match_analysis(
        request.model_copy(update={"enhance_with_llm": True}),
    )

    assert enriched.fit_score == baseline.fit_score
    assert enriched.match_tier == baseline.match_tier
    assert enriched.explanation.strip()
    assert enriched.strengths
    assert enriched.interview_questions
