"""MVP40 benchmark: environment-selected providers, bounded workers and strict resume."""
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import os
import re
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from benchmark.metrics import METRIC_VERSION
from benchmark.pacing import RateGate, RateLimits
from benchmark.run_benchmark import Dataset, EvaluationContext, LiveMethods, evaluate, write_reports
from benchmark.session import (
    SessionSpec,
    append_record,
    benchmark_runtime,
    code_fingerprints,
    inspect_session,
    jd_batch_dataset,
    jobs,
    load_manifest,
    read_records,
    record_key,
    safe_endpoint,
    selected_dataset,
    session_lock,
)

DATASET = Path("benchmark/datasets/mvp40_8jd_40cv_v3.json")


def arguments() -> argparse.Namespace:
    """Keep live access explicit and quotas tunable to the user's actual account."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", nargs="?", type=Path, default=DATASET)
    parser.add_argument("--session-dir", type=Path)
    _selection_arguments(parser)
    parser.add_argument("--live", action="store_true", help="Billable real provider calls; no API calls without this")
    parser.add_argument("--allow-provisional", action="store_true", help="Exploratory run, NOT approved golden evidence")
    parser.add_argument("--retry-failed", action="store_true", help="Append new attempts; keep original failed attempts")
    parser.add_argument("--repetitions", type=int, choices=range(1, 6))
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=3)
    parser.add_argument("--rpm", type=int, help="Default: OpenAI 60, Google 14; adjust to account quota")
    parser.add_argument("--tpm", type=int, default=200_000)
    parser.add_argument("--headroom", type=float, default=.8)
    parser.add_argument("--embedding-rpm", type=int)
    parser.add_argument("--embedding-tpm", type=int, default=200_000)
    parser.add_argument("--embedding-provider", choices=("openai", "google"), default=None)
    parser.add_argument("--embedding-model", default=None)
    parser.add_argument("--max-retries", type=int, choices=range(0, 6), default=3)
    parser.add_argument("--timeout", type=float, default=120, help="Per SDK call seconds, excluding pacing wait")
    parser.add_argument("--max-output-tokens", type=int, default=16384, help="Per chat call, 256..32768 tokens")
    return parser.parse_args()


def _selection_arguments(parser: argparse.ArgumentParser) -> None:
    """Separate three-case smoke from complete single-JD groups without ambiguous selection."""
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--smoke", action="store_true", help="3 representative pairs; default 1 repetition")
    selection.add_argument("--jd-batch", type=int, help="One numbered JD group (MVP40: 1..8); default 1 repetition")


def smoke_ids(dataset: Dataset) -> list[str]:
    """Cover mixed language, a positive OR group and a negative, without changing texts."""
    vietnamese = next(case for case in dataset.cases if case.id.startswith("vi-"))
    positive = next(case for case in dataset.cases if case.id.startswith("en-") and "mismatch" not in case.id)
    negative = next(case for case in dataset.cases if case.id.startswith("en-") and "mismatch" in case.id)
    return [vietnamese.id, positive.id, negative.id]


def make_spec(dataset: Dataset, args: argparse.Namespace) -> SessionSpec:
    """Read provider/model/sampling from env, with explicit CLI transport budgets."""
    from src.config import get_settings

    settings = get_settings()
    embedding_provider = args.embedding_provider or settings.active_embedding_provider
    embedding_model = args.embedding_model or _embedding_model(settings, embedding_provider)
    return SessionSpec(
        dataset_sha256=dataset_fingerprint(dataset, args), code_sha256=code_fingerprints(),
        case_ids=smoke_ids(dataset) if args.smoke else [case.id for case in dataset.cases],
        repetitions=args.repetitions or (1 if args.smoke or getattr(args, "jd_batch", None) is not None else 3), workers=args.workers,
        provider=settings.ai_provider, model=settings.active_model_name, temperature=settings.llm_temperature,
        reasoning_effort=settings.openai_reasoning_effort if settings.ai_provider == "openai" else "",
        use_responses_api=settings.openai_use_responses_api if settings.ai_provider == "openai" else False,
        thinking_level=settings.llm_thinking_level,
        endpoint="google" if settings.ai_provider == "google" else safe_endpoint(settings.openai_base_url or "https://api.openai.com/v1"),
        embedding_provider=embedding_provider, embedding_model=embedding_model,
        embedding_endpoint="google" if embedding_provider == "google" else safe_endpoint(
            settings.openai_embedding_base_url or settings.openai_base_url or "https://api.openai.com/v1"),
        chat_limits=RateLimits(rpm=args.rpm or (14 if settings.ai_provider == "google" else 60),
                               tpm=args.tpm, headroom=args.headroom, output_tokens=args.max_output_tokens),
        embedding_limits=RateLimits(rpm=args.embedding_rpm or (14 if embedding_provider == "google" else 120),
                                    tpm=args.embedding_tpm, headroom=args.headroom, output_tokens=0),
        retries=args.max_retries, timeout=args.timeout,
        runtime_guards={key: getattr(settings, key) for key in
                        ("ai_max_concurrent", "ai_input_max_chars", "ai_redact_contacts")},
    )


def dataset_fingerprint(dataset: Dataset, args: argparse.Namespace) -> str:
    """Freeze only the chosen JD batch, so unrelated approvals do not invalidate its resume."""
    value = dataset.model_dump_json().encode() if getattr(args, "jd_batch", None) is not None else args.dataset.read_bytes()
    return hashlib.sha256(value).hexdigest()


def _embedding_model(settings: object, provider: str) -> str:
    """Honor the selected embedding lane; CLI provider overrides use its default model."""
    if provider == settings.active_embedding_provider and settings.active_embedding_model:
        return settings.active_embedding_model
    return "models/gemini-embedding-001" if provider == "google" else "text-embedding-3-small"


def _require_credentials(spec: SessionSpec) -> None:
    """Require only credentials for the actual chat and embedding providers."""
    from src.config import get_settings

    settings = get_settings()
    credentials = {"openai": (settings.openai_api_key, "OPENAI_API_KEY"),
                   "google": (settings.google_api_key, "GOOGLE_API_KEY")}
    for provider in {spec.provider, spec.embedding_provider}:
        value, name = credentials[provider]
        if not value.strip():
            raise ValueError(f"Set {name} in .env for {provider}; benchmark never edits .env")
    if not spec.model.strip() or not spec.embedding_model.strip():
        raise ValueError("Configure MODEL_NAME and EMBEDDING_MODEL before a live run")
    if not 256 <= spec.chat_limits.output_tokens <= 32768:
        raise ValueError("--max-output-tokens must be between 256 and 32768")


def validate_setup(dataset: Dataset, spec: SessionSpec) -> None:
    """Validate reference contract and active-provider credentials before live access."""
    from src.config import get_settings
    from src.services.matching_service import SCORING_VERSION

    if not dataset.reference_metadata or dataset.reference_metadata.rubric_version != "mvp40-five-group-v3":
        raise ValueError("Use the MVP40 v3 reference dataset")
    if dataset.reference_metadata.production_scoring_version != SCORING_VERSION:
        raise ValueError("Dataset scoring version differs from the product; review the rubric first")
    settings = get_settings()
    _require_credentials(spec)
    if spec.workers > settings.ai_max_concurrent:
        raise ValueError("--workers exceeds AI_MAX_CONCURRENT; reduce workers")


def plan(dataset: Dataset, spec: SessionSpec) -> None:
    """Print nonsecret configuration and call counts, not credentials or document contents."""
    count = len(spec.case_ids) * spec.repetitions
    print(f"Dataset: {dataset.name}; JD groups: {len(dataset.reference_jds)}")
    print(f"Plan: {len(spec.case_ids)} pairs x 3 methods x {spec.repetitions} = {count * 3} evaluations")
    print(f"Chat: {spec.provider}/{spec.model}; requested temperature={spec.temperature}; reasoning={spec.reasoning_effort or 'provider default'}")
    print(f"Output budget: {spec.chat_limits.output_tokens} tokens; fallback disabled for reproducible comparisons")
    print(f"Chat calls before retry: approximately {count * 4}; separate embedding calls; {spec.workers} workers")
    print(f"RPM/TPM: {spec.chat_limits.rpm}/{spec.chat_limits.tpm}, headroom={spec.chat_limits.headroom:g}")
    print(f"Embeddings: {spec.embedding_provider}/{spec.embedding_model}; RPM={spec.embedding_limits.rpm}")
    print("Local 300/hour cap: disabled ONLY in this CLI; provider quotas and per-call security remain enabled")
    print(f"Reference status: {dataset.label_status}; no gold is sent to the LLM")


class SessionRunner:
    """One per-job adapter isolates event lists; shared gates coordinate bounded workers."""

    def __init__(self, directory: Path, spec: SessionSpec) -> None:
        """Use independent chat/embedding lanes shared by this session's workers."""
        self.directory, self.spec = directory, spec
        self.chat = RateGate(directory / "chat-rate.sqlite3", spec.chat_limits)
        self.embedding = RateGate(directory / "embedding-rate.sqlite3", spec.embedding_limits)
        self.stop = asyncio.Event()
        self.journal: list[dict] = []
        self.reason = None

    async def run(self, dataset: Dataset, retry_failed: bool) -> list[dict]:
        """Schedule only unfinished identities (or explicitly requested failed retries)."""
        self.journal = read_records(self.directory)
        previous = {record_key(row): row for row in self.journal}
        if any(key not in jobs(self.spec) for key in previous):
            raise ValueError("Journal has records outside the frozen session plan")
        queue = asyncio.Queue()
        for job in jobs(self.spec):
            if job not in previous or retry_failed and not previous[job]["schema_valid"]:
                queue.put_nowait(job)
        workers = [asyncio.create_task(self.worker(queue, dataset)) for _ in range(self.spec.workers)]
        try:
            await asyncio.gather(*workers)
        finally:
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
        return self.journal

    async def worker(self, queue: asyncio.Queue, dataset: Dataset) -> None:
        """Never enqueue unbounded provider calls; save output before taking another job."""
        cases = {case.id: case for case in dataset.cases}
        while not self.stop.is_set():
            try:
                case_id, method, repetition = queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            invoke = LiveMethods(dataset.weights, embeddings=True, enhance=True, safe_transport=True,
                                 retries=self.spec.retries, backoff=2, gate=self.chat, embedding_gate=self.embedding)
            context = EvaluationContext(invoke=invoke, repetition=repetition, threshold=dataset.threshold, timeout=None)
            row = await evaluate(cases[case_id], method, context)
            row["attempt_number"] = 1 + sum(record_key(old) == record_key(row) for old in self.journal)
            row["recorded_at"] = datetime.now(UTC).isoformat()
            append_record(self.directory, row)
            self.journal.append(row)
            print(f"{len({record_key(r) for r in self.journal})}/{len(jobs(self.spec))} "
                  f"{case_id} {method} r{repetition}: {'OK' if row['schema_valid'] else row['error_type']}", flush=True)
            if not row["schema_valid"] and any(event.get("terminal") or event.get("status_code") in
                    (400, 401, 403, 404, 429) for event in row.get("provider_events", [])):
                self.reason = "Provider error: paused new jobs; inspect quota/auth/model before resume"
                self.stop.set()


