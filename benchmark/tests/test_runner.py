import asyncio

import pytest

from benchmark.run_benchmark import Case, Dataset, measurements, run, summarize, write_reports
from src.models.matching import MatchAnalysisResponse


def case():
    return Case(id="a", jd_text="Required Python. " * 10, cv_text="Python developer. " * 10,
                expected_relevant=True, expected_skill_matches={"Python": True, "SQL": False})


def output():
    return MatchAnalysisResponse(fit_score=80, match_tier="high", recommendation="review",
                                required_skills_coverage=100, explanation="Python matches.",
                                skill_assessments=[{"requirement": "Python", "matched": True}])


def test_missing_assessment_is_not_correct_negative_and_no_quotes_is_na():
    result = measurements(output(), case(), 70)
    assert result["skill_accuracy"] == 0.5
    assert result["quote_presence_rate"] is None


def test_invalid_output_retained_and_failures_not_zero_scores(tmp_path):
    calls = []

    async def invoke(method, item):
        calls.append(method)
        return {"response": "not json" if method == "llm_only" else output().model_dump()}

    dataset = Dataset(name="test", cases=[case()])
    rows = asyncio.run(run(dataset, invoke, repetitions=2))
    assert calls == ["rule_based", "llm_only", "recruit_studio", "recruit_studio", "llm_only", "rule_based"]
    failures = [r for r in rows if not r["schema_valid"]]
    assert len(failures) == 2
    assert failures[0]["raw"]["response"] == "not json"
    assert "fit_score" not in failures[0]
    stats = summarize(rows)
    assert stats["llm_only"]["schema_valid_rate"] == 0
    assert stats["llm_only"]["relevance_accuracy_valid_only"] is None
    assert stats["recruit_studio"]["stability"]["a"]["score_stddev"] == 0
    write_reports(tmp_path / "run", dataset, rows, {"model": "fake"})
    assert (tmp_path / "run" / "raw_outputs.json").exists()
    assert (tmp_path / "run" / "evidence_review.csv").exists()


def test_timeout_and_single_run_stability():
    async def invoke(method, item):
        await asyncio.sleep(0.05)
    rows = asyncio.run(run(Dataset(name="test", cases=[case()]), invoke, 1, 0.001))
    assert all(r["error_type"] == "TimeoutError" for r in rows)
    assert summarize(rows)["llm_only"]["stability"]["a"]["score_stddev"] is None


def test_duplicate_ids_rejected():
    with pytest.raises(ValueError, match="unique"):
        Dataset(name="test", cases=[case(), case()])


def test_quote_presence_and_manual_review_report(tmp_path):
    from src.models.common import SourceEvidence
    result = output()
    result.skill_assessments[0].evidence = [SourceEvidence(text="Python developer."), SourceEvidence(text="Invented SQL expert")]
    metrics = measurements(result, case(), 70)
    assert metrics["quote_count"] == 2
    assert metrics["quote_presence_rate"] == 0.5
    row = {"case_id": "a", "method": "recruit_studio", "repetition": 1,
           "schema_valid": True, "latency_seconds": 0.1,
           "raw": {"response": result.model_dump()}, **metrics}
    assert summarize([row])["recruit_studio"]["stability"]["a"]["score_stddev"] is None
    write_reports(tmp_path / "run", Dataset(name="test", cases=[case()]), [row], {})
    report = (tmp_path / "run" / "evidence_review.csv").read_text(encoding="utf-8-sig")
    assert "Python developer.,True" in report
    assert "Invented SQL expert,False" in report


def test_example_dataset():
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "datasets" / "example.json"
    dataset = Dataset.model_validate_json(path.read_text(encoding="utf-8"))
    assert len(dataset.cases) == 3
    assert dataset.label_status == "provisional"


