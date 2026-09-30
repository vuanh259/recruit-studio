from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.config import get_settings


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    settings = get_settings()
    if settings.ai_mode == "demo":
        from src.services.demo_ai import DemoEmbeddings

        return DemoEmbeddings()
    if not settings.google_api_key:
        raise RuntimeError("GOOGLE_API_KEY is required to use Gemini embeddings")
    return GoogleGenerativeAIEmbeddings(
        model=settings.embedding_model,
        google_api_key=settings.google_api_key,
    )
