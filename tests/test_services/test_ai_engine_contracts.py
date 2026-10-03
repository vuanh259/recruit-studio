import pytest

from src.services.document_engine import TextDocumentEngine
from src.services.screening_engine import CriterionAssessment, TextEvidenceEngine


def test_text_engine_returns_exact_source_evidence():
    result = TextEvidenceEngine().assess("Alice\nPython and SQL", {"description": "Python"}, "cv-1").validate()
    assert result.score == 100
    assert result.evidence == [{"quote": "Python and SQL", "line": 2, "source_id": "cv-1"}]


def test_absence_is_unknown_not_a_fabricated_match():
    result = TextEvidenceEngine().assess("Accounting", {"description": "Python"}, "cv-1").validate()
    assert result.score == 0
    assert result.outcome == "UNKNOWN"
    assert result.evidence == []


@pytest.mark.parametrize("score,outcome,evidence", [
    (101, "MATCHED", [{}]), (float("nan"), "UNKNOWN", []),
    (50, "PARTIAL", []), (0, "INVENTED", []),
])
def test_invalid_engine_results_are_rejected(score, outcome, evidence):
    with pytest.raises(ValueError):
        CriterionAssessment(score, outcome, evidence, "test").validate()


def test_document_adapter_keeps_only_observed_skills():
    assert TextDocumentEngine().structure("Python SQL", ["Python", "Java"]) == {
        "personal_info": {"full_name": None}, "skills": ["Python"],
    }
