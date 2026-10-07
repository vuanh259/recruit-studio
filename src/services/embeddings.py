from src.config import get_settings
from src.services.ai_provider import AIProviderConfigurationError


def get_embeddings():
    settings = get_settings()
    if settings.active_embedding_provider == "openai":
        if not settings.openai_api_key:
            raise AIProviderConfigurationError("Set OPENAI_API_KEY in .env to use OpenAI embeddings.")
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(model=settings.active_embedding_model, api_key=settings.openai_api_key,
                                base_url=settings.openai_embedding_base_url or settings.openai_base_url
                                or "https://api.openai.com/v1")

    if not settings.google_api_key:
        raise AIProviderConfigurationError("Set GOOGLE_API_KEY in .env to use Gemini embeddings.")
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return GoogleGenerativeAIEmbeddings(model=settings.active_embedding_model, google_api_key=settings.google_api_key)
