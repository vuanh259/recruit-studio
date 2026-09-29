from __future__ import annotations

import math
from typing import Any

from src.config import get_settings
from src.services.matching_service import SemanticOverride, normalize_term


class EmbeddingConfigurationError(RuntimeError):
    pass


class EmbeddingSkillMatcher:
    """Optional semantic matcher backed by embeddings.

    The deterministic matcher remains the default so tests and local
    development do not make paid network calls. Enable this component only
    when an API key is configured.
    """

    def __init__(self, embeddings: Any | None = None) -> None:
        if embeddings is not None:
            self._embeddings = embeddings
            return
        settings = get_settings()
        if not settings.openai_api_key:
            raise EmbeddingConfigurationError("OPENAI_API_KEY is required when use_embeddings=true")
        from langchain_openai import OpenAIEmbeddings

        self._embeddings = OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.openai_api_key,
        )

    async def best_matches(
        self,
        requirements: list[str],
        candidate_skills: list[str],
        threshold: float,
    ) -> dict[str, SemanticOverride]:
        if not requirements or not candidate_skills:
            return {}
        values = [*requirements, *candidate_skills]
        vectors = await self._embeddings.aembed_documents(values)
        requirement_vectors = vectors[: len(requirements)]
        candidate_vectors = vectors[len(requirements) :]
        results: dict[str, SemanticOverride] = {}
        for requirement, requirement_vector in zip(requirements, requirement_vectors, strict=True):
            scores = [
                _cosine_similarity(requirement_vector, candidate_vector)
                for candidate_vector in candidate_vectors
            ]
            best_index = max(range(len(scores)), key=scores.__getitem__)
            best_score = scores[best_index]
            if best_score >= threshold:
                results[normalize_term(requirement)] = SemanticOverride(
                    candidate_skill=candidate_skills[best_index],
                    similarity=round(best_score, 4),
                )
        return results


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left:
        raise ValueError("Embedding vectors must have the same non-zero dimensions")
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return max(-1.0, min(1.0, numerator / (left_norm * right_norm)))
