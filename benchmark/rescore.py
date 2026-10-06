"""Recompute saved outputs offline into a new directory, preserving original runs."""
import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from benchmark.metrics import METRIC_VERSION
from benchmark.reliability import decode_response
from benchmark.run_benchmark import Dataset, measurements, summarize, write_reports


def rescore(source: Path, destination: Path):
    snapshot_bytes = (source / "dataset_snapshot.json").read_bytes()
    snapshot = json.loads(snapshot_bytes)
    original_status = snapshot.get("label_status", "provisional")
    if not snapshot.get("label_reviewers") or not snapshot.get("label_review_notes"):
        snapshot["label_status"] = "provisional"
    dataset = Dataset.model_validate(snapshot)
    cases = {c.id: c for c in dataset.cases}
    raw_bytes = (source / "raw_outputs.json").read_bytes()
    records = json.loads(raw_bytes)
    for row in records:
        if row["schema_valid"]:
            response, _ = decode_response(row["raw"]["response"])
            row.update(measurements(response, cases[row["case_id"]], dataset.threshold, row["method"]))
    metadata = json.loads((source / "metadata.json").read_text(encoding="utf-8"))
    metadata.update({"metric_version": METRIC_VERSION, "rescored_at": datetime.now(UTC).isoformat(),
                     "source_run": source.name, "source_snapshot_sha256": hashlib.sha256(snapshot_bytes).hexdigest(),
                     "source_raw_sha256": hashlib.sha256(raw_bytes).hexdigest(),
                     "original_label_status": original_status, "evaluation_label_status": dataset.label_status,
                     "rescore_scope": "offline metrics only; original outputs, scores, latency and prompt preserved"})
    write_reports(destination, dataset, records, metadata)
    return dataset, summarize(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="+")
    parser.add_argument("--output-root", type=Path, default=Path("benchmark/runs"))
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    batch = args.output_root / datetime.now(UTC).strftime("rescore_%Y%m%dT%H%M%S_%fZ")
    report = ["# Báo cáo tính lại benchmark với phép đo v3", "",
              "Tính lại offline trên output đã lưu ngày 06/10/2026; không gọi AI, không chạy lại sản phẩm.",
              "Fit Score, kết luận phù hợp, thời gian và lỗi giữ nguyên. Báo cáo gốc là số đo lịch sử.",
              "Nhãn thiếu hồ sơ người duyệt được đánh giá như provisional; chưa phải đáp án chuyên gia.", "",
              "Alias chỉ áp dụng cho tên kỹ năng nguyên mục. Không tách mục gộp hoặc suy đoán phán đoán thiếu.",
              "Accuracy kỹ năng gồm cả mục thiếu trong mẫu số; coverage báo tỷ lệ mục có phán đoán rõ ràng.",
              "CV/JD evidence được phân loại theo hợp đồng adapter: skill không khớp của Recruit Studio dùng JD; các evidence khác dùng CV.",
              "Đây là nguồn suy ra, có lưu source_attribution trong CSV review; chưa phải xác minh nhận định được bằng chứng hỗ trợ.", ""]
    for source in args.source:
        dataset, stats = rescore(source, batch / source.name)
        old = json.loads((source / "summary.json").read_text(encoding="utf-8"))
        report += [f"## {dataset.name}", "", f"Nguồn: `{source.name}`; {len(dataset.cases)} case; nhãn: {dataset.label_status}.", "",
                   "| Phương pháp | Thành công | Đúng phù hợp | Kỹ năng cũ | Kỹ năng v3 | Coverage kỹ năng | Đúng trên mục đã đánh giá | Mục thiếu / xung đột | Trích dẫn CV cũ (trộn nguồn) | Trích dẫn CV v3 | Trích dẫn JD v3 |",
                   "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        def percent(value):
            return "N/A" if value is None else f"{value * 100:.2f}%"
        for method, s in stats.items():
            report.append("| " + " | ".join([method, f"{s['successes']}/{s['attempts']}",
                percent(s['relevance_accuracy_valid_only']), percent(old[method]['skill_accuracy_valid_only']),
                percent(s['skill_accuracy_valid_only']), percent(s['skill_assessment_coverage']),
                percent(s['skill_accuracy_assessed_only']), f"{s['skill_missing_count']} / {s['skill_conflict_count']}",
                percent(old[method]['quote_presence_rate']), percent(s['quote_presence_rate']),
                percent(s['jd_quote_presence_rate'])]) + " |")
        report += ["", "Tỷ lệ CV cũ và v3 khác mẫu số nên không được hiểu là sản phẩm đã cải thiện.", ""]
    report += ["## Kết luận", "", "Các thay đổi phản ánh phép đo mới trên cùng output, không phải chất lượng model mới.",
               "Các lượt gộp tên kỹ năng vẫn có coverage thấp; không thể khôi phục phán đoán nguyên tử bằng cách đoán.",
               "Độ ổn định vẫn N/A vì mỗi case chỉ chạy một lần. Review ngữ nghĩa vẫn chưa hoàn tất.",
               "Cần duyệt nhãn, bổ sung ca khó và chạy lặp trước khi dùng kết quả để kết luận chất lượng tuyển dụng.", "",
               f"Chi tiết tính lại được lưu local trong `{batch.as_posix()}` (ignored by Git).", ""]
    if args.report:
        args.report.write_text("\n".join(report), encoding="utf-8")
    print(batch.resolve())


if __name__ == "__main__":
    main()
