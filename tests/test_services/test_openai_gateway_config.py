import pytest

from src.config import Settings
from src.services import embeddings, llm


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for key in (
        "OPENAI_BASE_URL",
        "OPENAI_EMBEDDING_BASE_URL",
        "EMBEDDING_PROVIDER",
        "AI_PROVIDER",
        "MODEL_NAME",
        "EMBEDDING_MODEL",
    ):
        monkeypatch.delenv(key, raising=False)



def test_gateway_is_passed_to_both_clients_without_network(monkeypatch):
    settings = Settings(_env_file=None, ai_provider="openai", openai_api_key="test-key",
                        openai_base_url="https://gateway.example/v1")
    monkeypatch.setattr(llm, "get_settings", lambda: settings)
    monkeypatch.setattr(embeddings, "get_settings", lambda: settings)
    chat = llm.get_llm()
    vectors = embeddings.get_embeddings()
    assert chat.openai_api_base == "https://gateway.example/v1"
    assert vectors.openai_api_base == "https://gateway.example/v1"


def test_separate_embedding_endpoint_and_official_default(monkeypatch):
    settings = Settings(_env_file=None, ai_provider="openai", openai_api_key="test-key",
                        openai_embedding_base_url="https://embedding.example/v1")
    monkeypatch.setattr(llm, "get_settings", lambda: settings)
    monkeypatch.setattr(embeddings, "get_settings", lambda: settings)
    assert llm.get_llm().openai_api_base == "https://api.openai.com/v1"
    assert embeddings.get_embeddings().openai_api_base == "https://embedding.example/v1"


def test_reasoning_omits_temperature(monkeypatch):
    settings = Settings(_env_file=None, ai_provider="openai", openai_api_key="test-key",
                        openai_use_responses_api=True, openai_reasoning_effort="low")
    monkeypatch.setattr(llm, "get_settings", lambda: settings)
    chat = llm.get_llm()
    assert chat.reasoning_effort == "low"
    assert chat.temperature is None
    assert chat.use_responses_api is True


def test_independent_google_embeddings_preserve_chat_provider(monkeypatch):
    settings = Settings(_env_file=None, ai_provider="openai", openai_api_key="test-key",
                        google_api_key="test-google-key", embedding_provider="google")
    monkeypatch.setattr(embeddings, "get_settings", lambda: settings)
    assert settings.ai_provider == "openai"
    assert settings.active_embedding_provider == "google"
    assert settings.active_embedding_model == "models/gemini-embedding-001"
    assert embeddings.get_embeddings().model == "models/gemini-embedding-001"


def test_google_embedding_budget_reaches_actual_request_config(monkeypatch):
    settings = Settings(_env_file=None, ai_provider="google", google_api_key="test-google-key",
                        llm_timeout_seconds=12, llm_max_retries=2)
    monkeypatch.setattr(embeddings, "get_settings", lambda: settings)
    config = embeddings.get_embeddings()._build_config(task_type="RETRIEVAL_QUERY")
    assert config.http_options.timeout == 12000
    assert config.http_options.retry_options.attempts == 3
    assert config.task_type == "RETRIEVAL_QUERY"


def test_llm_client_is_reused_per_configuration_and_rebuilt_when_key_changes(monkeypatch):
    from src.config import get_settings
    from src.services import llm

    settings = get_settings()
    monkeypatch.setattr(settings, "ai_provider", "openai")
    monkeypatch.setattr(settings, "openai_api_key", "sk-test-first")
    llm.clear_llm_cache()
    first = llm.get_llm()

    assert llm.get_llm() is first

    monkeypatch.setattr(settings, "openai_api_key", "sk-test-second")
    assert llm.get_llm() is not first
    llm.clear_llm_cache()
