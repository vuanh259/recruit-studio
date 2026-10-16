from __future__ import annotations

from inspect import isawaitable
from time import perf_counter
from typing import Any

from fastapi import HTTPException

from src.core.tracing import trace_backend, trace_stage
from src.models.matching import MatchAnalysisRequest, MatchAnalysisResponse, MatchMethod
from src.services.cv_skill_recovery import recover_explicit_cv_skills
from src.services.evidence_validator import (
    UnsafeDocumentError,
    inspect_cv_security,
    inspect_document_security,
    require_safe_jd,
)
from src.services.llm_match_analyzer import LLMAnalysisError, LLMMatchAnalyzer
from src.services.matching_service import analyze_match, candidate_skill_names
from src.services.semantic_matching import EmbeddingSkillMatcher
from src.services.skill_matching_policy import reviewed_tool_support, skill_identity
from src.services.text_normalizer import normalize_structured_jd, skill_requirement_options


@trace_backend("screening.match_analysis")
async def run_match_analysis(
    request: MatchAnalysisRequest,
    embedding_matcher: Any | None = None,
    llm_analyzer: Any | None = None,
    retrieved_passages: list | None = None,
    timings: dict[str, float] | None = None,
) -> MatchAnalysisResponse:
    """Orchestrate deterministic scoring with opt-in embedding/LLM enhancement."""
    with trace_stage("screening.inspect_security", run_type="tool") as span:
        security = inspect_cv_security(request.cv)
        span.set_output({"status": security.status})
    if security.status == "INJECTION":
        blocked = request.cv.model_copy(update={"security": security})
        return analyze_match(blocked, request.jd, weights=request.weights)
    with trace_stage("screening.deterministic_score", run_type="tool") as span:
        require_safe_jd(request.jd)
        request = request.model_copy(update={"cv": recover_explicit_cv_skills(request.cv),
                                             "jd": normalize_structured_jd(request.jd)})
        result = analyze_match(
            request.cv,
            request.jd,
            weights=request.weights,
            semantic_threshold=request.semantic_threshold,
        )
        span.set_output(result)
    if request.use_embeddings:
        # Exact and alias matches are already resolved locally. Only uncertain
        # requirements need an embedding request; the scoring formula stays the same.
        requirements = list(dict.fromkeys(
            option for item in result.skill_assessments
            if item.method not in (MatchMethod.EXACT, MatchMethod.ALIAS)
            for option in skill_requirement_options(item.requirement)
        ))
        reserved = {
            skill_identity(item.candidate_skill) for item in result.skill_assessments
            if item.candidate_skill and item.method in (MatchMethod.EXACT, MatchMethod.ALIAS)
        }
        candidate_skills = [name for name in _candidate_skill_names(request)
                            if skill_identity(name) not in reserved
                            or any(reviewed_tool_support(requirement, name) for requirement in requirements)]
        if requirements and candidate_skills:
            matcher = embedding_matcher or EmbeddingSkillMatcher()
            stage_started = perf_counter()
            with trace_stage(
                "screening.semantic_skill_matching",
                inputs={
                    "semantic_threshold": request.semantic_threshold,
                    "requirements": requirements,
                    "candidate_skills": candidate_skills,
                },
                run_type="embedding",
            ) as span:
                match = getattr(matcher, "score_matches", matcher.best_matches)
                semantic_overrides = await match(
                    requirements,
                    candidate_skills,
                    request.semantic_threshold,
                )
                span.set_output(semantic_overrides)
            if timings is not None:
                timings["skill_embeddings"] = round(perf_counter() - stage_started, 3)
            if semantic_overrides:
                result = analyze_match(
                    request.cv,
                    request.jd,
                    weights=request.weights,
                    semantic_threshold=request.semantic_threshold,
                    semantic_overrides=semantic_overrides,
                )
    if request.enhance_with_llm:
        if isawaitable(retrieved_passages):
            try:
                retrieved_passages = await retrieved_passages
            except (HTTPException, UnsafeDocumentError):
                raise
            except Exception:
                retrieved_passages = []
                result.narrative_warnings.append("Không truy xuất được RAG; nhận xét chỉ dựa trên dữ liệu đã phân tích.")
        if retrieved_passages is not None:
            safe_passages = [passage for passage in retrieved_passages
                             if inspect_document_security(getattr(passage, "content", str(passage))).status == "CLEAN"]
            if len(safe_passages) != len(retrieved_passages):
                retrieved_passages = safe_passages
        stage_started = perf_counter()
        with trace_stage(
            "screening.generate_llm_explanation",
            inputs={"retrieved_passages": retrieved_passages or []},
            run_type="llm",
        ) as span:
            warnings = list(result.narrative_warnings)
            try:
                analyzer = llm_analyzer or LLMMatchAnalyzer()
                if retrieved_passages is None:
                    result = await analyzer.enhance(result, request.cv, request.jd, request.weights)
                else:
                    result = await analyzer.enhance(
                        result, request.cv, request.jd, request.weights, retrieved_passages=retrieved_passages,
                    )
            except LLMAnalysisError:
                result.narrative_status = "degraded"
                result.narrative_warnings.append("Không tạo được nhận xét AI; giữ nguyên điểm và giải thích theo quy tắc.")
            else:
                result.narrative_warnings = list(dict.fromkeys([*warnings, *result.narrative_warnings]))
            if result.narrative_warnings:
                result.narrative_status = "degraded"
            span.set_output(result)
        if timings is not None:
            timings["llm_explanation"] = round(perf_counter() - stage_started, 3)
    return result


def _candidate_skill_names(request: MatchAnalysisRequest) -> list[str]:
    return candidate_skill_names(request.cv)
