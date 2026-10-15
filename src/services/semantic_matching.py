from __future__ import annotations

import math
from collections import OrderedDict
from threading import Lock
from typing import Any

from fastapi import HTTPException

from src.config import get_settings
from src.services.embeddings import get_embeddings
from src.services.matching_service import SemanticOverride
from src.services.skill_matching_policy import canonical_term, normalize_term, select_skill_pairs, skill_identity


class EmbeddingConfigurationError(RuntimeError):
    pass


_VECTOR_CACHE_LIMIT = 512
_vector_cache: OrderedDict[tuple[str, str], list[float]] = OrderedDict()
_vector_cache_lock = Lock()


class EmbeddingSkillMatcher:
    """Semantic matcher backed by the configured live embeddings provider."""

    def __init__(self, embeddings: Any | None = None, *, cache_namespace: str | None = None) -> None:
        settings = get_settings()
        self._cache_model = f"{settings.active_embedding_provider}:{settings.active_embedding_model}" if embeddings is None else None
        if embeddings is not None:
            self._cache_model = cache_namespace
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
        *,
        retain_scores: bool = False,
    ) -> dict[str, SemanticOverride]:
        if not requirements or not candidate_skills:
            return {}
        requirements = _unique_skills(requirements, canonical_term)
        candidate_skills = _unique_skills(candidate_skills, skill_identity)
        values = [*requirements, *candidate_skills]
        try:
            vectors = await self._embed_values(values)
        except HTTPException:
            raise
        except Exception as exc:
            raise EmbeddingConfigurationError("Embedding matching request failed") from exc
        if len(vectors) != len(values):
            raise EmbeddingConfigurationError("Embedding provider returned an invalid vector count")
        requirement_vectors = vectors[: len(requirements)]
        candidate_vectors = vectors[len(requirements) :]
        try:
            dimensions = {len(vector) for vector in vectors}
            if len(dimensions) != 1:
                raise ValueError("Embedding vector dimensions differ")
            # Normalized once in _embed_values; each pair needs only a dot product.
            scores = [
                [max(-1.0, min(1.0, sum(a * b for a, b in zip(left, right, strict=True))))
                 for right in candidate_vectors]
                for left in requirement_vectors
            ]
            selected = select_skill_pairs(requirements, candidate_skills, scores, threshold)
        except (TypeError, ValueError) as exc:
            raise EmbeddingConfigurationError("Embedding provider returned invalid vectors") from exc
        if retain_scores:
            return {
                normalize_term(requirement): SemanticOverride(
                    candidate_skill=candidate_skills[max(range(len(row)), key=row.__getitem__)],
                    similarity=max(row),
                    candidate_scores={canonical_term(candidate): score
                                      for candidate, score in zip(candidate_skills, row, strict=True)},
                ) for requirement, row in zip(requirements, scores, strict=True)
            }
        return {
            normalize_term(requirements[i]): SemanticOverride(
                candidate_skill=candidate_skills[pair.candidate_index], similarity=pair.similarity,
            )
            for i, pair in selected.items()
        }

    async def score_matches(self, requirements: list[str], candidate_skills: list[str],
                            threshold: float) -> dict[str, SemanticOverride]:
        """Retain the matrix; the scoring core assigns required skills before preferred ones."""
        return await self.best_matches(requirements, candidate_skills, threshold, retain_scores=True)

    async def _embed_values(self, values: list[str]) -> list[list[float]]:
        if self._cache_model is None:
            return [_unit_vector(vector) for vector in await self._embeddings.aembed_documents(values)]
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
            fresh = [_unit_vector(vector) for vector in fresh]
            if len({len(vector) for vector in [*cached.values(), *fresh]}) > 1:
                raise EmbeddingConfigurationError("Embedding provider returned inconsistent vector dimensions")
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
    return max(-1.0, min(1.0, sum(a * b for a, b in zip(_unit_vector(left), _unit_vector(right), strict=True))))


def _unit_vector(vector: list[float]) -> list[float]:
    if not vector or any(not math.isfinite(value) for value in vector):
        raise ValueError("Embedding vectors must contain finite numbers")
    norm = math.hypot(*vector)
    if not norm or not math.isfinite(norm):
        raise ValueError("Embedding vectors must have a finite non-zero norm")
    return [value / norm for value in vector]


def _unique_skills(values, key):
    unique = {}
    for value in values:
        if value.strip():
            unique.setdefault(key(value), value)
    return list(unique.values())
