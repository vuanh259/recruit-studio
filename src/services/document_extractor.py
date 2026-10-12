import re
from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import BadZipFile, ZipFile, ZipInfo

import pymupdf
from docx import Document
from docx.document import Document as DocxDocument

from src.models.document import DocumentSecurity, DocumentType, ExtractedDocument
from src.services.docx_text import read_docx_text
from src.services.evidence_validator import inspect_document_security

# Giữ cùng hợp đồng 10 MiB với API upload để file đã nhận luôn có thể được xử lý.
MAX_FILE_SIZE = 10 * 1024 * 1024
# DOCX là ZIP nên kích thước sau giải nén có thể lớn hơn nhiều file upload.
MAX_DOCX_UNCOMPRESSED_SIZE = 20 * 1024 * 1024
MAX_DOCX_ENTRIES = 500
MAX_EXTRACTED_CHARACTERS = 100_000
# Văn bản quá ngắn thường là file rỗng hoặc PDF scan chỉ chứa hình ảnh.
MIN_EXTRACTED_CHARACTERS = 50


class DocumentExtractionError(ValueError):
    """Lỗi nghiệp vụ có mã ổn định để backend chuyển thành HTTP response."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _validate_document_size(content: bytes) -> None:
    # Dừng sớm để không đưa dữ liệu không hợp lệ vào thư viện đọc file.
    if not content:
        raise DocumentExtractionError(
            "EMPTY_FILE",
            "Tep tai len khong co noi dung.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise DocumentExtractionError(
            "FILE_TOO_LARGE",
            "Kich thuoc tep khong duoc vuot qua 10 MB.",
        )


def _extract_by_type(content: bytes, filename: str) -> ExtractedDocument:
    # Chuẩn hóa đuôi file để .PDF và .pdf được xử lý giống nhau.
    extension = Path(filename).suffix.lower()

    # Mỗi định dạng có cách đọc riêng nhưng đều trả về ExtractedDocument.
    if extension == ".pdf":
        _validate_pdf_signature(content)
        return _extract_pdf(content, filename)
    elif extension == ".docx":
        _validate_docx_signature(content)
        return _extract_docx(content, filename)
    else:
        raise DocumentExtractionError(
            "UNSUPPORTED_FILE_TYPE",
            "Chi ho tro tep PDF va DOCX.",
        )


def extract_document(
    content: bytes, filename: str, *, minimum_characters: int = MIN_EXTRACTED_CHARACTERS
) -> ExtractedDocument:
    """Đọc text từ nội dung PDF/DOCX và trả về một model thống nhất.

    Hàm nhận bytes thay vì đường dẫn để dùng được với FastAPI UploadFile,
    Google Drive, object storage và unit test mà không phụ thuộc nguồn file.
    """
    _validate_document_size(content)
    result = _extract_by_type(content, filename)
    if result.character_count > MAX_EXTRACTED_CHARACTERS:
        raise DocumentExtractionError("TEXT_TOO_LARGE", "Van ban vuot qua 100.000 ky tu.")

    # Không chạy OCR trong MVP. PDF không có đủ text sẽ yêu cầu tải lại file.
    if result.character_count < minimum_characters and result.security.status != "INJECTION":
        raise DocumentExtractionError(
            "NO_EXTRACTABLE_TEXT",
            "Khong doc duoc noi dung. Vui long tai PDF hoac DOCX co the chon van ban.",
        )

    return result


def _validate_pdf_signature(content: bytes) -> None:
    """Kiểm tra header PDF để phát hiện file khác bị đổi đuôi thành `.pdf`.

    Header `%PDF-` thường nằm ở đầu file. Cho phép một ít whitespace phía trước
    để không từ chối các PDF hợp lệ do một số công cụ xuất file tạo ra.
    """
    if not content[:1024].lstrip().startswith(b"%PDF-"):
        raise DocumentExtractionError(
            "INVALID_PDF_SIGNATURE",
            "Noi dung tep khong dung dinh dang PDF.",
        )


def _docx_archive_entries(content: bytes) -> list[ZipInfo]:
    try:
        with ZipFile(BytesIO(content)) as archive:
            return archive.infolist()
    except (BadZipFile, OSError) as exc:
        raise DocumentExtractionError(
            "INVALID_DOCX_SIGNATURE",
            "Noi dung tep khong dung dinh dang DOCX.",
        ) from exc


def _validate_docx_signature(content: bytes) -> None:
    """Xác nhận file là gói DOCX thật thay vì một file ZIP thông thường.

    DOCX dùng chuẩn Office Open XML nên bên trong phải có manifest chung và
    tài liệu Word chính. Chỉ kiểm tra magic bytes `PK` là chưa đủ vì mọi file
    ZIP đều có cùng chữ ký đó.
    """
    required_entries = {"[Content_Types].xml", "word/document.xml"}
    archive_entries = _docx_archive_entries(content)
    entries = {entry.filename for entry in archive_entries}
    if not required_entries.issubset(entries):
        raise DocumentExtractionError(
            "INVALID_DOCX_SIGNATURE",
            "Tep ZIP khong chua cau truc tai lieu Word bat buoc.",
        )

    if len(archive_entries) > MAX_DOCX_ENTRIES:
        raise DocumentExtractionError(
            "DOCX_TOO_MANY_ENTRIES",
            "Tep DOCX chua qua nhieu thanh phan nen khong the xu ly an toan.",
        )

    uncompressed_size = sum(entry.file_size for entry in archive_entries)
    if uncompressed_size > MAX_DOCX_UNCOMPRESSED_SIZE:
        raise DocumentExtractionError(
            "DOCX_ARCHIVE_TOO_LARGE",
            "Kich thuoc DOCX sau giai nen vuot qua gioi han an toan.",
        )


def _validate_readable_pdf(document: pymupdf.Document) -> None:
    # File có mật khẩu không thể xử lý tự động vì hệ thống không có mật khẩu.
    if document.needs_pass:
        raise DocumentExtractionError("PASSWORD_PROTECTED", "Khong ho tro PDF co mat khau.")
    if document.page_count > 100:
        raise DocumentExtractionError("TOO_MANY_PAGES", "Tai lieu vuot qua 100 trang.")


def _pdf_text(document: pymupdf.Document) -> tuple[str, list[str]]:
    # Giữ ranh giới giữa các trang để parser phía sau dễ đọc hơn.
    page_texts = []
    hidden_texts = []
    characters = 0
    for page in document:
        page_texts.append(page.get_text("text").strip())
        characters += len(page_texts[-1])
        if characters > MAX_EXTRACTED_CHARACTERS:
            raise DocumentExtractionError("TEXT_TOO_LARGE", "Van ban vuot qua 100.000 ky tu.")
        hidden_texts.extend(_hidden_pdf_text(page))
    return "\n\n".join(value for value in page_texts if value), hidden_texts


def _pdf_security(document: pymupdf.Document, text: str, hidden_texts: list[str]) -> DocumentSecurity:
    # Metadata is inspected but never promoted to candidate qualifications.
    metadata_text = "\n".join(str(value) for value in document.metadata.values() if value)
    security = inspect_document_security(text + "\n" + metadata_text, hidden_texts=hidden_texts)
    if document.xref_length() > 20_000:
        security.reasons.append("PDF_OBJECT_LIMIT")
    else:
        for xref in range(1, document.xref_length()):
            obj = document.xref_object(xref)
            if re.search(r"/(?:JavaScript|JS|Launch)\b", obj) or (
                re.search(r"/EmbeddedFile\b", obj) and not _is_c2pa_manifest(document, xref)
            ):
                security.reasons.append("ACTIVE_DOCUMENT_CONTENT")
                break
    return type(security).model_validate(security.model_dump())


def _extract_pdf(content: bytes, filename: str) -> ExtractedDocument:
    """Đọc text layer của PDF trực tiếp từ bộ nhớ, không tạo file tạm."""
    try:
        with pymupdf.open(stream=content, filetype="pdf") as document:
            _validate_readable_pdf(document)
            text, hidden_texts = _pdf_text(document)
            security = _pdf_security(document, text, hidden_texts)
            return ExtractedDocument(
                filename=filename,
                document_type=DocumentType.PDF,
                text=text,
                character_count=len(text),
                page_count=document.page_count,
                security=security,
            )
    # Không bọc lại lỗi nghiệp vụ vì cần giữ nguyên error code cho API.
    except DocumentExtractionError:
        raise
    except Exception as exc:
        # Che chi tiết lỗi thư viện, đồng thời giữ nguyên nguyên nhân bằng `from exc`.
        raise DocumentExtractionError(
            "INVALID_PDF",
            "Tep PDF bi hong hoac khong hop le.",
        ) from exc


def _is_c2pa_manifest(document: pymupdf.Document, xref: int) -> bool:
    """Recognize inert C2PA metadata, without trusting filenames or executing it.

    This is a container check, not verification of the manifest's signature.
    Other attachments and PDF actions remain subject to quarantine.
    """
    if document.xref_get_key(xref, "Subtype") != ("name", "/application/c2pa"):
        return False
    referenced = any(
        document.xref_get_key(index, "Type") == ("name", "/Filespec")
        and document.xref_get_key(index, "AFRelationship") == ("name", "/C2PA_Manifest")
        and document.xref_get_key(index, "EF/F") == ("xref", f"{xref} 0 R")
        for index in range(1, document.xref_length())
    )
    if not referenced:
        return False
    # Bound decompression before reading the JUMBF container.
    raw = document.xref_stream_raw(xref)
    if raw is None or len(raw) > MAX_FILE_SIZE:
        return False
    if document.xref_get_key(xref, "Filter")[0] != "null":
        return False
    payload = raw
    return (
        len(payload) >= 32
        and int.from_bytes(payload[:4], "big") == len(payload)
        and payload[4:8] == b"jumb"
        and payload[12:16] == b"jumd"
        and payload[16:32] == b"c2pa\x00\x11\x00\x10\x80\x00\x00\xaa\x00\x38\x9b\x71"
    )


def _docx_metadata(document: DocxDocument) -> str:
    props = document.core_properties
    return "\n".join(
        str(getattr(props, key, "") or "") for key in ("title", "subject", "keywords", "comments", "author")
    )


def _docx_security(content: bytes, text: str, hidden_texts: list[str]) -> DocumentSecurity:
    security = inspect_document_security(text, hidden_texts=hidden_texts)
    with ZipFile(BytesIO(content)) as archive:
        entries = archive.namelist()
        if any("vbaproject" in name.casefold() or name.casefold().startswith("word/embeddings/") for name in entries):
            security.reasons.append("ACTIVE_DOCUMENT_CONTENT")
        if "word/_rels/settings.xml.rels" in entries:
            if b"attachedTemplate" in archive.read("word/_rels/settings.xml.rels"):
                security.reasons.append("EXTERNAL_TEMPLATE")
    return type(security).model_validate(security.model_dump())


def _extract_docx(content: bytes, filename: str) -> ExtractedDocument:
    """Đọc paragraph và table của DOCX trực tiếp từ bytes."""
    try:
        document = Document(BytesIO(content))
        hidden_texts = []
        text = read_docx_text(document, hidden_texts=hidden_texts)
        metadata_text = _docx_metadata(document)
        security = _docx_security(content, text + "\n" + metadata_text, hidden_texts)

        return ExtractedDocument(
            filename=filename,
            document_type=DocumentType.DOCX,
            text=text,
            character_count=len(text),
            security=security,
        )
    except Exception as exc:
        raise DocumentExtractionError(
            "INVALID_DOCX",
            "Tep DOCX bi hong hoac khong hop le.",
        ) from exc


def _white_pdf_text(span: dict[str, Any], drawings: list[dict[str, Any]]) -> bool:
    bbox = pymupdf.Rect(span["bbox"])
    color = span.get("color", (0,))
    white = min(color) >= 0.96
    if white:
        for drawing in drawings:
            fill = drawing.get("fill")
            if fill and min(fill) < 0.8 and pymupdf.Rect(drawing["rect"]).contains(bbox):
                white = False
                break
    return white


def _hidden_pdf_text(page: pymupdf.Page) -> list[str]:
    """Inspect rendered text traces, including non-rendering and off-page text."""
    hidden = []
    drawings = page.get_drawings()
    # Searchable scanned PDFs legitimately carry a non-rendering OCR layer.
    image_area = sum((pymupdf.Rect(item["bbox"]) & page.rect).get_area() for item in page.get_image_info())
    ocr_page = image_area >= page.rect.get_area() * 0.8
    for span in page.get_texttrace():
        text = "".join(chr(item[0]) for item in span.get("chars", ()) if item[0] >= 0)
        bbox = pymupdf.Rect(span["bbox"])
        white = _white_pdf_text(span, drawings)
        invisible = span.get("type") == 3 or span.get("opacity", 1) <= 0.05
        outside = (bbox & page.rect).get_area() < bbox.get_area() * 0.5
        tiny = span.get("size", 11) < 3
        if white or outside or tiny or (invisible and not ocr_page):
            hidden.append(text)
        elif invisible and inspect_document_security(text).status == "INJECTION":
            hidden.append(text)
    return hidden
