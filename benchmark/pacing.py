"""Persistent benchmark pacing across key changes; never reset application quotas."""
from __future__ import annotations

import asyncio
import hashlib
import sqlite3
from pathlib import Path
from time import time
from typing import Any

from pydantic import BaseModel, Field


class RatePolicy(BaseModel):
    """Conservative limits for sequential two-project Gemini evaluation."""

    state_path: Path
    interval: float = Field(default=20, ge=20)
    per_minute: int = Field(default=14, ge=1, le=14)
    per_hour: int = Field(default=300, ge=1, le=300)


class BenchmarkRateGate:
    """Reserve every LLM/embedding/retry slot atomically and persist across processes."""

    def __init__(self, policy: RatePolicy, settings: Any) -> None:
        self.policy = policy
        self.settings = settings
        policy.state_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(policy.state_path) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS requests (started REAL NOT NULL)")

    async def acquire(self, value: Any) -> None:
        """Wait without holding a DB lock; SDK retries must be disabled by the caller."""
        while True:
            delay = self._reserve(value)
            if delay <= 0:
                return
            print(f"AI pacing: waiting {min(delay, 30):.0f}s (spacing/quota; no key exposed)", flush=True)
            await asyncio.sleep(min(delay, 30))

    def _reserve(self, value: Any) -> float:
        now = time()
        with sqlite3.connect(self.policy.state_path, timeout=5) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM requests WHERE started <= ?", (now - 3600,))
            starts = [row[0] for row in conn.execute("SELECT started FROM requests ORDER BY started")]
            delay = max(self._own_delay(starts, now), self._application_delay(value, now))
            if delay <= 0:
                conn.execute("INSERT INTO requests(started) VALUES (?)", (now,))
            return delay

    def _own_delay(self, starts: list[float], now: float) -> float:
        delays = [0.0]
        if starts:
            delays.append(starts[-1] + self.policy.interval - now)
        minute = [started for started in starts if started > now - 60]
        if len(minute) >= self.policy.per_minute:
            delays.append(minute[-self.policy.per_minute] + 60 - now)
        if len(starts) >= self.policy.per_hour:
            delays.append(starts[-self.policy.per_hour] + 3600 - now)
        return max(delays)

    def _application_delay(self, value: Any, now: float) -> float:
        from src.services.security_controls import _input_chars

        path = Path(self.settings.security_state_path).resolve()
        if not path.exists():
            return 0
        window = int(now) // 3600 * 3600
        checks = [
            ("ai-calls:background", 1, self.settings.ai_calls_per_hour),
            ("ai-global", 1, self.settings.ai_global_calls_per_hour),
            ("ai-chars:background", _input_chars(value), self.settings.ai_chars_per_hour),
        ]
        try:
            with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5) as conn:
                if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='counters'").fetchone():
                    return 0
                for name, amount, maximum in checks:
                    key = hashlib.sha256(name.encode()).hexdigest()
                    row = conn.execute("SELECT used FROM counters WHERE key=? AND window=?", (key, window)).fetchone()
                    if (row[0] if row else 0) + amount > maximum:
                        return window + 3601 - now
        except sqlite3.Error as exc:
            raise RuntimeError("Cannot inspect application quota; benchmark stopped safely") from exc
        return 0
