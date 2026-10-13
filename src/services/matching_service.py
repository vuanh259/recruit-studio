from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache

from src.models.common import LanguageSkill, SourceEvidence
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
from src.services.cv_skill_recovery import recover_explicit_cv_skills
from src.services.evidence_validator import inspect_cv_security
from src.services.skill_matching_policy import (
    canonical_term,
    compatible_skills,
    normalize_term,
    reviewed_tool_support,
    select_skill_pairs,
    skill_identity,
    skill_profile,
)

SCORING_VERSION = "hybrid-fit-v13-language-test-certificates"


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


# Ordered by level; a text such as "Tốt nghiệp Đại học/Cao đẳng" takes the highest label it contains.
_DEGREE_RANKS = {
    "trung hoc": 1,          # THPT / trung học phổ thông
    "high school": 1,
    "trung cap": 2,          # vocational intermediate
    "cao dang": 3,
    "associate": 3,
    "dai hoc": 4,
    "university": 4,
    "cu nhan": 4,
    "bachelor": 4,
    "ky su": 4,
    "engineer": 4,
    "thac si": 5,
    "master": 5,
    "tien si": 6,
    "phd": 6,
    "doctor": 6,
}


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
    if not compatible_skills(left.normalized, right.normalized):
        return 0.0
    union = left.tokens | right.tokens
    jaccard = len(left.tokens & right.tokens) / len(union) if union else 0.0
    sequence = SequenceMatcher(None, left.normalized, right.normalized).ratio()
    containment = min(len(left.normalized), len(right.normalized)) / max(
        len(left.normalized), len(right.normalized)
    )
    if f" {left.normalized} " in f" {right.normalized} " or f" {right.normalized} " in f" {left.normalized} ":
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
    security = inspect_cv_security(cv)
    if security.status == "INJECTION":
        return MatchAnalysisResponse(
            security=security, scoring_version=SCORING_VERSION,
            fit_score=0, match_tier="INJECTION", recommendation="INJECTION",
            required_skills_coverage=0,
            explanation="INJECTION: CV có dấu hiệu chỉ dẫn độc hại hoặc nội dung bị che giấu. Điểm tự động bằng 0; không gửi CV tới LLM/embedding. Cần kiểm tra thủ công và tải lại CV sạch.",
            gaps=["INJECTION: " + ", ".join(security.reasons)],
        )
    from src.services.evidence_validator import require_safe_jd

    require_safe_jd(jd)
    cv = recover_explicit_cv_skills(cv)
    weights = weights or MatchWeights()
    candidate_index = _index_candidate_skills(_collect_candidate_skills(cv))
    overrides = semantic_overrides or {}

    required, preferred = _assess_skills(
        jd.required_skills, jd.preferred_skills, candidate_index, semantic_threshold, overrides,
    )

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

    preferred_score = _preferred_and_projects_score(cv, jd, preferred, candidate_index, required, semantic_threshold)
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

    credentials = _credential_score(cv, jd, semantic_threshold)
    if credentials is not None and weights.certifications > 0:
        score, explanation, evidence = credentials
        criteria_inputs.append(("certifications", "Chứng chỉ & ngoại ngữ", "certification", weights.certifications,
                                score, explanation, evidence))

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


def _add_candidate(collected: dict[str, _CandidateSkill], name: str,
                   evidence: list[SourceEvidence] | None = None) -> None:
    term = _prepare_lexical_term(name)
    if not term.normalized:
        return
    identity = skill_identity(name)
    existing = collected.get(identity)
    combined = tuple(evidence or ())
    if existing and not combined:
        return
    if existing:
        unique = {item.model_dump_json(): item for item in [*existing.evidence, *combined]}
        combined = tuple(unique.values())
    collected[identity] = _CandidateSkill(
        name=existing.name if existing else name,
        term=existing.term if existing else term,
        evidence=combined,
    )


