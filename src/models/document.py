from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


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
