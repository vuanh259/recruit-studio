from src.core.tracing import sanitize_inputs, sanitize_outputs, trace_backend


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
