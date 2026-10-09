"""Run the product's public JD-analysis service on the same ten source JDs."""

from __future__ import annotations

import asyncio
from time import perf_counter

from scripts.eval.run_live_product_benchmark import INPUT, OUTPUT, SAMPLE_JD_IDS, append, completed, read_jsonl
from src.services.job_service import analyze_jd


async def main() -> None:
    target = OUTPUT / "job_analysis.jsonl"
    seen = completed(target)
    rows = [(split, row) for split in ("validation", "test")
            for row in read_jsonl(INPUT / f"jd_{split}.jsonl") if row["id"] in SAMPLE_JD_IDS]
    semaphore = asyncio.Semaphore(3)
    write_lock = asyncio.Lock()

    async def one(split: str, row: dict) -> None:
        key = f"{split}:{row['id']}"
        if key in seen:
            return
        async with semaphore:
            started = perf_counter()
            try:
                result = await analyze_jd(body_text=row["jd_text"])
                payload = {"ok": True, "analysis": result.model_dump(mode="json")}
            except Exception as exc:
                payload = {"ok": False, "error_type": type(exc).__name__}
            payload.update(key=key, latency_seconds=round(perf_counter() - started, 3))
            async with write_lock:
                append(target, payload)
                print(f"job-analysis {len(completed(target))}/{len(rows)} {'ok' if payload['ok'] else payload['error_type']}", flush=True)

    await asyncio.gather(*(one(split, row) for split, row in rows))


if __name__ == "__main__":
    asyncio.run(main())
