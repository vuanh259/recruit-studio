from src.config import get_settings
from src.services.ai_provider import AIProviderConfigurationError
from src.services.google_structured_output import GeminiProvider
from src.services.security_controls import GuardedProvider


def get_llm(*, timeout_seconds=None, max_retries=None):
    settings = get_settings()
    timeout = settings.llm_timeout_seconds if timeout_seconds is None else timeout_seconds
    retries = settings.llm_max_retries if max_retries is None else max_retries
    if settings.ai_provider == "openai":
        if not settings.openai_api_key:
            raise AIProviderConfigurationError("Set OPENAI_API_KEY in .env to use OpenAI.")
        from langchain_openai import ChatOpenAI

        sampling = ({"reasoning_effort": settings.openai_reasoning_effort}
                    if settings.openai_reasoning_effort else {"temperature": settings.llm_temperature})
        return GuardedProvider(ChatOpenAI(
            model=settings.active_model_name,
            api_key=settings.openai_api_key,
            **sampling,
            timeout=timeout,
            max_retries=retries,
            max_tokens=settings.llm_max_output_tokens,
            base_url=settings.openai_base_url or "https://api.openai.com/v1",
            use_responses_api=settings.openai_use_responses_api,
        ))

    if not settings.google_api_key:
        raise AIProviderConfigurationError("Set GOOGLE_API_KEY in .env to use Gemini.")
    from langchain_google_genai import ChatGoogleGenerativeAI

    kwargs = {
        "model": settings.active_model_name,
        "api_key": settings.google_api_key,
        "temperature": settings.llm_temperature,
        "timeout": timeout,
        "max_retries": retries,
        "max_output_tokens": settings.llm_max_output_tokens,
    }
    if "thinking" in settings.active_model_name or "3.7" in settings.active_model_name:
        kwargs["thinking_level"] = settings.llm_thinking_level

    return GeminiProvider(ChatGoogleGenerativeAI(**kwargs))

