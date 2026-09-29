from __future__ import annotations

import pytest

from src.config import Settings
from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import MatchAnalysisRequest
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.semantic_matching import EmbeddingSkillMatcher

pytestmark = [pytest.mark.live, pytest.mark.live_ai]


@pytest.mark.asyncio
async def test_real_embedding_provider_returns_semantic_match(
    live_ai_settings: Settings,
) -> None:
    assert live_ai_settings.openai_api_key
    matcher = EmbeddingSkillMatcher()
    matches = await matcher.best_matches(
        ["data orchestration platform"],
        ["Apache Airflow workflow orchestration"],
        threshold=0.0,
    )

    match = matches["data orchestration platform"]
    assert match.candidate_skill == "Apache Airflow workflow orchestration"
    assert 0 < match.similarity <= 1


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
    assert live_ai_settings.openai_api_key
    baseline = await run_match_analysis(request)

    enriched = await run_match_analysis(
        request.model_copy(update={"enhance_with_llm": True}),
    )

    assert enriched.fit_score == baseline.fit_score
    assert enriched.match_tier == baseline.match_tier
    assert enriched.explanation.strip()
    assert enriched.strengths
    assert enriched.interview_questions
