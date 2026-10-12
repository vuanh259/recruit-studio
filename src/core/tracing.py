"""Privacy-safe backend tracing for Recruit Studio.

LangSmith traces are intentionally developer-only. Raw CV/JD text, prompts,
model responses, database connections, and file bytes are never serialized by
the custom spans in this module.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Mapping
from contextlib import contextmanager
from functools import wraps
from time import perf_counter
from typing import Any, TypeVar

from dotenv import load_dotenv

load_dotenv(override=False)

F = TypeVar("F", bound=Callable[..., Any])

_SAFE_SCALARS = {
    "application_id",
    "resume_id",
    "jd_id",
    "job_id",
    "run_key",
    "embed",
    "force",
    "use_embeddings",
    "enhance_with_llm",
    "semantic_threshold",
    "source_type",
    "structured_cv_id",
    "structured_jd_id",
    "workflow",
    "stage",
    "attempt",
    "model",
    "provider",
}
_PLACEHOLDERS = ("your-", "replace-", "<get-", "...")
_RETRYABLE_ERROR_CODES = {
    "AI_CAPACITY_EXCEEDED",
    "AI_CONCURRENCY_LIMIT",
    "AI_PROVIDER_ERROR",
    "AI_RATE_LIMITED",
    "AI_TIMEOUT",
    "DATABASE_BUSY",
    "PARSER_TIMEOUT",
    "PROCESSING_IN_PROGRESS",
}
_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\s().-]*){8,15}(?!\w)")
_SECRET_RE = re.compile(
    r"(?i)\b(api[_-]?key|authorization|password|secret|token)\b\s*[:=]\s*[^\s,;]+"
)


def _valid_api_key(value: str) -> bool:
    value = value.strip()
    return bool(value) and not any(marker in value.lower() for marker in _PLACEHOLDERS)


def _promote_legacy_environment() -> None:
    """Support the repository's old LANGCHAIN_* names during migration."""
    aliases = {
        "LANGSMITH_API_KEY": "LANGCHAIN_API_KEY",
        "LANGSMITH_PROJECT": "LANGCHAIN_PROJECT",
        "LANGSMITH_TRACING": "LANGCHAIN_TRACING_V2",
        "LANGSMITH_TRACING_V2": "LANGCHAIN_TRACING_V2",
    }
    for current, legacy in aliases.items():
        if not os.getenv(current) and os.getenv(legacy):
            os.environ[current] = os.environ[legacy]

    # LangChain model calls become child spans automatically. Keep their prompt
    # and response bodies hidden unless the team explicitly opts in.
    if os.getenv("TRACE_CAPTURE_CONTENT", "false").strip().lower() != "true":
        os.environ["LANGSMITH_HIDE_INPUTS"] = "true"
        os.environ["LANGSMITH_HIDE_OUTPUTS"] = "true"

    # A checked-in placeholder must never trigger background upload attempts.
    if not _valid_api_key(os.getenv("LANGSMITH_API_KEY", "")):
        os.environ["LANGSMITH_TRACING"] = "false"
        os.environ["LANGSMITH_TRACING_V2"] = "false"


_promote_legacy_environment()


def tracing_enabled() -> bool:
    flag = os.getenv("LANGSMITH_TRACING", os.getenv("LANGSMITH_TRACING_V2", "false"))
    key = os.getenv("LANGSMITH_API_KEY", "").strip()
    return flag.strip().lower() in {"1", "true", "yes", "on"} and _valid_api_key(key)


