from src.models.cv import CVSkill, ProjectExperience, StructuredCV, WorkExperience
from src.models.jd import SkillRequirement, StructuredJD
from src.services.text_normalizer import (
    normalize_skill_name,
    normalize_skill_names,
    normalize_structured_cv,
    normalize_structured_jd,
    normalize_text,
)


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
