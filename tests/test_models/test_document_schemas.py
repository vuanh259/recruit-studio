import pytest
from pydantic import ValidationError

from src.models.common import SourceEvidence
from src.models.cv import CVSkill, ProjectExperience, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD


def test_structured_cv_keeps_project_and_evidence() -> None:
    """Project cá nhân phải là evidence độc lập, không bị gộp vào work experience."""
    cv = StructuredCV(
        skills=[CVSkill(name="FastAPI", normalized_name="fastapi")],
        projects=[
            ProjectExperience(
                name="Recruitment Screening System",
                technologies=["Python", "FastAPI", "PostgreSQL"],
                evidence=[
                    SourceEvidence(
                        text="Built a recruitment screening API using FastAPI.",
                        section="Projects",
                        confidence=0.95,
                    ),
                ],
            ),
        ],
    )

    assert cv.projects[0].name == "Recruitment Screening System"
    assert "FastAPI" in cv.projects[0].technologies
    assert cv.projects[0].evidence[0].section == "Projects"


def test_structured_jd_separates_required_and_preferred_skills() -> None:
    """Must-have và nice-to-have phải nằm ở hai danh sách khác nhau."""
    jd = StructuredJD(
        job_title="Backend Developer",
        required_skills=[SkillRequirement(name="Python")],
        preferred_skills=[SkillRequirement(name="PostgreSQL")],
    )

    assert jd.required_skills[0].name == "Python"
    assert jd.preferred_skills[0].name == "PostgreSQL"


def test_schema_lists_are_not_shared_between_instances() -> None:
    """default_factory bảo đảm hai CV không vô tình dùng chung một list."""
    first_cv = StructuredCV()
    second_cv = StructuredCV()

    first_cv.skills.append(CVSkill(name="Python"))

    assert second_cv.skills == []


def test_reject_negative_experience_years() -> None:
    """Số năm kinh nghiệm âm là dữ liệu không hợp lệ."""
    with pytest.raises(ValidationError):
        CVSkill(name="Python", years_experience=-1)


def test_reject_evidence_confidence_outside_valid_range() -> None:
    """Confidence chỉ có giá trị từ 0 đến 1."""
    with pytest.raises(ValidationError):
        SourceEvidence(text="Python", confidence=1.5)
