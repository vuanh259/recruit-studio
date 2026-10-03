from __future__ import annotations

from typing import Any

from src.models.matching import MatchAnalysisRequest, MatchAnalysisResponse, MatchMethod
from src.services.llm_match_analyzer import LLMMatchAnalyzer
from src.services.matching_service import analyze_match
from src.services.semantic_matching import EmbeddingSkillMatcher


async def run_match_analysis(
    request: MatchAnalysisRequest,
    embedding_matcher: Any | None = None,
    llm_analyzer: Any | None = None,
) -> MatchAnalysisResponse:
    """Orchestrate deterministic scoring with opt-in embedding/LLM enhancement."""
    result = analyze_match(
        request.cv,
        request.jd,
        weights=request.weights,
        semantic_threshold=request.semantic_threshold,
    )
    if request.use_embeddings:
        # Exact and alias matches are already resolved locally. Only uncertain
        # requirements need an embedding request; the scoring formula stays the same.
        requirements = list(dict.fromkeys(
            item.requirement for item in result.skill_assessments
            if item.method not in (MatchMethod.EXACT, MatchMethod.ALIAS)
        ))
        candidate_skills = _candidate_skill_names(request)
        if requirements and candidate_skills:
            matcher = embedding_matcher or EmbeddingSkillMatcher()
            semantic_overrides = await matcher.best_matches(
                requirements,
                candidate_skills,
                request.semantic_threshold,
            )
            if semantic_overrides:
                result = analyze_match(
                    request.cv,
                    request.jd,
                    weights=request.weights,
                    semantic_threshold=request.semantic_threshold,
                    semantic_overrides=semantic_overrides,
                )
    if request.enhance_with_llm:
        analyzer = llm_analyzer or LLMMatchAnalyzer()
        result = await analyzer.enhance(result, request.cv, request.jd, request.weights)
    elif request.jd.behavioral_requirements:
        from src.services.matching_service import apply_behavioral_assessments

        result = apply_behavioral_assessments(result, request.jd, request.weights, [])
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
