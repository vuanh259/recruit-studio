from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache

from src.models.common import SourceEvidence
from src.models.cv import StructuredCV
from src.models.jd import SkillRequirement, StructuredJD
from src.models.matching import (
    CriterionAssessment,
    InterviewQuestionSuggestion,
    MatchAnalysisResponse,
    MatchMethod,
    MatchWeights,
    RankedCandidate,
    RankingCandidate,
    SkillAssessment,
)
from src.services.text_normalizer import normalize_skill_name

SCORING_VERSION = "hybrid-fit-v5-project-experience"


class MatchingInputError(ValueError):
    pass


@dataclass(frozen=True)
class SemanticOverride:
    candidate_skill: str
    similarity: float


@dataclass(frozen=True)
class _LexicalTerm:
    normalized: str
    canonical: str
    tokens: frozenset[str]


@dataclass(frozen=True)
class _CandidateSkill:
    name: str
    term: _LexicalTerm
    evidence: tuple[SourceEvidence, ...]

    @property
    def normalized(self) -> str:
        return self.term.normalized

    @property
    def canonical(self) -> str:
        return self.term.canonical


@dataclass(frozen=True)
class _CandidateSkillIndex:
    items: tuple[_CandidateSkill, ...]
    by_normalized: dict[str, _CandidateSkill]
    by_canonical: dict[str, _CandidateSkill]


_DEGREE_RANKS = {
    "high school": 1,
    "trung hoc": 1,
    "associate": 2,
    "cao dang": 2,
    "bachelor": 3,
    "cu nhan": 3,
    "engineer": 3,
    "ky su": 3,
    "master": 4,
    "thac si": 4,
    "phd": 5,
    "doctor": 5,
    "tien si": 5,
}


def normalize_term(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.casefold())
    without_marks = "".join(char for char in normalized if not unicodedata.combining(char))
    return " ".join(re.sub(r"[^a-z0-9+#.]+", " ", without_marks).split())


def canonical_term(value: str) -> str:
    return normalize_term(normalize_skill_name(value))


@lru_cache(maxsize=4096)
def _prepare_lexical_term(value: str) -> _LexicalTerm:
    normalized = normalize_term(value)
    return _LexicalTerm(
        normalized=normalized,
        canonical=canonical_term(normalized) if normalized else "",
        tokens=frozenset(normalized.split()),
    )


def lexical_similarity(left: str, right: str) -> float:
    return _lexical_similarity(_prepare_lexical_term(left), _prepare_lexical_term(right))


def _lexical_similarity(left: _LexicalTerm, right: _LexicalTerm) -> float:
    if not left.normalized or not right.normalized:
        return 0.0
    if left.normalized == right.normalized:
        return 1.0
    if left.canonical == right.canonical:
        return 0.96
    union = left.tokens | right.tokens
    jaccard = len(left.tokens & right.tokens) / len(union) if union else 0.0
    sequence = SequenceMatcher(None, left.normalized, right.normalized).ratio()
    containment = min(len(left.normalized), len(right.normalized)) / max(
        len(left.normalized), len(right.normalized)
    )
    if left.normalized in right.normalized or right.normalized in left.normalized:
        return max(0.82, containment)
    return max(jaccard, sequence * 0.9)


