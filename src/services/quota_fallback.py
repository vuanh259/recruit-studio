"""Retry provider capacity failures without bypassing application budgets."""
import logging

from fastapi import HTTPException


class QuotaFallbackProvider:
    def __init__(self, primary, fallback):
        self.primary = primary
        self.fallback = fallback

    def __getattr__(self, name):
        return getattr(self.primary, name)

    def with_structured_output(self, *args, **kwargs):
        return type(self)(self.primary.with_structured_output(*args, **kwargs),
                          self.fallback.with_structured_output(*args, **kwargs))

    @staticmethod
    def _eligible(exc):
        return (isinstance(exc, HTTPException) and exc.status_code == 429
                and isinstance(exc.detail, dict)
                and exc.detail.get("code") == "AI_PROVIDER_RATE_LIMIT")

    def invoke(self, value, *args, **kwargs):
        try:
            return self.primary.invoke(value, *args, **kwargs)
        except Exception as exc:
            if not self._eligible(exc):
                raise
            logging.getLogger(__name__).warning("Gemini capacity exhausted; using OpenAI fallback")
        return self.fallback.invoke(value, *args, **kwargs)

    async def ainvoke(self, value, *args, **kwargs):
        try:
            return await self.primary.ainvoke(value, *args, **kwargs)
        except Exception as exc:
            if not self._eligible(exc):
                raise
            logging.getLogger(__name__).warning("Gemini capacity exhausted; using OpenAI fallback")
        return await self.fallback.ainvoke(value, *args, **kwargs)
