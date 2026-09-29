import pytest

from src.models.classification import DocumentCategory
from src.services.document_classifier import classify_document


@pytest.mark.parametrize(
    "text",
    [
        (
            "Nguyen Van A. Professional experience: three years as a backend "
            "developer. Education: Bachelor of Computer Science. Technical skills: "
            "Python and FastAPI. Personal projects: recruitment screening platform."
        ),
        (
            "Nguyễn Văn A. Kinh nghiệm làm việc: ba năm phát triển backend. "
            "Học vấn: Cử nhân Công nghệ thông tin. Kỹ năng: Python và FastAPI. "
            "Dự án: xây dựng hệ thống tuyển dụng sử dụng trí tuệ nhân tạo."
        ),
    ],
)
def test_classify_cv_in_english_and_vietnamese(text: str) -> None:
    """CV tiếng Anh và tiếng Việt đều phải được nhận diện bằng section đặc trưng."""
    result = classify_document(text)

    assert result.category == DocumentCategory.CV
    assert result.cv_score > result.jd_score
    assert result.matched_signals


@pytest.mark.parametrize(
    "text",
    [
        (
            "Job description: Backend Developer. Responsibilities: design REST APIs "
            "and maintain services. Job requirements: Python and FastAPI experience. "
            "Qualifications: two years of backend development. Benefits include insurance."
        ),
        (
            "Mô tả công việc: phát triển dịch vụ backend. Trách nhiệm: thiết kế REST API. "
            "Yêu cầu ứng viên: có kinh nghiệm Python và FastAPI. Quyền lợi: bảo hiểm "
            "và chương trình đào tạo chuyên môn hàng năm."
        ),
    ],
)
def test_classify_jd_in_english_and_vietnamese(text: str) -> None:
    """JD tiếng Anh và tiếng Việt phải ưu tiên tín hiệu requirement/responsibility."""
    result = classify_document(text)

    assert result.category == DocumentCategory.JD
    assert result.jd_score > result.cv_score
    assert result.matched_signals


def test_classify_unrelated_document_as_other() -> None:
    """Tài liệu hợp lệ về kỹ thuật nhưng không phải CV/JD phải bị loại."""
    text = (
        "Invoice number 2026-001. Customer account statement for September. "
        "The total amount due is one million VND and payment must be completed "
        "before the final date shown on this commercial invoice."
    )

    result = classify_document(text)

    assert result.category == DocumentCategory.OTHER
    assert result.cv_score == 0
    assert result.jd_score == 0


def test_classify_short_content_as_other() -> None:
    """Một vài từ đơn lẻ không đủ để kết luận loại tài liệu."""
    result = classify_document("Python FastAPI developer")

    assert result.category == DocumentCategory.OTHER
    assert "quá ngắn" in result.reason


def test_classify_ambiguous_content_as_other() -> None:
    """Tín hiệu hai phía ngang nhau phải chuyển sang fallback thay vì đoán."""
    text = (
        "Work experience, education and projects are included in this candidate profile. "
        "The attached job description also lists responsibilities and requirements "
        "for comparison during an internal recruitment review process."
    )

    result = classify_document(text)

    assert result.category == DocumentCategory.OTHER
    assert abs(result.cv_score - result.jd_score) < 2