def merge_reviews(original: Path, generated: Path) -> None:
    """Carry annotations only to the exact same immutable output content."""
    if not original.exists():
        return
    fields = {"supports_claim", "reviewer_notes", "grounded", "relevant", "useful"}
    with original.open(encoding="utf-8-sig", newline="") as stream:
        old = list(csv.DictReader(stream))
    def identity(row: dict) -> tuple:
        """Do not transfer reviews to a changed/retried model response."""
        return tuple(sorted((key, value) for key, value in row.items() if key not in fields))

    saved = {identity(row): {key: value for key, value in row.items() if key in fields} for row in old}
    with generated.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns, rows = reader.fieldnames, list(reader)
    for row in rows:
        row.update(saved.get(identity(row), {}))
    with generated.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def export_reports(directory: Path, dataset: Dataset, state: dict) -> None:
    """Publish derived reports while retaining the journal and existing human reviews."""
    from benchmark.readiness import write_readiness

    journal = read_records(directory)
    latest = list({record_key(row): row for row in journal}.values())
    metadata = {**state, "recorded_evaluations": len(latest),
                "complete": len(latest) == state["expected_evaluations"], "journal_attempts": len(journal),
                "original_failed_attempts": sum(not row["schema_valid"] for row in journal),
                "report_policy": "Latest explicit attempt per identity; all original attempts retained in raw_outputs.jsonl"}
    with tempfile.TemporaryDirectory(prefix="report-", dir=directory) as temporary:
        target = Path(temporary)
        write_reports(target, dataset, latest, metadata)
        for filename in ("evidence_review.csv", "narrative_review.csv"):
            merge_reviews(directory / filename, target / filename)
        write_readiness(target)
        for path in target.iterdir():
            os.replace(path, directory / path.name)


