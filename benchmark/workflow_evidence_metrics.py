"""Measure structural warning behavior only when independent expectations exist."""
from benchmark.quality import classification
from benchmark.run_jd_parsing import percent


def evidence_warning_metrics(rows: list[dict]) -> dict:
    """Unlabeled legacy runs remain N/A, not fabricated successful guard tests."""
    successful = [row for row in rows if (row.get('result') or {}).get('actual_status') == 200]
    labeled = [row for row in successful if type((row['result'].get('profile') or {}).get('expected_evidence_warning')) is bool]
    measured = [row for row in labeled if isinstance(row['result'].get('evidence_warnings'), list)]
    pairs = [(row['result']['profile']['expected_evidence_warning'], bool(row['result']['evidence_warnings'])) for row in measured]
    return {'eligible': len(successful), 'independently_labeled': len(labeled), 'measured': len(measured),
            'unmeasured': len(successful) - len(measured), 'classification': classification(pairs),
            'scope': 'Structural evidence-warning controls, not semantic correctness or hiring quality'}


def evidence_report_lines(summary: dict) -> list[str]:
    """Keep contract, judgment quality and warning detection in separate denominators."""
    metric = summary.get('evidence_warning_detection') or {}
    measured = metric.get('measured', 0)
    confusion = metric.get('classification') or {}
    return ['', '## Ba phép đo riêng biệt',
            '- Contract: quyền ghi, lưu dữ liệu, audit và thông báo; không phải độ đúng quyết định tuyển dụng.',
            '- Chất lượng căn cứ: đánh giá độc lập trên nội dung giả lập; không đổi nhãn fail thành pass.',
            '- Cảnh báo thiếu căn cứ: chỉ đo ca có nhãn kỳ vọng rõ ràng và output cảnh báo thực tế.',
            f"- Trạng thái nhãn tham chiếu: {metric.get('reference_status', 'unverified')}; chưa approved thì kết quả chỉ là thăm dò.",
            f"- Cảnh báo đã đo / có nhãn / đủ điều kiện: {measured}/{metric.get('independently_labeled', 0)}/{metric.get('eligible', 0)}.",
            f"- Precision / recall cảnh báo: {percent(confusion.get('precision'))} / {percent(confusion.get('recall'))}." if measured else
            '- Precision / recall cảnh báo: N/A — chưa có nhãn hoặc chưa đo, không suy ra từ nhãn chất lượng quyết định.',
            '- Ca cố ý thiếu bằng chứng phải được đánh giá khả năng cảnh báo; không yêu cầu mọi quyết định đều pass.',
            '- Trích dẫn khớp nguồn chỉ chứng minh nguồn tồn tại, không chứng minh nhận định hay điểm số đúng.']


def confirmed_profile_lines(human: dict) -> list[str]:
    """Show which synthetic profiles lack support instead of hiding them in one percentage."""
    groups = human.get('confirmed_by_profile') or {}
    if not groups:
        return []
    return ['', '| Tình huống đã duyệt | Số dòng | Căn cứ đạt đủ rubric |', '|---|---:|---:|',
            *[f"| {name} | {value['count']} | {percent(value['pass_rate'])} |" for name, value in groups.items()]]
