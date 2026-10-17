"""Bounded API/provider access; SQLite coordinates workers on a single host.

No prompts, raw bearer tokens, IP addresses or provider responses are persisted.
This is not a distributed rate limiter or a currency billing guarantee.
"""

import asyncio
import hashlib
import re
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from langsmith import tracing_context
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.config import Settings, get_settings
from src.services.ai_diagnostics import raise_provider_limit
from src.services.async_worker import run_sync_workflow
from src.services.matching_facts import source_date_ranges


@dataclass
class RequestBudget:
    """Mutable call budget shared by one request and its thread contexts."""

    identity: str
    calls: int = 0


request_budget: ContextVar[RequestBudget | None] = ContextVar("request_budget", default=None)
_benchmark_hourly_exemption: ContextVar[bool] = ContextVar("benchmark_hourly_exemption", default=False)


@contextmanager
def benchmark_hourly_exemption() -> Iterator[None]:
    """Trust only a CLI context; bypass hourly counters, not HTTP or per-call safeguards."""
    if request_budget.get() is not None:
        raise ValueError("Benchmark quota overrides are not permitted inside HTTP requests")
    token = _benchmark_hourly_exemption.set(True)
    try:
        yield
    finally:
        _benchmark_hourly_exemption.reset(token)


def bind_ai_user(user_id: str) -> None:
    """Replace the anonymous budget identity after authenticating the request."""
    # Mutate the shared object: sync dependencies run in a copied thread context.
    budget = request_budget.get()
    if budget is not None:
        budget.identity = "user:" + str(user_id)


