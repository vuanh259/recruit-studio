import re
import unicodedata
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile, ZipInfo

import pymupdf
from docx import Document
from docx.document import Document as WordDocument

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
PDFLine = tuple[float, float, float, float, str]
QUALITY_MESSAGES = {
    "SPARSE_TEXT": "SPARSE_TEXT: Văn bản trích xuất quá ít; cần kiểm tra nội dung có bị thiếu không.",
    "UNREADABLE_TEXT": "UNREADABLE_TEXT: Có nhiều ký tự lỗi; cần kiểm tra văn bản trước khi tin kết quả chấm.",
    "PDF_IMAGE_TEXT": "PDF_IMAGE_TEXT: Có trang chứa ảnh lớn nhưng ít văn bản; chữ trong ảnh có thể chưa được đọc (chưa có OCR).",
    "PDF_COMPLEX_LAYOUT": "PDF_COMPLEX_LAYOUT: Bố cục phức tạp hoặc chữ xoay; cần đối chiếu thứ tự đọc với file gốc.",
    "PDF_COLUMN_ORDER": "PDF_COLUMN_ORDER: Đã sắp xếp văn bản theo cột bằng tọa độ; cần kiểm tra thứ tự, nhất là bảng hoặc bố cục không đều.",
    "PDF_EMPTY_PAGE": "PDF_EMPTY_PAGE: Có trang không đọc được đủ văn bản (trang trống hoặc scan); cần kiểm tra file gốc.",
    "DOCX_IMAGES": "DOCX_IMAGES: Tệp có hình ảnh; chữ trong ảnh (nếu có) chưa được đọc vì chưa có OCR.",
    "DOCX_UNSUPPORTED_CONTENT": "DOCX_UNSUPPORTED_CONTENT: Có nội dung nhúng hoặc phần Word chưa hỗ trợ đầy đủ; cần đối chiếu file gốc.",
}


