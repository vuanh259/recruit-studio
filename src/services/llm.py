from src.config import get_settings
from src.services.ai_provider import AIProviderConfigurationError


def get_llm():
    settings = get_settings()
    if settings.ai_provider == "openai":
        if not settings.openai_api_key:
            raise AIProviderConfigurationError("Set OPENAI_API_KEY in .env to use OpenAI.")
        from langchain_openai import ChatOpenAI

        kwargs = {
            "model": settings.active_model_name,
            "api_key": settings.openai_api_key,
            "temperature": settings.llm_temperature,
            "timeout": settings.llm_timeout_seconds,
            "max_retries": settings.llm_max_retries,
        }
        if settings.openai_base_url:
            kwargs["base_url"] = settings.openai_base_url
        return ChatOpenAI(**kwargs)

    if not settings.google_api_key:
        raise AIProviderConfigurationError("Set GOOGLE_API_KEY in .env to use Gemini.")
    from langchain_google_genai import ChatGoogleGenerativeAI

    kwargs = {
        "model": settings.active_model_name,
        "api_key": settings.google_api_key,
        "temperature": settings.llm_temperature,
        "timeout": settings.llm_timeout_seconds,
        "max_retries": settings.llm_max_retries,
    }
    if "thinking" in settings.active_model_name or "3.7" in settings.active_model_name:
        kwargs["thinking_level"] = settings.llm_thinking_level

    return ChatGoogleGenerativeAI(**kwargs)

