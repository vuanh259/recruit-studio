"""Shared skill identity and assignment rules for lexical and vector matching.

Thresholds are conservative starting points, not calibrated probabilities.
Known products in the same category are not interchangeable technologies.
"""

from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

from src.services.text_normalizer import normalize_skill_name


def normalize_term(value: str) -> str:
    # "đ" has no decomposition under NFKD, so map it first or "Đại học" loses its first letter.
    normalized = unicodedata.normalize("NFKD", value.casefold().replace("đ", "d"))
    without_marks = "".join(char for char in normalized if not unicodedata.combining(char))
    return " ".join(re.sub(r"[^a-z0-9+#.]+", " ", without_marks).split())


def canonical_term(value: str) -> str:
    term = normalize_term(normalize_skill_name(value))
    term = GENERIC_CAPABILITY_ALIASES.get(term, term)
    # Reviewed descriptive suffixes, not arbitrary competence/level qualifiers.
    short = re.sub(r" (?:programming|programming language|development|framework|database)$", "", term)
    known = {normalize_term(normalize_skill_name(name)) for names in TECHNOLOGIES.values() for name in names}
    return normalize_term(normalize_skill_name(short)) if short in known else term


# Exact aliases only: administrative/advanced requirements must not collapse
# into generic tool familiarity. These relations are directional.
GENERIC_CAPABILITY_ALIASES = {
    "csdl pho bien": "database familiarity",
    "lam viec voi csdl pho bien": "database familiarity",
    "co kha nang lam viec voi csdl pho bien": "database familiarity",
    "database fundamentals": "database familiarity",
    "database familiarity": "database familiarity",
    "quan ly bug": "bug tracking",
    "ky nang quan ly bug chat che tren cac cong cu": "bug tracking",
    "bug tracking": "bug tracking",
    "defect tracking": "bug tracking",
}

# Extend these registries with reviewed skills, not with embedding suggestions.
TECHNOLOGIES = {
    "language": (
        "python", "java", "javascript", "typescript", "c", "c++", "c#", "r", "go", "golang",
        "rust", "ruby", "php", "swift", "kotlin", "scala", "perl", "dart", "sql", "bash",
    ),
    "web_standard": ("html", "html5", "css", "css3", "scss"),
    "framework": (
        "fastapi", "django", "flask", "spring", "spring boot", "react", "vue", "angular",
        "next.js", "nuxt", "express", "laravel", "rails", "asp.net", ".net", "node.js",
        "langchain", "llamaindex", "pytorch", "tensorflow", "scikit learn",
    ),
    "database": (
        "postgresql", "mysql", "sqlite", "redis", "mongodb", "microsoft sql server", "oracle",
        "mariadb", "cassandra", "dynamodb", "elasticsearch", "neo4j", "qdrant", "chroma",
        "chromadb", "pinecone", "pgvector",
    ),
    "cloud": ("amazon web services", "google cloud platform", "azure", "aws ecs", "aws eks"),
    "devops": ("docker", "kubernetes", "terraform", "ansible", "jenkins", "github actions", "linux"),
    "quality_tools": ("jira", "trello", "bugzilla", "mantisbt"),
    "data_engineering": ("airflow", "prefect", "dagster", "kafka", "spark", "dbt", "hadoop", "flink"),
    "mlops": ("kubeflow", "mlflow", "wandb", "dvc"),
}

CAPABILITIES = {
    "database": ("databases", "database familiarity"),
    "testing": ("automation testing",),
    "quality_tools": ("bug tracking",),
    "mlops": ("mlops",),
    "data_engineering": (
        "data orchestration", "workflow orchestration", "data pipeline", "etl", "stream processing",
        "dieu phoi du lieu", "dieu phoi workflow",
    ),
    "api": ("rest api", "restful api", "restful", "rest", "api development", "phat trien api"),
    "ai": (
        "machine learning", "natural language processing", "large language model",
        "retrieval augmented generation", "rag", "hoc may",
    ),
    "devops": (
        "continuous integration", "continuous delivery", "ci cd", "containerization", "containerisation",
        "infrastructure as code",
    ),
    "soft_skill": ("communication", "giao tiep", "teamwork", "lam viec nhom", "problem solving"),
}

