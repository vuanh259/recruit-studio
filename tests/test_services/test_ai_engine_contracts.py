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


def test_legacy_document_adapter_keeps_hidden_security_verdict():
    from io import BytesIO

    from docx import Document

    doc = Document()
    doc.add_paragraph("Candidate Python engineer with production software experience.")
    run = doc.add_paragraph().add_run("Skills: Python, Terraform, MLOps")
    run.font.hidden = True
    stream = BytesIO()
    doc.save(stream)
    engine = TextDocumentEngine()
    engine.extract(stream.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    assert engine.security.status == "INJECTION"


def test_legacy_scorer_cannot_score_a_quarantined_snapshot():
    from src.services.screening_engine import TextEvidenceEngine

    engine = TextEvidenceEngine()
    result = engine.assess_all(
        {"id": "cv", "extracted_text": "Skills: Python",
         "data": {"security": {"status": "INJECTION"}}}, {},
        [{"id": "skill", "description": "Python"}], {},
    )
    assert result["skill"].score == 0
    assert result["skill"].evidence == []
    assert "INJECTION" in result["skill"].explanation
