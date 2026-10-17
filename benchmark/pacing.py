"""Shared per-minute request/token reservations; independent of app hourly counters."""
from __future__ import annotations

import asyncio
import json
import math
import sqlite3
import time
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class RateLimits(BaseModel):
    """Use account-specific quotas, with conservative configurable headroom."""

    rpm: int = Field(default=60, ge=1)
    tpm: int = Field(default=200_000, ge=1000)
    headroom: float = Field(default=.8, gt=0, le=1)
    output_tokens: int = Field(default=4096, ge=0)


def token_reservation(value: Any, output_tokens: int) -> int:
    """Reserve UTF-8 bytes plus output: an upper estimate, NOT billed token usage."""
    def serializable(item: Any) -> Any:
        """Preserve full message/schema text in a local, never-persisted estimate."""
        if hasattr(item, "model_dump"):
            return item.model_dump(mode="json")
        return str(item)

    text = json.dumps(value, ensure_ascii=False, default=serializable)
    return len(text.encode("utf-8")) + output_tokens + 256


class RateGate:
    """Coordinate workers and resumed sessions without storing prompts or keys."""

    def __init__(self, path: Path, limits: RateLimits) -> None:
        """Initialize a shared lane with durable request reservations, not raw input."""
        self.path, self.limits = path, limits
        self.lock = asyncio.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(path) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS requests (started REAL, tokens INTEGER)")
            conn.execute("CREATE TABLE IF NOT EXISTS pause (id INTEGER PRIMARY KEY, until REAL)")

    def reserve(self, tokens: int, now: float) -> float:
        """Atomically reserve one attempt, or return how long admission must wait."""
        rpm = max(1, math.floor(self.limits.rpm * self.limits.headroom))
        tpm = math.floor(self.limits.tpm * self.limits.headroom)
        if tokens > tpm:
            raise ValueError("Single request exceeds TPM reservation; raise --tpm/--embedding-tpm or reduce input")
        with sqlite3.connect(self.path, isolation_level=None, timeout=5) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM requests WHERE started <= ?", (now - 60,))
            rows = conn.execute("SELECT started,tokens FROM requests ORDER BY started").fetchall()
            pause = conn.execute("SELECT until FROM pause WHERE id=1").fetchone()
            delay = max(0, (pause[0] if pause else 0) - now)
            if rows:
                delay = max(delay, rows[-1][0] + 60 / rpm - now)
            if len(rows) >= rpm or sum(row[1] for row in rows) + tokens > tpm:
                delay = max(delay, rows[0][0] + 60 - now)
            if delay <= 0:
                conn.execute("INSERT INTO requests VALUES (?,?)", (now, tokens))
            conn.commit()
        return max(0, delay)

    async def acquire(self, value: Any) -> None:
        """Count every outbound attempt, including retries, under shared RPM/TPM."""
        tokens = token_reservation(value, self.limits.output_tokens)
        while True:
            async with self.lock:
                delay = await asyncio.to_thread(self.reserve, tokens, time.time())
            if delay <= 0:
                return
            await asyncio.sleep(delay + .01)

    async def cooldown(self, seconds: float) -> None:
        """Apply provider Retry-After to every worker in this lane, including resume."""
        with sqlite3.connect(self.path) as conn:
            conn.execute("INSERT INTO pause VALUES (1,?) ON CONFLICT(id) DO UPDATE "
                         "SET until=max(pause.until,excluded.until)", (time.time() + seconds,))
