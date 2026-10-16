from typing import Annotated

from pydantic import BaseModel, Field

from src.models.common import AdditionalSection, SourceEvidence


class SkillRequirement(BaseModel):
    """Một kỹ năng JD yêu cầu, kèm mức độ và số năm tối thiểu nếu có."""

    name: str = Field(min_length=1, max_length=500)
    normalized_name: str | None = None
    minimum_years: float | None = Field(default=None, ge=0.0)
    proficiency: str | None = None
    alternatives: list[Annotated[str, Field(min_length=1, max_length=500)]] = Field(default_factory=list, max_length=32)
    hard_required: bool = Field(default=False, description="Explicit knockout condition only; not every required skill is a hard gate.")
    evidence: list[SourceEvidence] = Field(default_factory=list)


class ExperienceRequirement(BaseModel):
    """Yêu cầu kinh nghiệm tổng quát, vai trò hoặc domain của vị trí."""

    minimum_years_total: float | None = Field(default=None, ge=0.0)
    minimum_years_relevant: float | None = Field(default=None, ge=0.0)
    relevant_roles: list[str] = Field(default_factory=list)
    relevant_domains: list[str] = Field(default_factory=list)
    required: bool = True
    evidence: list[SourceEvidence] = Field(default_factory=list)


class EducationRequirement(BaseModel):
    """Yêu cầu học vấn; `required=False` biểu thị điều kiện ưu tiên."""

    minimum_level: str | None = None
    fields_of_study: list[str] = Field(default_factory=list)
    required: bool = True
    evidence: list[SourceEvidence] = Field(default_factory=list)


class CertificationRequirement(BaseModel):
    """Chứng chỉ bắt buộc hoặc ưu tiên được nêu trong JD."""

    name: str = Field(min_length=1)
    required: bool = True
    evidence: list[SourceEvidence] = Field(default_factory=list)


class LanguageRequirement(BaseModel):
    """Ngoại ngữ và mức độ mà vị trí yêu cầu."""

    name: str = Field(min_length=1)
    proficiency: str | None = None
    required: bool = True
    evidence: list[SourceEvidence] = Field(default_factory=list)


class BehavioralRequirement(BaseModel):
    key: str = Field(min_length=1, max_length=80)
    label: str = Field(min_length=1, max_length=120)
    expectation: str = Field(min_length=1, max_length=1000)
    anchors: list[str] = Field(default_factory=list, max_length=8)


class StructuredJD(BaseModel):
    """Các tiêu chí được trích xuất từ JD để matching và tính điểm sau này."""

    schema_version: str = "1.0"
    # job_title để optional nhằm tránh LLM tự bịa khi tài liệu không ghi rõ chức danh.
    job_title: str | None = None
    department: str | None = None
    seniority_level: str | None = None
    behavioral_requirements: list[BehavioralRequirement] = Field(default_factory=list, max_length=10)
    employment_type: str | None = None
    location: str | None = None
    summary: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    required_skills: list[SkillRequirement] = Field(default_factory=list, max_length=128)
    preferred_skills: list[SkillRequirement] = Field(default_factory=list, max_length=128)
    experience_requirements: list[ExperienceRequirement] = Field(default_factory=list, max_length=100)
    education_requirements: list[EducationRequirement] = Field(default_factory=list, max_length=100)
    certification_requirements: list[CertificationRequirement] = Field(
        default_factory=list, max_length=100,
    )
    language_requirements: list[LanguageRequirement] = Field(default_factory=list, max_length=32)
    keywords: list[str] = Field(default_factory=list)
    additional_sections: list[AdditionalSection] = Field(default_factory=list)
