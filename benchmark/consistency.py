"""Compare explicit criterion judgments; never substitute missing judgments."""
from collections import Counter
from itertools import combinations

CRITERION_KEYS = ("required_skills", "relevant_experience", "education", "preferred_projects")


def criterion_metrics(result, labels):
    votes = {}
    for item in result.criteria:
        votes.setdefault(item.key, []).append(item)
    predictions = {key: {"state": items[0].state, "score": items[0].score}
                   for key, items in votes.items() if len(items) == 1}
    assessed = sum(key in predictions for key in labels)
    correct = sum(key in predictions and predictions[key]["state"] == state
                  for key, state in labels.items())
    return {"criterion_predictions": predictions, "criterion_labels": labels,
            "criterion_label_count": len(labels), "criterion_assessed_count": assessed,
            "criterion_correct_count": correct,
            "criterion_accuracy": correct / len(labels) if labels else None,
            "criterion_assessment_coverage": assessed / len(labels) if labels else None,
            "duplicate_criterion_keys": [key for key, items in votes.items() if len(items) > 1]}


def summarize_consistency(rows):
    valid = [r for r in rows if r["schema_valid"]]
    groups = {}
    for row in valid:
        for key, label in row.get("criterion_labels", {}).items():
            group = (row["jd_sha256"], key, label, row["repetition"])
            groups.setdefault(group, []).append(row)
    consistency = []
    for (jd, key, label, repetition), items in groups.items():
        case_count = len({r["case_id"] for r in items})
        if case_count < 2:
            continue
        states = [r["criterion_predictions"][key]["state"] for r in items
                  if key in r.get("criterion_predictions", {})]
        consistency.append({"jd_sha256": jd, "criterion": key, "expected_state": label,
                            "repetition": repetition, "case_count": case_count,
                            "assessed_count": len(states), "coverage": len(states) / len(items),
                            "majority_agreement": Counter(states).most_common(1)[0][1] / len(states)
                            if states else None})
    equivalent = {}
    for row in rows:
        if row.get("equivalent_group"):
            group = (row["jd_sha256"], row["equivalent_group"], row["repetition"])
            equivalent.setdefault(group, []).append(row)
    pairs = []
    for (jd, group, repetition), items in equivalent.items():
        for left, right in combinations(items, 2):
            if left["case_id"] == right["case_id"]:
                continue
            both = left["schema_valid"] and right["schema_valid"]
            common = (left.get("criterion_predictions", {}).keys()
                      & right.get("criterion_predictions", {}).keys()) if both else set()
            expected = (set(CRITERION_KEYS) | set(left.get("criterion_labels", {}))
                        | set(right.get("criterion_labels", {})))
            left_keys = set(left.get("criterion_predictions", {})) if left["schema_valid"] else set()
            right_keys = set(right.get("criterion_predictions", {})) if right["schema_valid"] else set()
            pairs.append({"jd_sha256": jd, "group": group, "repetition": repetition,
                          "cases": [left["case_id"], right["case_id"]], "both_successful": both,
                          "score_delta": abs(left["fit_score"] - right["fit_score"]) if both else None,
                          "same_recommendation": left["recommendation"] == right["recommendation"] if both else None,
                          "expected_criteria": sorted(expected),
                          "missing_left": sorted(expected - left_keys),
                          "missing_right": sorted(expected - right_keys),
                          "common_criterion_coverage": len(common & expected) / len(expected) if both else None,
                          "criteria": {key: {
                              "score_delta": abs(left["criterion_predictions"][key]["score"] - right["criterion_predictions"][key]["score"]),
                              "same_state": left["criterion_predictions"][key]["state"] == right["criterion_predictions"][key]["state"]}
                              for key in sorted(common)}})
    successful_pairs = [pair for pair in pairs if pair["both_successful"]]
    return {"criterion_label_conditioned_consistency": consistency, "equivalent_cv_pairs": pairs,
            "equivalent_cv_summary": {"pair_count": len(pairs), "successful_pair_count": len(successful_pairs),
                                      "failed_pair_count": len(pairs) - len(successful_pairs),
                                      "recommendation_change_rate": sum(not p["same_recommendation"] for p in successful_pairs)
                                      / len(successful_pairs) if successful_pairs else None,
                                      "max_score_delta": max((p["score_delta"] for p in successful_pairs), default=None)}}
