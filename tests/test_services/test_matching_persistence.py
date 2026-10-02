from src.models.cv import StructuredCV, WorkExperience
from src.models.jd import SkillRequirement, StructuredJD
from src.services.matching_persistence import _apply_confirmed_jd_criteria, _ground_experience_evidence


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


def test_confirmed_experience_preserves_years_and_domain():
    merged = _apply_confirmed_jd_criteria(StructuredJD(), {
        "experience_requirements": ["Tối thiểu 2 năm kinh nghiệm liên quan · Backend Engineer · hệ thống thanh toán"],
    })
    requirement = merged.experience_requirements[0]
    assert requirement.minimum_years_relevant == 2
    assert requirement.relevant_roles == ["Backend Engineer", "hệ thống thanh toán"]


def test_missing_work_evidence_uses_only_verbatim_cv_line():
    cv = StructuredCV(work_experience=[WorkExperience(position="AI Engineer", company="CyberSoft")])
    grounded = _ground_experience_evidence(cv, "Tóm tắt: AI Engineer nhiều kinh nghiệm\nKINH NGHIỆM LÀM VIỆC\nAI Engineer | CyberSoft\n01/2022 - Hiện tại")
    assert grounded.work_experience[0].evidence[0].text == "AI Engineer | CyberSoft"
    assert cv.work_experience[0].evidence == []


def test_missing_work_evidence_does_not_invent_quote():
    cv = StructuredCV(work_experience=[WorkExperience(position="AI Engineer")])
    grounded = _ground_experience_evidence(cv, "Sales Executive | Another Company")
    assert grounded.work_experience[0].evidence == []
