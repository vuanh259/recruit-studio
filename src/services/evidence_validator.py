import re
import unicodedata
from dataclasses import dataclass

from src.models.common import SourceEvidence
from src.models.cv import StructuredCV
from src.models.jd import StructuredJD


@dataclass(frozen=True)
class EvidenceValidationIssue:
    """Ghi lại evidence bị loại để caller có thể log/debug nếu cần."""

    path: str
    evidence_text: str
    reason: str = "Evidence không xuất hiện trong tài liệu nguồn."


def validate_cv_evidence(
    cv: StructuredCV,
    source_text: str,
) -> tuple[StructuredCV, list[EvidenceValidationIssue]]:
    """Trả bản sao CV chỉ giữ evidence có thể truy ngược về source text.

    Validation không sửa object parser ban đầu. Evidence không hợp lệ bị loại
    riêng lẻ thay vì làm hỏng toàn bộ CV, vì một CV vẫn có thể dùng được dù LLM
    trả sai một trích dẫn.
    """
    validated = cv.model_copy(deep=True)
    issues: list[EvidenceValidationIssue] = []

    _validate_items(validated.skills, "skills", source_text, issues)
    _validate_items(validated.work_experience, "work_experience", source_text, issues)
    _validate_items(validated.projects, "projects", source_text, issues)
    _validate_items(validated.education, "education", source_text, issues)
    _validate_items(validated.certifications, "certifications", source_text, issues)
    _validate_items(validated.languages, "languages", source_text, issues)

    return validated, issues


def validate_jd_evidence(
    jd: StructuredJD,
    source_text: str,
) -> tuple[StructuredJD, list[EvidenceValidationIssue]]:
    """Trả bản sao JD chỉ giữ evidence xuất hiện trong JD nguồn."""
    validated = jd.model_copy(deep=True)
    issues: list[EvidenceValidationIssue] = []

    _validate_items(validated.required_skills, "required_skills", source_text, issues)
    _validate_items(validated.preferred_skills, "preferred_skills", source_text, issues)
    _validate_items(
        validated.experience_requirements,
        "experience_requirements",
        source_text,
        issues,
    )
    _validate_items(
        validated.education_requirements,
        "education_requirements",
        source_text,
        issues,
    )
    _validate_items(
        validated.certification_requirements,
        "certification_requirements",
        source_text,
        issues,
    )
    _validate_items(
        validated.language_requirements,
        "language_requirements",
        source_text,
        issues,
    )

    return validated, issues


def evidence_exists_in_source(evidence_text: str, source_text: str) -> bool:
    """Kiểm tra trích dẫn theo exact substring sau chuẩn hóa trình bày.

    Chỉ whitespace, Unicode và dấu gạch nối do xuống dòng được chuẩn hóa. Không
    dùng fuzzy matching vì một câu paraphrase không còn là trích dẫn nguyên văn.
    """
    normalized_evidence = _normalize_evidence_text(evidence_text)
    normalized_source = _normalize_evidence_text(source_text)
    return bool(normalized_evidence) and normalized_evidence in normalized_source


def _validate_items(items, field_name, source_text, issues) -> None:
    """Lọc field `evidence` của một danh sách Pydantic models."""
    for index, item in enumerate(items):
        path = f"{field_name}[{index}].evidence"
        item.evidence = _filter_evidence(item.evidence, source_text, path, issues)


def _filter_evidence(
    evidence_items: list[SourceEvidence],
    source_text: str,
    path: str,
    issues: list[EvidenceValidationIssue],
) -> list[SourceEvidence]:
    """Giữ evidence hợp lệ và ghi issue cho từng trích dẫn bị loại."""
    valid_items: list[SourceEvidence] = []

    for evidence in evidence_items:
        if evidence_exists_in_source(evidence.text, source_text):
            valid_items.append(evidence)
        else:
            issues.append(
                EvidenceValidationIssue(
                    path=path,
                    evidence_text=evidence.text,
                ),
            )

    return valid_items


def _normalize_evidence_text(text: str) -> str:
    """Chuẩn hóa khác biệt trình bày nhưng không thay đổi nội dung câu."""
    normalized = unicodedata.normalize("NFKC", text).casefold()
    # PDF đôi khi ngắt một từ bằng dấu gạch nối ở cuối dòng.
    normalized = re.sub(r"(?<=\w)-\s+(?=\w)", "", normalized)
    return " ".join(normalized.split())
