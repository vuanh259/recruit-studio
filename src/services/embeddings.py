from src.config import get_settings
from src.services.ai_provider import AIProviderConfigurationError
from src.services.security_controls import GuardedProvider


def get_embeddings():
    settings = get_settings()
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
    from google.genai.types import HttpOptions, HttpRetryOptions
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    class BoundedGoogleEmbeddings(GoogleGenerativeAIEmbeddings):
        def _build_config(self, **kwargs):
            # request_options/client_args timeout is not forwarded by all SDK versions.
            # Put the budget on the actual embed request; covered by a contract test.
            config = super()._build_config(**kwargs)
            return config.model_copy(update={"http_options": HttpOptions(
                timeout=int(settings.llm_timeout_seconds * 1000),
                retry_options=HttpRetryOptions(attempts=settings.llm_max_retries + 1),
            )})

    return GuardedProvider(BoundedGoogleEmbeddings(
        model=settings.active_embedding_model, google_api_key=settings.google_api_key))