def _evidence_mentioning(evidence: list[SourceEvidence], name: str) -> list[SourceEvidence]:
    """Keep only the quotes that actually name the technology, never a company header or unrelated line."""
    term = normalize_term(name)
    if not term:
        return []
    pattern = re.compile(rf"(?<![\w]){re.escape(term)}(?![\w])")
    return [item for item in evidence if pattern.search(normalize_term(item.text))]


def _add_certification(collected: dict[str, _CandidateSkill], certification) -> None:
    _add_candidate(collected, certification.name, certification.evidence)
    # Words that name a technology prove it: "AWS Certified Solutions Architect" proves AWS.
    for word in re.findall(r"[\w+#.]+", certification.name):
        if skill_profile(word).technologies:
            _add_candidate(collected, word, certification.evidence)


def _collect_candidate_skills(cv: StructuredCV) -> list[_CandidateSkill]:
    collected: dict[str, _CandidateSkill] = {}
    for skill in cv.skills:
        _add_candidate(collected, skill.normalized_name or skill.name, skill.evidence)
    for experience in cv.work_experience:
        for technology in experience.technologies:
            _add_candidate(collected, technology, _evidence_mentioning(experience.evidence, technology))
    for project in cv.projects:
        for technology in project.technologies:
            _add_candidate(collected, technology, _evidence_mentioning(project.evidence, technology))
    for certification in cv.certifications:
        _add_certification(collected, certification)
    return list(collected.values())


def candidate_skill_names(cv: StructuredCV) -> list[str]:
    """Every name the exact matcher can match, including certifications and their technologies."""
    return [item.name for item in _collect_candidate_skills(cv)]


def _collect_certification_candidates(cv: StructuredCV) -> list[_CandidateSkill]:
    collected: dict[str, _CandidateSkill] = {}
    for certification in cv.certifications:
        _add_certification(collected, certification)
    return list(collected.values())


def _index_candidate_skills(candidates: list[_CandidateSkill]) -> _CandidateSkillIndex:
    by_normalized: dict[str, _CandidateSkill] = {}
    by_canonical: dict[str, _CandidateSkill] = {}
    for candidate in candidates:
        by_normalized.setdefault(candidate.normalized, candidate)
        by_canonical.setdefault(candidate.canonical, candidate)
    return _CandidateSkillIndex(tuple(candidates), by_normalized, by_canonical)


