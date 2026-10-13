from pydantic import BaseModel, Field, field_validator


class SourceEvidence(BaseModel):
    """Đoạn văn bản nguồn chứng minh cho dữ liệu mà parser trích xuất.

    Evidence giúp bước matching và giải thích kết quả không phải tin hoàn toàn
    vào dữ liệu do LLM sinh ra. Mỗi nhận định quan trọng có thể truy ngược về CV/JD.
    """

    text: str = Field(min_length=1)
    section: str | None = None
    page_number: int | None = Field(default=None, ge=1)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    requirement: str | None = None
    candidate_skill: str | None = None

    @field_validator("requirement", "candidate_skill", mode="before")
    @classmethod
    def blank_placeholders_are_absent(cls, value):
        # LLM output sometimes writes the word "null" instead of a missing value.
        if isinstance(value, str) and value.strip().lower() in {"", "null", "none"}:
            return None
        return value


class AdditionalSection(BaseModel):
    """Giữ lại section lạ không nằm trong schema cố định để tránh mất dữ liệu."""

    title: str = Field(min_length=1)
    content: str = Field(min_length=1)


class LanguageSkill(BaseModel):
    """Ngoại ngữ và mức độ sử dụng được nêu trong CV."""

    name: str = Field(min_length=1)
    proficiency: str | None = None
    evidence: list[SourceEvidence] = Field(default_factory=list)
