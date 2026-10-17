import re
import unicodedata
from collections.abc import Iterable

from src.models.cv import StructuredCV
from src.models.jd import LanguageRequirement, SkillRequirement, StructuredJD

# Alias được khai báo theo dạng đã qua `_normalize_lookup_key`.
# Danh sách này chỉ chứa các tên phổ biến và có thể mở rộng dần từ dữ liệu thật.
SKILL_ALIASES: dict[str, str] = {
    "react.js": "react",
    "reactjs": "react",
    "vue.js": "vue",
    "vuejs": "vue",
    "node": "node.js",
    "node.js": "node.js",
    "nodejs": "node.js",
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "js": "javascript",
    "javascript": "javascript",
    "ts": "typescript",
    "typescript": "typescript",
    "py": "python",
    "python3": "python",
    "python 3": "python",
    "fast api": "fastapi",
    "fastapi": "fastapi",
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",
    "aws": "amazon web services",
    "amazon web services": "amazon web services",
    "gcp": "google cloud platform",
    "google cloud": "google cloud platform",
    "google cloud platform": "google cloud platform",
    "ml": "machine learning",
    "machine learning": "machine learning",
    "nlp": "natural language processing",
    "natural language processing": "natural language processing",
    "llm": "large language model",
    "large language model": "large language model",
    "large language models": "large language model",
    "rag": "retrieval augmented generation",
    "retrieval augmented generation": "retrieval augmented generation",
    "ci cd": "continuous integration continuous delivery",
    "cicd": "continuous integration continuous delivery",
    "continuous integration continuous delivery": "continuous integration continuous delivery",
    "pytorch": "pytorch",
    "torch": "pytorch",
    "mssql": "microsoft sql server",
    "ms sql": "microsoft sql server",
    "sql server": "microsoft sql server",
    "c sharp": "c#",
    "c#": "c#",
    "c plus plus": "c++",
    "c++": "c++",
    "golang": "go",
    "apache airflow": "airflow",
    "apache kafka": "kafka",
    "apache spark": "spark",
    "scikit-learn": "scikit learn",
    "sklearn": "scikit learn",
    "ml ops": "mlops",
    "ml-ops": "mlops",
    "machine learning operations": "mlops",
    "mlops (machine learning operations)": "mlops",
    "full mlops stack": "mlops",
    "mlops stack": "mlops",
    "weights & biases": "wandb",
    "weights and biases": "wandb",
    "w&b": "wandb",
    "thống kê": "statistics",
    "thong ke": "statistics",
    "xác suất": "probability",
    "xac suat": "probability",
    "automation test": "automation testing",
    "test automation": "automation testing",
    "automated testing": "automation testing",
    "kiểm thử tự động": "automation testing",
    "csdl": "databases",
    "cơ sở dữ liệu": "databases",
    "co so du lieu": "databases",
    "database systems": "databases",
    "database": "databases",
    "a / b testing": "a/b testing",
    "a/ b testing": "a/b testing",
    "a /b testing": "a/b testing",
}


def normalize_text(text: str) -> str:
    """Chuẩn hóa Unicode, chữ hoa/thường và khoảng trắng của một chuỗi.

    NFKC giúp đưa các biến thể Unicode tương đương về cùng biểu diễn. Hàm không
    xóa dấu câu vì các kỹ năng như C++, C# và .NET cần giữ ký tự đặc biệt.
    """
    unicode_normalized = unicodedata.normalize("NFKC", text)
    return " ".join(unicode_normalized.casefold().split())


def normalize_skill_name(name: str) -> str:
    """Chuyển tên kỹ năng về canonical name dùng cho exact matching.

    Tên gốc vẫn được giữ trong model; kết quả hàm này được ghi vào
    `normalized_name`. Kỹ năng chưa có alias sẽ dùng phiên bản đã chuẩn hóa text.
    """
    lookup_key = _normalize_lookup_key(name)
    return SKILL_ALIASES.get(lookup_key, lookup_key)


