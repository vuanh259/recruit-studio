"""Run a frozen evidence-contract experiment; never tune labels after results."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from benchmark.reliability import PacedLLM, ProviderPacer
from src.config import get_settings
from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import MatchWeights
from src.services.cv_parser import CVParser
from src.services.evidence_contract import EvidenceContractAssessor, compile_contract
from src.services.jd_parser import JDParser
from src.services.llm import get_llm
from src.services.matching_service import analyze_match

OUT = Path("output/part5-contract")


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_previous(path: Path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    snapshot = json.loads(path.with_name("dataset_snapshot.json").read_text(encoding="utf-8"))
    texts = {c["id"]: c for c in snapshot["cases"]}
    return [r for r in rows if r["method"] == "recruit_studio" and r["schema_valid"]], texts, snapshot["weights"]


async def experiment(challenge, reuse: Path | None = None, previous_run: Path | None = None):
    settings = get_settings()
    if settings.ai_quota_fallback_enabled:
        raise ValueError("Disable AI_QUOTA_FALLBACK_ENABLED to avoid mixing providers")
    old_rows, texts, weights = load_previous(previous_run) if previous_run else ([], {}, None)
    total = len(challenge["cases"]) + len(old_rows)
    run = OUT / datetime.now(UTC).strftime("run_%Y%m%dT%H%M%S")
    run.mkdir(parents=True)
    paths = [*Path("src").rglob("*.py"), Path(__file__), OUT / "challenge.json"]
    metadata = {"protocol": "evidence-contract-experiment-v2", "provider": settings.ai_provider,
                "model": settings.active_model_name, "threshold": 70, "request_interval": 6,
                "baseline": "v22 deterministic scorer; no embeddings/narrative",
                "alternative": "confirmed typed JD -> semantic evidence -> quote validation -> binary score bounds",
                "label_status": "synthetic provisional; no human semantic review",
                "source_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    if previous_run:
        metadata["previous_run"] = str(previous_run)
        metadata["previous_run_sha256"] = hashlib.sha256(previous_run.read_bytes()).hexdigest()
    reused = {}
    if reuse:
        reused = {r["id"]: r for r in json.loads((reuse / "records.json").read_text(encoding="utf-8"))
                  if r["split"] == "synthetic_development"}
        metadata["baseline_reused_from"] = str(reuse)
        metadata["baseline_sha256"] = hashlib.sha256((reuse / "records.json").read_bytes()).hexdigest()
    save(run / "metadata.json", metadata)
    pacer = ProviderPacer(interval=6, retries=1, backoff=60)
    llm = PacedLLM(get_llm(temperature=0, max_retries=0), pacer)
    assessor = EvidenceContractAssessor(llm)
    records, parsing = [], {}
    # Independent parsing diagnostics; confirmed JD is pinned for scoring trials.
    for key, data in challenge["jds"].items():
        if reuse:
            parsing = json.loads((reuse / "jd_parsing.json").read_text(encoding="utf-8"))
            save(run / "jd_parsing.json", parsing)
            break
        try:
            parsed = await JDParser(llm, enforce_total_timeout=False).parse(data["text"])
            confirmed = compile_contract(StructuredJD.model_validate(data["structured"]), data["text"])
            actual = compile_contract(parsed, data["text"])
            parsing[key] = {"parsed": parsed.model_dump(), "confirmed_clauses": len(confirmed.clauses),
                            "parsed_clauses": len(actual.clauses), "unconfirmed": sum(c.needs_confirmation for c in actual.clauses)}
        except Exception as exc:
            parsing[key] = {"error": type(exc).__name__}
        save(run / "jd_parsing.json", parsing)
    for case in challenge["cases"]:
        data = challenge["jds"][case["jd_id"]]
        jd = StructuredJD.model_validate(data["structured"])
        row = {"id": case["id"], "split": "synthetic_development", "expected": case["expected_decision"]}
        started = perf_counter()
        try:
            if reuse:
                previous = reused[case["id"]]
                row["baseline"] = previous["baseline"]
                row["parsed_cv"] = previous["parsed_cv"]
            else:
                cv = await CVParser(llm).parse(case["cv_text"])
                row["baseline"] = analyze_match(cv, jd).model_dump()
                row["parsed_cv"] = cv.model_dump()
        except Exception as exc:
            row["baseline_error"] = type(exc).__name__
        try:
            contract = compile_contract(jd, data["text"])
            row["contract"] = contract.model_dump()
            row["alternative"] = (await assessor.assess(contract, case["cv_text"])).model_dump()
        except Exception as exc:
            row["alternative_error"] = type(exc).__name__
        row["latency_combined_seconds"] = round(perf_counter()-started, 3)
        records.append(row)
        save(run / "records.json", records)
        print(f"{len(records)}/{total} {case['id']} baseline={row.get('baseline', {}).get('fit_score')} alternative={row.get('alternative', {}).get('fit_score')} {row.get('alternative', {}).get('decision', row.get('alternative_error'))}", flush=True)
    pinned = {}
    for old in old_rows:
        key = old["case_id"]
        jd = pinned.setdefault(key, StructuredJD.model_validate(old["raw"]["parsed_jd"]))
        contract = compile_contract(jd, texts[key]["jd_text"])
        row = {"id": key, "repetition": old["repetition"], "split": "known_regression",
               "baseline": analyze_match(StructuredCV.model_validate(old["raw"]["parsed_cv"]), jd,
                    weights=MatchWeights.model_validate(weights)).model_dump(), "contract": contract.model_dump()}
        try:
            row["alternative"] = (await assessor.assess(contract, texts[key]["cv_text"], MatchWeights.model_validate(weights))).model_dump()
        except Exception as exc:
            row["alternative_error"] = type(exc).__name__
        records.append(row)
        save(run / "records.json", records)
        print(f"{len(records)}/{total} {key} alternative={row.get('alternative', {}).get('fit_score')} {row.get('alternative', {}).get('decision', row.get('alternative_error'))}", flush=True)
    save(run / "provider_events.json", pacer.events)
    metadata["completed_at"] = datetime.now(UTC).isoformat()
    save(run / "metadata.json", metadata)
    print(run, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--reuse-baseline", type=Path)
    parser.add_argument("--previous-run", type=Path, help="Optional saved raw_outputs.json with adjacent dataset_snapshot.json")
    args = parser.parse_args()
    challenge = json.loads((OUT / "challenge.json").read_text(encoding="utf-8"))
    if args.live:
        asyncio.run(experiment(challenge, args.reuse_baseline, args.previous_run))
    else:
        print(f"Validated {len(challenge['cases'])} synthetic cases; use --live for Google/provider calls.")
