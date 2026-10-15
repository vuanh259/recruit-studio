import re
import unicodedata
from collections.abc import Iterable

from src.models.cv import StructuredCV
from src.models.jd import SkillRequirement, StructuredJD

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
    """Trả một bản sao JD với required/preferred skill đã có canonical name."""
    normalized_jd = jd.model_copy(deep=True)

    normalized_jd.required_skills = _normalize_requirements(normalized_jd.required_skills)
    normalized_jd.preferred_skills = _normalize_requirements(normalized_jd.preferred_skills)

    return normalized_jd


_ATOMIC_COMPOSITES = ("CI/CD", "UI/UX", "QA/QC", "TCP/IP", "I/O", "Weights & Biases", "Weights and Biases")


def _protect_skill_names(value: str) -> tuple[str, dict[str, str]]:
    protected = {}
    for i, name in enumerate(_ATOMIC_COMPOSITES):
        token = f"SKILLTOKEN{i}"
        pattern = re.escape(name).replace("/", r"\s*/\s*")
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


def _normalize_requirements(requirements: list[SkillRequirement]) -> list[SkillRequirement]:
    result, seen = [], {}
    for requirement in requirements:
        for name in _requirement_parts(requirement):
            options = requirement.alternatives or skill_requirement_options(name)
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