def _assess_skills(
    required_skills: list[SkillRequirement],
    preferred_skills: list[SkillRequirement],
    candidates: _CandidateSkillIndex,
    semantic_threshold: float,
    overrides: dict[str, SemanticOverride],
) -> tuple[list[SkillAssessment], list[SkillAssessment]]:
    """Reserve direct matches before assigning any fuzzy/embedding match.

    Required criteria take precedence over identical preferred criteria. A
    canonical skill appears once, even when the parser emits multiple aliases.
    """
    entries = []
    seen_requirements = set()
    for required, requirements in ((True, required_skills), (False, preferred_skills)):
        for requirement in requirements:
            term = _prepare_lexical_term(requirement.normalized_name or requirement.name)
            if term.canonical and term.canonical not in seen_requirements:
                entries.append((requirement, required, term))
                seen_requirements.add(term.canonical)
    assessments: dict[int, SkillAssessment] = {}
    reserved = set()
    for i, (requirement, required, term) in enumerate(entries):
        exact = candidates.by_normalized.get(term.normalized)
        candidate = exact or candidates.by_canonical.get(term.canonical)
        if candidate:
            method = MatchMethod.EXACT if exact else MatchMethod.ALIAS
            assessments[i] = _skill_result(requirement, candidate, required, method, 1.0 if exact else 0.96)
            reserved.add(candidate.canonical)

    unresolved = [i for i in range(len(entries)) if i not in assessments]
    available = list(candidates.items)
    matrix = []
    for i in unresolved:
        requirement, _, term = entries[i]
        override = overrides.get(term.normalized) or overrides.get(normalize_term(requirement.name))
        scores = []
        for candidate in available:
            if candidate.canonical in reserved and not reviewed_tool_support(term.normalized, candidate.name):
                scores.append(0.0)
                continue
            score = _lexical_similarity(term, candidate.term)
            if reviewed_tool_support(term.normalized, candidate.name):
                score = max(score, 0.86)
            if (override and canonical_term(override.candidate_skill) == candidate.canonical
                    and compatible_skills(term.normalized, candidate.name)
                    and math.isfinite(override.similarity) and 0 <= override.similarity <= 1):
                score = max(score, override.similarity)
            scores.append(score)
        matrix.append(scores)
    selected = {}
    used_required = set()
    for is_required in (True, False):
        positions = [row for row, i in enumerate(unresolved) if entries[i][1] == is_required]
        group_matrix = [[score if is_required or j not in used_required else 0.0
                         for j, score in enumerate(matrix[row])] for row in positions]
        group_pairs = select_skill_pairs([entries[unresolved[row]][2].normalized for row in positions],
                                        [candidate.name for candidate in available], group_matrix, semantic_threshold)
        for group_row, pair in group_pairs.items():
            selected[positions[group_row]] = pair
            if is_required:
                used_required.add(pair.candidate_index)
    for row, i in enumerate(unresolved):
        requirement, required, _ = entries[i]
        pair = selected.get(row)
        if pair:
            assessment = _skill_result(
                requirement, available[pair.candidate_index], required, MatchMethod.SEMANTIC, pair.similarity,
            )
            assessment.match_reason = pair.reason
        else:
            assessment = SkillAssessment(
                requirement=requirement.name, required=required,
                similarity=round(max(0.0, max(matrix[row], default=0.0)), 3),
                evidence=requirement.evidence[:2],
                match_reason="Chưa có kỹ năng CV đáp ứng kiểm tra loại, ngưỡng, độ rõ ràng và khớp hai chiều; cần xác minh.",
            )
        assessments[i] = assessment
    ordered = [assessments[i] for i in range(len(entries))]
    return [item for item in ordered if item.required], [item for item in ordered if not item.required]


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
        match_reason="Khớp chính xác tên kỹ năng." if method == MatchMethod.EXACT else "Khớp alias đã được khai báo.",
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


_SENIORITY_WORDS = {"intern", "junior", "middle", "senior", "lead", "principal"}


def _experience_text(value: str) -> str:
    """Normalize reviewed role/domain wording without crossing specializations.

    "Developer", "kỹ sư" and "lập trình viên" are the same role as "Engineer".
    """
    text = normalize_term(value)
    for area in ("backend", "frontend"):
        text = re.sub(rf"\b{area}\s+(?:developer|engineer|development)\b", area + " development", text)
    return re.sub(r"\b(?:developer|ky su|lap trinh vien)\b", "engineer", text)


def _role_matches(role: str, text: str) -> bool:
    """A role matches when its wording appears, or when all its distinctive words appear with 'engineer'.

    "AI Engineer" matches "Kỹ sư AI/ML"; "NLP Engineer" does not match a sentence that lacks "engineer".
    """
    term = _experience_text(role)
    body = _experience_text(text)
    if term and term in body:
        return True
    words = [word for word in term.split() if word not in _SENIORITY_WORDS]
    tokens = set(re.findall(r"[a-z0-9+#.]+", body))
    return len(words) >= 2 and "engineer" in words and all(word in tokens for word in words)


def _entry_role_match(role: str, item) -> bool:
    """A role matches one work entry only inside a single line, never by words spread across the entry."""
    lines = [item.position, item.description, *item.responsibilities, *item.achievements]
    return any(_role_matches(role, line) for line in lines if line)


