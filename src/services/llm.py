from threading import Lock

from src.config import get_settings
from src.services.ai_provider import AIProviderConfigurationError
from src.services.google_structured_output import GeminiProvider
from src.services.security_controls import GuardedProvider

_llm_cache: dict[tuple, object] = {}
_llm_cache_lock = Lock()


def get_llm(*, timeout_seconds=None, max_retries=None, temperature=None):
    """Return a process-wide chat client per configuration.

    SDK HTTP clients hold pooled connections; creating one per call leaked them.
    The key covers every setting that changes the client, including the API key.
    """
    settings = get_settings()
    timeout = settings.llm_timeout_seconds if timeout_seconds is None else timeout_seconds
    retries = settings.llm_max_retries if max_retries is None else max_retries
    sampling_temperature = settings.llm_temperature if temperature is None else temperature
    key = (
        settings.ai_provider, settings.active_model_name, settings.openai_api_key, settings.openai_base_url,
        settings.openai_reasoning_effort, settings.openai_use_responses_api, settings.google_api_key,
        settings.llm_thinking_level, settings.llm_max_output_tokens, sampling_temperature, timeout, retries,
        settings.ai_quota_fallback_enabled, settings.openai_fallback_model,
    )
    with _llm_cache_lock:
        if key not in _llm_cache:
            _llm_cache[key] = _build_llm(settings, timeout, retries, sampling_temperature)
        return _llm_cache[key]


def clear_llm_cache() -> None:
    with _llm_cache_lock:
        _llm_cache.clear()


def _build_llm(settings, timeout, retries, sampling_temperature):
    def openai_provider(model):
        if not settings.openai_api_key:
            raise AIProviderConfigurationError("Set OPENAI_API_KEY in .env to use OpenAI.")
        from langchain_openai import ChatOpenAI

        sampling = _openai_sampling(settings.openai_reasoning_effort, sampling_temperature)
        return GuardedProvider(ChatOpenAI(
            model=model,
            api_key=settings.openai_api_key,
            **sampling,
            timeout=timeout,
            max_retries=retries,
            max_tokens=settings.llm_max_output_tokens,
            base_url=settings.openai_base_url or "https://api.openai.com/v1",
            use_responses_api=settings.openai_use_responses_api,
        ))

    if settings.ai_provider == "openai":
        return openai_provider(settings.active_model_name)

    if not settings.google_api_key:
        raise AIProviderConfigurationError("Set GOOGLE_API_KEY in .env to use Gemini.")
    from langchain_google_genai import ChatGoogleGenerativeAI

    kwargs = {
        "model": settings.active_model_name,
        "api_key": settings.google_api_key,
        "temperature": sampling_temperature,
        "timeout": timeout,
        "max_retries": retries,
        "max_output_tokens": settings.llm_max_output_tokens,
    }
    if "thinking" in settings.active_model_name or "3.7" in settings.active_model_name:
        kwargs["thinking_level"] = settings.llm_thinking_level

    primary = GeminiProvider(ChatGoogleGenerativeAI(**kwargs))
    if settings.ai_quota_fallback_enabled:
        if not settings.openai_fallback_model.strip():
            raise AIProviderConfigurationError("Set OPENAI_FALLBACK_MODEL to enable quota fallback.")
        from src.services.quota_fallback import QuotaFallbackProvider

        return QuotaFallbackProvider(primary, openai_provider(settings.openai_fallback_model))
    return primary


def _openai_sampling(reasoning: str, temperature: float) -> dict[str, str | float]:
    """Explicit none allows sampling; active reasoning must omit temperature."""
    sampling = {"reasoning_effort": reasoning} if reasoning else {}
    if reasoning in ("", "none"):
        sampling["temperature"] = temperature
    return sampling