def normalize_skill_names(names: Iterable[str]) -> list[str]:
    """Chuẩn hóa và loại trùng danh sách kỹ năng nhưng vẫn giữ thứ tự ban đầu."""
    normalized_names: list[str] = []
    seen: set[str] = set()

    for name in names:
        normalized_name = normalize_skill_name(name)
        if not normalized_name or normalized_name in seen:
            continue
        seen.add(normalized_name)
        normalized_names.append(normalized_name)

    return normalized_names


_CERTIFICATE_VALIDITY = (
    r"(?:còn hiệu lực|con hieu luc|chưa hết hạn|chua het han|"
    r"(?:(?:is\s+)?(?:still\s+|currently\s+)?)?(?:valid|current|active|unexpired|not(?: yet)? expired))"
)
_CERTIFICATE_WRAPPERS = tuple(re.compile(pattern, re.I) for pattern in (
    r"^(?:(?:a|an|the)\s+)?(?:currently\s+)?(?:valid|current|active|unexpired)\s+",
    r"^(?:(?:có|sở hữu|yêu cầu)\s+)*(?:chứng chỉ|chung chi|certification|certificate)(?:\s*[:：]\s*|\s+)",
    r"\s+(?:certification|certificate)(?:\s+(?:is\s+)?(?:required|mandatory))?[.!]?$",
    rf"\s*\(\s*{_CERTIFICATE_VALIDITY}\s*\)[.!]?$",
    rf"\s+(?:[-–—,:;]\s*)?{_CERTIFICATE_VALIDITY}[.!]?$",
))


def certificate_status_invalid(name: str) -> bool:
    """Recognize explicit expiry/revocation without negating 'not expired' statements."""
    text = normalize_text(name)
    text = re.sub(r"\bnot(?: yet)? expired\b|\bchưa hết hạn\b|\bchua het han\b", "", text)
    return bool(re.search(r"\b(?:expired|revoked|lapsed|invalid)\b|\bnot\s+(?:currently\s+)?(?:valid|current|active)\b|"
                          r"\bhết hạn\b|\bhet han\b|\bkhông (?:còn )?hiệu lực\b|\bkhong (?:con )?hieu luc\b", text))


def normalize_certification_name(name: str) -> str:
    """Strip only certificate/status wrappers for comparison; retain levels, editions and negations."""
    original = unicodedata.normalize("NFKC", name).strip()
    if certificate_status_invalid(original):
        return original
    result = original
    for _ in range(4):
        previous = result
        for pattern in _CERTIFICATE_WRAPPERS:
            result = pattern.sub("", result).strip()
        if result == previous:
            break
    return result or original


def normalize_structured_cv(cv: StructuredCV) -> StructuredCV:
    """Trả một bản sao CV đã chuẩn hóa skill và technology.

    Không sửa object đầu vào để caller vẫn có thể lưu hoặc đối chiếu dữ liệu thô
    do parser trả về. Evidence và tên skill gốc được giữ nguyên.
    """
    normalized_cv = cv.model_copy(deep=True)

    for skill in normalized_cv.skills:
        skill.normalized_name = normalize_skill_name(skill.name)

    for experience in normalized_cv.work_experience:
        experience.technologies = normalize_skill_names(experience.technologies)

    for project in normalized_cv.projects:
        project.technologies = normalize_skill_names(project.technologies)

    return normalized_cv


def normalize_structured_jd(jd: StructuredJD) -> StructuredJD:
    """Normalize skill identities and unambiguous language levels without mutating the JD."""
    normalized_jd = jd.model_copy(deep=True)

    normalized_jd.required_skills = _normalize_requirements(normalized_jd.required_skills)
    normalized_jd.preferred_skills = _normalize_requirements(normalized_jd.preferred_skills)
    normalized_jd.language_requirements = normalize_language_requirements(normalized_jd.language_requirements)

    return normalized_jd


