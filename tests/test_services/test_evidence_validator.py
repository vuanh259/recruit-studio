from src.models.common import SourceEvidence
from src.models.cv import CVSkill, ProjectExperience, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD
from src.services.evidence_validator import (
    evidence_exists_in_source,
    validate_cv_evidence,
    validate_jd_evidence,
)


def test_evidence_matches_across_case_and_whitespace() -> None:
    """Khác chữ hoa và xuống dòng không làm mất một trích dẫn hợp lệ."""
    source = "Built production APIs using\nPython and FastAPI."

    assert evidence_exists_in_source(
        "built production APIs using Python and FastAPI",
        source,
    )


def test_evidence_matches_pdf_hyphenated_line_break() -> None:
    """Từ bị ngắt dòng bằng dấu gạch nối trong PDF vẫn được nhận diện."""
    source = "Worked with Post-\ngreSQL in production systems."

    assert evidence_exists_in_source("Worked with PostgreSQL", source)


def test_cv_validation_removes_hallucinated_evidence_without_mutating_input() -> None:
    """Evidence bịa bị loại khỏi bản sao, còn model parser ban đầu được giữ nguyên."""
    valid = SourceEvidence(text="Built APIs using FastAPI", section="projects")
    invalid = SourceEvidence(text="Managed a team of fifty engineers", section="projects")
    original = StructuredCV(
        skills=[CVSkill(name="FastAPI", evidence=[valid])],
        projects=[
            ProjectExperience(
                name="Recruitment Platform",
                evidence=[valid, invalid],
            ),
        ],
    )

    result, issues = validate_cv_evidence(
        original,
        "Recruitment Platform. Built APIs using FastAPI for candidate screening.",
    )

    assert result.skills[0].evidence == [valid]
    assert result.projects[0].evidence == [valid]
    assert len(issues) == 1
    assert issues[0].path == "projects[0].evidence"
    assert original.projects[0].evidence == [valid, invalid]


def test_jd_validation_checks_required_and_preferred_skills() -> None:
    """Evidence của cả must-have và nice-to-have đều phải có trong JD."""
    jd = StructuredJD(
        required_skills=[
            SkillRequirement(
                name="Python",
                evidence=[SourceEvidence(text="Python is required")],
            ),
        ],
        preferred_skills=[
            SkillRequirement(
                name="Kubernetes",
                evidence=[SourceEvidence(text="Kubernetes is preferred")],
            ),
        ],
    )

    result, issues = validate_jd_evidence(
        jd,
        "Python is required. Docker experience is preferred.",
    )

    assert len(result.required_skills[0].evidence) == 1
    assert result.preferred_skills[0].evidence == []
    assert len(issues) == 1
