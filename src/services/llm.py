from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import get_settings


def get_llm() -> ChatGoogleGenerativeAI:
    settings = get_settings()
    if settings.ai_mode == "demo":
        from src.services.demo_ai import DemoLLM

        return DemoLLM()
    if not settings.google_api_key:
        raise RuntimeError("GOOGLE_API_KEY is required to use Gemini")
    return ChatGoogleGenerativeAI(
        model=settings.model_name,
        api_key=settings.google_api_key,
        temperature=settings.llm_temperature,
        thinking_level=settings.llm_thinking_level,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
    )