def _is_header_line(text: str) -> bool:
    """Titles such as 'AI Engineer (Middle) — Phòng ban …' or 'Company | Role' are not descriptions of work."""
    stripped = text.strip()
    return len(stripped) < 40 or any(mark in stripped for mark in (" — ", " – ", " | ", "Phòng ban", "phòng ban"))


def _role_evidence(evidence: list[SourceEvidence], role: str) -> list[SourceEvidence]:
    """Quotes that describe the role; descriptions come before titles."""
    matched = [item for item in evidence if _role_matches(role, item.text)]
    descriptions = [item for item in matched if not _is_header_line(item.text)]
    return descriptions or matched


def drop_company_lines(evidence: list[SourceEvidence], company: str | None) -> list[SourceEvidence]:
    """Remove quotes that are just the employer's name (e.g. a header line)."""
    name = normalize_term(company or "")
    if not name:
        return list(evidence)
    return [item for item in evidence if normalize_term(item.text) not in {name} and not (
        name in normalize_term(item.text) and len(normalize_term(item.text)) <= len(name) + 12)]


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
        _experience_text(value)
        for requirement in jd.experience_requirements
        for value in [*requirement.relevant_roles, *requirement.relevant_domains]
        if normalize_term(value)
    }
    work = [
        (_experience_text(" ".join(filter(None, [item.position, item.description, *item.responsibilities,
                                                   *item.achievements, *item.technologies]))), item.evidence, item.company)
        for item in cv.work_experience
    ]
    projects = [
        (_experience_text(" ".join(filter(None, [item.name, item.role, item.description,
                                                   *item.responsibilities, *item.outcomes,
                                                   *item.technologies]))), item.evidence)
        for item in cv.projects
    ]
    certificates = [
        (_experience_text(" ".join(filter(None, [item.name, item.issuer]))), item.evidence)
        for item in cv.certifications
    ]
    work_matched = [term for term in requested if any(_entry_role_match(term, item) for item in cv.work_experience)]
    project_matched = [term for term in requested if term not in work_matched
                       and any(_role_matches(term, text) for text, _ in projects)]
    certificate_matched = [term for term in requested if term not in work_matched and term not in project_matched
                           and any(_role_matches(term, text) for text, _ in certificates)]
    # Evidence must name the matched role; a company-name line is not proof of a role.
    relevant_evidence = []
    seen_quotes = set()
    for item in cv.work_experience:
        for term in work_matched:
            if not _entry_role_match(term, item):
                continue
            for source in _role_evidence(item.evidence, term)[:2]:
                if source.text not in seen_quotes:
                    seen_quotes.add(source.text)
                    relevant_evidence.append(source)
    relevant_evidence.extend(source for text, evidence in projects
                             if any(term in text for term in project_matched) for source in evidence)
    relevant_evidence.extend(source for text, evidence in certificates
                             if any(term in text for term in certificate_matched) for source in evidence)
    # A work-history quote is useful for review even when its role or domain
    # does not satisfy the JD; the score and explanation still record that gap.
    if not relevant_evidence:
        relevant_evidence = [source for _, evidence, company in work for source in drop_company_lines(evidence, company)]
    actual_years = cv.total_experience_years or 0.0
    if minimums:
        required_years = max(minimums)
        years_score = 100.0 if required_years == 0 else min(100.0, actual_years / required_years * 100)
    else:
        years_score = None
    if requested:
        relevance_score = (len(work_matched) + 0.65 * len(project_matched) + 0.5 * len(certificate_matched)) / len(requested) * 100
        if years_score is not None and any(item.minimum_years_relevant is not None for item in jd.experience_requirements):
            years_score = min(years_score, relevance_score)
        score = relevance_score if years_score is None else (0.4 * years_score + 0.6 * relevance_score if relevance_score else 0)
        explanation = (f"Khớp {len(work_matched)} yêu cầu qua kinh nghiệm làm việc, {len(project_matched)} qua dự án, "
                       f"{len(certificate_matched)} qua chứng chỉ, trên tổng {len(requested)} vai trò hoặc lĩnh vực liên quan")
        if years_score is not None:
            explanation += f"; CV ghi {actual_years:g}/{required_years:g} năm kinh nghiệm tổng, cần xác minh thời gian thực sự liên quan."
        else:
            explanation += "."
        return round(score, 2), explanation, relevant_evidence
    if years_score is not None:
        evidence = [source for _, sources in work for source in sources]
        return years_score, f"CV thể hiện {actual_years:g} năm so với yêu cầu tối thiểu {required_years:g} năm.", evidence
    return None


