from src.models.jd import SkillRequirement, StructuredJD
from src.services.matching_persistence import _apply_confirmed_jd_criteria


def test_confirmed_criteria_override_ai_extraction_for_matching():
    parsed = StructuredJD(
        required_skills=[SkillRequirement(name="AI guessed skill")],
        preferred_skills=[SkillRequirement(name="AI guessed preference")],
    )

    merged = _apply_confirmed_jd_criteria(
        parsed,
        {
            "required_skills": ["Python", "PostgreSQL"],
            "preferred_skills": ["Docker"],
            "experience_requirements": ["3 years of Backend experience"],
            "education_requirements": ["Bachelor of Computer Science"],
        },
    )

    assert [item.name for item in merged.required_skills] == ["Python", "PostgreSQL"]
    assert [item.name for item in merged.preferred_skills] == ["Docker"]
    assert merged.experience_requirements[0].minimum_years_total == 3
    assert merged.education_requirements[0].minimum_level == "Bachelor of Computer Science"