def report_metadata(dataset: Dataset, manifest: dict) -> dict:
    """Disclose measured scope, parser/cache policy and quota isolation."""
    spec = SessionSpec.model_validate(manifest["spec"])
    return {**manifest["spec"], "provider": spec.provider, "dataset": dataset.name,
            "embedding_model": spec.embedding_model, "metric_version": METRIC_VERSION,
            "weights": dataset.weights.scoring_weights(), "embeddings": True, "enhance_with_llm": True,
            "openai_reasoning_effort": spec.reasoning_effort if spec.provider == "openai" else None,
            "openai_use_responses_api": spec.use_responses_api if spec.provider == "openai" else False,
            "openai_base_url": spec.endpoint if spec.provider == "openai" else "",
            "llm_timeout_seconds": spec.timeout, "llm_max_retries": 0,
            "max_retries": spec.retries, "retry_backoff": 2, "timeout": None,
            "request_interval": "shared RPM/TPM gates", "normalization_version": "outer-json-fence-v1",
            "started_at": manifest["started_at"], "commit": manifest["commit"],
            "worktree_dirty": manifest.get("worktree_dirty", False),
            "expected_evaluations": len(jobs(spec)), "local_hourly_exemption": True,
            "token_pacing": "UTF-8 byte upper estimate + output reservation; not billed token usage",
            "parsing_order": "fresh JD then CV for every repetition; bounded parallel evaluations",
            "embedding_cache": "process-local skill vector cache may be reused across repetitions",
            "direct_output_mode": "json_schema; original provider JSON validated without score repair",
            "scope": "AI service pipeline only; no PDF/DOCX extraction, upload, DB or UI"}


