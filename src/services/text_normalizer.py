import re
import unicodedata
from collections.abc import Iterable

from src.models.cv import StructuredCV
from src.models.jd import StructuredJD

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

    for skill in normalized_jd.required_skills:
        skill.normalized_name = normalize_skill_name(skill.name)

    for skill in normalized_jd.preferred_skills:
        skill.normalized_name = normalize_skill_name(skill.name)

    return normalized_jd


def _normalize_lookup_key(name: str) -> str:
    """Tạo key ổn định trước khi tra alias, kể cả khi có space quanh dấu chấm."""
    normalized = normalize_text(name)
    # `React . js` và `React.js` cần trở thành cùng một lookup key.
    return re.sub(r"\s*\.\s*", ".", normalized).strip()
