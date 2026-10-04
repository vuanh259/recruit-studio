import re

from src.models.classification import DocumentCategory, DocumentClassification

# Nội dung quá ngắn không có đủ ngữ cảnh để kết luận là CV hay JD.
MIN_CLASSIFIABLE_CHARACTERS = 80
# Nhãn thắng cần ít nhất số điểm này và phải hơn nhãn còn lại đủ rõ ràng.
MIN_CATEGORY_SCORE = 3
MIN_SCORE_DIFFERENCE = 2

# Các phrase đặc trưng được gán trọng số cao hơn từ khóa chung như "skills".
# Có cả tiếng Việt và tiếng Anh để classifier hoạt động trước khi gọi LLM.
CV_SIGNALS: dict[str, int] = {
    "curriculum vitae": 5,
    "resume": 5,
    "résumé": 5,
    "work experience": 3,
    "professional experience": 3,
    "kinh nghiệm làm việc": 3,
    "kinh nghiem lam viec": 3,
    "education": 2,
    "học vấn": 2,
    "hoc van": 2,
    "personal projects": 2,
    "projects": 2,
    "dự án": 2,
    "du an": 2,
    "certifications": 2,
    "chứng chỉ": 2,
    "chung chi": 2,
    "technical skills": 2,
    "kỹ năng": 1,
    "ky nang": 1,
    "career objective": 2,
    "mục tiêu nghề nghiệp": 2,
    "muc tieu nghe nghiep": 2,
}

CV_SECTION_HEADINGS: dict[str, int] = {
    "curriculum vitae": 5,
    "resume": 5,
    "résumé": 5,
    "professional summary": 4,
    "personal profile": 4,
    "profile": 3,
    "work experience": 4,
    "professional experience": 4,
    "employment history": 4,
    "kinh nghiệm làm việc": 4,
    "kinh nghiem lam viec": 4,
    "education": 3,
    "học vấn": 3,
    "hoc van": 3,
    "technical skills": 3,
    "kỹ năng": 2,
    "ky nang": 2,
    "certifications": 2,
    "chứng chỉ": 2,
    "chung chi": 2,
    "projects": 2,
    "dự án": 2,
    "du an": 2,
}

JD_SIGNALS: dict[str, int] = {
    "job description": 3,
    "mô tả công việc": 3,
    "mo ta cong viec": 3,
    "job responsibilities": 3,
    "responsibilities": 2,
    "trách nhiệm": 2,
    "trach nhiem": 2,
    "job requirements": 3,
    "requirements": 2,
    "yêu cầu ứng viên": 3,
    "yeu cau ung vien": 3,
    "qualifications": 2,
    "required skills": 2,
    "preferred skills": 2,
    "we are looking for": 2,
    "benefits": 2,
    "quyền lợi": 2,
    "quyen loi": 2,
    "employment type": 2,
}

# CV and JD can both mention experience, education, projects and skills.
# Section titles are stronger evidence of the document's purpose than those
# words appearing anywhere in the body of a long job description.
JD_SECTION_HEADINGS: dict[str, int] = {
    "mục tiêu công việc": 4,
    "trách nhiệm chính": 4,
    "yêu cầu năng lực": 4,
    "quyền lợi": 3,
    "phúc lợi": 3,
    "job responsibilities": 4,
    "job requirements": 4,
}


def classify_document(text: str) -> DocumentClassification:
    """Phân loại nhanh CV/JD/OTHER bằng rule, chưa sử dụng LLM.

    Classifier này là lớp lọc rẻ tiền sau extraction. Trường hợp tín hiệu hai
    phía gần bằng nhau được trả về OTHER thay vì cố đoán sai. Sau này có thể gọi
    LLM làm fallback riêng cho các trường hợp không chắc chắn.
    """
    normalized_text = _normalize_text(text)

    if len(normalized_text) < MIN_CLASSIFIABLE_CHARACTERS:
        return DocumentClassification(
            category=DocumentCategory.OTHER,
            confidence=0.95,
            cv_score=0,
            jd_score=0,
            reason="Nội dung quá ngắn để xác định là CV hay JD.",
        )

    cv_score, cv_matches = _score_signals(normalized_text, CV_SIGNALS)
    jd_score, jd_matches = _score_signals(normalized_text, JD_SIGNALS)
    cv_heading_score, cv_heading_matches = _score_headings(text, CV_SECTION_HEADINGS)
    heading_score, heading_matches = _score_jd_headings(text)
    cv_score += cv_heading_score
    cv_matches.extend(cv_heading_matches)
    jd_score += heading_score
    jd_matches.extend(heading_matches)
    highest_score = max(cv_score, jd_score)
    score_difference = abs(cv_score - jd_score)

    if highest_score < MIN_CATEGORY_SCORE:
        return DocumentClassification(
            category=DocumentCategory.OTHER,
            confidence=0.85,
            cv_score=cv_score,
            jd_score=jd_score,
            matched_signals=cv_matches + jd_matches,
            reason="Không tìm thấy đủ dấu hiệu đặc trưng của CV hoặc JD.",
        )

    if score_difference < MIN_SCORE_DIFFERENCE:
        return DocumentClassification(
            category=DocumentCategory.OTHER,
            confidence=0.5,
            cv_score=cv_score,
            jd_score=jd_score,
            matched_signals=cv_matches + jd_matches,
            reason="Nội dung có tín hiệu CV và JD gần tương đương nên chưa thể kết luận.",
        )

    category = DocumentCategory.CV if cv_score > jd_score else DocumentCategory.JD
    winning_matches = cv_matches if category == DocumentCategory.CV else jd_matches
    total_score = cv_score + jd_score
    # Chênh lệch càng lớn thì confidence càng cao, nhưng không trả tuyệt đối 1.0.
    confidence = min(0.99, 0.55 + (score_difference / total_score) * 0.44)

    return DocumentClassification(
        category=category,
        confidence=round(confidence, 2),
        cv_score=cv_score,
        jd_score=jd_score,
        matched_signals=winning_matches,
        reason=f"Nội dung có nhiều dấu hiệu đặc trưng của {category.value.upper()}.",
    )


def _normalize_text(text: str) -> str:
    """Chuẩn hóa chữ hoa/thường và khoảng trắng trước khi tìm phrase."""
    return re.sub(r"\s+", " ", text.casefold()).strip()


def _score_signals(text: str, signals: dict[str, int]) -> tuple[int, list[str]]:
    """Tính tổng trọng số của các phrase xuất hiện ít nhất một lần."""
    matches = [phrase for phrase in signals if phrase in text]
    score = sum(signals[phrase] for phrase in matches)
    return score, matches


def _score_jd_headings(text: str) -> tuple[int, list[str]]:
    return _score_headings(text, JD_SECTION_HEADINGS)


def _score_headings(text: str, signals: dict[str, int]) -> tuple[int, list[str]]:
    """Score phrases only when they begin a line, optionally after numbering."""
    headings = set()
    for line in text.splitlines():
        heading = re.sub(r"^\s*(?:\d+[.)]|[ivx]+[.)])\s*", "", line.casefold()).strip()
        # A heading is a compact line. Long prose beginning with words such as
        # "work experience" must not receive structural heading weight.
        if len(heading) > 100:
            continue
        for phrase in signals:
            if heading.startswith(phrase) and (len(heading) == len(phrase) or not heading[len(phrase)].isalpha()):
                headings.add(phrase)
    return sum(signals[phrase] for phrase in headings), sorted(headings)
