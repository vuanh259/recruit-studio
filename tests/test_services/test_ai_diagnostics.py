import pytest
from fastapi import HTTPException
from pydantic import BaseModel, ValidationError

from src.services.ai_diagnostics import log_ai_failure, raise_provider_limit


def test_diagnostic_does_not_log_provider_body_or_validation_input(caplog):
    class Payload(BaseModel):
        value: int

    try:
        Payload(value="private CV and api key")
    except ValidationError as exc:
        log_ai_failure("cv_schema", exc)
    assert "ValidationError" in caplog.text
    assert "int_parsing" in caplog.text
    assert "private CV" not in caplog.text
    assert "api key" not in caplog.text
    caplog.clear()
    log_ai_failure("cv_parse", RuntimeError("secret provider body"))
    assert "RuntimeError" in caplog.text
    assert "secret provider body" not in caplog.text


def test_provider_quota_preserves_retry_header_and_hides_body():
    class ClientError(Exception):
        code = 429
    with pytest.raises(HTTPException) as caught:
        raise_provider_limit(ClientError("secret key and provider response"))
    assert caught.value.status_code == 429
    assert caught.value.headers["Retry-After"] == "60"
    assert caught.value.detail["code"] == "AI_PROVIDER_RATE_LIMIT"
    assert "secret" not in str(caught.value.detail)


def test_nonquota_errors_are_not_reclassified():
    assert raise_provider_limit(ValueError("bad schema")) is None


def test_document_error_preserves_quota_metadata():
    from src.api.routes.documents import _processing_http_error
    from src.services.document_processing_pipeline import _as_processing_error
    error = HTTPException(429, {"code": "AI_PROVIDER_RATE_LIMIT", "message": "Retry later"},
                          headers={"Retry-After": "60"})
    converted = _processing_http_error(_as_processing_error(error))
    assert converted.detail == error.detail
    assert converted.status_code == 429
    assert converted.headers == error.headers
