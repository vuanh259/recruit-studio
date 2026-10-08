"""Run the actual OpenAI-backed product services on the curated HF corpus.

Outputs are private, resumable JSONL under benchmark/runs/. No reference labels
are sent to the model. A failed request is recorded as a failure, never score 0.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from src.config import get_settings
from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import MatchAnalysisRequest
from src.services.cv_parser import CVParser
from src.services.jd_parser import JDParser
from src.services.llm import get_llm
from src.services.llm_match_analyzer import LLMMatchAnalyzer
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.matching_service import analyze_match

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "eval" / "datasets" / "external" / "curated"
OUTPUT = ROOT / "benchmark" / "runs" / "hf_20261008_small_live_product"
SAMPLE_JD_IDS = {3929, 8889, 1373, 4436, 459534,
                 605720, 604904, 211581, 4745, 604768}
BUCKETS = ("positive_candidate", "hard_negative_candidate", "easy_negative_candidate")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def completed(path: Path) -> set[str]:
    return {row["key"] for row in read_jsonl(path)} if path.exists() else set()


def append(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def safe_failure(exc: Exception) -> dict:
    # SDK exceptions may contain request headers or document text.
    return {"ok": False, "error_type": type(exc).__name__}


def source_hashes() -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for pattern in ("jd_*.jsonl", "cv_parser_*.jsonl", "pair_review_*.jsonl")
        for path in sorted(INPUT.glob(pattern))
    }


def selected_pairs() -> list[dict]:
    queue = [row for split in ("validation", "test")
             for row in read_jsonl(INPUT / f"pair_review_{split}.jsonl")
             if row["jd_id"] in SAMPLE_JD_IDS]
    pairs = []
    for jd_id in sorted(SAMPLE_JD_IDS):
        for bucket in BUCKETS:
            choices = sorted((row for row in queue if row["jd_id"] == jd_id
                              and row["proposed_bucket"] == bucket), key=lambda row: row["cv_sample_id"])
            if not choices:
                raise ValueError(f"No {bucket} for JD {jd_id}")
            pairs.append(choices[0])
    return pairs


async def parse_documents(concurrency: int) -> None:
    llm = get_llm()
    jd_parser = JDParser(llm)
    cv_parser = CVParser(llm)
    semaphore = asyncio.Semaphore(concurrency)
    write_lock = asyncio.Lock()
    pairs = selected_pairs()
    jd_ids = {row["jd_id"] for row in pairs}
    cv_keys = {(row["split"], row["cv_sample_id"]) for row in pairs}
    for kind, prefix, filename in (
        ("jd", "jd", "parsed_jds.jsonl"),
        ("cv", "cv_parser", "parsed_cvs.jsonl"),
    ):
        target = OUTPUT / filename
        seen = completed(target)
        rows = [{**row, "split": split}
                for split in ("validation", "test")
                for row in read_jsonl(INPUT / f"{prefix}_{split}.jsonl")]
        if kind == "jd":
            rows = [row for row in rows if row["id"] in jd_ids]
        else:
            rows = [row for row in rows if (row["split"], row["sample_id"]) in cv_keys]
        keys = [f"{row['split']}:{row['id'] if kind == 'jd' else row['sample_id']}" for row in rows]
        if len(set(keys)) != len(keys):
            raise ValueError(f"Duplicate {kind} source IDs")

        async def one(row: dict) -> None:
            key = f"{row['split']}:{row['id'] if kind == 'jd' else row['sample_id']}"
            if key in seen:
                return
            async with semaphore:
                start = perf_counter()
                try:
                    document = await (jd_parser.parse(row["jd_text"]) if kind == "jd"
                                      else cv_parser.parse(row["resume_text"]))
                    result = {"ok": True, "parsed": document.model_dump(mode="json")}
                except Exception as exc:
                    result = safe_failure(exc)
                result.update(key=key, split=row["split"], source_id=row["id"] if kind == "jd" else row["sample_id"],
                              latency_seconds=round(perf_counter() - start, 3))
                async with write_lock:
                    append(target, result)
                    print(f"{kind} {len(completed(target))}/{len(rows)} {'ok' if result['ok'] else result['error_type']}", flush=True)

        await asyncio.gather(*(one(row) for row in rows))


async def match_pairs(concurrency: int, narrative_per_jd: int) -> None:
    parsed_jds = {row["key"]: row for row in read_jsonl(OUTPUT / "parsed_jds.jsonl")}
    parsed_cvs = {row["key"]: row for row in read_jsonl(OUTPUT / "parsed_cvs.jsonl")}
    pairs = selected_pairs()
    if len({row["pair_id"] for row in pairs}) != len(pairs):
        raise ValueError("Duplicate pair IDs")
    target = OUTPUT / "matched_pairs.jsonl"
    seen = completed(target)
    llm = get_llm()
    analyzer = LLMMatchAnalyzer(llm)
    semaphore = asyncio.Semaphore(concurrency)
    write_lock = asyncio.Lock()
    jd_quotas: dict[str, int] = {}
    narratives = set()
    for pair in pairs:
        key = f"{pair['split']}:{pair['jd_id']}"
        if jd_quotas.get(key, 0) < narrative_per_jd:
            narratives.add(pair["pair_id"])
            jd_quotas[key] = jd_quotas.get(key, 0) + 1

    async def one(pair: dict) -> None:
        key = pair["pair_id"]
        if key in seen:
            return
        jd_row = parsed_jds.get(f"{pair['split']}:{pair['jd_id']}")
        cv_row = parsed_cvs.get(f"{pair['split']}:{pair['cv_sample_id']}")
        if not jd_row or not cv_row or not jd_row["ok"] or not cv_row["ok"]:
            append(target, {"key": key, "ok": False, "error_type": "PARSER_UNAVAILABLE",
                            "split": pair["split"], "bucket": pair["proposed_bucket"]})
            return
        async with semaphore:
            start = perf_counter()
            try:
                jd = StructuredJD.model_validate(jd_row["parsed"])
                cv = StructuredCV.model_validate(cv_row["parsed"])
                deterministic = analyze_match(cv, jd)
                timings = {}
                enhanced = await run_match_analysis(
                    MatchAnalysisRequest(cv=cv, jd=jd, use_embeddings=True,
                                         enhance_with_llm=key in narratives),
                    llm_analyzer=analyzer if key in narratives else None,
                    timings=timings,
                )
                result = {"ok": True, "without_embeddings": deterministic.model_dump(mode="json"),
                          "product": enhanced.model_dump(mode="json"), "stage_timings": timings,
                          "narrative_requested": key in narratives}
            except Exception as exc:
                result = safe_failure(exc)
            result.update(key=key, split=pair["split"], jd_id=pair["jd_id"],
                          cv_sample_id=pair["cv_sample_id"], bucket=pair["proposed_bucket"],
                          role_proxy_relevant=pair["proposed_relevant_by_role"],
                          latency_seconds=round(perf_counter() - start, 3))
            async with write_lock:
                append(target, result)
                print(f"pair {len(completed(target))}/{len(pairs)} {'ok' if result['ok'] else result['error_type']}", flush=True)

    await asyncio.gather(*(one(pair) for pair in pairs))


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("parse", "match", "all"), default="all")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--narrative-per-jd", type=int, default=1)
    args = parser.parse_args()
    if not 1 <= args.concurrency <= 8 or not 0 <= args.narrative_per_jd <= 5:
        parser.error("concurrency must be 1–8 and narrative-per-jd 0–5")
    settings = get_settings()
    if settings.ai_provider != "openai" or not settings.openai_api_key:
        parser.error("A configured OpenAI key is required")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    metadata_path = OUTPUT / "metadata.json"
    metadata = {"started_at_utc": datetime.now(UTC).isoformat(), "commit": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "provider": settings.ai_provider, "model": settings.active_model_name,
        "embedding_model": settings.active_embedding_model,
        "llm_temperature": settings.llm_temperature,
        "input_sha256": source_hashes(), "narrative_per_jd": args.narrative_per_jd,
        "selected_pair_ids": [row["pair_id"] for row in selected_pairs()]}
    if metadata_path.exists():
        previous = json.loads(metadata_path.read_text(encoding="utf-8"))
        for field in ("commit", "provider", "model", "embedding_model", "input_sha256", "narrative_per_jd", "selected_pair_ids"):
            if previous[field] != metadata[field]:
                raise ValueError(f"Cannot resume with different {field}")
    else:
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.stage in ("parse", "all"):
        await parse_documents(args.concurrency)
    if args.stage in ("match", "all"):
        await match_pairs(args.concurrency, args.narrative_per_jd)


if __name__ == "__main__":
    asyncio.run(main())
