from enum import StrEnum

from pydantic import BaseModel, Field


class DocumentCategory(StrEnum):
    """Các nhóm nội dung mà hệ thống chấp nhận sau bước extraction."""

    CV = "cv"
    JD = "jd"
    OTHER = "other"


class DocumentClassification(BaseModel):
    """Kết quả phân loại cùng điểm và tín hiệu để có thể giải thích/debug."""

    category: DocumentCategory
    confidence: float = Field(ge=0.0, le=1.0)
    cv_score: int = Field(ge=0)
    jd_score: int = Field(ge=0)
    matched_signals: list[str] = Field(default_factory=list)
    reason: str = Field(min_length=1)
