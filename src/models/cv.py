from typing import Literal

from pydantic import BaseModel, Field

from src.models.common import AdditionalSection, LanguageSkill, SourceEvidence
from src.models.document import DocumentSecurity


class PersonalInfo(BaseModel):
    """Thông tin liên hệ; mọi field đều optional để parser không phải tự bịa."""

    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    linkedin_url: str | None = None
    portfolio_url: str | None = None
    github_url: str | None = None


class CVSkill(BaseModel):
    """Một kỹ năng cùng mức độ và bằng chứng tìm thấy trong CV."""

    name: str = Field(min_length=1, max_length=500)
    # normalized_name dành cho bước chuẩn hóa: React.js -> react, Postgres -> postgresql.
    normalized_name: str | None = None
    proficiency: str | None = None
    years_experience: float | None = Field(default=None, ge=0.0)
    evidence_status: Literal["unverified", "supported", "rejected"] = "unverified"
    evidence: list[SourceEvidence] = Field(default_factory=list)


class WorkExperience(BaseModel):
    """Kinh nghiệm làm việc chính thức tại một công ty hoặc tổ chức."""

    company: str | None = None
    position: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    is_current: bool = False
    description: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    evidence: list[SourceEvidence] = Field(default_factory=list)


class ProjectExperience(BaseModel):
    """Project cá nhân/học tập được tách riêng khỏi kinh nghiệm công việc.

    Đây thường là nguồn evidence quan trọng với sinh viên và fresher, nhưng bước
    scoring có thể gán trọng số thấp hơn kinh nghiệm làm việc chính thức.
    """

    name: str = Field(min_length=1)
    description: str | None = None
    role: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    technologies: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    outcomes: list[str] = Field(default_factory=list)
    url: str | None = None
    evidence: list[SourceEvidence] = Field(default_factory=list)


class Education(BaseModel):
    """Một quá trình học tập hoặc bằng cấp được ghi trong CV."""

    institution: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    grade: str | None = None
    evidence: list[SourceEvidence] = Field(default_factory=list)


class Certification(BaseModel):
    """Chứng chỉ chuyên môn của ứng viên."""

    name: str = Field(min_length=1)
    issuer: str | None = None
    issued_date: str | None = None
    expiration_date: str | None = None
    credential_url: str | None = None
    evidence: list[SourceEvidence] = Field(default_factory=list)


class StructuredCV(BaseModel):
    """Dữ liệu CV chuẩn để matching mà vẫn giữ evidence và section mở rộng."""

    schema_version: str = "1.0"
    security: DocumentSecurity = Field(default_factory=DocumentSecurity)
    extraction_warnings: list[str] = Field(default_factory=list, max_length=16)
    personal_info: PersonalInfo = Field(default_factory=PersonalInfo)
    professional_summary: str | None = None
    total_experience_years: float | None = Field(default=None, ge=0.0)
    skills: list[CVSkill] = Field(default_factory=list, max_length=512)
    work_experience: list[WorkExperience] = Field(default_factory=list, max_length=64)
    projects: list[ProjectExperience] = Field(default_factory=list, max_length=64)
    education: list[Education] = Field(default_factory=list, max_length=32)
    certifications: list[Certification] = Field(default_factory=list, max_length=64)
    languages: list[LanguageSkill] = Field(default_factory=list, max_length=32)
    additional_sections: list[AdditionalSection] = Field(default_factory=list, max_length=64)
