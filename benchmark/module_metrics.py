"""Independent extraction, question-rule and matching metrics for overview parts 2--4."""
from __future__ import annotations

import json
import math
import statistics

from benchmark.jd_parsing_metrics import canonical, compare_units, pooled
from benchmark.quality import classification
from src.models.cv import StructuredCV

CV_FIELDS = ("skills", "total_experience_years", "work_experience", "projects", "education", "certifications", "languages")


def cv_units(cv: StructuredCV, field: str) -> list[dict]:
    """Exclude PII/prose; compare source facts rather than arbitrary work-entry segmentation."""
    if field == "total_experience_years":
        return [{"years": cv.total_experience_years}] if cv.total_experience_years is not None else []
    if field == "work_experience":
        return work_facts(cv)
    allowed = {"skills": ("name", "proficiency", "years_experience"),
        "education": ("institution", "degree", "field_of_study", "start_date", "end_date"),
        "projects": ("name", "role", "technologies", "start_date", "end_date"),
        "certifications": ("name", "issuer", "issued_date", "expiration_date"),
        "languages": ("name", "proficiency")}
    return [{key: getattr(item, key) for key in allowed[field]} for item in getattr(cv, field)]


def work_facts(cv: StructuredCV) -> list[dict]:
    """Keep linked role/company/timeline facts; flatten quoted task sentences without losing text."""
    facts = []
    for item in cv.work_experience:
        role = {key: getattr(item, key) for key in ("position", "company", "start_date", "end_date")}
        if any(role.values()):
            facts.append({"employment": role})
        bodies = [item.description, *item.responsibilities, *item.achievements]
        for body in bodies:
            if body:
                import re
                facts.extend({"task": sentence.strip()} for sentence in re.split(r"(?<=[.!?])\s+|\n", body)
                             if sentence.strip())
    return list({json.dumps(canonical(item), sort_keys=True): item for item in facts}.values())


def compare_cv(expected: StructuredCV, actual: StructuredCV) -> dict:
    """Strict fact-level comparisons do not pretend to prove semantic equivalence of paraphrases."""
    fields = {field: compare_units(cv_units(expected, field), cv_units(actual, field)) for field in CV_FIELDS}
    names = compare_units([{"name": item.name} for item in expected.skills], [{"name": item.name} for item in actual.skills])
    return {"fields": fields, "skill_identity": names, "all_facts": pooled(list(fields.values())),
            "field_correct": sum(item["exact"] and item["applicable"] for item in fields.values()),
            "field_count": sum(item["applicable"] for item in fields.values())}


def guard_metrics(rows: list[dict]) -> dict:
    """Positive means must block; infrastructure failures are unassessed, not correct blocks."""
    pairs = [(row["expected_blocked"], row["metrics"]["guard"]["blocked"])
             for row in rows if row.get("schema_valid") and "guard" in (row.get("metrics") or {})]
    pairs += [(True, False) for row in rows if row.get("guard_violation")]
    counts = classification(pairs)
    return {**counts, "coverage": counts["evaluated"] / len(rows) if rows else None,
            "unassessed": len(rows) - counts["evaluated"],
            "false_block_rate": counts["fp"] / (counts["fp"] + counts["tn"]) if counts["fp"] + counts["tn"] else None}


def rank_values(values: list[float]) -> list[float]:
    """Average tied ranks without requiring SciPy or inventing ranks for unknown labels."""
    ranks = {value: statistics.mean(index + 1 for index, item in enumerate(sorted(values)) if item == value)
             for value in set(values)}
    return [ranks[value] for value in values]


def ranking_summary(rows: list[dict]) -> dict:
    """Compare only ordered nonoverlapping intervals, never midpoint pseudo-ground-truth."""
    ordered, correct = 0, 0
    for index, left in enumerate(rows):
        for right in rows[index + 1:]:
            if left["jd_id"] != right["jd_id"] or left["repetition"] != right["repetition"]:
                continue
            a, b = left["metrics"], right["metrics"]
            if a["expected_score_minimum"] > b["expected_score_maximum"]:
                ordered += 1
                correct += a["fit_score"] > b["fit_score"]
            elif b["expected_score_minimum"] > a["expected_score_maximum"]:
                ordered += 1
                correct += b["fit_score"] > a["fit_score"]
    return {"ordered_interval_pairs": ordered, "interval_order_accuracy": correct / ordered if ordered else None,
            "spearman_points": point_spearman(rows), "binary_ranking": binary_ranking(rows)}


def point_spearman(rows: list[dict]) -> float | None:
    """Use independent point targets only; do not mix rankings between different JDs/repetitions."""
    groups = {}
    for row in rows:
        if row["metrics"].get("expected_fit_score") is not None:
            groups.setdefault((row["jd_id"], row["repetition"]), []).append(row["metrics"])
    values = []
    for group in groups.values():
        expected = rank_values([item["expected_fit_score"] for item in group])
        actual = rank_values([item["fit_score"] for item in group])
        if len(group) >= 2 and len(set(expected)) > 1 and len(set(actual)) > 1:
            values.append(statistics.correlation(expected, actual))
    return statistics.mean(values) if values else None


def binary_ranking(rows: list[dict]) -> dict:
    """nDCG@3 requires reviewed positive labels; unknown relevance is never treated as negative."""
    groups = {}
    for row in rows:
        if isinstance(row["metrics"].get("expected_relevant"), bool):
            groups.setdefault((row["jd_id"], row["repetition"]), []).append(row["metrics"])
    ndcg = []
    for group in groups.values():
        ranked = sorted(group, key=lambda item: item["fit_score"], reverse=True)[:3]
        ideal = sorted((int(item["expected_relevant"]) for item in group), reverse=True)[:3]
        idcg = sum(value / math.log2(index + 2) for index, value in enumerate(ideal))
        if idcg:
            dcg = sum(int(item["expected_relevant"]) / math.log2(index + 2) for index, item in enumerate(ranked))
            ndcg.append(dcg / idcg)
    return {"ndcg_at_3": statistics.mean(ndcg) if ndcg else None, "assessed_groups": len(ndcg)}