def analyze_match(
    cv: StructuredCV,
    jd: StructuredJD,
    weights: MatchWeights | None = None,
    semantic_threshold: float = 0.76,
    semantic_overrides: dict[str, SemanticOverride] | None = None,
) -> MatchAnalysisResponse:
    """Produce an explainable, deterministic Fit Score from parsed CV/JD data.

    Exact and alias matches are evaluated first. Optional embedding matches can
    be supplied through ``semantic_overrides`` by the async orchestration layer.
    """
    weights = weights or MatchWeights()
    candidate_index = _index_candidate_skills(_collect_candidate_skills(cv))
    overrides = semantic_overrides or {}

    required = [
        _assess_skill(requirement, candidate_index, True, semantic_threshold, overrides)
        for requirement in jd.required_skills
    ]
    preferred = [
        _assess_skill(requirement, candidate_index, False, semantic_threshold, overrides)
        for requirement in jd.preferred_skills
    ]

    criteria_inputs: list[tuple[str, str, str, float, float, str, list[SourceEvidence]]] = []
    if required:
        score = _average_similarity(required)
        criteria_inputs.append(
            (
                "required_skills",
                "Kỹ năng bắt buộc",
                "skills",
                weights.required_skills,
                score,
                _coverage_explanation(required, "kỹ năng bắt buộc"),
                _assessment_evidence(required),
            )
        )

    experience = _experience_score(cv, jd)
    if experience is not None:
        score, explanation, evidence = experience
        criteria_inputs.append(
            (
                "relevant_experience",
                "Kinh nghiệm liên quan",
                "experience",
                weights.relevant_experience,
                score,
                explanation,
                evidence,
            )
        )

    education = _education_score(cv, jd)
    if education is not None:
        score, explanation, evidence = education
        criteria_inputs.append(
            (
                "education",
                "Học vấn",
                "education",
                weights.education,
                score,
                explanation,
                evidence,
            )
        )

    preferred_score = _preferred_and_projects_score(cv, jd, preferred, candidate_index.items)
    if preferred_score is not None:
        score, explanation, evidence = preferred_score
        criteria_inputs.append(
            (
                "preferred_projects",
                "Kỹ năng ưu tiên và dự án",
                "preferred",
                weights.preferred_projects,
                score,
                explanation,
                evidence,
            )
        )

    if not criteria_inputs:
        raise MatchingInputError("JD does not contain any scoreable requirement")

    active_weight = sum(item[3] for item in criteria_inputs)
    if active_weight <= 0:
        raise MatchingInputError("At least one active matching weight must be greater than zero")

    criteria = []
    fit_score = 0.0
    for key, label, category, configured_weight, score, explanation, evidence in criteria_inputs:
        effective_weight = configured_weight / active_weight
        fit_score += effective_weight * score
        criteria.append(
            CriterionAssessment(
                key=key,
                label=label,
                category=category,
                weight=round(effective_weight, 4),
                score=round(score, 2),
                state=_score_state(score),
                explanation=explanation,
                evidence=evidence[:5],
            )
        )

    fit_score = round(max(0.0, min(100.0, fit_score)), 2)
    strengths, gaps = _strengths_and_gaps(required, preferred, criteria)
    tier, recommendation = _recommendation(fit_score, required)
    questions = build_interview_questions(gaps, strengths)
    required_coverage = _average_similarity(required) if required else 100.0

    return MatchAnalysisResponse(
        scoring_version=SCORING_VERSION,
        fit_score=fit_score,
        match_tier=tier,
        recommendation=recommendation,
        required_skills_coverage=round(required_coverage, 2),
        skill_assessments=[*required, *preferred],
        criteria=criteria,
        strengths=strengths,
        gaps=gaps,
        explanation=_overall_explanation(fit_score, criteria, required),
        interview_questions=questions,
        seniority_level=jd.seniority_level,
    )


def apply_behavioral_assessments(result, jd, weights, judgments):
    """Keep level competencies as interview prompts, outside the CV Fit Score."""
    if not jd.behavioral_requirements:
        return result
    by_key = {item.key: item for item in judgments}
    criteria = list(result.criteria)
    supported = []
    for requirement in jd.behavioral_requirements:
        judgment = by_key.get(requirement.key)
        evidence = judgment.evidence if judgment else []
        if evidence:
            supported.append(requirement)
        criteria.append(CriterionAssessment(
            key=f"behavior:{requirement.key}", label=requirement.label, category="behavior",
            weight=0, score=0, state="unknown",
            explanation=(
                f"CV có dấu hiệu liên quan; cần hỏi về hành động, phạm vi và kết quả để xác minh mức {jd.seniority_level or 'yêu cầu'}. "
                f"Kỳ vọng: {requirement.expectation}"
                if evidence else f"CV chưa đủ thông tin để đánh giá; cần xác minh khi phỏng vấn. Kỳ vọng: {requirement.expectation}"
            ),
            evidence=evidence,
        ))
    coverage = round(len(supported) / len(jd.behavioral_requirements) * 100, 2)
    gaps = [*result.gaps, *[f"{item.label}: cần xác minh trong phỏng vấn" for item in jd.behavioral_requirements]][:8]
    return result.model_copy(update={
        "criteria": criteria,
        "seniority_level": jd.seniority_level,
        "behavioral_coverage": coverage,
        "behavioral_assessments": [*judgments],
        "gaps": gaps,
        "interview_questions": build_interview_questions(gaps, result.strengths),
    })


def rank_candidates(
    candidates: list[RankingCandidate],
    jd: StructuredJD,
    weights: MatchWeights | None = None,
    semantic_threshold: float = 0.76,
) -> list[RankedCandidate]:
    scored = [
        (
            candidate,
            analyze_match(
                candidate.cv,
                jd,
                weights=weights,
                semantic_threshold=semantic_threshold,
            ),
        )
        for candidate in candidates
    ]
    scored.sort(
        key=lambda item: (
            -item[1].fit_score,
            -item[1].required_skills_coverage,
            item[0].candidate_id,
        )
    )
    return [
        RankedCandidate(
            rank=index,
            candidate_id=candidate.candidate_id,
            display_name=candidate.display_name,
            result=result,
        )
        for index, (candidate, result) in enumerate(scored, start=1)
    ]


