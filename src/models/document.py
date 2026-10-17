from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import BaseModel, Field, model_validator


class DocumentSecurity(BaseModel):
    """Local guard verdict, not an LLM judgement or proof of malicious intent."""

    version: str = "cv-guard-v1"
    status: Literal["CLEAN", "INJECTION"] = "CLEAN"
    reasons: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def block_findings(self) -> Self:
        """Deduplicate findings and preserve the existing blocked verdict policy."""
        self.reasons = list(dict.fromkeys(self.reasons))
        if self.reasons:
            self.status = "INJECTION"
        return self


class DocumentType(StrEnum):
    """Các định dạng tài liệu mà pipeline hiện hỗ trợ."""

    PDF = "pdf"
    DOCX = "docx"


class ExtractedDocument(BaseModel):
    """Kết quả chuẩn hóa sau khi đọc nội dung từ PDF hoặc DOCX.

    Các bước phía sau chỉ làm việc với model này nên không cần biết nội dung
    ban đầu đến từ file PDF, DOCX, Google Drive hay API upload.
    """

    filename: str
    document_type: DocumentType
    text: str
    character_count: int = Field(ge=0)
    page_count: int | None = Field(default=None, ge=1)
    metadata: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list, max_length=16)
    security: DocumentSecurity = Field(default_factory=DocumentSecurity)