def _credential_score(
    cv: StructuredCV,
    jd: StructuredJD,
    semantic_threshold: float,
) -> tuple[float, str, list[SourceEvidence]] | None:
    """Score required certifications and languages together; each required item is one unit."""
    required_certs = [item for item in jd.certification_requirements if item.required]
    required_langs = [item for item in jd.language_requirements if item.required]
    if not required_certs and not required_langs:
        return None
    scores, notes, evidence = [], [], []
    if required_certs:
        requirements = [SkillRequirement(name=item.name, evidence=item.evidence) for item in required_certs]
        candidates = _index_candidate_skills(_collect_certification_candidates(cv))
        assessments, _ = _assess_skills(requirements, [], candidates, semantic_threshold, {})
        scores.extend(item.similarity * 100 if item.matched else 0.0 for item in assessments)
        evidence.extend(_assessment_evidence(assessments))
        notes.append(f"khớp {sum(item.matched for item in assessments)}/{len(required_certs)} chứng chỉ")
    if required_langs:
        found = {}
        # A language test listed under certifications (e.g. "IELTS 6.5") is still evidence of that language.
        for item in [*cv.languages, *_language_test_candidates(cv)]:
            found.setdefault(_language_key(item.name), item)
        matched = 0
        for requirement in required_langs:
            candidate = found.get(_language_key(requirement.name))
            if candidate is None:
                scores.append(0.0)
                notes.append(f"{requirement.name}: CV chưa ghi nhận")
                continue
            matched += 1
            evidence.extend(candidate.evidence)
            needed = _language_level(requirement.proficiency)
            actual = _language_level(candidate.proficiency)
            if needed is None:
                scores.append(100.0)
                if requirement.proficiency:
                    notes.append(f"{requirement.name}: mức '{requirement.proficiency}' chưa đối chiếu được, chỉ chấm có/không")
            elif actual is None:
                scores.append(60.0)
                notes.append(f"{requirement.name}: CV chưa ghi mức, cần xác minh")
            else:
                scores.append(min(100.0, actual / needed * 100))
        notes.append(f"khớp {matched}/{len(required_langs)} ngoại ngữ")
    explanation = "; ".join(notes) + "."
    return round(sum(scores) / len(scores), 2), explanation, evidence


_LANGUAGE_ALIASES = {
    "english": ("english", "tieng anh", "anh van", "anh"),
    "japanese": ("japanese", "tieng nhat", "nhat"),
    "chinese": ("chinese", "mandarin", "tieng trung", "trung quoc", "trung"),
    "korean": ("korean", "tieng han", "han quoc", "han"),
    "french": ("french", "tieng phap", "phap"),
    "german": ("german", "tieng duc", "duc"),
}
# Ordered from highest level; keywords are matched on normalized text (accents removed).
_LANGUAGE_LEVELS = (
    (5, ("native", "mother tongue", "ban ngu")),
    (4, ("fluent", "proficient", "thanh thao", "c1", "c2")),
    (3, ("advanced", "professional", "business", "nang cao", "b2")),
    (2, ("intermediate", "trung cap", "giao tiep", "kha", "b1")),
    (1, ("basic", "elementary", "beginner", "co ban", "a1", "a2")),
)