def build_interview_questions(
    gaps: list[str],
    strengths: list[str],
) -> list[InterviewQuestionSuggestion]:
    focus = gaps[0] if gaps else (strengths[0] if strengths else "kinh nghiệm thực tế")
    return [
        InterviewQuestionSuggestion(
            level=1,
            criterion=focus,
            question=f"Hãy giải thích các khái niệm nền tảng liên quan đến {focus}.",
            reason="Xác minh kiến thức cơ bản thay vì chỉ dựa trên nội dung CV.",
            priority="Cao" if gaps else "Trung bình",
        ),
        InterviewQuestionSuggestion(
            level=2,
            criterion=focus,
            question=f"Hãy mô tả một tình huống thực tế bạn đã áp dụng {focus}, vai trò và kết quả đo được.",
            reason="Đối chiếu kinh nghiệm áp dụng và bằng chứng định lượng.",
            priority="Cao",
        ),
        InterviewQuestionSuggestion(
            level=3,
            criterion=focus,
            question=f"Nếu phải triển khai {focus} ở quy mô production, bạn sẽ thiết kế, giám sát và xử lý sự cố như thế nào?",
            reason="Đánh giá tư duy kiến trúc, trade-off và khả năng vận hành.",
            priority="Trung bình",
        ),
    ]


def _collect_candidate_skills(cv: StructuredCV) -> list[_CandidateSkill]:
    collected: dict[str, _CandidateSkill] = {}

    def add(name: str, evidence: list[SourceEvidence] | None = None) -> None:
        term = _prepare_lexical_term(name)
        if not term.normalized:
            return
        existing = collected.get(term.normalized)
        combined = tuple(evidence or ())
        if existing and not combined:
            return
        if existing:
            unique = {item.model_dump_json(): item for item in [*existing.evidence, *combined]}
            combined = tuple(unique.values())
        collected[term.normalized] = _CandidateSkill(
            name=name,
            term=term,
            evidence=combined,
        )

    for skill in cv.skills:
        add(skill.normalized_name or skill.name, skill.evidence)
    for experience in cv.work_experience:
        for technology in experience.technologies:
            add(technology, experience.evidence)
    for project in cv.projects:
        for technology in project.technologies:
            add(technology, project.evidence)
    return list(collected.values())


def _index_candidate_skills(candidates: list[_CandidateSkill]) -> _CandidateSkillIndex:
    by_normalized: dict[str, _CandidateSkill] = {}
    by_canonical: dict[str, _CandidateSkill] = {}
    for candidate in candidates:
        by_normalized.setdefault(candidate.normalized, candidate)
        by_canonical.setdefault(candidate.canonical, candidate)
    return _CandidateSkillIndex(tuple(candidates), by_normalized, by_canonical)


def _assess_skill(
    requirement: SkillRequirement,
    candidates: _CandidateSkillIndex,
    required: bool,
    semantic_threshold: float,
    overrides: dict[str, SemanticOverride],
) -> SkillAssessment:
    requirement_name = requirement.normalized_name or requirement.name
    requirement_term = _prepare_lexical_term(requirement_name)

    exact = candidates.by_normalized.get(requirement_term.normalized)
    if exact:
        return _skill_result(requirement, exact, required, MatchMethod.EXACT, 1.0)
    alias = candidates.by_canonical.get(requirement_term.canonical)
    if alias:
        return _skill_result(requirement, alias, required, MatchMethod.ALIAS, 0.96)

    best, best_score = _best_lexical_candidate(requirement_term, candidates.items)
    override = overrides.get(requirement_term.normalized)
    if override and override.similarity > best_score:
        override_term = _prepare_lexical_term(override.candidate_skill)
        candidate = candidates.by_normalized.get(
            override_term.normalized,
            _CandidateSkill(
                name=override.candidate_skill,
                term=override_term,
                evidence=(),
            ),
        )
        best = candidate
        best_score = override.similarity
    if best and best_score >= semantic_threshold:
        return _skill_result(requirement, best, required, MatchMethod.SEMANTIC, best_score)

    return SkillAssessment(
        requirement=requirement.name,
        required=required,
        matched=False,
        method=MatchMethod.NONE,
        similarity=round(best_score, 3),
        evidence=requirement.evidence[:2],
    )


