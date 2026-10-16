"""Run Gemini benchmark in two sequential key slots, with durable resume and pacing.

Without --live this only displays the plan. Change GOOGLE_API_KEY between parts;
never pass credentials on the command line. All benchmark outputs go to a NEW session.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from benchmark.metrics import METRIC_VERSION
from benchmark.pacing import BenchmarkRateGate, RatePolicy
from benchmark.run_benchmark import (
    METHODS,
    PROMPT_VERSION,
    Dataset,
    EvaluationContext,
    LiveMethods,
    evaluate,
    write_reports,
)
from benchmark.session import SessionSpec, SessionStore, record_id, session_lock, split_cases


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--part", type=int, choices=(1, 2), required=True)
    parser.add_argument("--session-dir", type=Path, required=True)
    parser.add_argument("--live", action="store_true", help="Call real Gemini APIs (billable)")
    parser.add_argument("--repetitions", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--request-interval", type=float, default=20)
    parser.add_argument("--max-retries", type=int, choices=range(0, 6), default=3)
    parser.add_argument("--retry-backoff", type=float, default=60)
    args = parser.parse_args()
    if args.request_interval < 20 or args.retry_backoff < 60:
        parser.error("Two-project safety settings require interval >=20s and backoff >=60s")
    return args


def _gemini_settings() -> Any:
    from src.config import get_settings

    # Process-scoped overrides only; do not edit .env or the user's keys.
    os.environ["AI_PROVIDER"] = "google"
    os.environ["AI_QUOTA_FALLBACK_ENABLED"] = "false"
    os.environ["AI_TRACING_ENABLED"] = "false"
    get_settings.cache_clear()
    settings = get_settings()
    if not settings.model_name.startswith("gemini-"):
        raise ValueError("Set MODEL_NAME to the same Gemini model for both parts")
    if not settings.google_api_key.strip():
        raise ValueError("Set GOOGLE_API_KEY locally before a --live run; never paste it in chat")
    return settings


def _source_hashes() -> dict[str, str]:
    return {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            for root in ("src", "benchmark") for path in sorted(Path(root).rglob("*.py"))}


def _spec(args: argparse.Namespace, dataset: Dataset, settings: Any) -> SessionSpec:
    return SessionSpec(
        dataset_sha256=hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
        provider="google", model=settings.active_model_name,
        embedding_provider=settings.active_embedding_provider, embedding_model=settings.active_embedding_model,
        temperature=settings.llm_temperature, repetitions=args.repetitions, interval=args.request_interval,
        retries=args.max_retries, retry_backoff=args.retry_backoff,
        provider_timeout=settings.llm_timeout_seconds, output_token_limit=settings.llm_max_output_tokens,
        thinking_level=settings.llm_thinking_level, code_sha256=_source_hashes(), parts=split_cases(dataset),
    )


def _display_plan(args: argparse.Namespace, dataset: Dataset) -> None:
    parts = split_cases(dataset)
    for number, ids in enumerate(parts, 1):
        print(f"Part {number}: {len(ids)} cases x {args.repetitions} repetitions; "
              f"{len(ids) * args.repetitions * len(METHODS)} evaluations; "
              f"about {len(ids) * args.repetitions * 4} LLM calls before retries + skill embeddings")
    print(f"Spacing >= {args.request_interval:g}s across LLM, embeddings and retries; "
          "SDK retries disabled in this runner; application quotas are NOT reset.")
    print(f"Session: {args.session_dir.resolve()}")


def _metadata(store: SessionStore) -> dict:
    complete = [part for part in (1, 2) if store.complete(part)]
    expected = sum(map(len, store.spec.parts)) * store.spec.repetitions * len(METHODS)
    return {
        **store.spec.model_dump(mode="json"), "prompt_version": PROMPT_VERSION,
        "metric_version": METRIC_VERSION, "embeddings": True, "enhance_with_llm": True,
        "sdk_retries": 0, "per_minute": 14, "per_hour": 300,
        "completed_parts": complete, "complete": complete == [1, 2],
        "expected_evaluations": expected, "recorded_evaluations": len(store.rows),
        "segments": store.segments, "updated_at": datetime.now(UTC).isoformat(),
        "scope": "text -> fresh parsing -> matching; two project slots, no upload/DB/UI",
        "quota_note": "Shared local background/global counters are respected, not reset on key change",
    }


def _pending_jobs(store: SessionStore, part: int) -> list[tuple[str, str, int]]:
    recorded = {record_id(row) for row in store.rows}
    return [(case_id, method, repetition)
            for repetition in range(1, store.spec.repetitions + 1)
            for case_id in store.spec.parts[part - 1]
            for method in METHODS[::1 if repetition % 2 else -1]
            if (case_id, method, repetition) not in recorded]


async def execute_part(dataset: Dataset, store: SessionStore, options: tuple[int, Any]) -> None:
    """Append only unfinished jobs; preserve both successes and failures on resume."""
    part, invoke = options
    segment = store.begin_segment(part)
    cases = {case.id: case for case in dataset.cases}
    for case_id, method, repetition in _pending_jobs(store, part):
        # Provider SDK calls are individually bounded. Quota waits must not turn
        # into a bogus case timeout simply because an hour bucket is exhausted.
        context = EvaluationContext(invoke=invoke, repetition=repetition, threshold=dataset.threshold, timeout=None)
        row = await evaluate(cases[case_id], method, context)
        row.update(part=part, project_slot=part, segment_id=segment)
        store.append(row)
        print(f"{len(store.rows)}/{len(dataset.cases) * len(METHODS) * store.spec.repetitions} "
              f"part={part} {case_id} repetition={repetition} {method} "
              f"{'OK' if row['schema_valid'] else row['error_type']}", flush=True)
        if row.get("provider_events") and row["provider_events"][-1].get("status_code") == 429:
            print("Provider quota remains exhausted; pausing this part. Resume with the same command later.")
            break


def _live(args: argparse.Namespace, dataset: Dataset) -> None:
    settings = _gemini_settings()
    store = SessionStore(args.session_dir.resolve(), _spec(args, dataset, settings))
    with session_lock(store.directory):
        store.open()
        if args.part == 2 and not store.complete(1):
            raise ValueError("Finish/resume part 1 before switching to part 2")
        if store.complete(args.part):
            print(f"Part {args.part} already recorded; no API calls needed")
            return
        policy = RatePolicy(state_path=store.directory / "pacing.sqlite3", interval=args.request_interval)
        gate = BenchmarkRateGate(policy, settings)
        invoke = LiveMethods(dataset.weights, embeddings=True, enhance=True, safe_transport=True,
                             interval=args.request_interval, retries=args.max_retries,
                             backoff=args.retry_backoff, gate=gate)
        try:
            asyncio.run(execute_part(dataset, store, (args.part, invoke)))
        finally:
            write_reports(store.directory, dataset, store.rows, _metadata(store))
        _finish_message(args.part, store)


def _finish_message(part: int, store: SessionStore) -> None:
    failed = sum(not row["schema_valid"] for row in store.rows)
    print(f"Saved {len(store.rows)} rows ({failed} failed); append-only checkpoint: "
          f"{store.directory / 'raw_outputs.jsonl'}")
    if not store.complete(part):
        print("Part is incomplete; rerun this part to append only unfinished jobs")
    elif part == 1:
        print("Part 1 finished. Change GOOGLE_API_KEY locally to project 2, then run --part 2 with this SAME directory")
    else:
        print("Both parts finished. Read results.csv, summary.json and summary.md in the session directory")
    if failed or not store.complete(part):
        raise SystemExit(1)


def main() -> None:
    """Display a plan without API calls; live execution requires an explicit flag."""
    args = _arguments()
    try:
        dataset = Dataset.model_validate_json(args.dataset.read_text(encoding="utf-8"))
        _display_plan(args, dataset)
        if args.live:
            _live(args, dataset)
        else:
            print("Plan only: no API calls, no session files written. Add --live when ready")
    except ValidationError as exc:
        fields = sorted({str(item["loc"][0]) for item in exc.errors() if item["loc"]})
        raise SystemExit(f"Validation failed in fields {fields}; no credentials printed") from None
    except (OSError, ValueError, RuntimeError) as exc:
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