def _safe_value(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(value)[:100]


def _capture_content() -> bool:
    return os.getenv("TRACE_CAPTURE_CONTENT", "false").strip().lower() in {"1", "true", "yes", "on"}


def _runtime_metadata(run_type: str) -> dict[str, Any]:
    """Attach provider/model identity without importing application config here."""
    if run_type == "llm":
        provider = os.getenv("AI_PROVIDER", "openai").strip().lower()
        model = (
            os.getenv("MODEL_NAME")
            or (os.getenv("GOOGLE_MODEL") if provider == "google" else os.getenv("OPENAI_MODEL"))
        )
        return {"provider": provider, "model": model or "not-configured"}
    if run_type == "embedding":
        provider = os.getenv("EMBEDDING_PROVIDER", os.getenv("AI_PROVIDER", "openai")).strip().lower()
        model = os.getenv("EMBEDDING_MODEL") or (
            os.getenv("GOOGLE_EMBEDDING_MODEL") if provider == "google" else os.getenv("OPENAI_EMBEDDING_MODEL")
        )
        return {"provider": provider, "model": model or "not-configured"}
    return {}


def redact_text(value: str, *, limit: int = 500) -> str:
    """Return a bounded diagnostic preview with common PII and secrets removed."""
    redacted = _EMAIL_RE.sub("[REDACTED_EMAIL]", value)
    redacted = _PHONE_RE.sub("[REDACTED_PHONE]", redacted)
    redacted = _SECRET_RE.sub(lambda match: f"{match.group(1)}=[REDACTED_SECRET]", redacted)
    return redacted[:limit]


def describe_error(exc: BaseException, *, stage: str | None = None) -> dict[str, Any]:
    """Build a stable, filterable error payload for LangSmith metadata."""
    code = str(getattr(exc, "code", "") or type(exc).__name__).upper()
    status_code = getattr(exc, "status_code", None)
    cause = exc.__cause__ or exc.__context__
    details: dict[str, Any] = {
        "status": "failed",
        "error_code": code[:100],
        "error_type": type(exc).__name__,
        "error_message": redact_text(str(exc), limit=300),
        "retryable": code in _RETRYABLE_ERROR_CODES or status_code in {408, 429, 502, 503, 504},
    }
    if stage:
        details["failed_stage"] = stage
    if status_code is not None:
        details["status_code"] = status_code
    if cause is not None:
        details["root_cause_type"] = type(cause).__name__
        details["root_cause_message"] = redact_text(str(cause), limit=300)
    return details


def sanitize_inputs(inputs: Mapping[str, Any]) -> dict[str, Any]:
    """Return useful operational metadata without document or prompt content."""
    safe: dict[str, Any] = {}
    for key, value in inputs.items():
        if key in _SAFE_SCALARS:
            safe[key] = _safe_value(value)
        elif key == "content" and isinstance(value, (bytes, bytearray)):
            safe["content_bytes"] = len(value)
        elif key in {"chunks", "seeds", "retrieved_passages"} and value is not None:
            try:
                safe[f"{key}_count"] = len(value)
            except TypeError:
                pass
        elif key == "request":
            for field in ("use_embeddings", "enhance_with_llm", "semantic_threshold"):
                if hasattr(value, field):
                    safe[field] = _safe_value(getattr(value, field))
        elif _capture_content() and key in {"query", "text"} and isinstance(value, str):
            safe[f"{key}_preview"] = redact_text(value)
            safe[f"{key}_characters"] = len(value)
    return safe


def sanitize_outputs(output: Any) -> dict[str, Any]:
    """Summarize a result without uploading model-generated or document text."""
    if output is None:
        return {"result_type": "None"}
    summary: dict[str, Any] = {"result_type": type(output).__name__}
    if isinstance(output, Mapping):
        for key in ("status", "reused"):
            if key in output:
                summary[key] = _safe_value(output[key])
        summary["field_count"] = len(output)
    elif isinstance(output, (list, tuple, set)):
        summary["item_count"] = len(output)
    else:
        for field in ("status", "chunk_count", "embedded_chunk_count", "fit_score"):
            if hasattr(output, field):
                summary[field] = _safe_value(getattr(output, field))
    return summary


def trace_backend(name: str, *, run_type: str = "chain") -> Callable[[F], F]:
    """Decorate a backend operation; degrade to a no-op without credentials."""
    if not tracing_enabled():
        def passthrough(function: F) -> F:
            return function
        return passthrough

    try:
        from langsmith import traceable
    except ImportError:
        def passthrough(function: F) -> F:
            return function
        return passthrough

    def decorate(function: F) -> F:
        traced = traceable(
            name=name,
            run_type=run_type,
            process_inputs=sanitize_inputs,
            process_outputs=sanitize_outputs,
            metadata=_runtime_metadata(run_type),
            tags=["recruit-studio", "backend"],
            enabled=True,
        )(function)
        return wraps(function)(traced)

    return decorate


class TraceStage:
    """Mutable result handle returned by :func:`trace_stage`."""

    def __init__(self) -> None:
        self.output: Any = None

    def set_output(self, output: Any) -> Any:
        self.output = output
        return output


@contextmanager
def trace_stage(
    name: str,
    *,
    inputs: Mapping[str, Any] | None = None,
    metadata: Mapping[str, Any] | None = None,
    run_type: str = "chain",
):
    """Create a child span with consistent timing and structured failure data.

    The context is a no-op when tracing is disabled. Exceptions still propagate
    unchanged; LangSmith receives both its native traceback and filterable error
    fields such as ``error_code`` and ``failed_stage``.
    """
    handle = TraceStage()
    if not tracing_enabled():
        yield handle
        return

    try:
        from langsmith import trace
    except ImportError:
        yield handle
        return

    started = perf_counter()
    safe_inputs = sanitize_inputs(inputs or {})
    safe_metadata = {
        "workflow": name.split(".", 1)[0],
        "stage": name,
        **_runtime_metadata(run_type),
        **safe_inputs,
        **{key: _safe_value(value) for key, value in (metadata or {}).items()},
    }
    with trace(
        name,
        run_type=run_type,
        inputs=safe_inputs,
        metadata=safe_metadata,
        tags=["recruit-studio", "backend", name.split(".", 1)[0]],
    ) as run:
        try:
            yield handle
        except BaseException as exc:
            failure = describe_error(exc, stage=name)
            failure["duration_ms"] = round((perf_counter() - started) * 1000, 2)
            run.metadata.update(failure)
            run.end(outputs=failure)
            raise
        else:
            duration_ms = round((perf_counter() - started) * 1000, 2)
            run.metadata.update({"status": "completed", "duration_ms": duration_ms})
            outputs = sanitize_outputs(handle.output)
            outputs.update({"status": outputs.get("status", "completed"), "duration_ms": duration_ms})
            run.end(outputs=outputs)
