"""Transport-only normalization and bounded provider retry, never score repair."""
import asyncio
import random
import re
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from time import monotonic
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from src.models.matching import MatchAnalysisResponse


def decode_response(response):
    if not isinstance(response, str):
        return MatchAnalysisResponse.model_validate(response), False
    text = response.strip()
    fence = re.fullmatch(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL | re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()
    # No regex JSON extraction, no field/type correction or invented defaults.
    return MatchAnalysisResponse.model_validate_json(text), bool(fence)


def transient_error(exc):
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        if isinstance(exc, (TimeoutError, ConnectionError)):
            return True
        if "ratelimit" in type(exc).__name__.casefold() or "resourceexhausted" in type(exc).__name__.casefold():
            return True
        status = getattr(exc, "status_code", None)
        if status is None:
            status = getattr(exc, "code", None)
        if isinstance(status, int) and status in (429, 500, 502, 503, 504):
            return True
        exc = exc.__cause__ or exc.__context__
    return False


class PacerOptions(BaseModel):
    """Transport retry settings; one owner avoids nested SDK retries."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
    interval: float = Field(default=0, ge=0)
    retries: int = Field(default=0, ge=0)
    backoff: float = Field(default=30, ge=0)
    max_backoff: float = Field(default=120, ge=0)
    jitter: float = Field(default=1, ge=0)
    gate: Any = None


class ProviderPacer:
    """One sequential gate shared by direct calls and both structured parsers."""
    def __init__(self, **options: Any) -> None:
        settings = PacerOptions(**options)
        self.interval = settings.interval
        self.retries = settings.retries
        self.backoff = settings.backoff
        self.max_backoff = settings.max_backoff
        self.jitter = settings.jitter
        self.gate = settings.gate
        self.last_started = None
        self.events = []

    async def invoke(self, callable_: Any, messages: Any) -> Any:
        for attempt in range(self.retries + 1):
            await self._admit(messages)
            self.last_started = monotonic()
            event = {"attempt": attempt + 1, "error_type": None, "backoff_seconds": 0}
            self.events.append(event)
            try:
                return await callable_(messages)
            except Exception as exc:
                event["error_type"] = type(exc).__name__
                event["status_code"] = getattr(exc, "status_code", None)
                if attempt >= self.retries or not transient_error(exc):
                    raise
                delay = max(_retry_after(exc), min(self.max_backoff, self.backoff * 2 ** attempt))
                delay += random.uniform(0, self.jitter)
                event["backoff_seconds"] = round(delay, 3)
                await asyncio.sleep(delay)

    async def _admit(self, messages: Any) -> None:
        if self.gate is not None:
            await self.gate.acquire(messages)
        elif self.last_started is not None:
            delay = self.interval - (monotonic() - self.last_started)
            if delay > 0:
                await asyncio.sleep(delay)


def _retry_after(exc: Exception) -> float:
    current, seen, delays = exc, set(), [0.0]
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        response = getattr(current, "response", None)
        headers = getattr(current, "headers", None) or getattr(response, "headers", {}) or {}
        delays.append(_retry_after_seconds(headers.get("Retry-After", headers.get("retry-after", 0))))
        current = current.__cause__ or current.__context__
    return max(delays)


def _retry_after_seconds(value: Any) -> float:
    try:
        return max(0, float(value))
    except (TypeError, ValueError):
        try:
            date = parsedate_to_datetime(str(value))
            return max(0, (date - datetime.now(UTC)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return 0


class PacedEmbeddings:
    """Batch short skill strings so each SDK batch passes through the shared gate."""

    def __init__(self, provider: Any, pacer: ProviderPacer) -> None:
        self.provider = provider
        self.pacer = pacer

    async def aembed_documents(self, values: list[str]) -> list[list[float]]:
        vectors = []
        for batch in _embedding_batches(values):
            vectors.extend(await self.pacer.invoke(self.provider.aembed_documents, batch))
        return vectors


def _embedding_batches(values: list[str]) -> list[list[str]]:
    batches, batch, size = [], [], 0
    for value in values:
        if len(value) > 4000:
            raise ValueError("Benchmark skill embedding input exceeds the single-request budget")
        if batch and (len(batch) == 100 or size + len(value) > 4000):
            batches.append(batch)
            batch, size = [], 0
        batch.append(value)
        size += len(value)
    if batch:
        batches.append(batch)
    return batches


class PacedLLM:
    def __init__(self, llm, pacer):
        self.llm = llm
        self.pacer = pacer

    def with_structured_output(self, schema):
        return PacedLLM(self.llm.with_structured_output(schema), self.pacer)

    async def ainvoke(self, messages):
        return await self.pacer.invoke(self.llm.ainvoke, messages)
