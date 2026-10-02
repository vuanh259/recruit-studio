from __future__ import annotations

import math
from collections import OrderedDict
from threading import Lock
from typing import Any

from src.config import get_settings
from src.services.embeddings import get_embeddings
from src.services.matching_service import SemanticOverride, normalize_term


class EmbeddingConfigurationError(RuntimeError):
    pass


_VECTOR_CACHE_LIMIT = 512
_vector_cache: OrderedDict[tuple[str, str], list[float]] = OrderedDict()
_vector_cache_lock = Lock()


class EmbeddingSkillMatcher:
    """Semantic matcher backed by the configured live embeddings provider."""

    def __init__(self, embeddings: Any | None = None) -> None:
        self._cache_model = get_settings().active_embedding_model if embeddings is None else None
        if embeddings is not None:
            self._embeddings = embeddings
            return
        try:
            self._embeddings = get_embeddings()
        except RuntimeError as exc:
            raise EmbeddingConfigurationError(
                "Configure an AI provider API key when use_embeddings=true"
            ) from exc

    async def best_matches(
        self,
        requirements: list[str],
        candidate_skills: list[str],
        threshold: float,
    ) -> dict[str, SemanticOverride]:
        if not requirements or not candidate_skills:
            return {}
        values = [*requirements, *candidate_skills]
        try:
            vectors = await self._embed_values(values)
        except Exception as exc:
            raise EmbeddingConfigurationError("Embedding matching request failed") from exc
        if len(vectors) != len(values):
            raise EmbeddingConfigurationError("Embedding provider returned an invalid vector count")
        requirement_vectors = vectors[: len(requirements)]
        candidate_vectors = vectors[len(requirements) :]
        results: dict[str, SemanticOverride] = {}
        try:
            scored_requirements = [
                (
                    requirement,
                    [
                        _cosine_similarity(requirement_vector, candidate_vector)
                        for candidate_vector in candidate_vectors
                    ],
                )
                for requirement, requirement_vector in zip(requirements, requirement_vectors, strict=True)
            ]
        except (TypeError, ValueError) as exc:
            raise EmbeddingConfigurationError("Embedding provider returned invalid vectors") from exc
        for requirement, scores in scored_requirements:
            best_index = max(range(len(scores)), key=scores.__getitem__)
            best_score = scores[best_index]
            if best_score >= threshold:
                results[normalize_term(requirement)] = SemanticOverride(
                    candidate_skill=candidate_skills[best_index],
                    similarity=round(best_score, 4),
                )
        return results

    async def _embed_values(self, values: list[str]) -> list[list[float]]:
        if self._cache_model is None:
            return await self._embeddings.aembed_documents(values)
        unique_values = list(dict.fromkeys(values))
        cached = {}
        with _vector_cache_lock:
            for value in unique_values:
                key = (self._cache_model, value)
                if key in _vector_cache:
                    cached[value] = _vector_cache[key]
                    _vector_cache.move_to_end(key)
        missing = [value for value in unique_values if value not in cached]
        if missing:
            fresh = await self._embeddings.aembed_documents(missing)
            if len(fresh) != len(missing):
                raise EmbeddingConfigurationError("Embedding provider returned an invalid vector count")
            with _vector_cache_lock:
                for value, vector in zip(missing, fresh, strict=True):
                    key = (self._cache_model, value)
                    _vector_cache[key] = vector
                    _vector_cache.move_to_end(key)
                while len(_vector_cache) > _VECTOR_CACHE_LIMIT:
                    _vector_cache.popitem(last=False)
            cached.update(zip(missing, fresh, strict=True))
        return [cached[value] for value in values]


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left:
        raise ValueError("Embedding vectors must have the same non-zero dimensions")
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return max(-1.0, min(1.0, numerator / (left_norm * right_norm)))
