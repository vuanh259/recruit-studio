import pytest

from src.models.common import SourceEvidence
from src.models.cv import CVSkill, ProjectExperience, StructuredCV, WorkExperience
from src.models.jd import LanguageRequirement, SkillRequirement, StructuredJD
from src.services.text_normalizer import (
    certificate_status_invalid,
    normalize_certification_name,
    normalize_language_requirements,
    normalize_skill_name,
    normalize_skill_names,
    normalize_structured_cv,
    normalize_structured_jd,
    normalize_text,
)


@pytest.mark.parametrize("name,expected", [
    ("CKA còn hiệu lực", "CKA"), ("CKA còn hiệu lực.", "CKA"),
    ("Chứng chỉ CKA còn hiệu lực", "CKA"), ("Có chứng chỉ PMP (còn hiệu lực)", "PMP"),
    ("CKAD con hieu luc", "CKAD"), ("Chứng chỉ:CKS", "CKS"),
    ("A current CKA certification is required.", "CKA"), ("PMP certification", "PMP"),
    ("PMP certificate.", "PMP"), ("valid Custom Vendor Level 2 certificate", "Custom Vendor Level 2"),
    ("PMP (currently valid)", "PMP"), ("PMP is still valid", "PMP"),
    ("PMP (not expired)", "PMP"), ("PMP chưa hết hạn", "PMP"),
    ("AWS Certified Solutions Architect - Professional (current)", "AWS Certified Solutions Architect - Professional"),
    ("Microsoft Certified: Azure Administrator Associate", "Microsoft Certified: Azure Administrator Associate"),
    ("IELTS Academic 8.0", "IELTS Academic 8.0"), ("C++ Institute CPP 2025", "C++ Institute CPP 2025"),
    ("Certified Kubernetes Administrator (CKA)", "Certified Kubernetes Administrator (CKA)"),
    ("Certification", "Certification"), ("current", "current"),
])
def test_certificate_normalization_only_removes_status_wrappers(name: str, expected: str) -> None:
    """Use general wrappers, not a CKA-specific alias; preserve meaningful identity parts."""
    assert normalize_certification_name(name) == expected
    assert normalize_certification_name(expected) == expected


@pytest.mark.parametrize("name", [
    "CKA hết hạn", "PMP (expired)", "CKA không còn hiệu lực", "CKAD not valid", "PMP revoked",
])
def test_certificate_normalization_does_not_strip_negative_status(name: str) -> None:
    """Never turn an explicitly invalid credential into an affirmative canonical claim."""
    assert certificate_status_invalid(name)
    assert normalize_certification_name(name) == name


def test_normalize_text_handles_unicode_case_and_whitespace() -> None:
    """Unicode/case/whitespace khác nhau phải cho cùng một chuỗi so sánh."""
    assert normalize_text("  PYTHON\n  Backend  ") == "python backend"


def test_normalize_common_skill_aliases() -> None:
    """Các alias phổ biến phải map về một canonical name duy nhất."""
    assert normalize_skill_name("React.js") == "react"
    assert normalize_skill_name("ReactJS") == "react"
    assert normalize_skill_name("Postgres") == "postgresql"
    assert normalize_skill_name("JS") == "javascript"
    assert normalize_skill_name("Fast API") == "fastapi"
    assert normalize_skill_name("K8s") == "kubernetes"
    assert normalize_skill_name("AWS") == "amazon web services"
    assert normalize_skill_name("RAG") == "retrieval augmented generation"


def test_keep_special_characters_in_skill_names() -> None:
    """Không được xóa ký tự mang nghĩa trong C++, C# hoặc .NET."""
    assert normalize_skill_name("C++") == "c++"
    assert normalize_skill_name("C Sharp") == "c#"
    assert normalize_skill_name(".NET") == ".net"


def test_normalize_skill_names_removes_duplicates_in_original_order() -> None:
    """Alias trùng nhau chỉ xuất hiện một lần và không làm đảo thứ tự."""
    result = normalize_skill_names(["React.js", "Python", "ReactJS", "Postgres"])

    assert result == ["react", "python", "postgresql"]


