import pytest

from src.config import Settings
from src.models.common import SourceEvidence
from src.models.cv import CVSkill, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD
from src.services.matching_service import SemanticOverride, analyze_match
from src.services.skill_matching_policy import canonical_term, select_skill_pairs


@pytest.mark.parametrize("cv_name,jd_name", [("Python", "Python programming"), ("Python programming", "Python"),
                                          ("PostgreSQL", "PostgreSQL database")])
def test_same_named_technology_without_live_embeddings(cv_name, jd_name):
    result = analyze_match(StructuredCV(skills=[CVSkill(name=cv_name)]),
                           StructuredJD(required_skills=[SkillRequirement(name=jd_name)]))
    assert result.skill_assessments[0].matched
    assert result.skill_assessments[0].assessment_status == "needs_verification"  # No source quote supplied.


def test_level_qualifiers_are_not_erased():
    assert canonical_term("Advanced Python") != canonical_term("Python")
    assert canonical_term("Web development") == "web development"


@pytest.mark.parametrize("requirement,tool", [
    ("CSDL phổ biến", "MySQL"), ("Database fundamentals", "PostgreSQL"),
    ("Kỹ năng quản lý Bug chặt chẽ trên các công cụ", "Jira"), ("Defect tracking", "Bugzilla"),
])
def test_generic_capability_has_directional_tool_evidence(requirement, tool):
    quote = SourceEvidence(text=f"Used {tool} on a customer project.")
    result = analyze_match(StructuredCV(skills=[CVSkill(name=tool, evidence=[quote])]),
                           StructuredJD(required_skills=[SkillRequirement(name=requirement)]))
    item = result.skill_assessments[0]
    assert item.matched and item.evidence == [quote]
    assert result.fit_score >= 95
    reverse = analyze_match(StructuredCV(skills=[CVSkill(name=requirement)]),
                            StructuredJD(required_skills=[SkillRequirement(name=tool)]))
    assert not reverse.skill_assessments[0].matched


@pytest.mark.parametrize("requirement,tool", [
    ("Database administration", "MySQL"), ("Advanced database design", "PostgreSQL"),
    ("Bug tracking", "Docker"), ("CSDL phổ biến", "Jira"), ("Jira", "Trello"),
])
def test_generic_support_does_not_expand_to_specialist_or_unrelated_skills(requirement, tool):
    result = analyze_match(StructuredCV(skills=[CVSkill(name=tool)]),
                           StructuredJD(required_skills=[SkillRequirement(name=requirement)]))
    assert not result.skill_assessments[0].matched


def test_tool_presence_does_not_prove_proficiency_or_years():
    result = analyze_match(StructuredCV(skills=[CVSkill(name="Jira")]), StructuredJD(
        required_skills=[SkillRequirement(name="Bug tracking", proficiency="expert", minimum_years=3)]))
    assert result.skill_assessments[0].matched
    assert result.skill_assessments[0].qualification_status == "unknown"
    assert result.fit_score == 0 and result.score_status == "preliminary"
    assert "Ghi nhận 1/1" in result.criteria[0].explanation
    assert "đáp ứng đủ điều kiện 0/1" in result.criteria[0].explanation


def test_tool_can_support_named_requirement_and_reviewed_capability():
    quote = SourceEvidence(text="Built production workflows in Airflow")
    result = analyze_match(StructuredCV(skills=[CVSkill(name="Airflow", evidence=[quote])]),
                           StructuredJD(required_skills=[SkillRequirement(name="Airflow"),
                                                         SkillRequirement(name="Data orchestration")]))
    assert all(item.matched and item.evidence == [quote] for item in result.skill_assessments)
    assert result.fit_score <= 100


def test_multiple_valid_tools_are_corroborating_not_ambiguous():
    for candidates in (["Airflow", "Prefect"], ["Prefect", "Airflow"]):
        matches = select_skill_pairs(["Data orchestration"], candidates, [[0.95, 0.95]], .76)
        assert candidates[matches[0].candidate_index] == "Airflow"


def test_required_priority_over_higher_preferred_score():
    result = analyze_match(StructuredCV(skills=[CVSkill(name="Airflow")]),
                           StructuredJD(required_skills=[SkillRequirement(name="Data orchestration")],
                                        preferred_skills=[SkillRequirement(name="Workflow orchestration")]),
                           semantic_overrides={"data orchestration": SemanticOverride("Airflow", .97),
                                               "workflow orchestration": SemanticOverride("Airflow", .99)})
    assert result.skill_assessments[0].matched
    assert not result.skill_assessments[1].matched


def test_unverified_skill_preserves_jd_evidence_and_status():
    quote = SourceEvidence(text="Redis required")
    result = analyze_match(StructuredCV(skills=[CVSkill(name="SQLite")]),
                           StructuredJD(required_skills=[SkillRequirement(name="Redis", evidence=[quote])]))
    skill = result.skill_assessments[0]
    assert not skill.matched
    assert skill.evidence == [quote]
    assert skill.assessment_status == "needs_verification"
    assert "cần HR xác minh" in result.explanation


def test_configured_google_model_is_not_silently_replaced():
    settings = Settings(_env_file=None, ai_provider="google", model_name="gemini-2.5-flash")
    assert settings.active_model_name == "gemini-2.5-flash"
