"""Report evidence completeness, not a claim that a product is superior."""
import argparse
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
    for method in ai_methods:
        for case in dataset["cases"]:
            rows = [r for r in records if r["method"] == method and r["case_id"] == case["id"]]
            successful = {r["repetition"] for r in rows if r["schema_valid"]}
            if len(successful) < 3:
                missing_repeats.append({"method": method, "case_id": case["id"], "successful_repetitions": len(successful)})
        labeled_keys = {key for case in dataset["cases"] for key in case.get("expected_criterion_states", {})}
        observed_keys = {key for r in records if r["method"] == method and r["schema_valid"]
                         for key in r.get("criterion_predictions", {})}
        missing_criteria.append({"method": method,
                                 "unlabeled_core_criteria": sorted(set(CRITERION_KEYS) - labeled_keys),
                                 "unobserved_core_criteria": sorted(set(CRITERION_KEYS) - observed_keys)})
    required_reviews = [f"{method}/{kind}/{field}" for method in ai_methods
                        for kind, fields in (("evidence", ("supports_claim",)),
                                             ("explanation", ("grounded", "relevant", "useful")),
                                             ("question", ("grounded", "relevant", "useful"))) for field in fields]
    pending = [key for key in required_reviews if key not in reviews or reviews[key]["coverage"] < 1]
    report = {"label_status": dataset["label_status"], "missing_repetitions": missing_repeats,
              "criterion_coverage_gaps": missing_criteria, "pending_human_reviews": pending,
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
            "", "Chi tiết mục thiếu trong readiness.json. Nhóm không có bằng chứng/câu hỏi không được coi là đã đạt.",
            "Chỉ số N/A không phải điểm 0 hay điểm tuyệt đối. Không kết luận phương pháp tốt hơn chỉ từ tỷ lệ schema.",
            "Phạm vi chưa gồm upload PDF/DOCX, DB, phân quyền và UI."]
    (directory / "readiness.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(write_readiness(args.run_directory), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
