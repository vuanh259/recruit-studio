from io import BytesIO
from zipfile import ZipFile

import pymupdf
import pytest
from docx import Document

from src.models.document import DocumentType
from src.services import document_extractor
from src.services.document_extractor import (
    MAX_FILE_SIZE,
    DocumentExtractionError,
    extract_document,
)


def _create_pdf_bytes(text: str | None = None) -> bytes:
    """Tạo PDF ngay trong bộ nhớ để test không phụ thuộc file thật."""
    document = pymupdf.open()
    page = document.new_page()

    if text:
        page.insert_text((72, 72), text)

    content = document.tobytes()
    document.close()
    return content


def _create_docx_bytes(
    paragraph: str | None = None,
    table_rows: list[list[str]] | None = None,
) -> bytes:
    """Tạo DOCX trong bộ nhớ, hỗ trợ cả paragraph và table."""
    buffer = BytesIO()
    document = Document()

    if paragraph:
        document.add_paragraph(paragraph)

    if table_rows:
        column_count = len(table_rows[0])
        table = document.add_table(rows=0, cols=column_count)
        for values in table_rows:
            cells = table.add_row().cells
            for index, value in enumerate(values):
                cells[index].text = value

    document.save(buffer)
    return buffer.getvalue()


def test_extract_valid_pdf() -> None:
    """PDF có text layer phải trả đúng text, loại file và số trang."""
    content = _create_pdf_bytes(
        "Nguyen Van A is a Backend Developer with Python, FastAPI, and PostgreSQL.",
    )

    result = extract_document(content, "candidate.pdf")

    assert result.document_type == DocumentType.PDF
    assert result.page_count == 1
    assert result.character_count == len(result.text)
    assert "FastAPI" in result.text


def test_extract_valid_docx() -> None:
    """DOCX có paragraph phải được chuyển thành văn bản thống nhất."""
    content = _create_docx_bytes(
        paragraph=(
            "Nguyen Van A is a Backend Developer with Python, FastAPI, and PostgreSQL."
        ),
    )

    result = extract_document(content, "candidate.docx")

    assert result.document_type == DocumentType.DOCX
    assert result.page_count is None
    assert "PostgreSQL" in result.text


def test_extract_docx_table() -> None:
    """Nội dung trong table không được bỏ sót vì nhiều CV dùng bố cục bảng."""
    content = _create_docx_bytes(
        paragraph="Candidate technical skills and professional experience details.",
        table_rows=[
            ["Skill", "Experience"],
            ["Python and FastAPI", "Three years building backend services"],
        ],
    )

    result = extract_document(content, "candidate.docx")

    assert "Skill | Experience" in result.text
    assert "Python and FastAPI | Three years building backend services" in result.text


def test_reject_empty_file() -> None:
    """File không có byte dữ liệu phải bị từ chối trước khi gọi thư viện đọc file."""
    with pytest.raises(DocumentExtractionError) as error:
        extract_document(b"", "candidate.pdf")

    assert error.value.code == "EMPTY_FILE"


def test_reject_unsupported_file_type() -> None:
    """MVP chỉ chấp nhận PDF và DOCX, không chấp nhận TXT hoặc ảnh."""
    with pytest.raises(DocumentExtractionError) as error:
        extract_document(b"This is an unsupported text file.", "candidate.txt")

    assert error.value.code == "UNSUPPORTED_FILE_TYPE"


def test_reject_pdf_without_text() -> None:
    """PDF không có text layer được xem là scan và không chạy OCR trong MVP."""
    content = _create_pdf_bytes()

    with pytest.raises(DocumentExtractionError) as error:
        extract_document(content, "scanned-candidate.pdf")

    assert error.value.code == "NO_EXTRACTABLE_TEXT"


def test_reject_text_file_renamed_as_pdf() -> None:
    """Đổi đuôi file text thành PDF không được vượt qua bước kiểm tra header."""
    with pytest.raises(DocumentExtractionError) as error:
        extract_document(b"This is not a real PDF document.", "fake.pdf")

    assert error.value.code == "INVALID_PDF_SIGNATURE"


def test_reject_text_file_renamed_as_docx() -> None:
    """Nội dung không phải ZIP/DOCX phải bị từ chối trước khi gọi python-docx."""
    with pytest.raises(DocumentExtractionError) as error:
        extract_document(b"This is not a real DOCX document.", "fake.docx")

    assert error.value.code == "INVALID_DOCX_SIGNATURE"


def test_reject_regular_zip_renamed_as_docx() -> None:
    """ZIP hợp lệ nhưng thiếu cấu trúc Word vẫn không phải là file DOCX."""
    buffer = BytesIO()
    with ZipFile(buffer, mode="w") as archive:
        archive.writestr("notes.txt", "A regular ZIP file is not a Word document.")

    with pytest.raises(DocumentExtractionError) as error:
        extract_document(buffer.getvalue(), "fake.docx")

    assert error.value.code == "INVALID_DOCX_SIGNATURE"


def test_reject_file_larger_than_two_megabytes() -> None:
    """Một CV vượt giới hạn phải bị chặn trước khi đọc cấu trúc file."""
    oversized_content = b"x" * (MAX_FILE_SIZE + 1)

    with pytest.raises(DocumentExtractionError) as error:
        extract_document(oversized_content, "candidate.pdf")

    assert error.value.code == "FILE_TOO_LARGE"


def test_reject_pdf_longer_than_two_pages() -> None:
    """MVP chỉ nhận CV PDF tối đa hai trang."""
    document = pymupdf.open()
    for page_number in range(3):
        page = document.new_page()
        page.insert_text(
            (72, 72),
            f"Page {page_number + 1}: Backend Developer Python FastAPI PostgreSQL experience.",
        )
    content = document.tobytes()
    document.close()

    with pytest.raises(DocumentExtractionError) as error:
        extract_document(content, "long-candidate.pdf")

    assert error.value.code == "PDF_TOO_MANY_PAGES"


def test_reject_docx_with_too_many_archive_entries(monkeypatch) -> None:
    """Giới hạn entry bảo vệ pipeline khỏi DOCX/ZIP có cấu trúc bất thường."""
    content = _create_docx_bytes(
        paragraph=(
            "Nguyen Van A is a Backend Developer with Python, FastAPI, and PostgreSQL."
        ),
    )
    monkeypatch.setattr(document_extractor, "MAX_DOCX_ENTRIES", 1)

    with pytest.raises(DocumentExtractionError) as error:
        extract_document(content, "candidate.docx")

    assert error.value.code == "DOCX_TOO_MANY_ENTRIES"


def test_reject_docx_with_large_uncompressed_content(monkeypatch) -> None:
    """Kiểm tra kích thước sau giải nén mà không cần tạo file test hàng chục MB."""
    content = _create_docx_bytes(
        paragraph=(
            "Nguyen Van A is a Backend Developer with Python, FastAPI, and PostgreSQL."
        ),
    )
    monkeypatch.setattr(document_extractor, "MAX_DOCX_UNCOMPRESSED_SIZE", 100)

    with pytest.raises(DocumentExtractionError) as error:
        extract_document(content, "candidate.docx")

    assert error.value.code == "DOCX_ARCHIVE_TOO_LARGE"