def _best_lexical_candidate(
    requirement: _LexicalTerm,
    candidates: tuple[_CandidateSkill, ...],
) -> tuple[_CandidateSkill | None, float]:
    best: _CandidateSkill | None = None
    best_score = 0.0
    for candidate in candidates:
        score = _lexical_similarity(requirement, candidate.term)
        if best is None or score > best_score:
            best = candidate
            best_score = score
    return best, best_score


def _skill_result(
    requirement: SkillRequirement,
    candidate: _CandidateSkill,
    required: bool,
    method: MatchMethod,
    similarity: float,
) -> SkillAssessment:
    return SkillAssessment(
        requirement=requirement.name,
        candidate_skill=candidate.name,
        required=required,
        matched=True,
        method=method,
        similarity=round(similarity, 3),
        evidence=list(candidate.evidence)[:3],
    )


def _average_similarity(assessments: list[SkillAssessment]) -> float:
    if not assessments:
        return 100.0
    return round(
        sum(item.similarity if item.matched else 0.0 for item in assessments) / len(assessments) * 100,
        2,
    )


def _coverage_explanation(assessments: list[SkillAssessment], label: str) -> str:
    matches = sum(item.matched for item in assessments)
    return f"Khớp {matches}/{len(assessments)} {label}; điểm có tính độ tương đồng của từng kỹ năng."


def _assessment_evidence(assessments: list[SkillAssessment]) -> list[SourceEvidence]:
    seen = set()
    evidence = []
    for item in assessments:
        if not item.matched:
            continue
        for source in item.evidence:
            key = source.text.strip().casefold()
            if key not in seen:
                seen.add(key)
                evidence.append(source)
    return evidence


def _experience_score(
    cv: StructuredCV,
    jd: StructuredJD,
) -> tuple[float, str, list[SourceEvidence]] | None:
    if not jd.experience_requirements:
        return None
    minimums = [
        value
        for requirement in jd.experience_requirements
        for value in (requirement.minimum_years_total, requirement.minimum_years_relevant)
        if value is not None
    ]
    requested = {
        normalize_term(value)
        for requirement in jd.experience_requirements
        for value in [*requirement.relevant_roles, *requirement.relevant_domains]
        if normalize_term(value)
    }
    work = [
        (normalize_term(" ".join(filter(None, [item.position, item.description, *item.responsibilities,
                                                   *item.achievements, *item.technologies]))), item.evidence)
        for item in cv.work_experience
    ]
    projects = [
        (normalize_term(" ".join(filter(None, [item.name, item.role, item.description,
                                                   *item.responsibilities, *item.outcomes,
                                                   *item.technologies]))), item.evidence)
        for item in cv.projects
    ]
    work_matched = [term for term in requested if any(term in text for text, _ in work)]
    project_matched = [term for term in requested if term not in work_matched
                       and any(term in text for text, _ in projects)]
    relevant_evidence = [source for text, evidence in work if any(term in text for term in work_matched)
                         for source in evidence]
    relevant_evidence.extend(source for text, evidence in projects
                             if any(term in text for term in project_matched) for source in evidence)
    # A work-history quote is useful for review even when its role or domain
    # does not satisfy the JD; the score and explanation still record that gap.
    if not relevant_evidence:
        relevant_evidence = [source for _, evidence in work for source in evidence]
    actual_years = cv.total_experience_years or 0.0
    if minimums:
        required_years = max(minimums)
        years_score = 100.0 if required_years == 0 else min(100.0, actual_years / required_years * 100)
    else:
        years_score = None
    if requested:
        relevance_score = (len(work_matched) + 0.65 * len(project_matched)) / len(requested) * 100
        if years_score is not None and any(item.minimum_years_relevant is not None for item in jd.experience_requirements):
            years_score = min(years_score, relevance_score)
        score = relevance_score if years_score is None else (0.4 * years_score + 0.6 * relevance_score if relevance_score else 0)
        explanation = f"Khớp {len(work_matched)} yêu cầu qua kinh nghiệm làm việc, {len(project_matched)} qua dự án, trên tổng {len(requested)} vai trò hoặc lĩnh vực liên quan"
        if years_score is not None:
            explanation += f"; CV ghi {actual_years:g}/{required_years:g} năm kinh nghiệm tổng, cần xác minh thời gian thực sự liên quan."
        else:
            explanation += "."
        return round(score, 2), explanation, relevant_evidence
    if years_score is not None:
        evidence = [source for _, sources in work for source in sources]
        return years_score, f"CV thể hiện {actual_years:g} năm so với yêu cầu tối thiểu {required_years:g} năm.", evidence
    return None


