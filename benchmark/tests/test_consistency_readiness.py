import asyncio
from pathlib import Path

from benchmark.consistency import criterion_metrics, summarize_consistency
from benchmark.readiness import write_readiness
from benchmark.run_benchmark import Dataset, run, summarize, write_reports
from benchmark.tests.test_runner import case, output
from src.models.matching import CriterionAssessment


def with_criterion(score=80, state="match"):
    response = output()
    response.criteria = [CriterionAssessment(key="education", label="Education", category="education",
                          score=score, state=state, weight=1, explanation="Degree stated")]
    return type(response).model_validate(response.model_dump())


def test_missing_and_duplicate_criteria_not_inferred():
    metrics = criterion_metrics(output(), {"education": "err"})
    assert metrics["criterion_assessment_coverage"] == 0
    assert metrics["criterion_accuracy"] == 0
    result = with_criterion()
    result.criteria.append(result.criteria[0])
    assert criterion_metrics(result, {"education": "match"})["duplicate_criterion_keys"] == ["education"]
    assert criterion_metrics(result, {"education": "match"})["criterion_predictions"] == {}


def test_equivalent_pairs_respect_jd_repetition_and_failed_outputs():
    first = {"case_id": "a", "repetition": 1, "schema_valid": True,
             "jd_sha256": "jd", "equivalent_group": "same", "fit_score": 80,
             "recommendation": "review", **criterion_metrics(with_criterion(), {"education": "match"})}
    second = {**first, "case_id": "b", "fit_score": 75}
    unrelated = {**first, "case_id": "c", "jd_sha256": "other"}
    failed = {**first, "case_id": "d", "schema_valid": False}
    result = summarize_consistency([first, second, unrelated, failed])
    assert len(result["equivalent_cv_pairs"]) == 3
    assert result["equivalent_cv_pairs"][0]["score_delta"] == 5
    assert result["equivalent_cv_pairs"][1]["score_delta"] is None
    assert result["criterion_label_conditioned_consistency"][0]["majority_agreement"] == 1
    assert summarize_consistency([first, {**second, "repetition": 2}])["equivalent_cv_pairs"] == []


def test_three_repetitions_and_readiness_do_not_fake_human_review(tmp_path):
    async def invoke(method, item):
        return {"response": with_criterion().model_dump()}
    item = case().model_copy(update={"expected_criterion_states": {"education": "match"}})
    dataset = Dataset(name="test", cases=[item])
    rows = asyncio.run(run(dataset, invoke, repetitions=3))
    assert len(rows) == 9
    stats = summarize(rows)
    assert stats["llm_only"]["stability"]["a"]["successful_repetitions"] == 3
    assert stats["llm_only"]["criterion_accuracy_valid_only"] == 1
    directory = tmp_path / "run"
    write_reports(directory, dataset, rows, {"enhance_with_llm": True})
    report = write_readiness(directory)
    assert report["missing_repetitions"] == []
    assert report["pending_human_reviews"]
    assert report["label_status"] == "provisional"
    assert (directory / "review_context.md").exists()
    assert "relevant_experience" in report["criterion_coverage_gaps"][0]["unlabeled_core_criteria"]


def test_consistency_dataset_has_explicit_labels_and_equivalent_pairs():
    path = Path(__file__).resolve().parents[1] / "datasets" / "consistency_example.json"
    dataset = Dataset.model_validate_json(path.read_text(encoding="utf-8"))
    assert len(dataset.cases) == 5
    assert dataset.label_status == "provisional"
    assert sum(bool(c.equivalent_group) for c in dataset.cases) == 4


def test_five_repetitions_preserve_failures_and_stability():
    calls = {}

    async def invoke(method, item):
        calls[method] = calls.get(method, 0) + 1
        if method == "llm_only" and calls[method] == 2:
            return {"response": "invalid"}
        response = output().model_copy(update={"fit_score": 70 + calls[method]})
        return {"response": response.model_dump()}
    rows = asyncio.run(run(Dataset(name="test", cases=[case()]), invoke, repetitions=5))
    assert len(rows) == 15
    stability = summarize(rows)["llm_only"]["stability"]["a"]
    assert stability["successful_repetitions"] == 4
    assert stability["score_range"] == 4
    assert "fit_score" not in next(r for r in rows if not r["schema_valid"])


def test_equivalent_pair_reports_missing_criteria_and_recommendation_changes():
    first = {"case_id": "a", "repetition": 1, "schema_valid": True,
             "jd_sha256": "jd", "equivalent_group": "same", "fit_score": 80,
             "recommendation": "shortlist", **criterion_metrics(with_criterion(), {"education": "match"})}
    second = {**first, "case_id": "b", "recommendation": "review", "criterion_predictions": {}}
    report = summarize_consistency([first, second])
    pair = report["equivalent_cv_pairs"][0]
    assert "education" not in pair["missing_left"]
    assert "education" in pair["missing_right"]
    assert pair["common_criterion_coverage"] == 0
    assert pair["criteria"] == {}
    assert report["equivalent_cv_summary"]["recommendation_change_rate"] == 1
    failed_report = summarize_consistency([first, {**second, "schema_valid": False}])
    assert failed_report["equivalent_cv_summary"]["recommendation_change_rate"] is None
    assert failed_report["equivalent_cv_pairs"][0]["common_criterion_coverage"] is None


def test_readiness_other_case_cannot_hide_missing_output_or_review(tmp_path):
    import csv

    async def invoke(method, item):
        response = with_criterion() if item.id == "a" else output()
        return {"response": response.model_dump()}

    first = case().model_copy(update={"expected_criterion_states": {"education": "match"}})
    second = first.model_copy(update={"id": "b"})
    dataset = Dataset(name="case-gaps", cases=[first, second])
    records = asyncio.run(run(dataset, invoke, repetitions=3))
    directory = tmp_path / "run"
    write_reports(directory, dataset, records, {"enhance_with_llm": True})
    # A fully reviewed evidence table for a must not hide b having no evidence.
    path = directory / "evidence_review.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        entries = [row for row in reader if row["case_id"] == "a"]
    if not entries:
        entries = [{field: "" for field in fields} for _ in range(6)]
        for entry, (method, repetition) in zip(entries, ((m, r) for m in ("llm_only", "recruit_studio") for r in (1, 2, 3))):
            entry.update(case_id="a", method=method, repetition=str(repetition), quote="Degree")
    for entry in entries:
        entry["supports_claim"] = "true"
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(entries)
    report = write_readiness(directory)
    gaps = [gap for gap in report["criterion_coverage_gaps"] if gap["case_id"] == "b"]
    assert all("education" in gap["missing_labeled_criteria"] for gap in gaps)
    assert all("education" not in item["unobserved_core_criteria"] for item in report["criterion_coverage_overview"])
    assert "llm_only/evidence/supports_claim" in report["pending_human_reviews"]
    assert any(gap["case_id"] == "b" and gap["kind"] == "evidence" and gap["reason"] == "no_items"
               for gap in report["review_case_gaps"])