def _cefr_level(value: str) -> str | None:
    """Recognize a whole CEFR level field, never arbitrary text containing a level."""
    match = re.fullmatch(r"\s*(?:CEFR\s*:?\s*)?([ABC][12]\+?)\s*", value, re.IGNORECASE)
    return match[1].upper() if match else None


def _inline_language_requirement(item: LanguageRequirement) -> LanguageRequirement:
    """Separate explicitly labelled inline levels while preserving every source quote."""
    result = item.model_copy(deep=True)
    if _cefr_level(result.name):
        return result
    name, separator, level = result.name.partition(":")
    if not separator:
        match = re.fullmatch(r"(.+?)\s*\(((?:CEFR\s*:?\s*)?[ABC][12]\+?)\)", result.name, re.IGNORECASE)
        if not match:
            return result
        name, level = match[1], match[2]
    if name.strip() and level.strip():
        result.name = name.strip()
        result.proficiency = ", ".join(dict.fromkeys(filter(None, [result.proficiency, level.strip()])))
    return result


def _can_attach_language_level(target: LanguageRequirement, fragment: LanguageRequirement) -> bool:
    """Do not turn optional criteria into required ones or override conflicting evidence."""
    if target.required != fragment.required:
        return False
    pattern = r"(?<!\w)" + re.escape(normalize_text(target.name)) + r"(?!\w)"
    return all(re.search(pattern, normalize_text(quote.text)) for quote in fragment.evidence)


def _attach_language_level(target: LanguageRequirement, fragment: LanguageRequirement) -> LanguageRequirement:
    """Join explicit constraints and evidence, without inventing or lowering a level."""
    level = _cefr_level(fragment.name)
    if level is None:
        raise ValueError("A language-level fragment must contain a complete CEFR level")
    evidence = {quote.model_dump_json(): quote for quote in [*target.evidence, *fragment.evidence]}
    return target.model_copy(update={
        "proficiency": ", ".join(dict.fromkeys(filter(None, [target.proficiency, "CEFR " + level]))),
        "evidence": list(evidence.values()),
    })


def normalize_language_requirements(items: list[LanguageRequirement]) -> list[LanguageRequirement]:
    """Repair split CEFR fields only when one explicit language provides unique context."""
    normalized = [_inline_language_requirement(item) for item in items]
    named = [index for index, item in enumerate(normalized) if not _cefr_level(item.name)]
    if len(named) != 1:
        return normalized  # Multiple languages or an orphan level require human clarification.
    target_index = named[0]
    removed: set[int] = set()
    for index, item in enumerate(normalized):
        if index == target_index or not _cefr_level(item.name) or item.proficiency:
            continue
        if _can_attach_language_level(normalized[target_index], item):
            normalized[target_index] = _attach_language_level(normalized[target_index], item)
            removed.add(index)
    return [item for index, item in enumerate(normalized) if index not in removed]


_ATOMIC_COMPOSITES = ("CI/CD", "UI/UX", "QA/QC", "TCP/IP", "I/O", "Weights & Biases", "Weights and Biases",
                      "A/B Testing")


def _protect_skill_names(value: str) -> tuple[str, dict[str, str]]:
    """Protect complete composite identities, never fragments inside neighboring product names."""
    protected = {}
    for i, name in enumerate(_ATOMIC_COMPOSITES):
        token = f"SKILLTOKEN{i}"
        pattern = r"(?<!\w)" + re.escape(name).replace("/", r"\s*/\s*") + r"(?!\w)"
        if re.search(pattern, value, re.IGNORECASE):
            protected[token] = name
            value = re.sub(pattern, token, value, flags=re.IGNORECASE)
    return value, protected


def _restore_skill_names(value: str, protected: dict[str, str]) -> str:
    for token, name in protected.items():
        value = value.replace(token, name)
    return value.strip()