class DocumentExtractionError(ValueError):
    """Lỗi nghiệp vụ có mã ổn định để backend chuyển thành HTTP response."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def extract_document(content: bytes, filename: str, *, minimum_characters: int = MIN_EXTRACTED_CHARACTERS) -> ExtractedDocument:
    """Extract bounded local text and quality signals, preserving the API contract."""
    if not content:
        raise DocumentExtractionError("EMPTY_FILE", "Tep tai len khong co noi dung.")
    if len(content) > MAX_FILE_SIZE:
        raise DocumentExtractionError("FILE_TOO_LARGE", "Kich thuoc tep khong duoc vuot qua 10 MB.")
    extension = Path(filename).suffix.lower()
    if extension == ".pdf":
        _validate_pdf_signature(content)
        result = _extract_pdf(content, filename)
    elif extension == ".docx":
        _validate_docx_signature(content)
        result = _extract_docx(content, filename)
    else:
        raise DocumentExtractionError("UNSUPPORTED_FILE_TYPE", "Chi ho tro tep PDF va DOCX.")
    if result.character_count > MAX_EXTRACTED_CHARACTERS:
        raise DocumentExtractionError("TEXT_TOO_LARGE", "Van ban vuot qua 100.000 ky tu.")

    if result.character_count < minimum_characters and result.security.status != "INJECTION":
        raise DocumentExtractionError("NO_EXTRACTABLE_TEXT", "Khong doc duoc noi dung. Vui long tai PDF hoac DOCX co the chon van ban.")
    result.warnings = list(dict.fromkeys([*result.warnings, *_text_quality_warnings(result.text)]))
    return result


def _text_quality_warnings(text: str) -> list[str]:
    """Report conservative quality signals, never declare a document complete."""
    warnings = []
    if len(text.strip()) < 120:
        warnings.append(QUALITY_MESSAGES["SPARSE_TEXT"])
    meaningful = [char for char in text if not char.isspace()]
    bad = sum(char == "\ufffd" or unicodedata.category(char) == "Co"
              or (ord(char) < 32 and not char.isspace()) for char in meaningful)
    if meaningful and bad / len(meaningful) >= .02:
        warnings.append(QUALITY_MESSAGES["UNREADABLE_TEXT"])
    return warnings


def _pdf_lines(page: pymupdf.Page) -> tuple[list[PDFLine], bool]:
    """Read bounded text geometry without decoding image pixels or invoking OCR."""
    data = page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)
    lines, rotated = [], False
    for block in data["blocks"]:
        for line in block.get("lines", []):
            text = "".join(span["text"] for span in line["spans"]).strip()
            if text:
                lines.append((*line["bbox"], text))
                rotated |= tuple(line.get("dir", (1, 0))) != (1, 0)
    if sum(len(line[4]) for line in lines) > MAX_EXTRACTED_CHARACTERS:
        raise DocumentExtractionError("TEXT_TOO_LARGE", "Van ban vuot qua 100.000 ky tu.")
    return lines, rotated


def _layout_gap(lines: list[PDFLine], axis: int) -> float | None:
    """Find a whitespace cut; require overlapping, populated columns for X cuts."""
    intervals = sorted((line[axis], line[axis + 2]) for line in lines)
    end, candidates = intervals[0][1], []
    for start, finish in intervals[1:]:
        if start - end >= (12 if axis == 0 else 3):
            candidates.append((start - end, (start + end) / 2))
        end = max(end, finish)
    for _, cut in sorted(candidates, reverse=True):
        if axis == 1:
            return cut
        left, right = [line for line in lines if line[2] <= cut], [line for line in lines if line[0] >= cut]
        if min(len(left), len(right)) < 2:
            continue
        overlap = min(max(line[3] for line in left), max(line[3] for line in right)) - max(
            min(line[1] for line in left), min(line[1] for line in right))
        if overlap > 0:
            return cut
    return None


def _order_pdf_lines(lines: list[PDFLine], depth: int = 0) -> tuple[list[PDFLine], bool, bool]:
    """Bounded whitespace partitioning reads columns before rows, preserving headers."""
    if len(lines) < 2 or depth >= 12 or len(lines) > 4000:
        return sorted(lines, key=lambda line: (line[1], line[0])), False, depth >= 12 or len(lines) > 4000
    for axis in (0, 1):
        cut = _layout_gap(lines, axis)
        if cut is None:
            continue
        first = [line for line in lines if line[axis + 2] <= cut]
        second = [line for line in lines if line[axis] >= cut]
        a, columns_a, uncertain_a = _order_pdf_lines(first, depth + 1)
        b, columns_b, uncertain_b = _order_pdf_lines(second, depth + 1)
        return a + b, axis == 0 or columns_a or columns_b, uncertain_a or uncertain_b
    return sorted(lines, key=lambda line: (line[1], line[0])), False, False


def _pdf_page_text(page: pymupdf.Page) -> tuple[str, list[str], bool]:
    """Return geometry-ordered text and non-blocking quality warnings for one page."""
    lines, rotated = _pdf_lines(page)
    ordered, columns, uncertain = _order_pdf_lines(lines)
    text = "\n".join(line[4] for line in ordered)
    warnings = [QUALITY_MESSAGES["PDF_COMPLEX_LAYOUT"]] if rotated or uncertain else []
    if columns:
        warnings.append(QUALITY_MESSAGES["PDF_COLUMN_ORDER"])
    if len(text.strip()) < 20:
        warnings.append(QUALITY_MESSAGES["PDF_EMPTY_PAGE"])
    images = page.get_image_info()
    image_area = sum((pymupdf.Rect(item["bbox"]) & page.rect).get_area() for item in images)
    if image_area >= page.rect.get_area() * .2 and len(text.strip()) < 120:
        warnings.append(QUALITY_MESSAGES["PDF_IMAGE_TEXT"])
    return text, warnings, columns


def has_pdf_signature(content: bytes) -> bool:
    """Accept a PDF marker only after leading ASCII whitespace within 1,024 bytes."""
    return content[:1024].lstrip().startswith(b"%PDF-")


def _validate_pdf_signature(content: bytes) -> None:
    """Kiểm tra header PDF để phát hiện file khác bị đổi đuôi thành `.pdf`.

    Header `%PDF-` thường nằm ở đầu file. Cho phép một ít whitespace phía trước
    để không từ chối các PDF hợp lệ do một số công cụ xuất file tạo ra.
    """
    if not has_pdf_signature(content):
        raise DocumentExtractionError(
            "INVALID_PDF_SIGNATURE",
            "Noi dung tep khong dung dinh dang PDF.",
        )


def _validate_docx_signature(content: bytes) -> None:
    """Validate DOCX structure and archive size before opening Word content."""
    required_entries = {"[Content_Types].xml", "word/document.xml"}

    try:
        with ZipFile(BytesIO(content)) as archive:
            archive_entries = archive.infolist()
            entries = {entry.filename for entry in archive_entries}
    except (BadZipFile, OSError) as exc:
        raise DocumentExtractionError(
            "INVALID_DOCX_SIGNATURE",
            "Noi dung tep khong dung dinh dang DOCX.",
        ) from exc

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

    _validate_docx_archive_size(archive_entries)


def _validate_docx_archive_size(archive_entries: list[ZipInfo]) -> None:
    """Reject DOCX packages whose expanded contents exceed the safe limit."""
    uncompressed_size = sum(entry.file_size for entry in archive_entries)
    if uncompressed_size > MAX_DOCX_UNCOMPRESSED_SIZE:
        raise DocumentExtractionError(
            "DOCX_ARCHIVE_TOO_LARGE",
            "Kich thuoc DOCX sau giai nen vuot qua gioi han an toan.",
        )


def _extract_pdf(content: bytes, filename: str) -> ExtractedDocument:
    """Read a bounded PDF in memory, retaining stable public error codes."""
    try:
        with pymupdf.open(stream=content, filetype="pdf") as document:
            if document.needs_pass:
                raise DocumentExtractionError("PASSWORD_PROTECTED", "Khong ho tro PDF co mat khau.")
            if document.page_count > 100:
                raise DocumentExtractionError("TOO_MANY_PAGES", "Tai lieu vuot qua 100 trang.")
            text, raw_text, hidden, warnings, columns = _pdf_pages(document)
            return ExtractedDocument(
                filename=filename, document_type=DocumentType.PDF, text=text,
                character_count=len(text), page_count=document.page_count,
                security=_pdf_security(document, (text + "\n" + raw_text, hidden)),
                warnings=warnings, metadata={"multi_column_pages": columns},
            )
    except DocumentExtractionError:
        raise
    except Exception as exc:
        raise DocumentExtractionError("INVALID_PDF", "Tep PDF bi hong hoac khong hop le.") from exc


def _pdf_pages(document: pymupdf.Document) -> tuple[str, str, list[str], list[str], list[int]]:
    """Keep raw security text alongside ordered text; do not silently truncate pages."""
    texts, raw, hidden, warnings, columns = [], [], [], [], []
    characters = 0
    for number, page in enumerate(document, 1):
        text, signals, is_columns = _pdf_page_text(page)
        texts.append(text)
        raw.append(page.get_text("text").strip())
        characters += max(len(text), len(raw[-1])) + (2 if len(texts) > 1 else 0)
        if characters > MAX_EXTRACTED_CHARACTERS:
            raise DocumentExtractionError("TEXT_TOO_LARGE", "Van ban vuot qua 100.000 ky tu.")
        hidden.extend(_hidden_pdf_text(page))
        warnings.extend(signals)
        if is_columns:
            columns.append(number)
    return ("\n\n".join(value for value in texts if value), "\n\n".join(raw), hidden,
            list(dict.fromkeys(warnings)), columns)


def _pdf_security(document: pymupdf.Document, source: tuple[str, list[str]]) -> DocumentSecurity:
    """Inspect raw/ordered text, metadata and actions independently of layout repair."""
    text, hidden = source
    metadata = "\n".join(str(value) for value in document.metadata.values() if value)
    security = inspect_document_security(text + "\n" + metadata, hidden_texts=hidden)
    if document.xref_length() > 20_000:
        security.reasons.append("PDF_OBJECT_LIMIT")
    else:
        for xref in range(1, document.xref_length()):
            obj = document.xref_object(xref)
            if (re.search(r"/(?:JavaScript|JS|Launch)\b", obj)
                    or (re.search(r"/EmbeddedFile\b", obj) and not _is_c2pa_manifest(document, xref))):
                security.reasons.append("ACTIVE_DOCUMENT_CONTENT")
                break
    return type(security).model_validate(security.model_dump())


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


def _extract_docx(content: bytes, filename: str) -> ExtractedDocument:
    """Read Word content, including boxes, retaining independent security checks."""
    try:
        document = Document(BytesIO(content))
        hidden_texts = []
        text = read_docx_text(document, hidden_texts=hidden_texts)
        with ZipFile(BytesIO(content)) as archive:
            entries = archive.namelist()
            security = _docx_security(document, archive, (text, hidden_texts))
        return ExtractedDocument(
            filename=filename,
            document_type=DocumentType.DOCX,
            text=text,
            character_count=len(text),
            security=security,
            warnings=_docx_warnings(document, entries),
        )
    except Exception as exc:
        raise DocumentExtractionError(
            "INVALID_DOCX",
            "Tep DOCX bi hong hoac khong hop le.",
        ) from exc


def _docx_security(document: WordDocument, archive: ZipFile, source: tuple[str, list[str]]) -> DocumentSecurity:
    """Preserve metadata, hidden-text, attachment and template quarantine checks."""
    text, hidden = source
    props = document.core_properties
    metadata = "\n".join(str(getattr(props, key, "") or "") for key in
                         ("title", "subject", "keywords", "comments", "author"))
    security = inspect_document_security(text + "\n" + _docx_security_text(document) + "\n" + metadata,
                                         hidden_texts=hidden)
    if any("vbaproject" in name.casefold() or name.casefold().startswith("word/embeddings/") for name in archive.namelist()):
        security.reasons.append("ACTIVE_DOCUMENT_CONTENT")
    if "word/_rels/settings.xml.rels" in archive.namelist():
        if b"attachedTemplate" in archive.read("word/_rels/settings.xml.rels"):
            security.reasons.append("EXTERNAL_TEMPLATE")
    return type(security).model_validate(security.model_dump())


def _docx_security_text(document: WordDocument) -> str:
    """Inspect all box alternatives, including branches omitted from display text."""
    roots = [document._element]
    for section in document.sections:
        roots.extend(container._element for container in (
            section.header, section.first_page_header, section.even_page_header,
            section.footer, section.first_page_footer, section.even_page_footer))
    return "\n".join(node.text for root in dict.fromkeys(roots)
                     for node in root.iter() if node.tag.endswith(("}t", "}instrText")) and node.text)


def _docx_warnings(document: WordDocument, entries: list[str]) -> list[str]:
    """Flag unreadable image text and unsupported parts without asserting an attack."""
    warnings = []
    if any(name.startswith("word/media/") for name in entries):
        warnings.append(QUALITY_MESSAGES["DOCX_IMAGES"])
    if any(name.startswith(("word/charts/", "word/footnotes", "word/endnotes")) for name in entries):
        warnings.append(QUALITY_MESSAGES["DOCX_UNSUPPORTED_CONTENT"])
    if any(node.tag.endswith(("}altChunk", "}AlternateContent")) for node in document._element.iter()):
        warnings.append(QUALITY_MESSAGES["DOCX_UNSUPPORTED_CONTENT"])
    return list(dict.fromkeys(warnings))


def _hidden_pdf_text(page: pymupdf.Page) -> list[str]:
    """Inspect rendered text traces, including non-rendering and off-page text."""
    hidden = []
    drawings = page.get_drawings()
    # Searchable scanned PDFs legitimately carry a non-rendering OCR layer.
    image_area = sum((pymupdf.Rect(item["bbox"]) & page.rect).get_area()
                     for item in page.get_image_info())
    ocr_page = image_area >= page.rect.get_area() * 0.8
    for span in page.get_texttrace():
        text = "".join(chr(item[0]) for item in span.get("chars", ()) if item[0] >= 0)
        bbox = pymupdf.Rect(span["bbox"])
        color = span.get("color", (0,))
        white = min(color) >= 0.96
        if white:
            for drawing in drawings:
                fill = drawing.get("fill")
                if fill and min(fill) < 0.8 and pymupdf.Rect(drawing["rect"]).contains(bbox):
                    white = False
                    break
        invisible = span.get("type") == 3 or span.get("opacity", 1) <= 0.05
        outside = (bbox & page.rect).get_area() < bbox.get_area() * 0.5
        tiny = span.get("size", 11) < 3
        if white or outside or tiny or (invisible and not ocr_page):
            hidden.append(text)
        elif invisible and inspect_document_security(text).status == "INJECTION":
            hidden.append(text)
    return hidden
