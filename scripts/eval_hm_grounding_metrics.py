"""Synthetic regression benchmark for alias matching and quote presence.

This measures these two functions, not hiring quality, LLM hallucination rates,
resource authorization, or end-to-end UI behavior.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.services.evidence_validator import evidence_exists_in_source
from src.services.manager_decision_insights_service import evaluate_candidate_against_hm_history

ROOT_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT_DIR / "eval" / "datasets" / "hm_insights_benchmark.json"
REPORT_PATH = ROOT_DIR / "eval" / "results" / "report.md"
SECTION_HEADER = "## 7. Đánh giá Định lượng: Accuracy, Precision, Recall & Hallucination Grounding"


def percentage(numerator, denominator):
    return 100 * numerator / denominator if denominator else None


def run_benchmark(dataset_path=DATASET_PATH, report_path=REPORT_PATH, *, write_report=True):
    dataset = json.loads(Path(dataset_path).read_text(encoding="utf-8"))
    fixtures = {f["job_id"]: f for f in dataset["guidelines_fixtures"]}
    cases = []
    tp = fp = tn = fn = factors_correct = 0
    for tc in dataset["candidate_test_cases"]:
        result = evaluate_candidate_against_hm_history(
            job_info={"guidelines": fixtures.get(tc["job_id"], {})}, candidate_gaps=tc["gaps"],
        )
        actual, expected = result["has_rejection_risk"], tc["expected_alert"]
        if actual and expected:
            tp += 1
        elif actual:
            fp += 1
        elif expected:
            fn += 1
        else:
            tn += 1
        correct_factors = set(result["matched_risk_factors"]) == set(tc["expected_factors"])
        factors_correct += correct_factors
        cases.append({"id": tc["id"], "description": tc["description"], "expected": expected,
                      "actual": actual, "passed": actual == expected and correct_factors})

    gtp = gfp = gtn = gfn = 0
    quote_cases = []
    for tc in dataset.get("grounding_test_cases", []):
        actual = evidence_exists_in_source(tc["evidence_candidate"], tc["source_text"])
        expected = tc["expected_grounded"]
        if actual and expected:
            gtp += 1
        elif actual:
            gfp += 1
        elif expected:
            gfn += 1
        else:
            gtn += 1
        quote_cases.append({"id": tc["id"], "description": tc["description"],
                            "expected": expected, "actual": actual, "passed": actual == expected})
    precision, recall = percentage(tp, tp + fp), percentage(tp, tp + fn)
    f1 = None if precision is None or recall is None else (2 * precision * recall / (precision + recall) if precision + recall else 0)
    metrics = {
        "accuracy": percentage(tp + tn, len(cases)), "precision": precision, "recall": recall, "f1": f1,
        "factor_accuracy": percentage(factors_correct, len(cases)),
        "grounding_verification_rate": percentage(gtp, gtp + gfn),
        "invalid_quote_acceptance_rate": percentage(gfp, gfp + gtn),
        "grounding_accuracy": percentage(gtp + gtn, len(quote_cases)),
        "matching_count": len(cases), "quote_count": len(quote_cases),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "grounding_tp": gtp, "grounding_fp": gfp, "grounding_tn": gtn, "grounding_fn": gfn,
    }
    if write_report:
        update_markdown_report(metrics, cases, quote_cases, Path(report_path))
    print(json.dumps(metrics, indent=2))
    return metrics


def metric_row(name, value, target, *, maximum=False):
    if value is None:
        actual, status = "N/A", "Chưa đủ mẫu"
    else:
        actual = f"{value:.1f}%"
        passed = value <= target if maximum else value > target
        status = "Đạt trên tập thử" if passed else "Chưa đạt"
    operator = "≤" if maximum else ">"
    return f"| {name} | {operator} {target:.1f}% | {actual} | {status} |"


def update_markdown_report(metrics, cases, quote_cases, report_path):
    content = report_path.read_text(encoding="utf-8") if report_path.exists() else "# Evaluation Report\n"
    now = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d %H:%M:%S UTC+07:00")
    lines = [SECTION_HEADER, "", f"Thời điểm: {now}.", "",
             f"Tập regression tổng hợp: {metrics['matching_count']} ca matching, {metrics['quote_count']} ca kiểm tra trích dẫn.",
             "Chỉ đo hàm đối chiếu tiền lệ và hàm kiểm tra văn bản nguồn. Kết quả không đại diện cho chất lượng tuyển dụng, tỷ lệ ảo giác của LLM hoặc toàn bộ luồng giao diện/API.", "",
             "| Chỉ số | Mục tiêu | Kết quả | Trạng thái |", "| --- | --- | --- | --- |"]
    for name, key, target, maximum in [
        ("Matching accuracy", "accuracy", 85, False), ("Matching precision", "precision", 90, False),
        ("Matching recall", "recall", 85, False), ("Matching F1", "f1", 85, False),
        ("Đúng toàn bộ tiêu chí cảnh báo", "factor_accuracy", 95, False),
        ("Nhận diện trích dẫn hợp lệ", "grounding_verification_rate", 95, False),
        ("Chấp nhận nhầm trích dẫn không hợp lệ", "invalid_quote_acceptance_rate", 0, True),
    ]:
        lines.append(metric_row(name, metrics[key], target, maximum=maximum))
    lines.extend(["", f"Matching: TP={metrics['tp']}, FP={metrics['fp']}, TN={metrics['tn']}, FN={metrics['fn']}.",
                  f"Trích dẫn: TP={metrics['grounding_tp']}, FP={metrics['grounding_fp']}, TN={metrics['grounding_tn']}, FN={metrics['grounding_fn']}.", "",
                  "Mẫu số của tỷ lệ chấp nhận nhầm là số trích dẫn không hợp lệ (FP + TN). N/A nghĩa là không có mẫu phù hợp để tính.", "",
                  "| Ca | Mục đích | Kỳ vọng | Thực tế | Kết quả |", "| --- | --- | --- | --- | --- |"])
    for case in cases + quote_cases:
        desc = case["description"].replace("|", "/").replace("\n", " ")
        lines.append(f"| {case['id']} | {desc} | {case['expected']} | {case['actual']} | {'Pass' if case['passed'] else 'Fail'} |")
    lines.extend(["", "Các ca khác JD ở đây chỉ kiểm tra đầu vào rỗng; phân quyền phải được xác minh bằng test API riêng.",
                  "Có trích dẫn trong CV chỉ chứng minh nguồn của câu chữ. HM vẫn phải xác nhận câu đó liên quan tới lý do từ chối."])
    if SECTION_HEADER in content:
        before, rest = content.split(SECTION_HEADER, 1)
        next_section = rest.find("\n## ")
        after = rest[next_section:] if next_section != -1 else ""
    else:
        before, after = content, ""
    report_path.write_text(before.rstrip() + "\n\n" + "\n".join(lines) + "\n" + after, encoding="utf-8")


if __name__ == "__main__":
    run_benchmark()