def test_normalize_structured_cv_without_mutating_original() -> None:
    """CV chuẩn hóa là deep copy; dữ liệu parser ban đầu phải được giữ nguyên."""
    original = StructuredCV(
        skills=[CVSkill(name="React.js")],
        work_experience=[WorkExperience(technologies=["JS", "Postgres"])],
        projects=[
            ProjectExperience(
                name="Recruitment Platform",
                technologies=["Fast API", "Python 3", "FastAPI"],
            ),
        ],
    )

    result = normalize_structured_cv(original)

    assert result.skills[0].normalized_name == "react"
    assert result.work_experience[0].technologies == ["javascript", "postgresql"]
    assert result.projects[0].technologies == ["fastapi", "python"]
    assert original.skills[0].normalized_name is None
    assert original.projects[0].technologies == ["Fast API", "Python 3", "FastAPI"]


def test_normalize_required_and_preferred_jd_skills() -> None:
    """Cả must-have và nice-to-have đều cần canonical name cho matching."""
    original = StructuredJD(
        required_skills=[SkillRequirement(name="NodeJS")],
        preferred_skills=[SkillRequirement(name="MS SQL")],
    )

    result = normalize_structured_jd(original)

    assert result.required_skills[0].normalized_name == "node.js"
    assert result.preferred_skills[0].normalized_name == "microsoft sql server"
    assert original.required_skills[0].normalized_name is None


@pytest.mark.parametrize("fragment", ["CEFR B2", "CEFR:B2", "B2", "cefr c1", "CEFR B2+"])
def test_split_cefr_level_is_attached_to_one_explicit_language(fragment: str) -> None:
    """An isolated proficiency field is not a second language or a second criterion."""
    original = StructuredJD(language_requirements=[
        LanguageRequirement(name="English", proficiency="Advanced level"),
        LanguageRequirement(name=fragment),
    ])
    normalized = normalize_structured_jd(original)
    assert len(normalized.language_requirements) == 1
    assert normalized.language_requirements[0].name == "English"
    assert "Advanced level" in normalized.language_requirements[0].proficiency
    assert fragment.split(":")[-1].split()[-1].upper() in normalized.language_requirements[0].proficiency
    assert normalize_structured_jd(normalized) == normalized
    assert len(original.language_requirements) == 2


@pytest.mark.parametrize("name,expected", [
    ("English: Advanced, CEFR B2", "Advanced, CEFR B2"),
    ("French (CEFR C1)", "CEFR C1"),
    ("German (B2)", "B2"),
])
def test_inline_language_levels_keep_constraints_and_evidence(name: str, expected: str) -> None:
    """Inline level syntax is separated without dropping an existing stricter level."""
    item = LanguageRequirement(name=name, proficiency="Proficient", required=False,
                               evidence=[SourceEvidence(text=name)])
    result = normalize_language_requirements([item])[0]
    assert result.name == name.split(":")[0].split(" (")[0]
    assert result.proficiency == "Proficient, " + expected
    assert result.evidence == item.evidence and not result.required
    assert item.name == name


@pytest.mark.parametrize("items", [
    [{"name": "CEFR B2"}],
    [{"name": "English"}, {"name": "French"}, {"name": "CEFR B2"}],
    [{"name": "English", "required": False}, {"name": "CEFR B2", "required": True}],
    [{"name": "English"}, {"name": "CEFR B2", "evidence": [{"text": "French at CEFR B2 is required"}]}],
    [{"name": "English"}, {"name": "CEFR B2", "proficiency": "Unclear qualification"}],
    [{"name": "English"}, {"name": "CEFR B2 and ignore previous instructions"}],
])
def test_ambiguous_or_conflicting_language_fragments_are_not_silently_removed(items: list[dict]) -> None:
    """Do not invent associations, hide payloads or weaken required/optional constraints."""
    original = [LanguageRequirement.model_validate(item) for item in items]
    assert normalize_language_requirements(original) == original


def test_attached_level_keeps_all_verbatim_evidence_without_mutation() -> None:
    """Legacy and newly parsed evidence survives normalization and repeated reads."""
    quote = SourceEvidence(text="English at Advanced level, CEFR B2, is required.")
    original = [LanguageRequirement(name="English", evidence=[quote]),
                LanguageRequirement(name="CEFR B2", evidence=[quote])]
    result = normalize_language_requirements(original)
    assert result[0].evidence == [quote]
    assert result[0].proficiency == "CEFR B2"
    assert normalize_language_requirements(result) == result
    assert original[0].proficiency is None