def _education_score(
    cv: StructuredCV,
    jd: StructuredJD,
) -> tuple[float, str, list[SourceEvidence]] | None:
    requirements = [item for item in jd.education_requirements if item.required]
    if not requirements:
        return None
    candidate_rank = max((_degree_rank(item.degree) for item in cv.education), default=0)
    required_rank = max((_degree_rank(item.minimum_level) for item in requirements), default=0)
    required_fields = {
        normalize_term(field)
        for requirement in requirements
        for field in requirement.fields_of_study
        if normalize_term(field)
    }
    candidate_fields = {normalize_term(item.field_of_study or "") for item in cv.education}
    level_score = 100.0 if required_rank == 0 or candidate_rank >= required_rank else candidate_rank / required_rank * 100
    field_score = 100.0 if not required_fields else (100.0 if required_fields & candidate_fields else 40.0)
    score = level_score * 0.7 + field_score * 0.3
    evidence = [item for education in cv.education for item in education.evidence]
    return score, "Đối chiếu bậc học và chuyên ngành bắt buộc trong JD.", evidence


def _degree_rank(value: str | None) -> int:
    normalized = normalize_term(value or "")
    return max((rank for label, rank in _DEGREE_RANKS.items() if label in normalized), default=0)


def _preferred_and_projects_score(
    cv: StructuredCV,
    jd: StructuredJD,
    preferred: list[SkillAssessment],
    candidate_skills: tuple[_CandidateSkill, ...],
) -> tuple[float, str, list[SourceEvidence]] | None:
    if preferred:
        score = _average_similarity(preferred)
        evidence = _assessment_evidence(preferred)
        return score, _coverage_explanation(preferred, "kỹ năng ưu tiên"), evidence
    keywords = [keyword for keyword in jd.keywords if normalize_term(keyword)]
    if not keywords:
        return None
    matches = []
    for keyword in keywords:
        _, best_score = _best_lexical_candidate(_prepare_lexical_term(keyword), candidate_skills)
        matches.append(best_score)
    evidence = [item for project in cv.projects for item in project.evidence]
    score = sum(matches) / len(matches) * 100
    return score, f"Đối chiếu {len(keywords)} keyword ưu tiên với kỹ năng và dự án trong CV.", evidence


def _score_state(score: float) -> str:
    if score >= 80:
        return "match"
    if score >= 50:
        return "warn"
    return "err"


def _strengths_and_gaps(
    required: list[SkillAssessment],
    preferred: list[SkillAssessment],
    criteria: list[CriterionAssessment],
) -> tuple[list[str], list[str]]:
    strengths = [f"Khớp kỹ năng: {item.requirement}" for item in [*required, *preferred] if item.matched]
    gaps = [f"Thiếu hoặc chưa đủ bằng chứng: {item.requirement}" for item in required if not item.matched]
    for criterion in criteria:
        if criterion.score >= 80 and criterion.key not in {"required_skills", "preferred_projects"}:
            strengths.append(f"{criterion.label}: {criterion.score:.0f}/100")
        elif criterion.score < 60 and criterion.key not in {"required_skills", "preferred_projects"}:
            gaps.append(f"{criterion.label}: {criterion.score:.0f}/100")
    return strengths[:8], gaps[:8]


def _recommendation(
    score: float,
    required: list[SkillAssessment],
) -> tuple[str, str]:
    missing_required = sum(not item.matched for item in required)
    if score >= 85 and missing_required == 0:
        return "tier-high", "STRONG_MATCH"
    if score >= 70:
        return "tier-potential", "INTERVIEW"
    if score >= 55:
        return "tier-potential", "REVIEW"
    return "tier-low", "NOT_RECOMMENDED"


def _overall_explanation(
    fit_score: float,
    criteria: list[CriterionAssessment],
    required: list[SkillAssessment],
) -> str:
    leading = max(criteria, key=lambda item: item.score)
    weakest = min(criteria, key=lambda item: item.score)
    missing = [item.requirement for item in required if not item.matched]
    missing_text = f" Thiếu kỹ năng bắt buộc: {', '.join(missing)}." if missing else " Đã phủ toàn bộ kỹ năng bắt buộc."
    return (
        f"Fit Score {fit_score:.2f}/100. Điểm mạnh nhất là {leading.label} ({leading.score:.1f}); "
        f"phần cần xác minh nhất là {weakest.label} ({weakest.score:.1f}).{missing_text}"
    )


SimilarityFunction = Callable[[str, str], float]
