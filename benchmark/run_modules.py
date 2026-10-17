"""Run overview part 2, 3 or 4 independently, with real app adapters and frozen v3 references."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from contextlib import nullcontext
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from pydantic import BaseModel, Field

from benchmark.interview_adapter import question_provider_scope
from benchmark.module_adapters import backend_matching, cv_and_guard, interview_questions
from benchmark.module_reports import export_module_results
from benchmark.pacing import RateGate, RateLimits
from benchmark.reliability import ProviderPacer
from benchmark.run_benchmark import Case, Dataset
from benchmark.run_jd_parsing import (
    JDParseSpec,
    JDRunner,
    output_directory,
    specification,
    validate_live,
    write_json,
)
from benchmark.run_session import DATASET, smoke_ids
from benchmark.session import benchmark_runtime, jd_batch_dataset, load_manifest, session_lock
from src.models.jd import StructuredJD


class ModuleInput(BaseModel):
    """One case or binary fixture; golden facts are never passed as model answers."""

    id: str
    case: Case | None = None
    jd: StructuredJD
    fixture: dict | None = None

    @property
    def jd_id(self) -> str:
        """Generic checkpoint identity for the existing JD runner engine."""
        return self.id


class ModuleSpec(JDParseSpec):
    """Freeze the isolated module, document manifest and embedding lane."""

    part: int = Field(ge=2, le=4)
    embeddings: bool = True
    weights: dict
    threshold: float
    reference_reviewers: list[str] = Field(default_factory=list)


def arguments() -> argparse.Namespace:
    """Module runs are dry by default; offline execution is limited to deterministic part 4."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", type=int, choices=(2, 3, 4), required=True)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--manifest", type=Path, default=Path("data/benchmark-v3/manifest.json"))
    parser.add_argument("--variants", nargs="+", choices=("base", "phrasing", "noise"), default=["base"])
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--jd-batch", type=int)
    parser.add_argument("--repetitions", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--operator", default="Dat")
    parser.add_argument("--session-dir", type=Path)
    parser.add_argument("--report-dir", type=Path, default=Path("benchmark"))
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=2)
    parser.add_argument("--rpm", type=int)
    parser.add_argument("--tpm", type=int, default=200_000)
    parser.add_argument("--max-retries", type=int, choices=range(0, 6), default=3)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--max-output-tokens", type=int, default=16384)
    parser.add_argument("--embedding-rpm", type=int)
    parser.add_argument("--embedding-tpm", type=int, default=200_000)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--no-embeddings", action="store_true")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--allow-provisional", action="store_true")
    parser.add_argument("--report-only", type=Path)
    return parser.parse_args()


def selected_cases(dataset: Dataset, args: argparse.Namespace) -> list[Case]:
    """Keep golden approval and source facts unchanged while selecting small test batches."""
    if args.smoke and args.jd_batch is not None:
        raise ValueError("Choose --smoke or --jd-batch, not both")
    selected = jd_batch_dataset(dataset, args.jd_batch) if args.jd_batch is not None else dataset
    cases = [case for case in selected.cases if not args.smoke or case.id in smoke_ids(selected)]
    if any(case.reference is None for case in cases):
        raise ValueError("Use v3 cases with structured references; missing gold is not a provisional answer")
    if not args.allow_provisional and any(case.reference is None or case.reference.review.status != "approved"
            or selected.reference_jds[case.reference.jd_id].review.status != "approved" for case in cases):
        raise ValueError("Selected v3 references need human approval")
    return cases


def verify_fixture(fixture: dict) -> None:
    """Accept only hash-frozen files under data/, not arbitrary local secret paths."""
    path = Path(fixture["path"]).resolve()
    if not path.is_relative_to(Path("data").resolve()) or path.suffix not in {".pdf", ".docx", ".txt"}:
        raise ValueError("Fixture must be a supported benchmark artifact under data/")
    if hashlib.sha256(path.read_bytes()).hexdigest() != fixture["sha256"]:
        raise ValueError(f"Fixture changed; rebuild/review in a NEW directory: {path.name}")


