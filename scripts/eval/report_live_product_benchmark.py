"""Summarize the saved live run without sending another provider request."""

from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from datetime import UTC, datetime

from scripts.eval.run_live_product_benchmark import INPUT, OUTPUT, read_jsonl, selected_pairs
from src.services.evidence_validator import evidence_exists_in_source
from src.services.skill_matching_policy import canonical_term, normalize_term


def pct(numerator: int, denominator: int) -> float | None:
    return round(100 * numerator / denominator, 2) if denominator else None


def normalized_text(value: str | None) -> str:
    return " ".join((value or "").casefold().split())


def phone(value: str | None) -> str:
    return "".join(char for char in (value or "") if char.isdigit())


def evidence_stats(parsed: dict, source: str) -> tuple[int, int]:
    quotes = [evidence.get("text", "") for values in parsed.values() if isinstance(values, list)
              for item in values if isinstance(item, dict)
              for evidence in item.get("evidence", [])]
    return len(quotes), sum(evidence_exists_in_source(quote, source) for quote in quotes)


def main() -> None:
    metadata = json.loads((OUTPUT / "metadata.json").read_text(encoding="utf-8"))
    jd_output = {row["key"]: row for row in read_jsonl(OUTPUT / "parsed_jds.jsonl")}
    cv_output = {row["key"]: row for row in read_jsonl(OUTPUT / "parsed_cvs.jsonl")}
    pair_output = {row["key"]: row for row in read_jsonl(OUTPUT / "matched_pairs.jsonl")}
    source_jds = {f"{split}:{row['id']}": row for split in ("validation", "test")
                  for row in read_jsonl(INPUT / f"jd_{split}.jsonl")}
    source_cvs = {f"{split}:{row['sample_id']}": row for split in ("validation", "test")
                  for row in read_jsonl(INPUT / f"cv_parser_{split}.jsonl")}
    pairs = selected_pairs()
    expected_jds = {f"{row['split']}:{row['jd_id']}" for row in pairs}
    expected_cvs = {f"{row['split']}:{row['cv_sample_id']}" for row in pairs}
    if set(jd_output) != expected_jds or set(cv_output) != expected_cvs or set(pair_output) != {row["pair_id"] for row in pairs}:
        raise ValueError("The live run is incomplete")

    contacts = Counter()
    skill_counts = Counter()
    entity_counts: dict[str, Counter] = defaultdict(Counter)
    quote_counts = Counter()
    jd_titles = Counter()
    for key, row in cv_output.items():
        if not row["ok"]:
            continue
        gt = source_cvs[key]["ground_truth"]
        parsed = row["parsed"]
        person = parsed["personal_info"]
        expected_name = " ".join(filter(None, [gt.get("first_name"), gt.get("last_name")]))
        for field, expected, actual in (
            ("name", expected_name, person.get("full_name")),
            ("email", gt.get("email"), person.get("email")),
            ("phone", gt.get("phone"), person.get("phone")),
        ):
            if expected:
                contacts[f"{field}_total"] += 1
                compare = phone if field == "phone" else normalized_text
                contacts[f"{field}_correct"] += compare(expected) == compare(actual)
        gold = {canonical_term(item["skill_name"]) for item in gt.get("skills", []) if item.get("skill_name")}
        predicted = {canonical_term(item["name"]) for item in parsed["skills"]}
        skill_counts.update(tp=len(gold & predicted), fp=len(predicted - gold), fn=len(gold - predicted))
        entity_fields = {
            "work_company": ([item.get("company_name") for item in gt.get("experiences", [])],
                             [item.get("company") for item in parsed["work_experience"]]),
            "work_position": ([item.get("job") for item in gt.get("experiences", [])],
                              [item.get("position") for item in parsed["work_experience"]]),
            "education_institution": ([item.get("name") for item in gt.get("educations", [])],
                                      [item.get("institution") for item in parsed["education"]]),
            "education_degree": ([item.get("degree") for item in gt.get("educations", [])],
                                 [item.get("degree") for item in parsed["education"]]),
            "certification": ([item.get("certificate_name") for item in gt.get("certificates", [])],
                              [item.get("name") for item in parsed["certifications"]]),
            "project_title": ([item.get("title") for item in gt.get("projects", [])],
                              [item.get("name") for item in parsed["projects"]]),
            "language": ([item.get("language_name") for item in gt.get("languages", [])],
                         [item.get("name") for item in parsed["languages"]]),
        }
        for field, (expected_items, predicted_items) in entity_fields.items():
            expected_set = {normalize_term(item) for item in expected_items if item}
            predicted_set = {normalize_term(item) for item in predicted_items if item}
            entity_counts[field].update(tp=len(expected_set & predicted_set),
                                        fp=len(predicted_set - expected_set), fn=len(expected_set - predicted_set))
        total, present = evidence_stats(parsed, source_cvs[key]["resume_text"])
        quote_counts.update(cv_total=total, cv_present=present)

    for key, row in jd_output.items():
        if not row["ok"]:
            continue
        parsed = row["parsed"]
        jd_titles["total"] += 1
        jd_titles["exact_normalized"] += normalize_term(parsed.get("job_title") or "") == normalize_term(source_jds[key]["job_title"])
        total, present = evidence_stats(parsed, source_jds[key]["jd_text"])
        quote_counts.update(jd_total=total, jd_present=present)

    valid_pairs = [row for row in pair_output.values() if row["ok"]]
    score_by_bucket = defaultdict(list)
    scores_by_jd = defaultdict(dict)
    arithmetic_failures = 0
    narrative = Counter()
    embedding_changed = 0
    for row in valid_pairs:
        result = row["product"]
        score = result["fit_score"]
        score_by_bucket[row["bucket"]].append(score)
        scores_by_jd[row["jd_id"]][row["bucket"]] = score
        weighted = sum(item["score"] * item["weight"] for item in result["criteria"])
        arithmetic_failures += abs(weighted - score) > 0.1
        embedding_changed += score != row["without_embeddings"]["fit_score"]
        if row["narrative_requested"]:
            narrative["total"] += 1
            narrative["explanation_present"] += bool((result.get("overall_narrative") or "").strip())
            narrative["all_three_levels"] += {item["level"] for item in result["interview_questions"]} == {1, 2, 3}
            narrative["criterion_reasons_complete"] += all((item.get("ai_reason") or "").strip() for item in result["criteria"])

    role_ordering = Counter()
    for scores in scores_by_jd.values():
        if set(scores) == {"positive_candidate", "hard_negative_candidate", "easy_negative_candidate"}:
            for bucket in ("hard_negative_candidate", "easy_negative_candidate"):
                role_ordering["comparisons"] += 1
                role_ordering["higher"] += scores["positive_candidate"] > scores[bucket]
                role_ordering["ties"] += scores["positive_candidate"] == scores[bucket]

    same_role_rows = [row for row in valid_pairs if row["bucket"] == "positive_candidate"]
    same_role_skill_assessments = [item for row in same_role_rows
                                   for item in row["product"]["skill_assessments"] if item["required"]]
    same_role_required_matches = {
        row["key"]: sum(item["matched"] for item in row["product"]["skill_assessments"] if item["required"])
        for row in same_role_rows
    }

    precision = pct(skill_counts["tp"], skill_counts["tp"] + skill_counts["fp"])
    recall = pct(skill_counts["tp"], skill_counts["tp"] + skill_counts["fn"])
    f1 = round(2 * precision * recall / (precision + recall), 2) if precision is not None and recall is not None and precision + recall else None
    entities = {}
    for field, counts in sorted(entity_counts.items()):
        field_precision = pct(counts["tp"], counts["tp"] + counts["fp"])
        field_recall = pct(counts["tp"], counts["tp"] + counts["fn"])
        field_f1 = (round(2 * field_precision * field_recall / (field_precision + field_recall), 2)
                    if field_precision is not None and field_recall is not None and field_precision + field_recall else None)
        entities[field] = {**dict(counts), "precision_pct": field_precision,
                           "recall_pct": field_recall, "f1_pct": field_f1}
    interview_path = OUTPUT / "interview_questions.jsonl"
    interview_rows = read_jsonl(interview_path) if interview_path.exists() else []
    job_path = OUTPUT / "job_analysis.jsonl"
    job_rows = read_jsonl(job_path) if job_path.exists() else []
    summary = {
        "generated_at_utc": datetime.now(UTC).isoformat(), "commit": metadata["commit"],
        "model": metadata["model"], "embedding_model": metadata["embedding_model"],
        "input_sha256": metadata["input_sha256"],
        "counts": {"jds": len(jd_output), "jds_ok": sum(row["ok"] for row in jd_output.values()),
                   "cvs": len(cv_output), "cvs_ok": sum(row["ok"] for row in cv_output.values()),
                   "pairs": len(pair_output), "pairs_ok": len(valid_pairs)},
        "cv_contacts": {field: {"correct": contacts[f"{field}_correct"], "total": contacts[f"{field}_total"],
                                "accuracy_pct": pct(contacts[f"{field}_correct"], contacts[f"{field}_total"])}
                        for field in ("name", "email", "phone")},
        "cv_skills": {**dict(skill_counts), "precision_pct": precision, "recall_pct": recall, "f1_pct": f1},
        "cv_entities": entities,
        "jd_title": {"correct": jd_titles["exact_normalized"], "total": jd_titles["total"]},
        "retained_evidence": {"cv_present": quote_counts["cv_present"], "cv_total": quote_counts["cv_total"],
                              "jd_present": quote_counts["jd_present"], "jd_total": quote_counts["jd_total"]},
        "score_arithmetic_failures": arithmetic_failures,
        "score_changed_vs_raw_deterministic": embedding_changed,
        "embedding_stage_attempts": sum("skill_embeddings" in row.get("stage_timings", {}) for row in valid_pairs),
        "scores_by_bucket": {bucket: {"n": len(values), "mean": round(statistics.mean(values), 2),
                                      "median": round(statistics.median(values), 2),
                                      "min": min(values), "max": max(values)}
                             for bucket, values in score_by_bucket.items()},
        "role_proxy_ordering": dict(role_ordering), "narrative": dict(narrative),
        "same_role_candidate_diagnostic": {
            "pairs": len(same_role_rows),
            "required_skill_assessments": len(same_role_skill_assessments),
            "required_skills_matched": sum(item["matched"] for item in same_role_skill_assessments),
            "pairs_without_required_skill_match": sum(value == 0 for value in same_role_required_matches.values()),
            "pairs_below_50_fit_score": sum(row["product"]["fit_score"] < 50 for row in same_role_rows),
        },
        "interview_generator": {"runs": len(interview_rows), "ok": sum(row["ok"] for row in interview_rows),
                                "three_questions": sum(len(row.get("questions", [])) == 3 for row in interview_rows),
                                "with_rule_validation_problems": sum(bool(row.get("validation_problems")) for row in interview_rows)},
        "job_analysis_endpoint": {"runs": len(job_rows), "ok": sum(row["ok"] for row in job_rows),
                                  "zero_required_skills": sum(row["ok"] and not row["analysis"]["required_skills"] for row in job_rows),
                                  "median_latency_seconds": round(statistics.median(row["latency_seconds"] for row in job_rows), 3) if job_rows else None},
        "latency_seconds": {"jd_median": round(statistics.median(row["latency_seconds"] for row in jd_output.values()), 2),
                            "cv_median": round(statistics.median(row["latency_seconds"] for row in cv_output.values()), 2),
                            "pair_median": round(statistics.median(row["latency_seconds"] for row in pair_output.values()), 2)},
    }
    (OUTPUT / "quality_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