def test_service_adapter_fresh_parsing_and_shared_prompt(monkeypatch):
    from types import SimpleNamespace

    from benchmark.run_benchmark import LiveMethods
    from src.models.cv import StructuredCV
    from src.models.jd import StructuredJD
    from src.models.matching import MatchWeights

    calls = []

    class FakeLLM:
        def with_structured_output(self, schema: type, **options: object) -> SimpleNamespace:
            async def parse(messages):
                calls.append(schema.__name__)
                if schema is MatchAnalysisResponse:
                    assert options == {"method": "json_schema", "include_raw": True}
                    return {"raw": await self.ainvoke(messages), "parsed": output(), "parsing_error": None}
                if schema is StructuredCV:
                    return StructuredCV(skills=[{"name": "Python"}])
                if schema.__name__ == "MatchNarrative":
                    return {"explanation": "Python matches.", "interview_questions": [
                        {"level": level, "criterion": "Python", "question": "Describe your Python work.",
                         "reason": "Verify stated Python experience."} for level in (1, 2, 3)]}
                return StructuredJD(required_skills=[{"name": "Python"}])
            return SimpleNamespace(ainvoke=parse)

        async def ainvoke(self, messages):
            assert '"cv"' in messages[1].content
            assert "expected_skill_matches" not in messages[1].content
            return SimpleNamespace(content=output().model_dump_json(), usage_metadata={"total_tokens": 12})

    monkeypatch.setattr("src.services.llm.get_llm", lambda: FakeLLM())
    adapter = LiveMethods(MatchWeights(), enhance=True)
    rows = asyncio.run(run(Dataset(name="test", cases=[case()]), adapter, repetitions=2))
    assert all(row["schema_valid"] for row in rows)
    assert calls.count("StructuredCV") == 2
    assert calls.count("StructuredJD") == 2
    assert calls.count("MatchNarrative") == 2
    assert all(r["question_levels_complete"] for r in rows if r["method"] == "recruit_studio")


def test_consistency_requires_multiple_cases_with_same_label():
    metrics = measurements(output(), case(), 70)
    row = {"case_id": "a", "method": "recruit_studio", "schema_valid": True,
           "latency_seconds": 0.1, **metrics}
    assert summarize([row, row])["recruit_studio"]["label_conditioned_consistency"] == []
    other = {**row, "case_id": "b", "skill_predictions": {"python": False}}
    groups = summarize([row, other])["recruit_studio"]["label_conditioned_consistency"]
    assert groups[0]["majority_agreement"] == 0.5


class DirectSchemaProvider:
    """Keep provider raw/parsed disagreement observable without real AI calls."""

    def __init__(self, content: str) -> None:
        """Store synthetic raw output and capture original messages."""
        self.content, self.calls = content, []

    def with_structured_output(self, schema: type, **options: object) -> "DirectSchemaProvider":
        """Capture the native schema binding, not a benchmark answer."""
        assert schema is MatchAnalysisResponse
        assert options == {"method": "json_schema", "include_raw": True}
        return self

    async def ainvoke(self, messages: list) -> dict:
        """Return a misleading parsed value; measurements must use raw JSON only."""
        from types import SimpleNamespace

        self.calls.append(messages)
        return {"raw": SimpleNamespace(content=self.content, usage_metadata=None),
                "parsed": output(), "parsing_error": None}


@pytest.mark.parametrize("invalid", [False, True])
def test_direct_json_schema_preserves_original_output_even_if_provider_parser_repairs(invalid: bool) -> None:
    """Constrain transport but retain invalid escape failures instead of substituting scores."""
    from benchmark.reliability import PacedLLM, ProviderPacer
    from benchmark.run_benchmark import EvaluationContext, LiveMethods, evaluate
    from src.models.matching import MatchWeights

    raw = '{"explanation":"bad \\u1n"}' if invalid else output().model_dump_json()
    provider = DirectSchemaProvider(raw)
    adapter = object.__new__(LiveMethods)
    adapter.weights, adapter.pacer = MatchWeights(), ProviderPacer()
    adapter.llm = PacedLLM(provider, adapter.pacer)
    row = asyncio.run(evaluate(case(), "llm_only", EvaluationContext(invoke=adapter, repetition=1, threshold=70, timeout=5)))
    assert len(provider.calls) == 1 and row["raw"]["response"] == raw
    assert row["schema_valid"] is not invalid
    assert row["raw"]["output_mode"] == "json_schema"
    assert row["error_type"] == ("ValidationError" if invalid else None)