def module_inputs(dataset: Dataset, args: argparse.Namespace) -> list[ModuleInput]:
    """Part 2 includes file guard fixtures; parts 3/4 consume only approved v3 structured facts."""
    cases = selected_cases(dataset, args)
    refs = dataset.reference_jds
    if args.part != 2:
        return [ModuleInput(id=case.id, case=case, jd=refs[case.reference.jd_id].structured_jd) for case in cases]
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    by_id = {case.id: case for case in cases}
    records = [item for item in manifest["variants"] if item["case_id"] in by_id and item["variant"] in args.variants]
    records += manifest["guards"]
    if len(records) != len(cases) * len(set(args.variants)) + len(manifest["guards"]):
        raise ValueError("Missing requested document variants; run benchmark.prepare_cv_files")
    result = []
    for item in records:
        verify_fixture(item)
        case = by_id.get(item.get("case_id"))
        if case:
            from benchmark.prepare_cv_files import variant_text
            if not item.get("gold_compatible") or item["text_sha256"] != hashlib.sha256(variant_text(case.cv_text, item["variant"]).encode()).hexdigest():
                raise ValueError("Fixture text no longer corresponds to the selected golden CV")
        jd = refs[case.reference.jd_id].structured_jd if case else next(iter(refs.values())).structured_jd
        result.append(ModuleInput(id=item["id"], case=case, jd=jd, fixture=item))
    if len({item.id for item in result}) != len(result):
        raise ValueError("Duplicate fixture identities")
    return result


def module_spec(dataset: Dataset, inputs: list[ModuleInput], args: argparse.Namespace) -> ModuleSpec:
    """Hash actual selected binary inputs, references and protocol, not just a file name."""
    base = specification(dataset, inputs, args).model_dump(mode="json")
    base["embedding_limits"] = RateLimits(rpm=getattr(args, "embedding_rpm", None) or base["embedding_limits"]["rpm"],
        tpm=getattr(args, "embedding_tpm", 200_000), headroom=.8, output_tokens=0).model_dump(mode="json")
    reviewers = sorted({review.reviewer for item in inputs if item.case for review in (
        item.case.reference.review, dataset.reference_jds[item.case.reference.jd_id].review) if review.reviewer})
    return ModuleSpec(**{**base, "protocol": f"overview-part-{args.part}", "part": args.part,
        "embeddings": args.part == 4 and not args.no_embeddings, "weights": dataset.weights.model_dump(),
        "threshold": dataset.threshold, "reference_reviewers": reviewers,
        "prompt_version": f"product-module-{args.part};code-hashes-freeze-prompts"})


def module_directory(spec: ModuleSpec, args: argparse.Namespace) -> Path:
    """Use a fresh fingerprint namespace, never attach modular outputs to old JD/matching journals."""
    if args.session_dir:
        return args.session_dir
    path = output_directory(spec, args)
    return path.with_name(path.name.replace("jd_parsing_", f"part{spec.part}_", 1))


def validate_access(spec: ModuleSpec, args: argparse.Namespace) -> None:
    """Require only providers actually used; offline mode cannot call any AI service."""
    from src.config import get_settings

    if args.offline and (args.live or spec.part != 4 or spec.embeddings):
        raise ValueError("--offline requires --part 4 --no-embeddings, without --live")
    if spec.part in (2, 3):
        validate_live(spec)
    elif spec.embeddings:
        settings = get_settings()
        if spec.workers > settings.ai_max_concurrent:
            raise ValueError("--workers exceeds AI_MAX_CONCURRENT")
        key = settings.openai_api_key if spec.embedding_provider == "openai" else settings.google_api_key
        if not key.strip():
            raise ValueError("Configure the selected EMBEDDING_PROVIDER key")


