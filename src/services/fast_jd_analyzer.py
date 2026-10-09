"""Fast, source-grounded JD criteria for the recruiter setup screen."""

import re
import unicodedata

from src.models.common import SourceEvidence
from src.models.jd import EducationRequirement, ExperienceRequirement, SkillRequirement, StructuredJD
from src.services.evidence_validator import require_safe_jd
from src.services.text_normalizer import normalize_skill_name

SKILLS = (
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", ".NET", "Go", "Rust",
    "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "FastAPI",
    "Django", "Flask", "Spring Boot", "Node.js", "React", "Vue", "Angular",
    "PyTorch", "TensorFlow", "Scikit-learn", "Pandas", "NumPy", "OpenCV",
    "Docker", "Kubernetes", "K8s", "AWS", "Azure", "GCP", "SageMaker", "Vertex AI",
    "MLflow", "Kubeflow", "Airflow", "Kafka", "Spark", "Git", "CI/CD", "Terraform",
    "MLOps", "DevOps", "LLM", "LLMs", "GenAI", "RAG", "LangChain", "LlamaIndex",
    "AutoGen", "Hugging Face", "Fine-tuning", "LoRA", "NLP", "Computer Vision",
    "Machine Learning", "Deep Learning", "Vector Database", "Pinecone", "Milvus",
    "Bash", "Helm", "vLLM", "Triton", "Ollama", "GPU", "CUDA", "Prometheus",
    "Grafana", "ELK", "DVC", "Weights & Biases", "Wandb", "GitHub Actions", "GitLab CI",
)

DISPLAY_ALIASES = {"K8s": "Kubernetes", "LLMs": "LLM", "Wandb": "Weights & Biases"}


def _fold(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    return "".join(char for char in value if not unicodedata.combining(char)).replace("đ", "d")


def _has(text: str, phrase: str) -> bool:
    return bool(re.search(rf"(?<![\w]){re.escape(_fold(phrase))}(?![\w])", text))


def quick_parse_jd(text: str) -> StructuredJD | None:
    """Extract explicit criteria; return None when a JD needs the full parser."""
    require_safe_jd(text)
    lines = [line.strip(" \t-•") for line in text.splitlines() if line.strip(" \t-•")]
    required: dict[str, SkillRequirement] = {}
    preferred: dict[str, SkillRequirement] = {}
    experience: list[ExperienceRequirement] = []
    education: list[EducationRequirement] = []
    section = ""
    for line in lines:
        folded = _fold(line)
        if re.search(r"(?:yeu cau|requirements?|qualifications?|ky nang|skills?)", folded) and len(line) < 100:
            section = "preferred" if re.search(r"(?:uu tien|loi the|preferred|nice.to.have)", folded) else "requirements"
        elif re.search(r"(?:mo ta cong viec|trach nhiem|responsibilities|quyen loi|benefits)", folded) and len(line) < 100:
            section = "other"
        evidence = [SourceEvidence(text=line)]
        is_preferred = bool(re.search(r"(?:uu tien|loi the|preferred|nice.to.have)", folded)) or section == "preferred"
        is_requirement = section in {"requirements", "preferred"} or bool(re.search(
            r"(?:yeu cau|can co|bat buoc|thanh thao|toi thieu|kinh nghiem|qualification|required|must have)", folded,
        ))
        if is_requirement:
            target = preferred if is_preferred else required
            line_skills = []
            for skill in SKILLS:
                if _has(folded, skill):
                    display = DISPLAY_ALIASES.get(skill, skill)
                    key = normalize_skill_name(display)
                    if display not in line_skills:
                        line_skills.append(display)
                    if key not in target:
                        target[key] = SkillRequirement(name=display, evidence=evidence)
            years = re.search(r"(?:(\d+(?:[.,]\d+)?)\s*[-–]\s*)?(\d+(?:[.,]\d+)?)\+?\s*(?:nam|years?)", folded)
            if years and re.search(r"(?:kinh nghiem|experience)", folded):
                minimum_years = float((years.group(1) or years.group(2)).replace(",", "."))
                experience.append(ExperienceRequirement(
                    minimum_years_relevant=minimum_years
                    if re.search(r"(?:lien quan|relevant)", folded) else None,
                    minimum_years_total=None if re.search(r"(?:lien quan|relevant)", folded)
                    else minimum_years,
                    relevant_domains=line_skills, evidence=evidence,
                ))
            if re.search(r"(?:hoc van|tot nghiep|dai hoc|cu nhan|cao dang|thac si|bachelor|master|degree|education)", folded):
                education.append(EducationRequirement(minimum_level=line, required=not is_preferred, evidence=evidence))
    if not required and not preferred and not experience and not education:
        return None
    seniority = next((level for level in ("senior", "middle", "junior", "intern")
                      if _has(_fold(text[:500]), level)), None)
    return StructuredJD(
        required_skills=list(required.values()),
        preferred_skills=[item for key, item in preferred.items() if key not in required],
        experience_requirements=experience[:8],
        education_requirements=education[:8],
        seniority_level=seniority,
    )
