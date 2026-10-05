from scripts import eval_hm_grounding_metrics as benchmark


def test_benchmark_includes_real_near_miss_controls():
    metrics = benchmark.run_benchmark(write_report=False)
    assert metrics["matching_count"] == 14
    assert metrics["quote_count"] == 8
    assert metrics["factor_accuracy"] == 100
    assert metrics["invalid_quote_acceptance_rate"] == 0


def test_benchmark_checks_factors_even_when_alert_boolean_is_correct(monkeypatch):
    original = benchmark.evaluate_candidate_against_hm_history

    def wrong_factors(**kwargs):
        result = original(**kwargs)
        if result["has_rejection_risk"]:
            result["matched_risk_factors"] = ["Unrelated skill"]
        return result

    monkeypatch.setattr(benchmark, "evaluate_candidate_against_hm_history", wrong_factors)
    metrics = benchmark.run_benchmark(write_report=False)
    assert metrics["accuracy"] == 100
    assert metrics["factor_accuracy"] < 100


def test_failed_and_undefined_metrics_are_not_reported_as_passed():
    assert "Chưa đạt" in benchmark.metric_row("Recall", 50, 85)
    assert "Chưa đạt" in benchmark.metric_row("Invalid quotes", 10, 0, maximum=True)
    assert "Chưa đủ mẫu" in benchmark.metric_row("Precision", None, 90)
    assert benchmark.percentage(0, 0) is None


def test_report_preserves_later_sections_and_limits_claims(tmp_path):
    path = tmp_path / "report.md"
    path.write_text("# Report\n\n" + benchmark.SECTION_HEADER + "\nOld\n\n## 8. Other\nKeep this\n", encoding="utf-8")
    benchmark.run_benchmark(report_path=path)
    report = path.read_text(encoding="utf-8")
    assert "## 8. Other\nKeep this" in report
    assert "không đại diện" in report
    assert "hoàn hảo" not in report.lower()
    assert "14 ca matching" in report