# Language tests recognised by name; a score is read from the certificate text itself.
_LANGUAGE_TESTS = (
    ("english", ("ielts", "toeic", "toefl", "pte")),
    ("japanese", ("jlpt",)),
    ("chinese", ("hsk",)),
    ("korean", ("topik",)),
    ("french", ("delf", "dalf", "tcf")),
    ("german", ("goethe", "testdaf")),
)


def _language_test_candidates(cv: StructuredCV) -> list[LanguageSkill]:
    candidates = []
    for item in cv.certifications:
        text = normalize_term(item.name)
        for language, tests in _LANGUAGE_TESTS:
            if any(re.search(rf"\b{test}\b", text) for test in tests):
                candidates.append(LanguageSkill(name=language, proficiency=item.name, evidence=item.evidence))
                break
    return candidates


def _language_key(name: str) -> str:
    value = normalize_term(name)
    for canonical, aliases in _LANGUAGE_ALIASES.items():
        if value in aliases:
            return canonical
    return value


def _language_level(value: str | None) -> int | None:
    text = normalize_term(value or "")
    if not text:
        return None
    # An IELTS band is a concrete level: "tương đương IELTS 6.0" means advanced.
    band = re.search(r"ielts\s*(\d+(?:\.\d+)?)", text)
    if band:
        score = float(band.group(1))
        return 5 if score >= 8 else 4 if score >= 7 else 3 if score >= 6 else 2 if score >= 5 else 1
    for rank, keywords in _LANGUAGE_LEVELS:
        if any(re.search(r"\b" + re.escape(keyword) + r"\b", text) for keyword in keywords):
            return rank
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
    # A degree can explicitly contain the field even if the parser leaves the
    # separate field empty (e.g. Bachelor of Computer Science).
    for education in cv.education:
        degree = normalize_term(education.degree or "")
        if _degree_rank(education.degree):
            candidate_fields.update(field for field in required_fields
                                    if re.search(r"\b" + re.escape(field) + r"\b", degree))
    field_score = 100.0 if not required_fields else (100.0 if required_fields & candidate_fields else 40.0)
    if required_rank == 0 and any(item.minimum_level for item in requirements):
        # The JD names a level we cannot read (e.g. a certificate line): never award it as a pass.
        if not required_fields:
            return None
        score = field_score
    else:
        level_score = 100.0 if required_rank == 0 or candidate_rank >= required_rank else candidate_rank / required_rank * 100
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
    candidate_skills: _CandidateSkillIndex,
    required: list[SkillAssessment],
    semantic_threshold: float,
) -> tuple[float, str, list[SourceEvidence]] | None:
    if preferred:
        score = _average_similarity(preferred)
        evidence = _assessment_evidence(preferred)
        return score, _coverage_explanation(preferred, "kỹ năng ưu tiên"), evidence
    required_names = {canonical_term(item.requirement) for item in required}
    keywords = [keyword for keyword in jd.keywords
                if normalize_term(keyword) and canonical_term(keyword) not in required_names]
    if not keywords:
        return None
    reserved = {canonical_term(item.candidate_skill) for item in required if item.matched and item.candidate_skill}
    available = _index_candidate_skills([item for item in candidate_skills.items if item.canonical not in reserved])
    matches, _ = _assess_skills(
        [SkillRequirement(name=keyword) for keyword in keywords], [], available, semantic_threshold, {},
    )
    evidence = _assessment_evidence(matches)
    score = _average_similarity(matches)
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
        return "tier-interview", "INTERVIEW"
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
    missing_text = f" Chưa đủ bằng chứng cho kỹ năng bắt buộc: {', '.join(missing)}; cần HR xác minh." if missing else " Đã phủ toàn bộ kỹ năng bắt buộc."
    return (
        f"Fit Score {fit_score:.2f}/100. Điểm mạnh nhất là {leading.label} ({leading.score:.1f}); "
        f"phần cần xác minh nhất là {weakest.label} ({weakest.score:.1f}).{missing_text}"
    )


SimilarityFunction = Callable[[str, str], float]
