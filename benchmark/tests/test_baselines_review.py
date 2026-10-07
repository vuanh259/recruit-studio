import asyncio
import csv

import pytest

from benchmark.review import aggregate, boolean
from benchmark.rule_based import assess
from benchmark.run_benchmark import Dataset, LiveMethods, run, write_reports
from benchmark.tests.test_runner import case, output


def test_keyword_boundary_negation_and_no_labels():
    result = assess("Python SQL Docker", "Python developer. No SQL or Docker experience. JavaScript expert.")
    assert {s.requirement: s.matched for s in result.skill_assessments} == {
        "Python": True, "SQL": False, "Docker": False}
    assert not assess("Java", "JavaScript developer").skill_assessments[0].matched
    assert assess("UnlistedSkill", "UnlistedSkill").fit_score == 0


def test_rule_does_not_call_ai():
    adapter = object.__new__(LiveMethods)
    result = asyncio.run(adapter("rule_based", case()))
    assert result["response"]["scoring_version"] == "keyword-coverage-v1"


def test_unreviewed_is_na_and_review_is_aggregated(tmp_path):
    async def invoke(method, item):
        return {"response": output().model_dump()}
    dataset = Dataset(name="test", cases=[case()])
    rows = asyncio.run(run(dataset, invoke, 1))
    directory = tmp_path / "run"
    write_reports(directory, dataset, rows, {})
    summary = aggregate(directory)
    assert summary["llm_only/explanation/grounded"]["pass_rate_reviewed_only"] is None
    path = directory / "narrative_review.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        annotations = list(reader)
    annotations[0]["grounded"] = "false"
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(annotations)
    assert aggregate(directory)["rule_based/explanation/grounded"]["pass_rate_reviewed_only"] == 0


def test_invalid_annotation_rejected():
    with pytest.raises(ValueError):
        boolean("maybe")
