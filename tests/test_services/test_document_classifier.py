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


def test_job_description_with_cv_like_requirement_names_is_still_jd() -> None:
    text = """1. Thông tin chung
Vị trí: MLOps Engineer (Junior/Mid/Senior)
2. Mục tiêu công việc
Xây dựng hệ thống huấn luyện mô hình và triển khai lên production.
3. Trách nhiệm chính
Thiết kế pipeline CI/CD, model serving và monitoring.
4. Yêu cầu năng lực (Requirements)
Kinh nghiệm làm việc với Python, Docker và Kubernetes.
Học vấn liên quan tới máy tính; từng tham gia dự án AI.
Chứng chỉ cloud là lợi thế. Technical skills và kỹ năng phối hợp nhóm.
5. Quyền lợi và Phúc lợi (Benefits)
Bảo hiểm và đào tạo chuyên môn.
"""

    result = classify_document(text)

    assert result.category == DocumentCategory.JD
    assert result.jd_score > result.cv_score
    assert "yêu cầu năng lực" in result.matched_signals


def test_cv_with_jd_vocabulary_in_work_history_is_still_cv() -> None:
    """A CV may describe responsibilities, requirements and employee benefits."""
    text = """CURRICULUM VITAE
Nguyen Minh Anh
PROFILE
Backend engineer with five years of experience building recruitment systems.
WORK EXPERIENCE
Senior Developer, Example Company
Responsibilities: designed APIs and reviewed product requirements.
Delivered a benefits administration module and improved service reliability.
EDUCATION
Bachelor of Computer Science
TECHNICAL SKILLS
Python, FastAPI, PostgreSQL and Docker
"""

    result = classify_document(text)

    assert result.category == DocumentCategory.CV
    assert result.cv_score > result.jd_score
    assert "curriculum vitae" in result.matched_signals