CAPABILITY_TOOLS = {
    "databases": frozenset(TECHNOLOGIES["database"]),
    "database familiarity": frozenset(("postgresql", "mysql", "sqlite", "microsoft sql server", "oracle",
                                       "mariadb", "mongodb", "cassandra", "dynamodb", "neo4j")),
    "bug tracking": frozenset(("jira", "trello", "bugzilla", "mantisbt")),
    "data orchestration": frozenset(("airflow", "prefect", "dagster")),
    "workflow orchestration": frozenset(("airflow", "prefect", "dagster")),
    "dieu phoi du lieu": frozenset(("airflow", "prefect", "dagster")),
    "dieu phoi workflow": frozenset(("airflow", "prefect", "dagster")),
    "data pipeline": frozenset(("airflow", "prefect", "dagster", "spark", "dbt", "flink")),
    "etl": frozenset(("airflow", "prefect", "dagster", "spark", "dbt")),
    "stream processing": frozenset(("kafka", "spark", "flink")),
    "containerization": frozenset(("docker", "kubernetes")),
    "containerisation": frozenset(("docker", "kubernetes")),
    "infrastructure as code": frozenset(("terraform", "ansible")),
    "continuous integration": frozenset(("jenkins", "github actions")),
    "continuous delivery": frozenset(("jenkins", "github actions")),
    "ci cd": frozenset(("jenkins", "github actions")),
}

# Explicit negative controls remain visible even if the taxonomy is extended.
NON_EQUIVALENT_PAIRS = frozenset(
    frozenset(pair) for pair in (
        ("java", "python"), ("java", "javascript"), ("javascript", "typescript"),
        ("spring boot", "fastapi"), ("django", "fastapi"), ("flask", "fastapi"),
        ("mysql", "postgresql"), ("sqlite", "redis"), ("docker", "kubernetes"),
        ("pytorch", "tensorflow"), ("r", "rag"), ("c", "c++"), ("c++", "c#"),
        ("css", "css3"), ("css", "scss"), ("html", "html5"),
        ("probability", "statistics"),
    )
)


@dataclass(frozen=True)
class GroupPolicy:
    threshold: float
    margin: float


GROUP_POLICIES = {
    "quality_tools": GroupPolicy(0.95, 0.06),
    "language": GroupPolicy(0.95, 0.06),
    "web_standard": GroupPolicy(0.95, 0.06),
    "framework": GroupPolicy(0.94, 0.06),
    "database": GroupPolicy(0.95, 0.06),
    "cloud": GroupPolicy(0.94, 0.06),
    "devops": GroupPolicy(0.92, 0.05),
    "data_engineering": GroupPolicy(0.86, 0.04),
    "api": GroupPolicy(0.88, 0.04),
    "ai": GroupPolicy(0.90, 0.05),
    "mlops": GroupPolicy(0.92, 0.05),
    "soft_skill": GroupPolicy(0.92, 0.06),
    "unknown": GroupPolicy(0.94, 0.06),
}


@dataclass(frozen=True)
class SkillProfile:
    canonical: str
    group: str
    technologies: frozenset[str]


def _contains_term(text: str, term: str) -> bool:
    return bool(re.search(r"(?<![a-z0-9+#.])" + re.escape(term) + r"(?![a-z0-9+#.])", text))


@lru_cache(maxsize=4096)
def skill_profile(value: str) -> SkillProfile:
    canonical = canonical_term(value)
    found = [
        (technology, group)
        for group, names in TECHNOLOGIES.items()
        for technology in names if _contains_term(canonical, technology)
    ]
    # A longer identity wins: Spring Boot must not also be labelled Spring.
    found = [(name, group) for name, group in found
             if not any(name != other and _contains_term(other, name) for other, _ in found)]
    groups = {group for _, group in found}
    if found:
        return SkillProfile(canonical, next(iter(groups)) if len(groups) == 1 else "mixed",
                            frozenset(name for name, _ in found))
    for group, phrases in CAPABILITIES.items():
        if any(_contains_term(canonical, phrase) for phrase in phrases):
            return SkillProfile(canonical, group, frozenset())
    return SkillProfile(canonical, "unknown", frozenset())