class ModuleRunner(JDRunner):
    """Reuse bounded workers, append-only retry and stopping contracts from part 1."""

    def __init__(self, directory: Path, spec: ModuleSpec) -> None:
        """Initialize no embedding lane unless part 4 explicitly enables it."""
        super().__init__(directory, spec)
        self.method = f"part_{spec.part}"
        self.embedding_gate = RateGate(directory / "embedding-rate.sqlite3", spec.embedding_limits) if spec.embeddings else None

    async def evaluate(self, task: tuple[ModuleInput, int], pacer: ProviderPacer) -> dict:
        """Capture product outputs and actual provider events without repairing failures."""
        item, rep = task
        row = {"case_id": item.id, "method": self.method, "repetition": rep, "schema_valid": False,
               "error_type": None, "error_code": None, "metrics": None, "jd_id": item.case.reference.jd_id if item.case else "guard",
               "expected_blocked": item.fixture["expected_blocked"] if item.fixture else None,
               "gold_cv": bool(item.case)}
        started = perf_counter()
        try:
            result = await self.dispatch(item, pacer)
            row.update(schema_valid=True, metrics=result)
            if self.spec.part == 2:
                result["guard"]["expected_kind"] = item.fixture.get("expected_kind", "clean")
                result["guard"]["kind_correct"] = result["guard"]["kind"] == result["guard"]["expected_kind"]
            if self.spec.part == 3 and result["fallback_count"]:
                row.update(schema_valid=False, error_code="LOCAL_FALLBACK", error_type="NotFullyLLMGenerated")
        except Exception as exc:
            row.update(error_type=type(exc).__name__, error_code=getattr(exc, "code", None),
                       guard_violation=getattr(exc, "status_code", None) == 599)
        row.update(latency_seconds=round(perf_counter() - started, 4), provider_events=list(pacer.events),
                   recorded_at=datetime.now(UTC).isoformat())
        return row

    async def dispatch(self, item: ModuleInput, pacer: ProviderPacer) -> dict:
        """Use only the real production module under test; do not chain unrelated parse calls."""
        from src.models.matching import MatchWeights

        weights = MatchWeights.model_validate(self.spec.weights)
        if self.spec.part == 2:
            return await cv_and_guard(item, pacer)
        if self.spec.part == 3:
            return await interview_questions(item, (pacer, weights))
        return await backend_matching(item, (self.spec, weights, self.spec.threshold, self.embedding_gate, pacer.events))


async def execute(inputs: list[ModuleInput], spec: ModuleSpec, args: argparse.Namespace) -> None:
    """Write short reports even for partial runs; no persistent app database is mutated."""
    directory = module_directory(spec, args)
    directory.mkdir(parents=True, exist_ok=True)
    with session_lock(directory):
        manifest = load_manifest(directory, spec)
        write_json(directory / "dataset_snapshot.json", [item.model_dump(mode="json") for item in inputs])
        try:
            with benchmark_runtime(directory, spec), question_provider_scope() if spec.part == 3 else nullcontext():
                await ModuleRunner(directory, spec).run(inputs, args.retry_failed)
        finally:
            report, rows = export_module_results(directory, manifest, args.report_dir)
            print(f"Results: {directory}\nReport: {report}")
    if len(rows) != len(inputs) * spec.repetitions or any(not row["schema_valid"] for row in rows):
        raise ValueError("Incomplete/failed records retained. Inspect before resume/--retry-failed")


def main() -> None:
    """Require explicit live consent; regenerate saved reports without AI or config changes."""
    args = arguments()
    if args.report_only:
        manifest = json.loads((args.report_only / "session.json").read_text(encoding="utf-8"))
        if manifest["spec"].get("part") != args.part:
            raise ValueError("--report-only directory belongs to another module")
        print(export_module_results(args.report_only, manifest, args.report_dir)[0])
        return
    dataset = Dataset.model_validate_json(args.dataset.read_text(encoding="utf-8"))
    inputs = module_inputs(dataset, args)
    spec = module_spec(dataset, inputs, args)
    print(f"Part {args.part}: {len(inputs)} cases x {spec.repetitions}; embeddings={spec.embeddings}; "
          f"chat RPM={spec.chat_limits.rpm}; operator={spec.operator}")
    print(f"Results: {module_directory(spec, args)}; report directory: {args.report_dir}")
    if args.live or args.offline:
        validate_access(spec, args)
        asyncio.run(execute(inputs, spec, args))
    else:
        print("Dry run: no files or API calls. Add --live, or --offline --no-embeddings for part 4 only.")


if __name__ == "__main__":
    main()