def skill_requirement_options(name: str) -> list[str]:
    """Parse simple explicit alternatives; leave nested/ambiguous prose intact."""
    value, protected = _protect_skill_names(name.strip())
    if value.startswith("(") and value.endswith(")"):
        value = value[1:-1].strip()
    if "(" in value or ")" in value or re.search(r"\band\b|\bvà\b|[,;&]", value, re.IGNORECASE):
        return [name]
    parts = re.split(r"\s*(?:\band/or\b|/|\bor\b|\bhoặc\b)\s*", value, flags=re.IGNORECASE)
    return list(dict.fromkeys(_restore_skill_names(part, protected) for part in parts if part.strip())) or [name]


def _requirement_parts(requirement: SkillRequirement) -> list[str]:
    if requirement.alternatives:
        return [requirement.name]
    value, protected = _protect_skill_names(requirement.name)
    value = re.sub(r"\band/or\b", "/", value, flags=re.IGNORECASE)
    ambiguous = (re.search(r"\([^)]*(?:\band\b|\bvà\b|[,;&])[^)]*\)", value, re.IGNORECASE)
                 or re.search(r"\bor\s*\(|\bhoặc\s*\(", value, re.IGNORECASE)
                 or (re.search(r"\bor\b|\bhoặc\b", value, re.IGNORECASE)
                     and re.search(r"\band\b|\bvà\b|&", value, re.IGNORECASE)))
    parts = [value] if ambiguous else re.split(r"\s*(?:,|;|&|\band\b|\bvà\b)\s*", value, flags=re.IGNORECASE)
    return [_restore_skill_names(part, protected) for part in parts if part.strip()]


def _requirement_options(requirement: SkillRequirement, name: str) -> list[str]:
    """Repair a whole named composite even when a provider incorrectly supplied alternatives."""
    protected, names = _protect_skill_names(name)
    if protected in names:
        return [names[protected]]
    return requirement.alternatives or skill_requirement_options(name)


def _normalize_requirements(requirements: list[SkillRequirement]) -> list[SkillRequirement]:
    """Expand explicit groups, preserving named composite identities and all source constraints."""
    result, seen = [], {}
    for requirement in requirements:
        for name in _requirement_parts(requirement):
            protected, names = _protect_skill_names(name)
            name = names.get(protected, name)
            options = _requirement_options(requirement, name)
            key = frozenset(normalize_skill_name(option) for option in options)
            if key in seen:
                index = seen[key]
                result[index] = _merge_skill_constraints(result[index], requirement)
                continue
            seen[key] = len(result)
            result.append(requirement.model_copy(update={
                "name": " / ".join(options) if len(options) > 1 else name,
                "normalized_name": normalize_skill_name(name),
                "alternatives": options if len(options) > 1 else [],
            }))
    if len(result) > 128 or any(len(item.name) > 500 for item in result):
        raise ValueError("Expanded JD is too large; confirm shorter, atomic requirements")
    return result


def _merge_skill_constraints(left: SkillRequirement, right: SkillRequirement) -> SkillRequirement:
    """Repeated AND requirements keep the strictest declared constraints, not whichever appears first."""
    from src.services.matching_facts import proficiency_rank

    years = [value for value in (left.minimum_years, right.minimum_years) if value is not None]
    levels = [value for value in (left.proficiency, right.proficiency) if value]
    level = next((value for value in levels if proficiency_rank(value) is None), None)
    level = level or max(levels, key=lambda value: proficiency_rank(value) or 0, default=None)
    return left.model_copy(update={"minimum_years": max(years) if years else None, "proficiency": level,
                                   "hard_required": left.hard_required or right.hard_required,
                                   "evidence": list({item.model_dump_json(): item for item in [*left.evidence, *right.evidence]}.values())})


def _normalize_lookup_key(name: str) -> str:
    """Tạo key ổn định trước khi tra alias, kể cả khi có space quanh dấu chấm."""
    normalized = normalize_text(name)
    # `React . js` và `React.js` cần trở thành cùng một lookup key.
    return re.sub(r"\s*\.\s*", ".", normalized).strip()
