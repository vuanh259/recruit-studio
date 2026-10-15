import pytest
from pydantic import ValidationError

from src.models.common import SourceEvidence
from src.models.cv import CVSkill, ProjectExperience, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD
from src.models.matching import MatchWeights
from src.models.schemas import WeightsConfig


def test_default_weights_use_five_professional_groups() -> None:
    expected = {"required_skills": .40, "relevant_experience": .25, "education": .10,
                "preferred_projects": .10, "certifications": .15}
    assert WeightsConfig().model_dump() == expected
    assert MatchWeights().scoring_weights() == expected
    assert MatchWeights().certifications == .15
    assert set(WeightsConfig.model_json_schema()["properties"]) == set(expected)


@pytest.mark.parametrize("extra", ["certifications", "languages", "behavioral_competencies"])
def test_saved_weights_preserve_credential_ratios_without_mutation(extra: str) -> None:
    original = {"required_skills": .40, "relevant_experience": .25, "education": .10,
                "preferred_projects": .10, extra: .15}
    before = dict(original)
    output = WeightsConfig.model_validate(original).model_dump()
    assert original == before
    assert len(output) == 5 and sum(output.values()) == pytest.approx(1)
    if extra == "behavioral_competencies":
        assert output["education"] == pytest.approx(.10 / .85)
    else:
        assert output == {"required_skills": .40, "relevant_experience": .25, "education": .10,
                          "preferred_projects": .10, "certifications": .15}


@pytest.mark.parametrize("weights", [
    {"required_skills": .40, "relevant_experience": .30, "education": .15, "preferred_projects": .10},
    {"required_skills": .40, "relevant_experience": .25, "education": .10, "preferred_projects": .10, "certifications": .20},
    {"required_skills": 0, "relevant_experience": 0, "education": 0, "preferred_projects": 0, "behavioral_competencies": 1},
])
def test_five_groups_do_not_accept_invalid_totals(weights: dict) -> None:
    with pytest.raises(ValidationError):
        WeightsConfig.model_validate(weights)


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
