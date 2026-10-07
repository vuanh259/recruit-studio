"""Transport-only normalization and bounded provider retry, never score repair."""
import asyncio
import random
import re
from time import monotonic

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


class ProviderPacer:
    """One sequential gate shared by direct calls and both structured parsers."""
    def __init__(self, interval=0, retries=0, backoff=30, max_backoff=120, jitter=1):
        self.interval = interval
        self.retries = retries
        self.backoff = backoff
        self.max_backoff = max_backoff
        self.jitter = jitter
        self.last_started = None
        self.events = []

    async def invoke(self, callable_, messages):
        for attempt in range(self.retries + 1):
            if self.last_started is not None:
                delay = self.interval - (monotonic() - self.last_started)
                if delay > 0:
                    await asyncio.sleep(delay)
            self.last_started = monotonic()
            event = {"attempt": attempt + 1, "error_type": None, "backoff_seconds": 0}
            self.events.append(event)
            try:
                return await callable_(messages)
            except Exception as exc:
                event["error_type"] = type(exc).__name__
                if attempt >= self.retries or not transient_error(exc):
                    raise
                delay = min(self.max_backoff, self.backoff * 2 ** attempt) + random.uniform(0, self.jitter)
                event["backoff_seconds"] = round(delay, 3)
                await asyncio.sleep(delay)


class PacedLLM:
    def __init__(self, llm, pacer):
        self.llm = llm
        self.pacer = pacer

    def with_structured_output(self, schema):
        return PacedLLM(self.llm.with_structured_output(schema), self.pacer)

    async def ainvoke(self, messages):
        return await self.pacer.invoke(self.llm.ainvoke, messages)
