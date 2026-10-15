from functools import lru_cache
from threading import Lock
from typing import Any

from src.config import get_settings
from src.services.ai_provider import AIProviderConfigurationError
from src.services.security_controls import GuardedProvider

_embeddings_cache: dict[tuple, object] = {}
_embeddings_cache_lock = Lock()


def get_embeddings(*, max_retries: int | None = None) -> Any:
    """Return a process-wide embeddings client per configuration (see get_llm)."""
    settings = get_settings()
    if max_retries is not None:
        # Benchmark owns retries and pacing; normal application settings stay unchanged.
        settings = settings.model_copy(update={"llm_max_retries": max_retries})
    key = (settings.active_embedding_provider, settings.active_embedding_model, settings.openai_api_key,
           settings.openai_base_url, settings.openai_embedding_base_url, settings.google_api_key,
           settings.llm_timeout_seconds, settings.llm_max_retries)
    with _embeddings_cache_lock:
        if key not in _embeddings_cache:
            _embeddings_cache[key] = _build_embeddings(settings)
        return _embeddings_cache[key]


def clear_embeddings_cache() -> None:
    with _embeddings_cache_lock:
        _embeddings_cache.clear()


def _build_embeddings(settings):
    if settings.active_embedding_provider == "openai":
        if not settings.openai_api_key:
            raise AIProviderConfigurationError("Set OPENAI_API_KEY in .env to use OpenAI embeddings.")
        from langchain_openai import OpenAIEmbeddings

        return GuardedProvider(OpenAIEmbeddings(model=settings.active_embedding_model, api_key=settings.openai_api_key,
                                request_timeout=settings.llm_timeout_seconds, max_retries=settings.llm_max_retries,
                                base_url=settings.openai_embedding_base_url or settings.openai_base_url
                                or "https://api.openai.com/v1"))

    if not settings.google_api_key:
        raise AIProviderConfigurationError("Set GOOGLE_API_KEY in .env to use Gemini embeddings.")
    return GuardedProvider(_bounded_google_embeddings_class(settings.llm_timeout_seconds, settings.llm_max_retries)(
        model=settings.active_embedding_model, google_api_key=settings.google_api_key))


@lru_cache(maxsize=4)
def _bounded_google_embeddings_class(timeout_seconds: float, max_retries: int):
    from google.genai.types import HttpOptions, HttpRetryOptions
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    class BoundedGoogleEmbeddings(GoogleGenerativeAIEmbeddings):
        def _build_config(self, **kwargs):
            # request_options/client_args timeout is not forwarded by all SDK versions.
            # Put the budget on the actual embed request; covered by a contract test.
            config = super()._build_config(**kwargs)
            return config.model_copy(update={"http_options": HttpOptions(
                timeout=int(timeout_seconds * 1000),
                retry_options=HttpRetryOptions(attempts=max_retries + 1),
            )})

    return BoundedGoogleEmbeddings
