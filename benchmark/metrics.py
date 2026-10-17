"""Conservative, versioned measurements; never infer missing model judgments."""
import re

METRIC_VERSION = "benchmark-metrics-v8-skill-identity-aliases"
ALIASES = {
    "spring framework": "spring", "hibernate orm": "hibernate",
    "postgres": "postgresql", "postgres sql": "postgresql",
    "fastapi rest apis": "fastapi",
    "chatgpt": "chat gpt",
    "vuejs": "vue", "vue.js": "vue",
    "unit test": "unit testing", "unit tests": "unit testing",
}


def normalized(text):
    return " ".join(text.casefold().split())


def skill_key(text):
    return ALIASES.get(normalized(text), normalized(text))


def assessment_key(value: str) -> frozenset[str]:
    """Canonicalize a whole OR group, preserving atomic slash-containing skill names."""
    text, protected = normalized(value), {}
    for index, name in enumerate(("ci/cd", "ui/ux", "qa/qc", "tcp/ip", "i/o")):
        marker = f"atomicskill{index}"
        pattern = r"(?<!\w)" + re.escape(name).replace("/", r"\s*/\s*") + r"(?!\w)"
        text = re.sub(pattern, marker, text)
        protected[marker] = name
    parts = re.split(r"\s*/\s*|\s+or\s+|\s+hoặc\s+", text)
    return frozenset(skill_key(protected.get(part.strip(), part.strip())) for part in parts if part.strip())


def assessment_alias_in_source(alias: str, source: str) -> bool:
    """Declared concrete aliases must occur in the JD; never infer an ability from a CV."""
    text = normalized(source)
    for name, canonical in sorted(ALIASES.items(), key=lambda pair: len(pair[0]), reverse=True):
        text = re.sub(r"(?<!\w)" + re.escape(name) + r"(?!\w)", canonical, text)
    return all(re.search(r"(?<!\w)" + re.escape(part) + r"(?!\w)", text) for part in assessment_key(alias))


def skill_metrics(assessments, labels):
    votes = {}
    for item in assessments:
        votes.setdefault(skill_key(item.requirement), set()).add(item.matched)
    targets = {}
    for name, value in labels.items():
        key = skill_key(name)
        if key in targets and targets[key] != value:
            raise ValueError(f"Conflicting reference labels for {key}")
        targets[key] = value
    predictions = {key: next(iter(values)) for key, values in votes.items() if len(values) == 1}
    conflicts = sum(key in votes and len(votes[key]) > 1 for key in targets)
    missing = sum(key not in votes for key in targets)
    assessed = len(targets) - missing - conflicts
    correct = sum(key in predictions and predictions[key] == value for key, value in targets.items())
    return {"skill_labels": targets, "skill_predictions": predictions,
            "skill_label_count": len(targets), "skill_correct_count": correct,
            "skill_missing_count": missing, "skill_conflict_count": conflicts,
            "skill_assessed_count": assessed,
            "skill_accuracy": correct / len(targets) if targets else None,
            "skill_accuracy_assessed_only": correct / assessed if assessed else None,
            "skill_assessment_coverage": assessed / len(targets) if targets else None}


def evidence_items(result, case, method):
    """Source attribution by adapter contract, not by wherever a quote happens to match.

    Product unmatched skill evidence comes from the JD; other current adapter
    evidence comes from the CV. This inference is recorded explicitly for audit.
    """
    for kind, entries in (("skill", result.skill_assessments), ("criterion", result.criteria)):
        for item in entries:
            source = "jd" if method == "recruit_studio" and kind == "skill" and not item.matched else "cv"
            for evidence in item.evidence:
                quote = normalized(evidence.text)
                yield {"kind": kind, "claim": item.requirement if kind == "skill" else item.explanation,
                       "matched": item.matched if kind == "skill" else item.state,
                       "quote": evidence.text, "source_document": source,
                       "source_attribution": "adapter_contract_inferred",
                       "source_present": bool(quote) and quote in normalized(case.cv_text if source == "cv" else case.jd_text),
                       "cv_present": bool(quote) and quote in normalized(case.cv_text),
                       "jd_present": bool(quote) and quote in normalized(case.jd_text)}


def quote_metrics(items):
    items = list(items)
    cv = [q for q in items if q['source_document'] == 'cv']
    jd = [q for q in items if q['source_document'] == 'jd']
    return {"quote_count": len(items),
            "cv_quote_count": len(cv), "jd_quote_count": len(jd),
            "source_quote_count": sum(q['source_present'] for q in cv),
            "jd_source_quote_count": sum(q['source_present'] for q in jd),
            "quote_presence_rate": sum(q['source_present'] for q in cv) / len(cv) if cv else None,
            "jd_quote_presence_rate": sum(q['source_present'] for q in jd) / len(jd) if jd else None}