def compatible_skills(left: str, right: str) -> bool:
    a, b = skill_profile(left), skill_profile(right)
    if not a.canonical or not b.canonical:
        return False
    if a.canonical == b.canonical:
        return True
    if frozenset((a.canonical, b.canonical)) in NON_EQUIVALENT_PAIRS:
        return False
    if a.group == "mixed" or b.group == "mixed" or a.group != b.group:
        return False
    if a.technologies and b.technologies:
        return a.technologies == b.technologies
    if a.technologies:
        return False  # A generic capability does not prove knowledge of a named product.
    if b.technologies:
        return any(_contains_term(a.canonical, phrase) and b.technologies <= tools
                   for phrase, tools in CAPABILITY_TOOLS.items())
    return True


def reviewed_tool_support(requirement: str, candidate: str) -> bool:
    a, b = skill_profile(requirement), skill_profile(candidate)
    return (not a.technologies and bool(b.technologies) and compatible_skills(requirement, candidate)
            and any(_contains_term(a.canonical, phrase) and b.technologies <= tools
                    for phrase, tools in CAPABILITY_TOOLS.items()))


def skill_identity(value: str) -> str:
    """A named technology is one skill even when its description changes."""
    profile = skill_profile(value)
    return next(iter(profile.technologies)) if len(profile.technologies) == 1 else profile.canonical


@dataclass(frozen=True)
class SelectedSkillPair:
    candidate_index: int
    similarity: float
    reason: str


def select_skill_pairs(
    requirements: list[str],
    candidates: list[str],
    scores: list[list[float]],
    threshold: float,
    *,
    requirement_options: list[list[str]] | None = None,
) -> dict[int, SelectedSkillPair]:
    """Accept only clear, mutual best matches, with one candidate per requirement.

Both runner-up margins are measured over eligible alternatives, including those
below the acceptance threshold. Ties are ambiguity, not a licence to pick first.
"""
    if not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Matching threshold must be finite and between zero and one")
    if len(scores) != len(requirements) or any(len(row) != len(candidates) for row in scores):
        raise ValueError("Skill score matrix has an invalid shape")
    if any(not math.isfinite(score) or not -1 <= score <= 1 for row in scores for score in row):
        raise ValueError("Skill similarities must be finite and between minus one and one")
    options = requirement_options or [[value] for value in requirements]
    if len(options) != len(requirements) or any(not row for row in options):
        raise ValueError("Skill requirement options have an invalid shape")
    eligible = [[j for j, candidate in enumerate(candidates)
                 if any(compatible_skills(option, candidate) for option in row)] for row in options]
    columns: list[list[int]] = [[] for _ in candidates]
    for i, indices in enumerate(eligible):
        indices.sort(key=lambda j: (-scores[i][j], skill_identity(candidates[j]), normalize_term(candidates[j])))
        for j in indices:
            columns[j].append(i)
    for j, indices in enumerate(columns):
        indices.sort(key=lambda i: -scores[i][j])
    selected = {}
    used = set()
    for i, requirement in enumerate(requirements):
        ranked = eligible[i]
        if not ranked:
            continue
        j = ranked[0]
        requirement = next(option for option in options[i] if compatible_skills(option, candidates[j]))
        group = skill_profile(requirement).group
        policy = GROUP_POLICIES.get(group, GROUP_POLICIES["unknown"])
        minimum = max(threshold, policy.threshold)
        score = scores[i][j]
        if score < minimum:
            continue
        # Several explicitly supported tools are corroborating evidence, not ambiguity.
        # A named tool may substantiate both its identity and an approved capability.
        if reviewed_tool_support(requirement, candidates[j]):
            selected[i] = SelectedSkillPair(j, score,
                f"Công cụ hỗ trợ năng lực theo quan hệ đã khai báo; similarity {score:.3f} ≥ {minimum:.2f}.")
            continue
        row_margin = score - scores[i][ranked[1]] if len(ranked) > 1 else float("inf")
        column = columns[j]
        column_margin = score - scores[column[1]][j] if len(column) > 1 else float("inf")
        if column[0] != i or row_margin + 1e-12 < policy.margin or column_margin + 1e-12 < policy.margin:
            continue
        identity = skill_identity(candidates[j])
        if identity in used:
            continue
        used.add(identity)
        selected[i] = SelectedSkillPair(
            j, score,
            f"Khớp hai chiều trong nhóm {group}; similarity {score:.3f} ≥ {minimum:.2f}; "
            f"đạt khoảng cách tối thiểu {policy.margin:.2f} ở cả hai chiều.",
        )
    return selected
