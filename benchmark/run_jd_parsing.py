"""Part 1: benchmark the real JD parser against reviewed MVP40 v3 JD references."""
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import re
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from time import perf_counter
from typing import Any

from pydantic import BaseModel, Field

from benchmark.jd_parsing_metrics import aggregate_jd_metrics, compare_jd, jd_summary
from benchmark.pacing import RateGate
from benchmark.reliability import PacedLLM, ProviderPacer
from benchmark.run_benchmark import Dataset
from benchmark.run_session import DATASET, make_spec
from benchmark.session import (
    SessionSpec,
    append_record,
    benchmark_runtime,
    load_manifest,
    read_records,
    record_key,
    session_lock,
)
from src.models.jd import StructuredJD
from src.services.jd_parser import JD_PARSER_SYSTEM_PROMPT, JDParser
from src.services.llm import get_llm

VIETNAM_TIME = timezone(timedelta(hours=7))


class JDInput(BaseModel):
    """Only a JD and its reference; CVs and matching answers never reach this runner."""

    jd_id: str
    text: str
    reference: StructuredJD
    review: dict[str, Any]


class JDParseSpec(SessionSpec):
    """Reuse isolated CLI runtime and strict manifests without the three-method workflow."""

    operator: str = Field(min_length=1)


def arguments() -> argparse.Namespace:
    """A dry run is the default; real provider use always requires --live."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", nargs="?", type=Path, default=DATASET)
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
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--allow-provisional", action="store_true")
    parser.add_argument("--report-only", type=Path, help="Append aggregate metrics to an existing run report; no AI")
    return parser.parse_args()


def inputs_from_dataset(dataset: Dataset, args: argparse.Namespace) -> list[JDInput]:
    """Deduplicate JD texts and validate reference hashes and only the selected JD approvals."""
    keys = list(dataset.reference_jds)
    if args.jd_batch is not None:
        if not 1 <= args.jd_batch <= len(keys):
            raise ValueError(f"--jd-batch must be between 1 and {len(keys)}")
        keys = [keys[args.jd_batch - 1]]
    result = []
    for key in keys:
        reference = dataset.reference_jds[key]
        texts = {case.jd_text for case in dataset.cases if case.reference and case.reference.jd_id == key}
        if len(texts) != 1 or hashlib.sha256(next(iter(texts)).encode()).hexdigest() != reference.jd_sha256:
            raise ValueError(f"JD source/reference mismatch: {key}")
        if reference.review.status != "approved" and not args.allow_provisional:
            raise ValueError(f"JD {key} needs human approval or --allow-provisional")
        result.append(JDInput(jd_id=key, text=next(iter(texts)), reference=reference.structured_jd,
                              review=reference.review.model_dump(mode="json")))
    if not result:
        raise ValueError("Dataset has no JD references")
    return result


def specification(dataset: Dataset, inputs: list[JDInput], args: argparse.Namespace) -> JDParseSpec:
    """Freeze source/reference, parser code, provider configuration and execution author."""
    options = argparse.Namespace(**{**vars(args), "smoke": False, "headroom": .8, "embedding_provider": None,
                                   "embedding_model": None, "embedding_rpm": None, "embedding_tpm": 200_000})
    base = make_spec(dataset, options).model_dump(mode="json")
    snapshot = json.dumps([item.model_dump(mode="json") for item in inputs], sort_keys=True, ensure_ascii=False)
    return JDParseSpec(**{**base, "protocol": "golden-jd-parsing", "case_ids": [item.jd_id for item in inputs],
                          "dataset_sha256": hashlib.sha256(snapshot.encode()).hexdigest(),
                          "prompt_version": hashlib.sha256(JD_PARSER_SYSTEM_PROMPT.encode()).hexdigest(),
                          "operator": args.operator.strip()})


def output_directory(spec: JDParseSpec, args: argparse.Namespace) -> Path:
    """Deterministic names permit resume; changed code/config chooses a different directory."""
    digest = hashlib.sha256(spec.model_dump_json().encode()).hexdigest()[:10]
    model = re.sub(r"[^A-Za-z0-9_-]+", "-", spec.model).strip("-")
    return args.session_dir or Path("benchmark/runs") / f"jd_parsing_{spec.provider}_{model}_{digest}"


def validate_live(spec: JDParseSpec) -> None:
    """Only the chat key is required; no embedding, DB, Drive or UI is used."""
    from src.config import get_settings

    settings = get_settings()
    key = settings.google_api_key if spec.provider == "google" else settings.openai_api_key
    if not key.strip() or not spec.model.strip():
        raise ValueError("Configure the selected AI_PROVIDER key and MODEL_NAME in .env")
    if spec.workers > settings.ai_max_concurrent:
        raise ValueError("--workers exceeds AI_MAX_CONCURRENT")
    if not 256 <= spec.chat_limits.output_tokens <= 32768:
        raise ValueError("--max-output-tokens must be between 256 and 32768")


async def evaluate_jd(task: tuple[JDInput, int], pacer: ProviderPacer) -> dict:
    """Call the unmodified product parser; record stable errors without provider messages/secrets."""
    item, repetition = task
    row = {"case_id": item.jd_id, "method": "jd_parser", "repetition": repetition,
           "schema_valid": False, "error_type": None, "error_code": None, "parsed_jd": None, "metrics": None}
    started = perf_counter()
    try:
        llm = PacedLLM(get_llm(max_retries=0), pacer)
        parsed = await JDParser(llm, enforce_total_timeout=False).parse(item.text)
        row.update(schema_valid=True, parsed_jd=parsed.model_dump(mode="json"),
                   metrics=compare_jd(item.reference, parsed))
    except Exception as exc:
        row.update(error_type=type(exc).__name__, error_code=getattr(exc, "code", None))
    row.update(latency_seconds=round(perf_counter() - started, 4), provider_events=list(pacer.events),
               recorded_at=datetime.now(UTC).isoformat())
    return row


class JDRunner:
    """Bounded fresh JD calls, append-only checkpoints and shared per-minute quota admission."""

    method = "jd_parser"

    def __init__(self, directory: Path, spec: JDParseSpec) -> None:
        """Create a single chat lane, without even initializing an embedding provider."""
        self.directory, self.spec = directory, spec
        self.gate = RateGate(directory / "chat-rate.sqlite3", spec.chat_limits)
        self.rows = read_records(directory)
        self.stop = asyncio.Event()

    async def run(self, inputs: list[JDInput], retry_failed: bool) -> None:
        """Resume only missing identities; retry failures only on explicit request."""
        planned = {(item.jd_id, self.method, rep) for item in inputs for rep in range(1, self.spec.repetitions + 1)}
        previous = {record_key(row): row for row in self.rows}
        if set(previous) - planned:
            raise ValueError("Journal has records outside this JD parsing plan")
        queue = asyncio.Queue()
        for item in inputs:
            for rep in range(1, self.spec.repetitions + 1):
                old = previous.get((item.jd_id, self.method, rep))
                if old is None or retry_failed and not old["schema_valid"]:
                    queue.put_nowait((item, rep))
        workers = [asyncio.create_task(self.worker(queue)) for _ in range(self.spec.workers)]
        try:
            await asyncio.gather(*workers)
        finally:
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)

    async def worker(self, queue: asyncio.Queue) -> None:
        """Finish and durably save admitted work; terminal provider failures stop new jobs."""
        while not self.stop.is_set():
            try:
                task = queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            pacer = ProviderPacer(gate=self.gate, retries=self.spec.retries, backoff=2)
            row = await self.evaluate(task, pacer)
            row["attempt_number"] = 1 + sum(record_key(old) == record_key(row) for old in self.rows)
            append_record(self.directory, row)
            self.rows.append(row)
            status = "OK" if row["schema_valid"] else row["error_code"] or row["error_type"]
            print(f"{row['case_id']} r{row['repetition']}: {status}", flush=True)
            if not row["schema_valid"] and any(event.get("terminal") or event.get("status_code") in
                    (400, 401, 403, 404, 429) for event in row["provider_events"]):
                self.stop.set()

    async def evaluate(self, task: tuple[JDInput, int], pacer: ProviderPacer) -> dict:
        """Default product JD adapter; module runners reuse checkpoint/concurrency behavior."""
        return await evaluate_jd(task, pacer)


def write_json(path: Path, data: Any) -> None:
    """Write derived local artifacts; the original journal remains append-only."""
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def percent(value: float | None) -> str:
    """Display undefined metrics as N/A, not zero or a perfect score."""
    return "N/A" if value is None else f"{100 * value:.1f}%"


def report_table(inputs: list[JDInput], rows: list[dict], repetitions: int) -> list[str]:
    """Keep the report to one row per distinct JD, aggregating only measured outputs."""
    lines = ["| JD | Parse OK | Kỹ năng/OR F1 | Kèm điều kiện F1 | Trường khớp | TB (s) | Ổn định |",
             "| --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    for item in inputs:
        summary = jd_summary([row for row in rows if row["case_id"] == item.jd_id])
        stable = summary["stable_scored_fields"]
        seconds = f"{summary['mean_latency_seconds']:.1f}" if summary["attempted"] else "N/A"
        lines.append(f"| {item.jd_id} | {summary['successful']}/{repetitions} | "
                     f"{percent(summary['skill_identity']['f1'])} | {percent(summary['skill_conditions']['f1'])} | "
                     f"{summary['field_correct']}/{summary['field_count']} | {seconds} | "
                     f"{'N/A' if stable is None else 'Có' if stable else 'Không'} |")
    return lines


def write_report(directory: Path, inputs: list[JDInput], metadata: dict) -> Path:
    """Publish a short Vietnamese report with scope, method, people, local time and results."""
    spec = JDParseSpec.model_validate(metadata["spec"])
    rows = metadata["rows"]
    reviewers = sorted({item.review.get("reviewer") or "chưa duyệt" for item in inputs})
    times = [datetime.fromisoformat(metadata[key]).astimezone(VIETNAM_TIME)
             for key in ("started_at", "updated_at")]
    report = directory / f"BAO_CAO_JD_PARSE_{metadata['run_name']}.md"
    lines = ["# Benchmark phần 1 — Parse JD", "",
             f"- Chấm: {len(inputs)} JD v3 × {spec.repetitions} lần; không chạy CV/matching/embedding.",
             "- Cách: JDParser thật (LLM + chuẩn hóa/đối chiếu nguồn) → code so với JSON golden; không LLM-judge.",
             f"- Model: `{spec.provider}/{spec.model}`; người chạy: {spec.operator}; duyệt golden: {', '.join(reviewers)}.",
             f"- Thời gian: {times[0]:%d/%m/%Y %H:%M:%S} → {times[1]:%d/%m/%Y %H:%M:%S} (Việt Nam).",
             f"- Tiến độ: {len(rows)}/{len(inputs) * spec.repetitions}; lỗi parse: {sum(not row['schema_valid'] for row in rows)}.",
             "", *report_table(inputs, rows, spec.repetitions), "",
             "Trường: chức danh, kỹ năng bắt buộc/ưu tiên, kinh nghiệm, học vấn, chứng chỉ, ngoại ngữ; "
             "không chấm văn xuôi/evidence. Trường rỗng cả hai bên là N/A. F1/trường chỉ trên output thành công.",
             "Ổn định chỉ xét các trường trên khi có ≥2 output thành công; không đồng nghĩa đúng. "
             "Nhãn v3 có thể cần duyệt lại cho parse-only; sai khác không tự chứng minh lỗi parser.",
             f"Chi tiết và output: `{metadata['run_path']}`. TB gồm chờ quota/retry; không sửa golden/điểm."]
    directory.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join([*lines, "", *aggregate_table(rows)]) + "\n", encoding="utf-8")
    return report


def aggregate_table(rows: list[dict]) -> list[str]:
    """Show micro counts, explicitly separating extraction from closed-set field presence."""
    summary = aggregate_jd_metrics(rows)
    lines = ["<!-- aggregate-metrics:start -->", "## Kết quả tổng hợp", "",
             "| Phép đo | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for key, label in (("skills", "Kỹ năng/OR"), ("conditions", "Kỹ năng kèm điều kiện"),
                       ("all_fields", "Toàn bộ đơn vị nghiệp vụ"), ("field_presence", "Có/không có nhóm trường")):
        item = summary[key]
        lines.append(f"| {label} | {item['tp']} | {item['fp']} | {item['fn']} | {item.get('tn', 'N/A')} | "
                     f"{percent(item['precision'])} | {percent(item['recall'])} | {percent(item['f1'])} | "
                     f"{percent(item.get('accuracy'))} |")
    lines += ["", f"Parse thành công: {summary['successful']}/{summary['attempted']}; "
              f"trường khớp chính xác: {summary['exact_fields']}/{summary['applicable_fields']}.",
              "TP/FP/FN trích xuất là số đơn vị đúng/thừa/thiếu (micro). TN và Accuracy trích xuất là N/A "
              "vì không có tập âm hữu hạn. Hàng cuối chỉ đo sự hiện diện của 7 nhóm trường, không đo đúng nội dung. "
              "Các phép đo nội dung loại output lỗi; đọc cùng tỷ lệ parse thành công.", "<!-- aggregate-metrics:end -->"]
    return lines


def append_existing_summary(directory: Path, report_dir: Path) -> Path:
    """Append/refresh only the marked summary, preserving original run time and narrative."""
    rows = json.loads((directory / "results.json").read_text(encoding="utf-8"))
    report = report_dir / f"BAO_CAO_JD_PARSE_{directory.name}.md"
    original = report.read_text(encoding="utf-8")
    block = "\n".join(aggregate_table(rows)) + "\n"
    pattern = r"<!-- aggregate-metrics:start -->.*?<!-- aggregate-metrics:end -->\n?"
    updated = re.sub(pattern, lambda _: block, original, flags=re.S) if re.search(pattern, original, re.S) else original.rstrip() + "\n\n" + block
    report.write_text(updated, encoding="utf-8")
    return report


def export_results(directory: Path, inputs: list[JDInput], manifest: dict) -> dict:
    """Retain every attempt and export latest-per-identity results with explicit failures."""
    journal = read_records(directory)
    rows = list({record_key(row): row for row in journal}.values())
    metadata = {**manifest, "updated_at": datetime.now(UTC).isoformat(), "run_name": directory.name,
                "run_path": directory.as_posix(), "attempt_count": len(journal),
                "original_failed_attempts": sum(not row["schema_valid"] for row in journal), "rows": rows}
    write_json(directory / "results.json", rows)
    write_csv(directory / "results.csv", rows)
    write_json(directory / "summary.json", {item.jd_id: jd_summary([row for row in rows if row["case_id"] == item.jd_id])
                                           for item in inputs})
    write_json(directory / "differences.json", [{"jd_id": row["case_id"], "repetition": row["repetition"],
                "error_type": row["error_type"], "fields": row["metrics"]["fields"] if row["metrics"] else None}
                for row in rows])
    write_json(directory / "metadata.json", {key: value for key, value in metadata.items() if key != "rows"})
    return metadata


def write_csv(path: Path, rows: list[dict]) -> None:
    """Export measured values only; a failed parse has blank, not zero, metrics."""
    columns = ("jd_id", "repetition", "schema_valid", "error_type", "skill_precision", "skill_recall",
               "skill_f1", "skill_conditions_f1", "field_correct", "field_count", "latency_seconds")
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            metrics = row["metrics"] or {}
            skills = metrics.get("skill_identity", {})
            writer.writerow({"jd_id": row["case_id"], "repetition": row["repetition"],
                "schema_valid": row["schema_valid"], "error_type": row["error_type"],
                **{f"skill_{key}": skills.get(key) for key in ("precision", "recall", "f1")},
                "skill_conditions_f1": metrics.get("skill_conditions", {}).get("f1"),
                "field_correct": metrics.get("field_correct"), "field_count": metrics.get("field_count"),
                "latency_seconds": row["latency_seconds"]})


async def execute(inputs: list[JDInput], spec: JDParseSpec, args: argparse.Namespace) -> None:
    """Guard ownership of the run directory and export even after interruption/errors."""
    directory = output_directory(spec, args)
    directory.mkdir(parents=True, exist_ok=True)
    with session_lock(directory):
        manifest = load_manifest(directory, spec)
        write_json(directory / "dataset_snapshot.json", [item.model_dump(mode="json") for item in inputs])
        try:
            with benchmark_runtime(directory, spec):
                await JDRunner(directory, spec).run(inputs, args.retry_failed)
        finally:
            metadata = export_results(directory, inputs, manifest)
            report = write_report(args.report_dir, inputs, metadata)
            print(f"Results: {directory}\nReport: {report}")
    if len(metadata["rows"]) != len(inputs) * spec.repetitions or any(not row["schema_valid"] for row in metadata["rows"]):
        raise ValueError("Incomplete/failed evaluations retained; inspect results before resume/--retry-failed")


def main() -> None:
    """Plan without writes/API; an explicit live command runs only part 1."""
    args = arguments()
    try:
        if getattr(args, "report_only", None):
            print(append_existing_summary(args.report_only, args.report_dir))
            return
        dataset = Dataset.model_validate_json(args.dataset.read_text(encoding="utf-8"))
        inputs = inputs_from_dataset(dataset, args)
        spec = specification(dataset, inputs, args)
        directory = output_directory(spec, args)
        print(f"Part 1: {len(inputs)} unique JDs x {spec.repetitions} = {len(inputs) * spec.repetitions} parses; "
              "0 CV parses, 0 matching calls, 0 embeddings")
        print(f"Chat: {spec.provider}/{spec.model}; RPM={spec.chat_limits.rpm}, workers={spec.workers}; "
              "schema repair/transport retries may add calls")
        print(f"Results when live: {directory}\nShort report directory: {args.report_dir}")
        if args.live:
            validate_live(spec)
            asyncio.run(execute(inputs, spec, args))
        else:
            print("Dry run only: no files written, no API calls. Add --live when ready.")
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