async def execute(directory: Path, dataset: Dataset, args: argparse.Namespace) -> None:
    """Always publish checkpoint reports on graceful interruption or provider failure."""
    spec = make_spec(dataset, args)
    directory.mkdir(parents=True, exist_ok=True)
    with session_lock(directory):
        manifest = load_manifest(directory, spec)
        runner = SessionRunner(directory, spec)
        chosen = selected_dataset(dataset, spec.case_ids)
        try:
            with benchmark_runtime(directory, spec):
                await runner.run(chosen, args.retry_failed)
        finally:
            state = report_metadata(chosen, manifest)
            state["pause_reason"] = runner.reason
            export_reports(directory, chosen, state)
        if runner.reason:
            raise ValueError(runner.reason)
        if any(not row["schema_valid"] for row in {record_key(r): r for r in runner.journal}.values()):
            raise ValueError("Some evaluations failed; originals are retained. Inspect before --retry-failed")


def default_directory(spec: SessionSpec, smoke: bool, jd_batch: int | None = None) -> Path:
    """Separate providers/models/code/configs without storing keys or mixing results."""
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", spec.model).strip("-")[:60]
    identity = hashlib.sha256(spec.model_dump_json().encode()).hexdigest()[:10]
    lane = f"jd_batch_{jd_batch:02d}" if jd_batch is not None else "smoke" if smoke else "full"
    return Path("benchmark/runs") / f"mvp40_v3_{spec.provider}_{slug}_{lane}_{identity}"


def main() -> None:
    """Default is read-only preflight; only --live initializes providers and run files."""
    args = arguments()
    try:
        dataset = Dataset.model_validate_json(args.dataset.read_bytes())
        if args.jd_batch is not None:
            dataset = jd_batch_dataset(dataset, args.jd_batch)
        spec = make_spec(dataset, args)
        plan(dataset, spec)
        directory = args.session_dir or default_directory(spec, args.smoke, args.jd_batch)
        inspect_session(directory, spec)
        if not args.live:
            print(f"Output when live: {directory}; NO API calls or output writes. Add --live to run.")
            return
        validate_setup(dataset, spec)
        if dataset.label_status != "reviewed" and not args.allow_provisional:
            raise ValueError("Reference labels are pending review: approve the JSON or use --allow-provisional for exploration")
        asyncio.run(execute(directory, dataset, args))
        print(f"Finished: {directory.resolve()}")
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from None
    except KeyboardInterrupt:
        raise SystemExit("Stopped safely. Run the SAME command to resume unfinished evaluations.") from None


if __name__ == "__main__":
    main()
