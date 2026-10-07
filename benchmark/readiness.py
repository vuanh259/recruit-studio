"""Report evidence completeness, not a claim that a product is superior."""
import argparse
import csv
import json
from pathlib import Path

from benchmark.consistency import CRITERION_KEYS
from benchmark.review import aggregate


def write_readiness(directory):
    records = json.loads((directory / "raw_outputs.json").read_text(encoding="utf-8"))
    dataset = json.loads((directory / "dataset_snapshot.json").read_text(encoding="utf-8"))
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    reviews = aggregate(directory)
    ai_methods = ("llm_only", "recruit_studio")
    missing_repeats = []
    missing_criteria = []
    criterion_overview = []
    review_case_gaps = []
    review_rows = []
    for filename, fields in (("evidence_review.csv", ("supports_claim",)),
                             ("narrative_review.csv", ("grounded", "relevant", "useful"))):
        with (directory / filename).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                kind = "evidence" if filename.startswith("evidence") else row["kind"].split("_level_")[0]
                review_rows.append((row, kind, fields))
    for method in ai_methods:
        for case in dataset["cases"]:
            rows = [r for r in records if r["method"] == method and r["case_id"] == case["id"]]
            successful = {r["repetition"] for r in rows if r["schema_valid"]}
            if len(successful) < 3:
                missing_repeats.append({"method": method, "case_id": case["id"], "successful_repetitions": len(successful)})
            labels = set(case.get("expected_criterion_states", {}))
            for row in rows:
                if row["schema_valid"]:
                    observed = set(row.get("criterion_predictions", {}))
                    missing_criteria.append({"method": method, "case_id": case["id"],
                                             "repetition": row["repetition"],
                                             "unlabeled_core_criteria": sorted(set(CRITERION_KEYS) - labels),
                                             "missing_labeled_criteria": sorted(labels - observed),
                                             "unobserved_core_criteria": sorted(set(CRITERION_KEYS) - observed),
                                             "duplicate_criterion_keys": row.get("duplicate_criterion_keys", [])})
                for kind in ("evidence", "explanation", "question"):
                    entries = [(entry, fields) for entry, entry_kind, fields in review_rows
                               if entry_kind == kind and entry["method"] == method
                               and entry["case_id"] == case["id"]
                               and str(entry["repetition"]) == str(row["repetition"])]
                    pending_fields = sorted({field for entry, fields in entries for field in fields
                                             if not entry[field].strip()})
                    empty_content = sum(not entry.get("quote" if kind == "evidence" else "text", "").strip()
                                        for entry, _ in entries)
                    if not entries or pending_fields or empty_content:
                        review_case_gaps.append({"method": method, "case_id": case["id"],
                                                 "repetition": row["repetition"], "kind": kind,
                                                 "item_count": len(entries), "empty_content_count": empty_content,
                                                 "pending_fields": pending_fields,
                                                 "reason": "failed_output" if not row["schema_valid"] else
                                                 "no_items" if not entries else "empty_content" if empty_content else "unreviewed"})
        labeled_keys = {key for case in dataset["cases"] for key in case.get("expected_criterion_states", {})}
        observed_keys = {key for r in records if r["method"] == method and r["schema_valid"]
                         for key in r.get("criterion_predictions", {})}
        # Retain the dataset-wide overview separately; it must not hide case gaps.
        criterion_overview.append({"method": method,
                                 "unlabeled_core_criteria": sorted(set(CRITERION_KEYS) - labeled_keys),
                                 "unobserved_core_criteria": sorted(set(CRITERION_KEYS) - observed_keys)})
    required_reviews = [f"{method}/{kind}/{field}" for method in ai_methods
                        for kind, fields in (("evidence", ("supports_claim",)),
                                             ("explanation", ("grounded", "relevant", "useful")),
                                             ("question", ("grounded", "relevant", "useful"))) for field in fields]
    pending = [key for key in required_reviews if key not in reviews or reviews[key]["coverage"] < 1]
    for gap in review_case_gaps:
        fields = ("supports_claim",) if gap["kind"] == "evidence" else ("grounded", "relevant", "useful")
        pending.extend(f"{gap['method']}/{gap['kind']}/{field}" for field in fields)
    pending = sorted(set(pending))
    report = {"label_status": dataset["label_status"], "missing_repetitions": missing_repeats,
              "criterion_coverage_gaps": missing_criteria, "pending_human_reviews": pending,
              "criterion_coverage_overview": criterion_overview,
              "review_case_gaps": review_case_gaps,
              "failed_attempts": sum(not r["schema_valid"] for r in records),
              "enhancement_enabled": metadata.get("enhance_with_llm"),
              "human_review": reviews,
              "scope": "AI services only; document upload, DB, permissions and UI require separate integration tests"}
    (directory / "readiness.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    text = ["# Mức hoàn thiện bằng chứng benchmark", "",
            f"Nhãn: {dataset['label_status']}. Không tự xác nhận đáp án chuyên gia.",
            f"Số cặp phương pháp/case chưa đủ 3 lượt thành công: {len(missing_repeats)}.",
            f"Số lượt lỗi: {report['failed_attempts']}.",
            f"Nhóm đánh giá thủ công chưa hoàn tất hoặc chưa có mục để duyệt: {len(pending)}.",
            f"Mục phương pháp/case/lượt/loại review còn thiếu: {len(review_case_gaps)}.",
            "", "Chi tiết mục thiếu trong readiness.json. Nhóm không có bằng chứng/câu hỏi không được coi là đã đạt.",
            "Chỉ số N/A không phải điểm 0 hay điểm tuyệt đối. Không kết luận phương pháp tốt hơn chỉ từ tỷ lệ schema.",
            "Phạm vi chưa gồm upload PDF/DOCX, DB, phân quyền và UI."]
    text += ["", "## Thiếu tiêu chí theo case/lượt", "",
             "Chưa có nhãn không tự có nghĩa là không áp dụng."]
    for gap in missing_criteria:
        if gap["unlabeled_core_criteria"] or gap["unobserved_core_criteria"] or gap["duplicate_criterion_keys"]:
            text.append(f"- {gap['method']} / {gap['case_id']} / lượt {gap['repetition']}: "
                        f"chưa có nhãn={gap['unlabeled_core_criteria']}; "
                        f"thiếu output={gap['unobserved_core_criteria']}; "
                        f"thiếu tiêu chí có nhãn={gap['missing_labeled_criteria']}; "
                        f"key trùng={gap['duplicate_criterion_keys']}.")
    text += ["", "## Review còn thiếu theo case/lượt", ""]
    for gap in review_case_gaps:
        text.append(f"- {gap['method']} / {gap['case_id']} / lượt {gap['repetition']} / {gap['kind']}: "
                    f"{gap['reason']}; số mục={gap['item_count']}; "
                    f"nội dung rỗng={gap['empty_content_count']}; chưa duyệt={gap['pending_fields']}.")
    (directory / "readiness.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(write_readiness(args.run_directory), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
