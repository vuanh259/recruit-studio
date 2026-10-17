import asyncio
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException

from src.services.ai_diagnostics import raise_provider_limit
from src.services.quota_fallback import QuotaFallbackProvider


def quota_error():
    return HTTPException(429, {"code": "AI_PROVIDER_RATE_LIMIT"})


def test_success_and_structured_fallback():
    primary, fallback = Mock(), Mock()
    provider = QuotaFallbackProvider(primary, fallback)
    assert provider.invoke("input") == primary.invoke.return_value
    fallback.invoke.assert_not_called()
    structured = provider.with_structured_output(dict, include_raw=True)
    primary.with_structured_output.return_value.invoke.side_effect = quota_error()
    assert structured.invoke("input") == fallback.with_structured_output.return_value.invoke.return_value
    fallback.with_structured_output.assert_called_once_with(dict, include_raw=True)


@pytest.mark.parametrize("error", [HTTPException(429, "Application budget"), ValueError("invalid schema"), HTTPException(401)])
def test_other_errors_do_not_fallback(error):
    primary, fallback = Mock(), Mock()
    primary.invoke.side_effect = error
    with pytest.raises(type(error)):
        QuotaFallbackProvider(primary, fallback).invoke("input")
    fallback.invoke.assert_not_called()


def test_async_quota_fallback_and_failure():
    primary, fallback = Mock(), Mock()
    primary.ainvoke = AsyncMock(side_effect=quota_error())
    fallback.ainvoke = AsyncMock(return_value="ok")
    provider = QuotaFallbackProvider(primary, fallback)
    assert asyncio.run(provider.ainvoke("input")) == "ok"
    fallback.ainvoke = AsyncMock(side_effect=quota_error())
    with pytest.raises(HTTPException):
        asyncio.run(provider.ainvoke("input"))


def test_google_resource_exhausted_is_provider_quota():
    from google.api_core.exceptions import ResourceExhausted

    with pytest.raises(HTTPException) as raised:
        raise_provider_limit(ResourceExhausted("quota"))
    assert raised.value.detail["code"] == "AI_PROVIDER_RATE_LIMIT"


def test_factory_uses_separate_fallback_model(monkeypatch):
    from src.config import Settings
    from src.services import llm

    settings = Settings(_env_file=None, ai_provider="google", google_api_key="test",
                        model_name="gemini-test", openai_api_key="test",
                        ai_quota_fallback_enabled=True, openai_fallback_model="gpt-6.1-sol")
    monkeypatch.setattr(llm, "get_settings", lambda: settings)
    provider = llm.get_llm()
    assert isinstance(provider, QuotaFallbackProvider)
    assert provider.primary.model == "gemini-test"
    assert provider.fallback.model_name == "gpt-6.1-sol"


def test_fallback_connection_failure_does_not_inherit_gemini_quota():
    primary, fallback = Mock(), Mock()
    primary.invoke.side_effect = quota_error()

    def disconnected(*args, **kwargs):
        error = ConnectionError("gateway unavailable")
        try:
            raise error
        except ConnectionError as exc:
            raise_provider_limit(exc)
            raise

    fallback.invoke.side_effect = disconnected
    with pytest.raises(ConnectionError):
        QuotaFallbackProvider(primary, fallback).invoke("input")


def test_cache_changes_with_fallback_configuration(monkeypatch):
    from src.config import Settings
    from src.services import llm

    settings = Settings(_env_file=None, ai_provider="google", google_api_key="test",
                        model_name="gemini-test", openai_api_key="test",
                        ai_quota_fallback_enabled=True, openai_fallback_model="gpt-6-luna")
    monkeypatch.setattr(llm, "get_settings", lambda: settings)
    llm.clear_llm_cache()
    first = llm.get_llm()
    assert llm.get_llm() is first
    settings.openai_fallback_model = "gpt-6.1-sol"
    second = llm.get_llm()
    assert second is not first
    assert second.fallback.model_name == "gpt-6.1-sol"
    settings.ai_quota_fallback_enabled = False
    assert not isinstance(llm.get_llm(), QuotaFallbackProvider)
    llm.clear_llm_cache()
