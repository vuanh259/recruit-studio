"""Exercise the separate product interview-question generator on the 10-JD sample."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from time import perf_counter

from scripts.eval.run_live_product_benchmark import INPUT, OUTPUT, append, completed, read_jsonl, selected_pairs
from src.services.interview_service import _draft_questions, _plan_seeds, _question_problem


def main() -> None:
    path = OUTPUT / "interview_questions.jsonl"
    seen = completed(path)
    matched = {row["key"]: row for row in read_jsonl(OUTPUT / "matched_pairs.jsonl")}
    jds = {f"{split}:{row['id']}": row for split in ("validation", "test")
           for row in read_jsonl(INPUT / f"jd_{split}.jsonl")}
    cvs = {f"{split}:{row['sample_id']}": row for split in ("validation", "test")
           for row in read_jsonl(INPUT / f"cv_parser_{split}.jsonl")}
    pairs = [row for row in selected_pairs() if row["proposed_bucket"] == "positive_candidate"]

    def one(pair: dict) -> dict:
        key = pair["pair_id"]
        start = perf_counter()
        try:
            result = matched[key]["product"]
            detail = {
                "cv_text": cvs[f"{pair['split']}:{pair['cv_sample_id']}"]["resume_text"],
                "jd_body": jds[f"{pair['split']}:{pair['jd_id']}"]["jd_text"],
                "skill_assessments": result["skill_assessments"],
                "criteria": result["criteria"],
            }
            seeds = _plan_seeds(detail)
            questions = _draft_questions(seeds)
            problems = []
            for index, (seed, question) in enumerate(zip(seeds, questions, strict=True)):
                problem = _question_problem(seed, question, questions[:index], None)
                if problem:
                    problems.append({"index": index, "type": problem})
            payload = {"ok": True, "seed_count": len(seeds), "questions": questions,
                       "validation_problems": problems}
        except Exception as exc:
            payload = {"ok": False, "error_type": type(exc).__name__}
        return {"key": key, "jd_id": pair["jd_id"], "split": pair["split"],
                "latency_seconds": round(perf_counter() - start, 3), **payload}

    with ThreadPoolExecutor(max_workers=3) as pool:
        tasks = {pool.submit(one, pair): pair for pair in pairs if pair["pair_id"] not in seen}
        for task in as_completed(tasks):
            row = task.result()
            append(path, row)
            print(f"interview {len(completed(path))}/{len(pairs)} {'ok' if row['ok'] else row['error_type']}", flush=True)


if __name__ == "__main__":
    main()
