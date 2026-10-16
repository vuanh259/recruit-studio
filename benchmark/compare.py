"""Compare saved runs only when inputs and evaluation settings agree."""
import argparse
import json
from pathlib import Path

CONFIG_KEYS = ("provider", "model", "temperature", "prompt_version", "metric_version",
               "weights", "repetitions", "embeddings", "enhance_with_llm", "request_interval",
               "max_retries", "retry_backoff", "timeout", "normalization_version", "parsing_order")


def compare_runs(before, after):
    def read(root, name):
        return json.loads((root / name).read_text(encoding="utf-8"))
    old_meta, new_meta = read(before, "metadata.json"), read(after, "metadata.json")
    mismatches = [key for key in CONFIG_KEYS if key not in old_meta or key not in new_meta
                  or old_meta[key] != new_meta[key]]
    # Preserve legacy-to-legacy comparisons, but reject differing transports.
    for key in ("openai_base_url", "openai_use_responses_api", "openai_reasoning_effort",
                "llm_timeout_seconds", "llm_max_retries", "protocol", "workers", "chat_limits",
                "embedding_limits", "embedding_endpoint", "embedding_cache", "local_hourly_exemption",
                "direct_output_mode"):
        if old_meta.get(key) != new_meta.get(key):
            mismatches.append(key)
    if read(before, "dataset_snapshot.json") != read(after, "dataset_snapshot.json"):
        mismatches.append("dataset_snapshot")
    if old_meta.get("embeddings"):
        if old_meta.get("embedding_provider") != new_meta.get("embedding_provider"):
            mismatches.append("embedding_provider")
        if (not old_meta.get("embedding_model") or
                old_meta.get("embedding_model") != new_meta.get("embedding_model")):
            mismatches.append("embedding_model")
    if mismatches:
        raise ValueError("Incompatible runs: " + ", ".join(mismatches))

    def index(rows):
        result = {}
        for row in rows:
            key = (row["method"], row["case_id"], row["repetition"])
            if key in result:
                raise ValueError(f"Duplicate result: {key}")
            result[key] = row
        return result
    old, new = index(read(before, "raw_outputs.json")), index(read(after, "raw_outputs.json"))
    changes = []
    for key in sorted(old.keys() | new.keys()):
        left, right = old.get(key), new.get(key)
        item = dict(zip(("method", "case_id", "repetition"), key))
        item["before_success"] = left["schema_valid"] if left else None
        item["after_success"] = right["schema_valid"] if right else None
        item["missing_before"], item["missing_after"] = left is None, right is None
        both = left and right and left["schema_valid"] and right["schema_valid"]
        item["score_delta"] = right["fit_score"] - left["fit_score"] if both else None
        item["recommendation_changed"] = left["recommendation"] != right["recommendation"] if both else None
        for field in ("skill_accuracy", "skill_assessment_coverage", "criterion_accuracy",
                      "criterion_assessment_coverage", "latency_seconds"):
            a, b = (left or {}).get(field), (right or {}).get(field)
            item[field + "_delta"] = b - a if a is not None and b is not None else None
        changes.append(item)
    return {"before_commit": old_meta.get("commit"), "after_commit": new_meta.get("commit"),
            "scope": "Paired saved outputs; score/recommendation changes require review, not automatic failure.",
            "new_failures": sum(r["before_success"] is True and r["after_success"] is False for r in changes),
            "missing_after_count": sum(r["missing_after"] for r in changes), "changes": changes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = compare_runs(args.before, args.after)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# So sánh benchmark", "", f"Lượt lỗi mới: {report['new_failures']}; lượt thiếu sau cập nhật: {report['missing_after_count']}.",
             "Điểm đổi không tự chứng minh chất lượng tăng/giảm; cần đối chiếu nhãn và review.", "",
             "| Method | Case | Lượt | Trước/sau thành công | Δ điểm | Đổi đề xuất | Δ skill accuracy | Δ criterion accuracy | Δ latency (s) |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for row in report["changes"]:
        fields = [row[k] for k in ("method", "case_id", "repetition")]
        fields += [f"{row['before_success']}/{row['after_success']}"]
        fields += [row[k] for k in ("score_delta", "recommendation_changed", "skill_accuracy_delta", "criterion_accuracy_delta", "latency_seconds_delta")]
        lines.append("| " + " | ".join("N/A" if v is None else str(v).replace("|", "\\|") for v in fields) + " |")
    args.output.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
