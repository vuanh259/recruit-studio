from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import pymupdf
from docx import Document

from src.models.document import DocumentType, ExtractedDocument

# CV thông thường nhỏ hơn 1 MB; cho phép tối đa 2 MB để không loại các PDF có font/ảnh.
MAX_FILE_SIZE = 2 * 1024 * 1024
# CV PDF dài hơn 2 trang nằm ngoài phạm vi tuyển dụng của MVP.
MAX_PDF_PAGES = 2
# DOCX là ZIP nên kích thước sau giải nén có thể lớn hơn nhiều file upload.
MAX_DOCX_UNCOMPRESSED_SIZE = 20 * 1024 * 1024
MAX_DOCX_ENTRIES = 500
# Văn bản quá ngắn thường là file rỗng hoặc PDF scan chỉ chứa hình ảnh.
MIN_EXTRACTED_CHARACTERS = 50


class DocumentExtractionError(ValueError):
    """Lỗi nghiệp vụ có mã ổn định để backend chuyển thành HTTP response."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def extract_document(content: bytes, filename: str) -> ExtractedDocument:
    """Đọc text từ nội dung PDF/DOCX và trả về một model thống nhất.

    Hàm nhận bytes thay vì đường dẫn để dùng được với FastAPI UploadFile,
    Google Drive, object storage và unit test mà không phụ thuộc nguồn file.
    """
    # Dừng sớm để không đưa dữ liệu không hợp lệ vào thư viện đọc file.
    if not content:
        raise DocumentExtractionError(
            "EMPTY_FILE",
            "Tep tai len khong co noi dung.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise DocumentExtractionError(
            "FILE_TOO_LARGE",
            "Kich thuoc tep khong duoc vuot qua 2 MB.",
        )

    # Chuẩn hóa đuôi file để .PDF và .pdf được xử lý giống nhau.
    extension = Path(filename).suffix.lower()

    # Mỗi định dạng có cách đọc riêng nhưng đều trả về ExtractedDocument.
    if extension == ".pdf":
        _validate_pdf_signature(content)
        result = _extract_pdf(content, filename)
    elif extension == ".docx":
        _validate_docx_signature(content)
        result = _extract_docx(content, filename)
    else:
        raise DocumentExtractionError(
            "UNSUPPORTED_FILE_TYPE",
            "Chi ho tro tep PDF va DOCX.",
        )

    # Không chạy OCR trong MVP. PDF không có đủ text sẽ yêu cầu tải lại file.
    if result.character_count < MIN_EXTRACTED_CHARACTERS:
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


def _validate_docx_signature(content: bytes) -> None:
    """Xác nhận file là gói DOCX thật thay vì một file ZIP thông thường.

    DOCX dùng chuẩn Office Open XML nên bên trong phải có manifest chung và
    tài liệu Word chính. Chỉ kiểm tra magic bytes `PK` là chưa đủ vì mọi file
    ZIP đều có cùng chữ ký đó.
    """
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

    uncompressed_size = sum(entry.file_size for entry in archive_entries)
    if uncompressed_size > MAX_DOCX_UNCOMPRESSED_SIZE:
        raise DocumentExtractionError(
            "DOCX_ARCHIVE_TOO_LARGE",
            "Kich thuoc DOCX sau giai nen vuot qua gioi han an toan.",
        )


def _extract_pdf(content: bytes, filename: str) -> ExtractedDocument:
    """Đọc text layer của PDF trực tiếp từ bộ nhớ, không tạo file tạm."""
    try:
        with pymupdf.open(stream=content, filetype="pdf") as document:
            # File có mật khẩu không thể xử lý tự động vì hệ thống không có mật khẩu.
            if document.needs_pass:
                raise DocumentExtractionError(
                    "PASSWORD_PROTECTED",
                    "Khong ho tro PDF co mat khau.",
                )

            if document.page_count > MAX_PDF_PAGES:
                raise DocumentExtractionError(
                    "PDF_TOO_MANY_PAGES",
                    "CV PDF khong duoc vuot qua 2 trang.",
                )

            # Giữ ranh giới giữa các trang để parser phía sau dễ đọc hơn.
            page_texts = [page.get_text("text").strip() for page in document]
            text = "\n\n".join(value for value in page_texts if value)

            return ExtractedDocument(
                filename=filename,
                document_type=DocumentType.PDF,
                text=text,
                character_count=len(text),
                page_count=document.page_count,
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


def _extract_docx(content: bytes, filename: str) -> ExtractedDocument:
    """Đọc paragraph và table của DOCX trực tiếp từ bytes."""
    try:
        document = Document(BytesIO(content))
        sections: list[str] = []

        # Nội dung văn bản thông thường nằm trong các paragraph.
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if text:
                sections.append(text)

        # Nhiều mẫu CV dùng bảng cho kỹ năng và kinh nghiệm nên phải đọc cả table.
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    sections.append(" | ".join(cells))

        text = "\n".join(sections)

        return ExtractedDocument(
            filename=filename,
            document_type=DocumentType.DOCX,
            text=text,
            character_count=len(text),
        )
    except Exception as exc:
        raise DocumentExtractionError(
            "INVALID_DOCX",
            "Tep DOCX bi hong hoac khong hop le.",
        ) from exc
