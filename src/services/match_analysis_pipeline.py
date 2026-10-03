from __future__ import annotations

from typing import Any

from src.models.matching import MatchAnalysisRequest, MatchAnalysisResponse
from src.services.llm_match_analyzer import LLMMatchAnalyzer
from src.services.matching_service import analyze_match
from src.services.semantic_matching import EmbeddingSkillMatcher


async def run_match_analysis(
    request: MatchAnalysisRequest,
    embedding_matcher: Any | None = None,
    llm_analyzer: Any | None = None,
) -> MatchAnalysisResponse:
    """Orchestrate deterministic scoring with opt-in embedding/LLM enhancement."""
    semantic_overrides = None
    if request.use_embeddings:
        matcher = embedding_matcher or EmbeddingSkillMatcher()
        requirements = [
            item.normalized_name or item.name
            for item in [*request.jd.required_skills, *request.jd.preferred_skills]
        ]
        candidate_skills = _candidate_skill_names(request)
        semantic_overrides = await matcher.best_matches(
            requirements,
            candidate_skills,
            request.semantic_threshold,
        )

    result = analyze_match(
        request.cv,
        request.jd,
        weights=request.weights,
        semantic_threshold=request.semantic_threshold,
        semantic_overrides=semantic_overrides,
    )
    if request.enhance_with_llm:
        analyzer = llm_analyzer or LLMMatchAnalyzer()
        result = await analyzer.enhance(result, request.cv, request.jd)
    return result


def _candidate_skill_names(request: MatchAnalysisRequest) -> list[str]:
    values = [item.normalized_name or item.name for item in request.cv.skills]
    values.extend(
        technology
        for experience in request.cv.work_experience
        for technology in experience.technologies
    )
    values.extend(
        technology
        for project in request.cv.projects
        for technology in project.technologies
    )
    return list(dict.fromkeys(value for value in values if value.strip()))
