"""Describe experimental results without treating provisional labels as expert gold."""
import argparse
import json
import statistics
from collections import Counter
from pathlib import Path


def range_decision(result):
    low, high = result["fit_score"], result.get("score_maximum")
    return "SUPPORTED" if low >= 70 else "NOT_SUPPORTED" if high is not None and high < 70 else "REVIEW"


def summarize(run):
    records = json.loads((run / "records.json").read_text(encoding="utf-8"))
    new = [r for r in records if r["split"] == "synthetic_development"]
    old = [r for r in records if r["split"] == "known_regression"]
    report = {"scope": "Opt-in evidence-contract experiment; provisional synthetic labels, not independent HR evaluation.",
              "records": len(records), "alternative_valid": sum("alternative" in r for r in records),
              "alternative_errors": [r["id"] for r in records if "alternative" not in r],
              "synthetic": {}, "known_regression": {},
              "validation_issues": dict(Counter(i.split(":", 1)[0] for r in records
                  for i in r.get("alternative", {}).get("validation_issues", [])))}
    for method in ("baseline", "alternative"):
        valid = [r for r in new if method in r]
        decisions = [(r["expected"], range_decision(r[method]) if method == "baseline" else r[method]["decision"]) for r in valid]
        labels = [r for r in valid if r["expected"] != "REVIEW"]
        report["synthetic"][method] = {
            "valid": len(valid), "attempts": len(new), "expected_counts": dict(Counter(r["expected"] for r in new)),
            "three_way_correct": sum(a == b for a, b in decisions),
            "review_count": sum(b == "REVIEW" for _, b in decisions),
            "decisive_count": sum(b != "REVIEW" for _, b in decisions),
            "positive_detected_at_70": sum(r[method]["fit_score"] >= 70 for r in labels if r["expected"] == "SUPPORTED"),
            "positive_cases": sum(r["expected"] == "SUPPORTED" for r in labels),
            "false_positive_at_70": sum(r[method]["fit_score"] >= 70 for r in labels if r["expected"] == "NOT_SUPPORTED"),
            "negative_cases": sum(r["expected"] == "NOT_SUPPORTED" for r in labels),
            "per_case": [{"id": r["id"], "expected": r["expected"], "score": r[method]["fit_score"],
                          "maximum": r[method].get("score_maximum"),
                          "decision": range_decision(r[method]) if method == "baseline" else r[method]["decision"]} for r in valid]}
    for key in sorted({r["id"] for r in old}):
        selected = [r for r in old if r["id"] == key]
        report["known_regression"][key] = {}
        for method in ("baseline", "alternative"):
            valid = [r[method] for r in selected if method in r]
            report["known_regression"][key][method] = {
                "scores": [r["fit_score"] for r in valid],
                "mean": statistics.mean(r["fit_score"] for r in valid) if valid else None,
                "maxima": [r.get("score_maximum") for r in valid],
                "decisions": [range_decision(r) if method == "baseline" else r["decision"] for r in valid]}
    report["limitations"] = ["New scoring protocol uses binary documentary support, not prior cosine/alias credit.",
        "Baseline parses CV; alternative judges raw CV against a pinned JD contract. This is an architecture comparison.",
        "Known cases are development regression, never held-out quality evidence.",
        "Synthetic new cases use repeated patterns and provisional authored labels; no independent generalization claim.",
        "Exact quote validation does not certify semantic entailment. Human review is pending.",
        "High review rate must be considered alongside recall and false positives."]
    (run / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    summarize(parser.parse_args().run)
