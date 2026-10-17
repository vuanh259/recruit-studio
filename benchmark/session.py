"""Append-only single-session journal, strict resume contracts and isolated runtime."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field

from benchmark.pacing import RateLimits
from benchmark.run_benchmark import METHODS, PROMPT_VERSION, Dataset


class SessionSpec(BaseModel):
    """Freeze experiment semantics and provider settings without credentials."""

    model_config = ConfigDict(extra="forbid")
    protocol: str = "mvp40-v3-provider-session-v1"
    dataset_sha256: str
    code_sha256: dict[str, str] = Field(default_factory=dict)
    case_ids: list[str]
    repetitions: int = Field(default=3, ge=1, le=5)
    workers: int = Field(default=3, ge=1, le=6)
    provider: Literal["openai", "google"] = "openai"
    model: str = ""
    temperature: float = 1
    reasoning_effort: str = ""
    use_responses_api: bool = False
    thinking_level: Literal["minimal", "low", "medium", "high"] = "low"
    prompt_version: str = PROMPT_VERSION
    endpoint: str = "https://api.openai.com/v1"
    embedding_provider: Literal["openai", "google"] = "openai"
    embedding_model: str = "text-embedding-3-small"
    embedding_endpoint: str = "https://api.openai.com/v1"
    chat_limits: RateLimits = Field(default_factory=RateLimits)
    embedding_limits: RateLimits = Field(default_factory=lambda: RateLimits(rpm=120, tpm=200_000, output_tokens=0))
    retries: int = Field(default=3, ge=0, le=5)
    timeout: float = Field(default=120, gt=0)
    runtime_guards: dict[str, bool | int] = Field(default_factory=dict)


def code_fingerprints() -> dict[str, str]:
    """Identify actual runtime code even when benchmark changes are not committed."""
    return {path.as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for folder in ("src", "benchmark") for path in sorted(Path(folder).rglob("*.py"))
            if not {"runs", "reports", "tests", "__pycache__"}.intersection(path.parts)}


def safe_endpoint(value: str) -> str:
    """Reject credential-bearing URLs instead of leaking secrets to manifests."""
    parts = urlsplit(value)
    if parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError("Provider endpoint must not contain credentials, query parameters or fragments")
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("Provider endpoint must be an HTTP(S) URL")
    return value.rstrip("/")


def record_key(row: dict) -> tuple[str, str, int]:
    """Use one immutable evaluation identity across restarts."""
    return row["case_id"], row["method"], row["repetition"]


def jobs(spec: SessionSpec) -> list[tuple[str, str, int]]:
    """Alternate method order across repetitions and keep every case/method identity."""
    return [(case_id, method, repetition) for repetition in range(1, spec.repetitions + 1)
            for case_id in spec.case_ids for method in METHODS[::1 if repetition % 2 else -1]]


def read_records(directory: Path) -> list[dict]:
    """Load the durable journal strictly; a damaged line is never silently discarded."""
    path = directory / "raw_outputs.jsonl"
    if not path.exists():
        return []
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Journal line {number} is incomplete; preserve the file before repairing") from exc
    return rows


def append_record(directory: Path, row: dict) -> None:
    """Flush each completed evaluation before scheduling more work."""
    with (directory / "raw_outputs.jsonl").open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def load_manifest(directory: Path, spec: SessionSpec) -> dict:
    """Refuse mixing datasets, code, providers or protocols in an existing session."""
    path = directory / "session.json"
    if path.exists():
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest.get("spec") != spec.model_dump(mode="json"):
            raise ValueError("Session configuration/code/dataset changed; use a NEW --session-dir")
        return manifest
    if any(path.name != ".running.lock" for path in directory.iterdir()):
        raise ValueError("Nonempty directory has no valid single-session manifest; use a new directory")
    manifest = {"spec": spec.model_dump(mode="json"), "started_at": datetime.now(UTC).isoformat(),
                "commit": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                                         text=True, check=False).stdout.strip(),
                "worktree_dirty": bool(subprocess.run(["git", "status", "--porcelain"], capture_output=True,
                                                       text=True, check=False).stdout.strip())}
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


@contextmanager
def session_lock(directory: Path) -> Iterator[None]:
    """An abandoned lock requires checking the old process; never auto-break it."""
    path = directory / ".running.lock"
    try:
        stream = path.open("x", encoding="utf-8")
    except FileExistsError as exc:
        raise ValueError("Session locked: check the recorded PID before removing .running.lock") from exc
    with stream:
        stream.write(str(os.getpid()))
        stream.flush()
    try:
        yield
    finally:
        path.unlink()


@contextmanager
def benchmark_runtime(directory: Path, spec: SessionSpec) -> Iterator[None]:
    """Change only this CLI process; restore settings/environment and never write .env."""
    from src.config import get_settings
    from src.services.security_controls import benchmark_hourly_exemption
    settings = get_settings()
    overrides = dict(ai_provider=spec.provider, model_name=spec.model, llm_temperature=spec.temperature,
                     openai_reasoning_effort=spec.reasoning_effort, openai_use_responses_api=spec.use_responses_api,
                     llm_thinking_level=spec.thinking_level,
                     ai_quota_fallback_enabled=False, ai_tracing_enabled=False,
                     embedding_provider=spec.embedding_provider, embedding_model=spec.embedding_model,
                     security_state_path=str(directory / "security.sqlite3"),
                     llm_timeout_seconds=spec.timeout, llm_max_output_tokens=spec.chat_limits.output_tokens)
    if spec.provider == "openai":
        overrides["openai_base_url"] = spec.endpoint
    if spec.embedding_provider == "openai":
        overrides["openai_embedding_base_url"] = spec.embedding_endpoint
    original = {key: getattr(settings, key) for key in overrides}
    names = ("LANGSMITH_TRACING", "LANGSMITH_TRACING_V2", "LANGCHAIN_TRACING_V2")
    env = {key: os.environ.get(key) for key in names}
    try:
        for key, value in overrides.items():
            setattr(settings, key, value)
        os.environ.update({key: "false" for key in names})
        with benchmark_hourly_exemption():
            yield
    finally:
        for key, value in original.items():
            setattr(settings, key, value)
        for key, value in env.items():
            os.environ.pop(key, None) if value is None else os.environ.__setitem__(key, value)


def selected_dataset(dataset: Dataset, case_ids: list[str]) -> Dataset:
    """Subset without regenerating gold or sending references to model prompts."""
    selected = dataset.model_copy(deep=True)
    selected.cases = [case for case in dataset.cases if case.id in case_ids]
    used = {case.reference.jd_id for case in selected.cases if case.reference}
    selected.reference_jds = {key: jd for key, jd in dataset.reference_jds.items() if key in used}
    return Dataset.model_validate(selected.model_dump())


def jd_batch_dataset(dataset: Dataset, batch: int) -> Dataset:
    """Select one numbered JD; inherit approval only from its explicitly approved references."""
    jd_ids = list(dataset.reference_jds)
    if not 1 <= batch <= len(jd_ids):
        raise ValueError(f"--jd-batch must be between 1 and {len(jd_ids)} for this dataset")
    jd_id = jd_ids[batch - 1]
    ids = [case.id for case in dataset.cases if case.reference and case.reference.jd_id == jd_id]
    selected = selected_dataset(dataset, ids)
    selected.name = f"{dataset.name}-jd-batch-{batch:02d}-{jd_id}"
    reviews = [selected.reference_jds[jd_id].review, *[case.reference.review for case in selected.cases]]
    approved = all(review.status == "approved" for review in reviews)
    selected.label_status = "reviewed" if approved else "provisional"
    selected.label_reviewers = sorted({review.reviewer for review in reviews if review.reviewer}) if approved else []
    selected.label_review_notes = (f"JD batch {batch:02d} ({jd_id}): inherited only from approved JD/case reviews. "
                                   "Other JD approvals are not inherited." if approved else None)
    return Dataset.model_validate(selected.model_dump())


def inspect_session(directory: Path, spec: SessionSpec) -> None:
    """Check resume compatibility without writing or calling any provider."""
    path = directory / "session.json"
    if path.exists():
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest.get("spec") != spec.model_dump(mode="json"):
            raise ValueError("Session configuration/code/dataset changed; use a NEW --session-dir")
        rows = read_records(directory)
        print(f"Existing journal: {len({record_key(row) for row in rows})}/{len(jobs(spec))} identities")