def _key(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


@contextmanager
def _state() -> Iterator[sqlite3.Connection]:
    conn = None
    try:
        path = Path(get_settings().security_state_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(path, timeout=0.25, isolation_level=None)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS counters (key TEXT, window INTEGER, "
            "used INTEGER NOT NULL, PRIMARY KEY(key,window))"
        )
        conn.execute("CREATE TABLE IF NOT EXISTS leases (id TEXT PRIMARY KEY, kind TEXT, expires REAL)")
        conn.execute("CREATE INDEX IF NOT EXISTS counters_expiry ON counters(window)")
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("DELETE FROM counters WHERE window < ?", (int(time.time()) - 7200,))
        conn.execute("DELETE FROM leases WHERE expires < ?", (time.time(),))
        yield conn
        conn.commit()
    except (sqlite3.Error, OSError) as exc:
        raise HTTPException(503, "Security limits temporarily unavailable") from exc
    finally:
        if conn is not None:
            conn.close()  # Rolls back an uncommitted transaction, including 429 paths.


@dataclass(frozen=True)
class _QuotaCharge:
    key: str
    window: int
    amount: int
    limit: int


def _consume(conn: sqlite3.Connection, charge: _QuotaCharge) -> None:
    key = _key(charge.key)
    row = conn.execute("SELECT used FROM counters WHERE key=? AND window=?", (key, charge.window)).fetchone()
    if (row[0] if row else 0) + charge.amount > charge.limit:
        raise HTTPException(429, "Request/AI quota exceeded; retry later", headers={"Retry-After": "60"})
    conn.execute(
        "INSERT INTO counters VALUES (?,?,?) ON CONFLICT(key,window) DO UPDATE SET used=used+excluded.used",
        (key, charge.window, charge.amount),
    )


def acquire_lease(kind: str, maximum: int, duration: float, *, chars: int | None = None) -> str:
    """Reserve shared capacity; preserve the existing keyword-only quota API."""
    settings = get_settings()
    budget = request_budget.get()
    lease = uuid4().hex
    with _state() as conn:
        if chars is not None and budget is not None and budget.calls >= settings.ai_calls_per_request:
            raise HTTPException(429, "AI request call budget exceeded")
        count = conn.execute("SELECT count(*) FROM leases WHERE kind=?", (kind,)).fetchone()[0]
        if count >= maximum:
            raise HTTPException(429, "Processing capacity reached; retry later", headers={"Retry-After": "5"})
        if chars is not None and not (_benchmark_hourly_exemption.get() and budget is None):
            identity = budget.identity if budget else "background"
            window = int(time.time()) // 3600 * 3600
            _consume(conn, _QuotaCharge("ai-calls:" + identity, window, 1, settings.ai_calls_per_hour))
            _consume(conn, _QuotaCharge("ai-chars:" + identity, window, chars, settings.ai_chars_per_hour))
            _consume(conn, _QuotaCharge("ai-global", window, 1, settings.ai_global_calls_per_hour))
        conn.execute("INSERT INTO leases VALUES (?,?,?)", (lease, kind, time.time() + duration))
        if chars is not None and budget is not None:
            budget.calls += 1
    return lease


def release_lease(lease: str) -> None:
    """Release a capacity reservation without resetting its consumed quotas."""
    with _state() as conn:
        conn.execute("DELETE FROM leases WHERE id=?", (lease,))


def _admit_api(ip: str, token: str) -> str:
    settings = get_settings()
    with _state() as conn:
        window = int(time.time()) // 60 * 60
        _consume(conn, _QuotaCharge("api-ip:" + ip, window, 1, settings.api_requests_per_minute))
        if token:
            _consume(conn, _QuotaCharge("api-token:" + token, window, 1, settings.api_requests_per_minute))
    return acquire_lease(
        "api",
        settings.api_max_concurrent,
        settings.api_body_timeout_seconds + settings.llm_timeout_seconds * (settings.llm_max_retries + 1) + 300,
    )


def contact_number_matches(text: str) -> list[re.Match[str]]:
    """Share contact detection with identity restoration, excluding validated date ranges."""
    shadow = list(text)
    for start, end, _, _ in source_date_ranges(text):
        prefix = text[text.rfind("\n", 0, start) + 1:start].rsplit(";", 1)[-1]
        if re.search(r"(?:phone|mobile|tel|telephone|điện thoại|sđt|cccd|cmnd|passport|id|dob|"
                     r"date of birth|ngày sinh)\s*[:：=]", prefix, re.I):
            continue  # Explicitly labelled personal data must still be redacted.
        shadow[start:end] = "#" * (end - start)
    return [match for match in re.finditer(r"(?<!\w)\+?\d[\d ()-]{8,}\d(?!\w)", "".join(shadow))
            if sum(char.isdigit() for char in match[0]) >= 10]


def redact_contacts(text: str) -> str:
    """Best effort contact minimization, NOT anonymization of a whole CV."""
    text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL]", text)
    parts, offset = [], 0
    for match in contact_number_matches(text):
        parts.extend((text[offset:match.start()], "[PHONE_OR_ID]"))
        offset = match.end()
    text = "".join([*parts, text[offset:]])
    text = re.sub(r"(?im)^(?:date of birth|dob|ngày sinh|address|địa chỉ|passport|cccd|cmnd)\s*[:：].*$",
                  "[PERSONAL_DETAIL]", text)
    return text


def _prepare(value: Any) -> Any:
    if isinstance(value, str):
        return redact_contacts(value) if get_settings().ai_redact_contacts else value
    if isinstance(value, list):
        return [_prepare(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_prepare(item) for item in value)
    if isinstance(value, dict):
        return {key: _prepare(item) for key, item in value.items()}
    if value is None or isinstance(value, (int, float, bool)):
        return value
    if hasattr(value, "content") and hasattr(value, "model_copy"):
        # System prompts are trusted application instructions; don't transform them.
        return (
            value
            if getattr(value, "type", "") == "system"
            else value.model_copy(update={"content": _prepare(value.content)})
        )
    raise HTTPException(422, "Unsupported AI input type")


def _input_chars(value: Any) -> int:
    if isinstance(value, str):
        return len(value)
    if isinstance(value, (list, tuple)):
        return sum(_input_chars(item) for item in value)
    if isinstance(value, dict):
        return sum(len(str(key)) + _input_chars(item) for key, item in value.items())
    if hasattr(value, "content"):
        return _input_chars(value.content)
    if value is None or isinstance(value, (int, float, bool)):
        return len(str(value))
    raise HTTPException(422, "Unsupported AI input type")


class GuardedProvider:
    """Wrap raw/structured chat and embedding calls without changing their output."""

    def __init__(self, provider: Any) -> None:
        self._provider = provider

    def __getattr__(self, name: str) -> Any:
        return getattr(self._provider, name)

    def with_structured_output(self, *args: Any, **kwargs: Any) -> "GuardedProvider":
        """Wrap the SDK's structured-output adapter with the same safeguards."""
        return GuardedProvider(self._provider.with_structured_output(*args, **kwargs))

    def _begin(self, value: Any) -> tuple[Any, str]:
        settings = get_settings()
        chars = _input_chars(value)
        if chars > settings.ai_input_max_chars:
            raise HTTPException(413, "AI input exceeds configured character budget")
        value = _prepare(value)
        # SDK retries are finite; leases expire after the entire retry window.
        lease = acquire_lease(
            "ai",
            settings.ai_max_concurrent,
            settings.llm_timeout_seconds * (settings.llm_max_retries + 1) + 60,
            chars=chars,
        )
        return value, lease

    def _sync(self, method: str, value: Any, *args: Any, **kwargs: Any) -> Any:
        value, lease = self._begin(value)
        try:
            with tracing_context(enabled=get_settings().ai_tracing_enabled):
                return getattr(self._provider, method)(value, *args, **kwargs)
        except Exception as exc:
            raise_provider_limit(exc)
            raise
        finally:
            release_lease(lease)

    async def _async(self, method: str, value: Any, *args: Any, **kwargs: Any) -> Any:
        value, lease = await run_sync_workflow(
            self._begin,
            value,
            cancellation_cleanup=lambda result: release_lease(result[1]),
        )
        try:
            settings = get_settings()
            with tracing_context(enabled=settings.ai_tracing_enabled):
                return await asyncio.wait_for(
                    getattr(self._provider, method)(value, *args, **kwargs),
                    timeout=settings.llm_timeout_seconds * (settings.llm_max_retries + 1),
                )
        except Exception as exc:
            raise_provider_limit(exc)
            raise
        finally:
            await run_sync_workflow(release_lease, lease)

    def invoke(self, value: Any, *args: Any, **kwargs: Any) -> Any:
        """Call synchronous chat with the provider's unchanged SDK arguments."""
        return self._sync("invoke", value, *args, **kwargs)

    async def ainvoke(self, value: Any, *args: Any, **kwargs: Any) -> Any:
        """Call asynchronous chat with timeout and capacity cleanup."""
        return await self._async("ainvoke", value, *args, **kwargs)

    def embed_query(self, value: Any, *args: Any, **kwargs: Any) -> Any:
        """Embed one query synchronously through the shared AI guard."""
        return self._sync("embed_query", value, *args, **kwargs)

    def embed_documents(self, value: Any, *args: Any, **kwargs: Any) -> Any:
        """Embed documents synchronously through the shared AI guard."""
        return self._sync("embed_documents", value, *args, **kwargs)

    async def aembed_query(self, value: Any, *args: Any, **kwargs: Any) -> Any:
        """Embed one query asynchronously through the shared AI guard."""
        return await self._async("aembed_query", value, *args, **kwargs)

    async def aembed_documents(self, value: Any, *args: Any, **kwargs: Any) -> Any:
        """Embed documents asynchronously through the shared AI guard."""
        return await self._async("aembed_documents", value, *args, **kwargs)


@dataclass
class _ApiExchange:
    scope: Scope
    receive: Receive
    send: Send
    headers: dict[bytes, bytes] = field(default_factory=dict, init=False)
    body: bytearray = field(default_factory=bytearray, init=False)
    replayed: bool = field(default=False, init=False)
    response_started: bool = field(default=False, init=False)

    async def read_body(self, maximum: int) -> None:
        """Buffer bounded bytes before replaying the request to the application."""
        while True:
            message = await self.receive()
            if message["type"] == "http.disconnect":
                raise HTTPException(400, "Client disconnected")
            self.body.extend(message.get("body", b""))
            if len(self.body) > maximum:
                raise HTTPException(413, "Request body too large")
            if not message.get("more_body", False):
                return

    async def replay(self) -> Message:
        """Replay the buffered body once, then delegate to the original receiver."""
        if not self.replayed:
            self.replayed = True
            return {"type": "http.request", "body": bytes(self.body), "more_body": False}
        return await self.receive()

    async def secure_send(self, message: Message) -> None:
        """Attach response security headers and remember when output starts."""
        if message["type"] == "http.response.start":
            self.response_started = True
            message["headers"] = list(message.get("headers", [])) + [
                (b"cache-control", b"no-store"),
                (b"x-content-type-options", b"nosniff"),
            ]
        await self.send(message)

    async def reject(self, exc: HTTPException) -> None:
        """Return the existing non-reflecting HTTP error contract."""
        response = JSONResponse(
            {"detail": exc.detail},
            status_code=exc.status_code,
            headers={**(exc.headers or {}), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        )
        await response(self.scope, self.receive, self.send)


def _validate_content_length(headers: dict[bytes, bytes], maximum: int) -> None:
    raw_length = headers.get(b"content-length")
    if raw_length is not None:
        if not raw_length.isdigit():
            raise HTTPException(400, "Invalid Content-Length")
        if int(raw_length) > maximum:
            raise HTTPException(413, "Request body too large")


class SecurityLimitsMiddleware:
    """Bound API admission and request buffering without blocking the event loop."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def _dispatch(self, request: _ApiExchange, settings: Settings) -> None:
        _validate_content_length(request.headers, settings.api_body_max_bytes)
        try:
            await asyncio.wait_for(request.read_body(settings.api_body_max_bytes), settings.api_body_timeout_seconds)
        except TimeoutError as exc:
            raise HTTPException(408, "Request body timeout") from exc
        await self.app(request.scope, request.replay, request.secure_send)

    async def _serve_api(self, request: _ApiExchange, identity: tuple[str, str], settings: Settings) -> None:
        lease = None
        try:
            lease = await run_sync_workflow(_admit_api, *identity, cancellation_cleanup=release_lease)
            await self._dispatch(request, settings)
        except HTTPException as exc:
            if request.response_started:
                raise
            await request.reject(exc)
        finally:
            if lease is not None:
                await run_sync_workflow(release_lease, lease)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Apply limits only to HTTP API traffic; preserve the ASGI interface."""
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        settings = get_settings()
        headers = dict(scope.get("headers", []))
        # Do not trust attacker-supplied X-Forwarded-For. Configure the ASGI proxy separately.
        ip = (scope.get("client") or ("unknown", 0))[0]
        token = headers.get(b"authorization", b"").decode("latin1")
        identity = "token:" + _key(token) if token else "ip:" + ip
        context = request_budget.set(RequestBudget(identity))
        try:
            exchange = _ApiExchange(scope, receive, send)
            exchange.headers = headers
            await self._serve_api(exchange, (ip, token), settings)
        finally:
            request_budget.reset(context)
