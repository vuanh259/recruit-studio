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
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from langsmith import tracing_context
from starlette.responses import JSONResponse

from src.config import get_settings
from src.services.ai_diagnostics import raise_provider_limit
from src.services.async_worker import run_sync_workflow
from src.services.matching_facts import source_date_ranges


@dataclass
class RequestBudget:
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
    # Mutate the shared object: sync dependencies run in a copied thread context.
    budget = request_budget.get()
    if budget is not None:
        budget.identity = "user:" + str(user_id)


def _key(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


@contextmanager
def _state():
    conn = None
    try:
        path = Path(get_settings().security_state_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(path, timeout=0.25, isolation_level=None)
        conn.execute("CREATE TABLE IF NOT EXISTS counters (key TEXT, window INTEGER, "
                     "used INTEGER NOT NULL, PRIMARY KEY(key,window))")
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


def _consume(conn, key: str, window: int, amount: int, limit: int) -> None:
    key = _key(key)
    row = conn.execute("SELECT used FROM counters WHERE key=? AND window=?", (key, window)).fetchone()
    if (row[0] if row else 0) + amount > limit:
        raise HTTPException(429, "Request/AI quota exceeded; retry later", headers={"Retry-After": "60"})
    conn.execute("INSERT INTO counters VALUES (?,?,?) ON CONFLICT(key,window) "
                 "DO UPDATE SET used=used+excluded.used", (key, window, amount))


def acquire_lease(kind: str, maximum: int, duration: float, *, chars: int | None = None) -> str:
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
            _consume(conn, "ai-calls:" + identity, window, 1, settings.ai_calls_per_hour)
            _consume(conn, "ai-chars:" + identity, window, chars, settings.ai_chars_per_hour)
            _consume(conn, "ai-global", window, 1, settings.ai_global_calls_per_hour)
        conn.execute("INSERT INTO leases VALUES (?,?,?)", (lease, kind, time.time() + duration))
        if chars is not None and budget is not None:
            budget.calls += 1
    return lease


def release_lease(lease: str) -> None:
    with _state() as conn:
        conn.execute("DELETE FROM leases WHERE id=?", (lease,))


def _admit_api(ip: str, token: str) -> str:
    settings = get_settings()
    with _state() as conn:
        window = int(time.time()) // 60 * 60
        _consume(conn, "api-ip:" + ip, window, 1, settings.api_requests_per_minute)
        if token:
            _consume(conn, "api-token:" + token, window, 1, settings.api_requests_per_minute)
    return acquire_lease("api", settings.api_max_concurrent,
                         settings.api_body_timeout_seconds +
                         settings.llm_timeout_seconds * (settings.llm_max_retries + 1) + 300)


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


def _prepare(value):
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
        return value if getattr(value, "type", "") == "system" else value.model_copy(
            update={"content": _prepare(value.content)})
    raise HTTPException(422, "Unsupported AI input type")


def _input_chars(value) -> int:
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

    def __init__(self, provider):
        self._provider = provider

    def __getattr__(self, name):
        return getattr(self._provider, name)

    def with_structured_output(self, *args, **kwargs):
        return GuardedProvider(self._provider.with_structured_output(*args, **kwargs))

    def _begin(self, value):
        settings = get_settings()
        chars = _input_chars(value)
        if chars > settings.ai_input_max_chars:
            raise HTTPException(413, "AI input exceeds configured character budget")
        value = _prepare(value)
        # SDK retries are finite; leases expire after the entire retry window.
        lease = acquire_lease("ai", settings.ai_max_concurrent,
                              settings.llm_timeout_seconds * (settings.llm_max_retries + 1) + 60, chars=chars)
        return value, lease

    def _sync(self, method, value, *args, **kwargs):
        value, lease = self._begin(value)
        try:
            with tracing_context(enabled=get_settings().ai_tracing_enabled):
                return getattr(self._provider, method)(value, *args, **kwargs)
        except Exception as exc:
            raise_provider_limit(exc)
            raise
        finally:
            release_lease(lease)

    async def _async(self, method, value, *args, **kwargs):
        value, lease = await run_sync_workflow(
            self._begin, value, cancellation_cleanup=lambda result: release_lease(result[1]),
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

    def invoke(self, value, *args, **kwargs):
        return self._sync("invoke", value, *args, **kwargs)

    async def ainvoke(self, value, *args, **kwargs):
        return await self._async("ainvoke", value, *args, **kwargs)

    def embed_query(self, value, *args, **kwargs):
        return self._sync("embed_query", value, *args, **kwargs)

    def embed_documents(self, value, *args, **kwargs):
        return self._sync("embed_documents", value, *args, **kwargs)

    async def aembed_query(self, value, *args, **kwargs):
        return await self._async("aembed_query", value, *args, **kwargs)

    async def aembed_documents(self, value, *args, **kwargs):
        return await self._async("aembed_documents", value, *args, **kwargs)


class SecurityLimitsMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        settings = get_settings()
        headers = dict(scope.get("headers", []))
        # Do not trust attacker-supplied X-Forwarded-For. Configure the ASGI proxy separately.
        ip = (scope.get("client") or ("unknown", 0))[0]
        token = headers.get(b"authorization", b"").decode("latin1")
        identity = "token:" + _key(token) if token else "ip:" + ip
        context = request_budget.set(RequestBudget(identity))
        lease = None
        response_started = False
        try:
            lease = await run_sync_workflow(_admit_api, ip, token, cancellation_cleanup=release_lease)
            raw_length = headers.get(b"content-length")
            if raw_length is not None:
                if not raw_length.isdigit():
                    raise HTTPException(400, "Invalid Content-Length")
                if int(raw_length) > settings.api_body_max_bytes:
                    raise HTTPException(413, "Request body too large")
            # Bound bytes even when Content-Length is absent or forged. Buffer once for replay.
            body = bytearray()
            async def read_body():
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        raise HTTPException(400, "Client disconnected")
                    body.extend(message.get("body", b""))
                    if len(body) > settings.api_body_max_bytes:
                        raise HTTPException(413, "Request body too large")
                    if not message.get("more_body", False):
                        return
            try:
                await asyncio.wait_for(read_body(), settings.api_body_timeout_seconds)
            except TimeoutError as exc:
                raise HTTPException(408, "Request body timeout") from exc
            replayed = False
            async def replay():
                nonlocal replayed
                if not replayed:
                    replayed = True
                    return {"type": "http.request", "body": bytes(body), "more_body": False}
                return await receive()
            async def secure_send(message):
                nonlocal response_started
                if message["type"] == "http.response.start":
                    response_started = True
                    message["headers"] = list(message.get("headers", [])) + [
                        (b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff")]
                await send(message)
            await self.app(scope, replay, secure_send)
        except HTTPException as exc:
            if response_started:
                raise
            response = JSONResponse({"detail": exc.detail}, status_code=exc.status_code,
                                    headers={**(exc.headers or {}), "Cache-Control": "no-store",
                                             "X-Content-Type-Options": "nosniff"})
            await response(scope, receive, send)
        finally:
            try:
                if lease is not None:
                    await run_sync_workflow(release_lease, lease)
            finally:
                request_budget.reset(context)
