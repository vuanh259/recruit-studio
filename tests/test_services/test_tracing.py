from contextlib import contextmanager

import langsmith
import pytest

from src.core.tracing import (
    describe_error,
    redact_text,
    sanitize_inputs,
    sanitize_outputs,
    trace_backend,
    trace_stage,
)


def test_trace_inputs_never_include_document_or_connection_content():
    secret_cv = b"Name: Candidate; email@example.com; secret CV body"
    inputs = sanitize_inputs({
        "conn": object(),
        "application_id": "application-1",
        "content": secret_cv,
        "prompt": "do not upload this prompt",
        "seeds": [{"cv_context": "private"}],
    })

    assert inputs == {
        "application_id": "application-1",
        "content_bytes": len(secret_cv),
        "seeds_count": 1,
    }
    assert "email@example.com" not in repr(inputs)
    assert "do not upload" not in repr(inputs)


def test_trace_outputs_only_include_operational_summary():
    output = {
        "status": "COMPLETED",
        "reused": False,
        "screening": {"explanation": "private model response"},
    }

    assert sanitize_outputs(output) == {
        "result_type": "dict",
        "status": "COMPLETED",
        "reused": False,
        "field_count": 3,
    }


def test_trace_decorator_preserves_behavior_without_credentials(monkeypatch):
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)

    @trace_backend("test.noop")
    def add(left, right):
        return left + right

    assert add(2, 3) == 5


def test_trace_stage_preserves_behavior_without_credentials(monkeypatch):
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)

    with trace_stage("screening.test", inputs={"application_id": "app-1"}) as span:
        result = span.set_output({"status": "COMPLETED"})

    assert result == {"status": "COMPLETED"}


def test_describe_error_exposes_actionable_fields_without_pii():
    class ProviderError(RuntimeError):
        code = "AI_TIMEOUT"
        status_code = 503

    try:
        try:
            raise ValueError("provider rejected candidate@example.com")
        except ValueError as cause:
            raise ProviderError("timeout for +84 912 345 678") from cause
    except ProviderError as exc:
        details = describe_error(exc, stage="screening.generate_llm_explanation")

    assert details == {
        "status": "failed",
        "error_code": "AI_TIMEOUT",
        "error_type": "ProviderError",
        "error_message": "timeout for [REDACTED_PHONE]",
        "retryable": True,
        "failed_stage": "screening.generate_llm_explanation",
        "status_code": 503,
        "root_cause_type": "ValueError",
        "root_cause_message": "provider rejected [REDACTED_EMAIL]",
    }


def test_opt_in_content_preview_is_bounded_and_redacted(monkeypatch):
    monkeypatch.setenv("TRACE_CAPTURE_CONTENT", "true")
    text = "Candidate candidate@example.com phone +84 912 345 678 " + "x" * 600

    inputs = sanitize_inputs({"text": text})

    assert inputs["text_characters"] == len(text)
    assert "candidate@example.com" not in inputs["text_preview"]
    assert "+84 912 345 678" not in inputs["text_preview"]
    assert len(inputs["text_preview"]) <= 500


def test_redact_text_masks_secret_assignments():
    assert redact_text("api_key=super-secret") == "api_key=[REDACTED_SECRET]"


def test_llm_stage_includes_model_identity(monkeypatch):
    recorded = {}

    class FakeRun:
        metadata = {}

        def end(self, **kwargs):
            recorded.update(kwargs)

    @contextmanager
    def fake_trace(*args, **kwargs):
        recorded["metadata"] = kwargs["metadata"]
        run = FakeRun()
        run.metadata = dict(kwargs["metadata"])
        yield run

    monkeypatch.setenv("LANGSMITH_API_KEY", "lsv2_test-key")
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("MODEL_NAME", "gpt-test")
    monkeypatch.setattr(langsmith, "trace", fake_trace)

    with trace_stage("interview.generate_questions", run_type="llm"):
        pass

    assert recorded["metadata"]["provider"] == "openai"
    assert recorded["metadata"]["model"] == "gpt-test"



def test_trace_stage_records_structured_failure(monkeypatch):
    recorded = {}

    class FakeRun:
        metadata = {}

        def end(self, **kwargs):
            recorded.update(kwargs)

    @contextmanager
    def fake_trace(*args, **kwargs):
        recorded["name"] = args[0]
        recorded["inputs"] = kwargs["inputs"]
        recorded["metadata"] = kwargs["metadata"]
        run = FakeRun()
        run.metadata = dict(kwargs["metadata"])
        recorded["run"] = run
        yield run

    monkeypatch.setenv("LANGSMITH_API_KEY", "lsv2_test-key")
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setattr(langsmith, "trace", fake_trace)

    with pytest.raises(RuntimeError, match="provider failed"):
        with trace_stage(
            "screening.generate_llm_explanation",
            inputs={"application_id": "app-1", "prompt": "private prompt"},
        ):
            raise RuntimeError("provider failed")

    assert recorded["name"] == "screening.generate_llm_explanation"
    assert recorded["inputs"] == {"application_id": "app-1"}
    assert recorded["metadata"]["application_id"] == "app-1"
    assert recorded["run"].metadata["failed_stage"] == "screening.generate_llm_explanation"
    assert recorded["run"].metadata["error_type"] == "RuntimeError"
    assert recorded["outputs"]["status"] == "failed"
