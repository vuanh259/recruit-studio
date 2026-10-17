"""Independent field-level JD comparisons; no product scorer or model-as-judge."""
from __future__ import annotations

import json
import unicodedata
from collections import Counter
from typing import Any

from benchmark.quality import classification
from src.models.jd import StructuredJD

FIELDS = {
    "required_skills": ("minimum_years", "proficiency", "hard_required"),
    "preferred_skills": ("minimum_years", "proficiency", "hard_required"),
    "experience_requirements": ("minimum_years_total", "minimum_years_relevant", "relevant_roles",
                                "relevant_domains", "required"),
    "education_requirements": ("minimum_level", "fields_of_study", "required"),
    "certification_requirements": ("name", "required"),
    "language_requirements": ("name", "proficiency", "required"),
}
ALIASES = {"vuejs": "vue.js", "js": "javascript"}


def canonical(value: Any) -> Any:
    """Ignore case, Unicode/spacing and reviewed aliases, not unknown semantic differences."""
    if isinstance(value, str):
        text = " ".join(unicodedata.normalize("NFKC", value).casefold().split())
        text = "/".join(part.strip() for part in text.split("/"))
        return ALIASES.get(text, text)
    if isinstance(value, list):
        return sorted((canonical(item) for item in value), key=repr)
    if isinstance(value, dict):
        return {key: canonical(item) for key, item in sorted(value.items())}
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value


def skill_unit(item: dict) -> dict:
    """Compare a whole OR group, never silently split or collapse its alternatives."""
    return {"options": item["alternatives"] or [item["name"]]}


def field_units(jd: StructuredJD, field: str) -> list[dict]:
    """Project seven scored fields, excluding evidence and free-form administrative prose."""
    if field == "job_title":
        return [{"job_title": jd.job_title}] if jd.job_title else []
    result = []
    for item in getattr(jd, field):
        value = item.model_dump(mode="json")
        unit = {key: value[key] for key in FIELDS[field]}
        if field in ("required_skills", "preferred_skills"):
            unit.update(skill_unit(value))
        result.append(unit)
    return result


def compare_units(expected: list[dict], actual: list[dict]) -> dict:
    """Multiset precision/recall: duplicates, extras and omissions remain visible."""
    gold = Counter(json.dumps(canonical(unit), ensure_ascii=False, sort_keys=True) for unit in expected)
    predicted = Counter(json.dumps(canonical(unit), ensure_ascii=False, sort_keys=True) for unit in actual)
    tp = sum((gold & predicted).values())
    fp, fn = sum((predicted - gold).values()), sum((gold - predicted).values())
    return {**count_metrics(tp, fp, fn), "exact": gold == predicted,
            "applicable": bool(gold or predicted),
            "missing": [json.loads(item) for item in (gold - predicted).elements()],
            "unexpected": [json.loads(item) for item in (predicted - gold).elements()]}


def count_metrics(tp: int, fp: int, fn: int) -> dict:
    """Empty/empty is N/A, never an invented perfect F1; false positives still count."""
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None}


def pooled(items: list[dict]) -> dict:
    """Micro-average from counts rather than averaging per-case percentages."""
    return count_metrics(*(sum(item[key] for item in items) for key in ("tp", "fp", "fn")))


def compare_jd(expected: StructuredJD, actual: StructuredJD) -> dict:
    """Report identity/AND-OR separately from strict skill qualification and other fields."""
    fields = {field: compare_units(field_units(expected, field), field_units(actual, field))
              for field in ("job_title", *FIELDS)}
    identities = [compare_units([skill_unit(item.model_dump()) for item in getattr(expected, field)],
                                [skill_unit(item.model_dump()) for item in getattr(actual, field)])
                  for field in ("required_skills", "preferred_skills")]
    return {"fields": fields, "skill_identity": pooled(identities),
            "skill_conditions": pooled([fields[key] for key in ("required_skills", "preferred_skills")]),
            "field_correct": sum(item["exact"] and item["applicable"] for item in fields.values()),
            "field_count": sum(item["applicable"] for item in fields.values())}


def jd_summary(rows: list[dict]) -> dict:
    """Keep failed outputs in success denominators, but never invent their field scores."""
    valid = [row for row in rows if row["schema_valid"]]
    signatures = {json.dumps(canonical(row["metrics"]["fields"]), sort_keys=True, ensure_ascii=False) for row in valid}
    return {"attempted": len(rows), "successful": len(valid),
            "skill_identity": pooled([row["metrics"]["skill_identity"] for row in valid]),
            "skill_conditions": pooled([row["metrics"]["skill_conditions"] for row in valid]),
            "field_correct": sum(row["metrics"]["field_correct"] for row in valid),
            "field_count": sum(row["metrics"]["field_count"] for row in valid),
            "mean_latency_seconds": sum(row["latency_seconds"] for row in rows) / len(rows) if rows else None,
            "stable_scored_fields": len(signatures) == 1 if len(valid) >= 2 else None}


def aggregate_jd_metrics(rows: list[dict]) -> dict:
    """Open-vocabulary extraction has no TN; field-presence has seven fixed binary labels."""
    valid = [row for row in rows if row["schema_valid"]]
    fields = [value for row in valid for value in row["metrics"]["fields"].values()]
    presence = classification([(item["tp"] + item["fn"] > 0, item["tp"] + item["fp"] > 0) for item in fields])
    return {"skills": pooled([row["metrics"]["skill_identity"] for row in valid]),
            "conditions": pooled([row["metrics"]["skill_conditions"] for row in valid]),
            "all_fields": pooled(fields), "field_presence": presence,
            "successful": len(valid), "attempted": len(rows),
            "exact_fields": sum(item["exact"] and item["applicable"] for item in fields),
            "applicable_fields": sum(item["applicable"] for item in fields)}
