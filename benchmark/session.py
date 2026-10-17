"""Balanced split plans and append-only checkpoints for a two-key benchmark."""
from __future__ import annotations

import hashlib
import json
import os
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from benchmark.run_benchmark import Dataset


class SessionSpec(BaseModel):
    """Only reproducibility settings; never include API keys or key fingerprints."""

    model_config = ConfigDict(extra="forbid")
    dataset_sha256: str
    provider: str
    model: str
    embedding_provider: str
    embedding_model: str
    temperature: float
    repetitions: int = Field(default=3, ge=1, le=5)
    interval: float = Field(default=20, ge=20)
    provider_timeout: float = Field(gt=0)
    retries: int = Field(default=3, ge=0, le=5)
    retry_backoff: float = Field(default=60, ge=60)
    output_token_limit: int
    thinking_level: str
    code_sha256: dict[str, str]
    parts: list[list[str]]


def split_cases(dataset: Dataset) -> list[list[str]]:
    """Balance both projects across JDs while keeping equivalent CV layouts together."""
    by_jd = defaultdict(list)
    for case in dataset.cases:
        by_jd[hashlib.sha256(case.jd_text.encode()).hexdigest()].append(case)
    parts: list[list[str]] = [[], []]
    for cases in by_jd.values():
        groups, local = defaultdict(list), [0, 0]
        for case in cases:
            groups[case.equivalent_group or case.id].append(case.id)
        for group in sorted(groups.values(), key=len, reverse=True):
            target = min(range(2), key=lambda index: (local[index], len(parts[index]), index))
            parts[target].extend(group)
            local[target] += len(group)
    if not all(parts):
        raise ValueError("Two-project execution requires two nonempty case partitions")
    return parts


def record_id(row: dict) -> tuple[str, str, int]:
    """Identify exactly one planned evaluation; key changes do not create new cases."""
    return row["case_id"], row["method"], row["repetition"]


class SessionStore:
    """Append rows durably; refuse unrelated directories or incompatible resumes."""

    def __init__(self, directory: Path, spec: SessionSpec) -> None:
        self.directory = directory
        self.spec = spec
        self.rows: list[dict] = []
        self.segments: list[dict] = []

    def open(self) -> None:
        """Read and verify existing state, or initialize an empty new result directory."""
        self.directory.mkdir(parents=True, exist_ok=True)
        manifest = self.directory / "session.json"
        if manifest.exists():
            stored = json.loads(manifest.read_text(encoding="utf-8"))
            if SessionSpec.model_validate(stored["spec"]) != self.spec:
                raise ValueError("Resume settings/dataset/code changed; use a NEW session directory")
            self.segments = stored["segments"]
        else:
            others = [path for path in self.directory.iterdir() if path.name != ".running.lock"]
            if others:
                raise ValueError("Result directory is not a new benchmark session; refusing overwrite")
            self.save_manifest()
        self.rows = self._read_rows()

    def _read_rows(self) -> list[dict]:
        path = self.directory / "raw_outputs.jsonl"
        if not path.exists():
            return []
        try:
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        except json.JSONDecodeError as exc:
            raise ValueError("Checkpoint JSONL is damaged; preserve it for recovery, do not overwrite") from exc
        identities = [record_id(row) for row in rows]
        if len(set(identities)) != len(identities):
            raise ValueError("Duplicate checkpoint rows; refusing to double-count results")
        for row in rows:
            self._validate_row(row)
        return rows

    def _validate_row(self, row: dict) -> None:
        from benchmark.run_benchmark import METHODS

        part = row.get("part")
        if part not in (1, 2) or row["case_id"] not in self.spec.parts[part - 1]:
            raise ValueError("Checkpoint case does not belong to its recorded project slot")
        if row["method"] not in METHODS or not 1 <= row["repetition"] <= self.spec.repetitions:
            raise ValueError("Checkpoint contains an unplanned method or repetition")

    def begin_segment(self, part: int) -> str:
        """Record a restart/key slot without exporting credentials or their hashes."""
        from uuid import uuid4

        segment = uuid4().hex
        self.segments.append({"id": segment, "part": part, "project_slot": part,
                              "started_at": datetime.now(UTC).isoformat()})
        self.save_manifest()
        return segment

    def append(self, row: dict) -> None:
        """An existing success OR failure is immutable and is not retried on resume."""
        self._validate_row(row)
        if record_id(row) in {record_id(previous) for previous in self.rows}:
            raise ValueError("Already checkpointed; refusing duplicate evaluation")
        with (self.directory / "raw_outputs.jsonl").open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        self.rows.append(row)

    def save_manifest(self) -> None:
        """Atomically replace only this session's generated metadata."""
        value = {"spec": self.spec.model_dump(mode="json"), "segments": self.segments}
        temporary = self.directory / "session.json.tmp"
        temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(self.directory / "session.json")

    def complete(self, part: int) -> bool:
        """Completion means every evaluation was attempted, not that every one passed."""
        from benchmark.run_benchmark import METHODS

        expected = len(self.spec.parts[part - 1]) * len(METHODS) * self.spec.repetitions
        return sum(row["part"] == part for row in self.rows) == expected


@contextmanager
def session_lock(directory: Path) -> Iterator[None]:
    """Prevent concurrent writers; a crash leaves a visible lock for manual recovery."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / ".running.lock"
    try:
        handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise ValueError("Session is locked. Stop its process before recovering a stale .running.lock") from exc
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(str(os.getpid()))
        yield
    finally:
        path.unlink(missing_ok=True)
