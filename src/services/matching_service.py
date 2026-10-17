from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from difflib import SequenceMatcher
from functools import lru_cache

from src.models.common import LanguageSkill, SourceEvidence
from src.models.cv import Certification, CVSkill, StructuredCV, WorkExperience
from src.models.document import DocumentSecurity
from src.models.jd import EducationRequirement, ExperienceRequirement, SkillRequirement, StructuredJD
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
from src.services.cv_skill_recovery import explicit_skill_names, recover_explicit_cv_skills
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
from src.services.text_normalizer import (
    normalize_certification_name,
    normalize_skill_name,
    normalize_structured_jd,
    skill_requirement_options,
)

SCORING_VERSION = "hybrid-fit-v23-unified-capability-evidence"


@dataclass(frozen=True)
class _CriterionScore:
    score: float
    explanation: str
    evidence: list[SourceEvidence]
    unknown: bool = False
    maximum: float | None = None

    def __iter__(self):
        return iter((self.score, self.explanation, self.evidence))


class MatchingInputError(ValueError):
    pass


@dataclass(frozen=True)
class SemanticOverride:
    candidate_skill: str
    similarity: float
    candidate_scores: dict[str, float] = field(default_factory=dict)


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
    years: float | None = None
    proficiency: str | None = None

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


@dataclass(frozen=True)
class _AnalysisOptions:
    weights: MatchWeights | None
    threshold: float
    overrides: dict[str, SemanticOverride] | None


@dataclass(frozen=True)
class _AnalysisContext:
    cv: StructuredCV
    jd: StructuredJD
    weights: MatchWeights
    candidates: _CandidateSkillIndex
    required: list[SkillAssessment]
    preferred: list[SkillAssessment]
    threshold: float


@dataclass(frozen=True)
class _ScoringPart:
    key: str
    label: str
    category: str
    weight: float
    result: _CriterionScore


def analyze_match(
    cv: StructuredCV,
    jd: StructuredJD,
    weights: MatchWeights | None = None,
    semantic_threshold: float = 0.76,
    semantic_overrides: dict[str, SemanticOverride] | None = None,
) -> MatchAnalysisResponse:
    """Produce deterministic professional scores while retaining the public call contract."""
    security = inspect_cv_security(cv)
    if security.status == "INJECTION":
        return _injected_analysis(security)
    context = _analysis_context(cv, jd, _AnalysisOptions(weights, semantic_threshold, semantic_overrides))
    return _finish_analysis(context, _scoring_parts(context))


def _injected_analysis(security: DocumentSecurity) -> MatchAnalysisResponse:
    """Keep the local zero-score quarantine ahead of matching and provider work."""
    return MatchAnalysisResponse(
        security=security, scoring_version=SCORING_VERSION, fit_score=0,
        match_tier="INJECTION", recommendation="INJECTION", required_skills_coverage=0,
        explanation="INJECTION: CV có dấu hiệu chỉ dẫn độc hại hoặc nội dung bị che giấu. Điểm tự động bằng 0; không gửi CV tới LLM/embedding. Cần kiểm tra thủ công và tải lại CV sạch.",
        gaps=["INJECTION: " + ", ".join(security.reasons)],
    )


def _analysis_context(cv: StructuredCV, jd: StructuredJD, options: _AnalysisOptions) -> _AnalysisContext:
    """Validate the JD and assign skills before applying professional weights."""
    from src.services.evidence_validator import require_safe_jd

    require_safe_jd(jd)
    try:
        jd = normalize_structured_jd(jd)
    except ValueError as exc:
        raise MatchingInputError(str(exc)) from exc
    cv = recover_explicit_cv_skills(cv)
    candidates = _index_candidate_skills(_collect_candidate_skills(cv))
    required, preferred = _assess_skills(
        jd.required_skills, jd.preferred_skills, candidates, options.threshold, options.overrides or {},
    )
    return _AnalysisContext(cv, jd, (options.weights or MatchWeights()).for_scoring(),
                            candidates, required, preferred, options.threshold)


def _skill_criterion(items: list[SkillAssessment], label: str) -> _CriterionScore | None:
    """Preserve skill coverage and optimistic bounds without treating unknown as passed."""
    if not items:
        return None
    return _CriterionScore(_average_similarity(items), _coverage_explanation(items, label),
                           _assessment_evidence(items),
                           any(item.qualification_status == "unknown" for item in items),
                           _average_similarity(items, optimistic=True))


def _preferred_criterion(context: _AnalysisContext) -> _CriterionScore | None:
    """Keep the existing preferred-skill/project score and its qualification bounds."""
    value = _preferred_and_projects_score(context.preferred)
    if value is None:
        return None
    return _CriterionScore(*value,
                           unknown=any(item.qualification_status == "unknown" for item in context.preferred),
                           maximum=_average_similarity(context.preferred, optimistic=True)
                           if context.preferred else value[0])


def _scoring_parts(context: _AnalysisContext) -> list[_ScoringPart]:
    """Build five independent groups, omitting absent or zero-weight requirements."""
    cv, jd = context.cv, context.jd
    records = [
        ("required_skills", "Kỹ năng bắt buộc", "skills", _skill_criterion(context.required, "kỹ năng bắt buộc")),
        ("relevant_experience", "Kinh nghiệm liên quan", "experience", _experience_score(cv, jd)),
        ("education", "Học vấn", "education", _education_score(cv, jd)),
        ("preferred_projects", "Kỹ năng ưu tiên và dự án", "preferred", _preferred_criterion(context)),
        ("certifications", "Chứng chỉ & ngoại ngữ", "certification", _credential_score(cv, jd, context.threshold)),
    ]
    return [_ScoringPart(key, label, category, getattr(context.weights, key), result)
            for key, label, category, result in records
            if result is not None and getattr(context.weights, key) > 0]


def _criterion_views(parts: list[_ScoringPart]) -> list[CriterionAssessment]:
    """Expose normalized contributions and independent uncertainty per group."""
    total = sum(part.weight for part in parts)
    return [CriterionAssessment(
        key=part.key, label=part.label, category=part.category, weight=round(part.weight / total, 4),
        score=round(part.result.score, 2),
        state="unknown" if part.result.unknown else _score_state(part.result.score),
        explanation=part.result.explanation, evidence=part.result.evidence[:5], reason_source="deterministic",
        score_maximum=round(part.result.maximum if part.result.maximum is not None else part.result.score, 2),
    ) for part in parts]


def _finish_analysis(context: _AnalysisContext, parts: list[_ScoringPart]) -> MatchAnalysisResponse:
    """Sum grounded contributions; a new rubric must not erase uncertainty or hard gates."""
    if not parts:
        raise MatchingInputError("JD does not contain any scoreable requirement")
    total = sum(part.weight for part in parts)
    fit = round(max(0.0, min(100.0, sum(part.weight / total * part.result.score for part in parts))), 2)
    maximum = round(sum(part.weight / total * (part.result.maximum if part.result.maximum is not None
                                              else part.result.score) for part in parts), 2)
    unknown = any(part.result.unknown for part in parts)
    criteria = _criterion_views(parts)
    strengths, gaps = _strengths_and_gaps(context.required, context.preferred, criteria)
    tier, recommendation = _recommendation(fit, context.required)
    if (unknown and maximum >= 55) or any(item.hard_required and (
        not item.matched or item.qualification_status != "supported") for item in context.required
    ):
        tier, recommendation = "tier-potential", "REVIEW"
    summary = dict(fit_score=fit, score_maximum=min(100.0, max(fit, maximum)),
                   score_status="preliminary" if unknown else "complete", match_tier=tier,
                   recommendation=recommendation, strengths=strengths, gaps=gaps)
    return _analysis_response(context, criteria, summary)


def _analysis_response(
    context: _AnalysisContext, criteria: list[CriterionAssessment], summary: dict,
) -> MatchAnalysisResponse:
    """Assemble the unchanged API response and deterministic interview suggestions."""
    coverage = _average_similarity(context.required) if context.required else 100.0
    return MatchAnalysisResponse(
        **summary, scoring_version=SCORING_VERSION, required_skills_coverage=round(coverage, 2),
        skill_assessments=[*context.required, *context.preferred], criteria=criteria,
        explanation=_overall_explanation(summary["fit_score"], criteria, context.required),
        interview_questions=build_interview_questions(summary["gaps"], summary["strengths"]),
        seniority_level=context.jd.seniority_level, review_policy="weighted-contribution",
        narrative_warnings=list(context.cv.extraction_warnings),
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
        years=existing.years if existing else None,
        proficiency=existing.proficiency if existing else None,
    )


def _evidence_mentioning(evidence: list[SourceEvidence], name: str) -> list[SourceEvidence]:
    """Keep only the quotes that actually name the technology, never a company header or unrelated line."""
    term = normalize_term(name)
    if not term:
        return []
    pattern = re.compile(rf"(?<![\w]){re.escape(term)}(?![\w])")
    return [item for item in evidence if pattern.search(normalize_term(item.text))]


def _add_certification(collected: dict[str, _CandidateSkill], certification: Certification) -> None:
    """Index the original credential and its wrapper-free identity without changing source evidence."""
    _add_candidate(collected, certification.name, certification.evidence)
    _add_candidate(collected, normalize_certification_name(certification.name), certification.evidence)
    # Words that name a technology prove it: "AWS Certified Solutions Architect" proves AWS.
    for word in re.findall(r"[\w+#.]+", certification.name):
        if skill_profile(word).technologies:
            _add_candidate(collected, word, certification.evidence)


def _is_expanded_group(skill: CVSkill, atomic_names: set[str]) -> bool:
    """A safely expanded group must not hide its literal tools or supply their qualifications."""
    declared = {normalize_skill_name(name) for name in explicit_skill_names(skill.name)}
    return bool(declared and normalize_skill_name(skill.name) not in declared and declared <= atomic_names)


def _add_typed_candidate(collected: dict[str, _CandidateSkill], skill: CVSkill) -> None:
    """Merge independently declared qualifiers for one literal identity, preserving existing semantics."""
    from src.services.matching_facts import proficiency_rank

    _add_candidate(collected, skill.name, skill.evidence)
    identity = skill_identity(skill.name)
    if identity not in collected:
        return
    previous = collected[identity]
    years = [value for value in (previous.years, skill.years_experience) if value is not None]
    levels = [value for value in (previous.proficiency, skill.proficiency) if value]
    collected[identity] = replace(previous, years=max(years) if years else None,
        proficiency=max(levels, key=lambda value: proficiency_rank(value) or 0, default=None))


def _collect_candidate_skills(cv: StructuredCV) -> list[_CandidateSkill]:
    """Index recovered atomic claims; retain group text in the CV without double-counting it."""
    cv = recover_explicit_cv_skills(cv)
    collected: dict[str, _CandidateSkill] = {}
    atomic_names = {normalize_skill_name(skill.name) for skill in cv.skills if skill.evidence_status != "rejected"}
    for skill in cv.skills:
        if skill.evidence_status != "rejected" and not _is_expanded_group(skill, atomic_names):
            _add_typed_candidate(collected, skill)
    for experience in cv.work_experience:
        for technology in experience.technologies:
            _add_candidate(collected, technology, _evidence_mentioning(experience.evidence, technology))
    for project in cv.projects:
        for technology in project.technologies:
            _add_candidate(collected, technology, _evidence_mentioning(project.evidence, technology))
    for certification in cv.certifications:
        from src.services.matching_facts import is_current_certificate

        if is_current_certificate(certification):
            _add_certification(collected, certification)
    return list(collected.values())


def candidate_skill_names(cv: StructuredCV) -> list[str]:
    """Every name the exact matcher can match, including certifications and their technologies."""
    return [item.name for item in _collect_candidate_skills(cv)]


def _collect_certification_candidates(cv: StructuredCV) -> list[_CandidateSkill]:
    collected: dict[str, _CandidateSkill] = {}
    for certification in cv.certifications:
        from src.services.matching_facts import is_current_certificate

        if is_current_certificate(certification):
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
        for requirement in sorted(requirements, key=lambda item: -(item.minimum_years or 0)):
            terms = tuple(_prepare_lexical_term(name) for name in (requirement.alternatives or skill_requirement_options(requirement.name)))
            key = frozenset(term.canonical for term in terms)
            if key and key not in seen_requirements:
                entries.append((requirement, required, terms))
                seen_requirements.add(key)
    assessments: dict[int, SkillAssessment] = {}
    direct_choices = []
    for _, _, terms in entries:
        choices = {}
        for term in terms:
            exact = candidates.by_normalized.get(term.normalized)
            candidate = exact or candidates.by_canonical.get(term.canonical)
            if candidate:
                method = MatchMethod.EXACT if exact else MatchMethod.ALIAS
                previous = choices.get(candidate.canonical)
                if previous is None or method == MatchMethod.EXACT:
                    choices[candidate.canonical] = (candidate, method)
        choices = dict(sorted(choices.items(), key=lambda pair: (
            -_skill_qualification(entries[len(direct_choices)][0], pair[1][0], 1.0)[1],
            pair[1][1] != MatchMethod.EXACT, pair[0],
        )))
        direct_choices.append(choices)
    owners: dict[str, int] = {}

    def assign_direct(i: int, visited: set[str]) -> bool:
        for identity in direct_choices[i]:
            if identity in visited:
                continue
            visited.add(identity)
            previous = owners.get(identity)
            if previous is None or assign_direct(previous, visited):
                owners[identity] = i
                return True
        return False

    # Atomic requirements first; augmenting paths move flexible OR choices to
    # another exact option rather than using one CV skill for two requirements.
    for i in sorted(range(len(entries)), key=lambda i: (not entries[i][1], len(direct_choices[i]))):
        assign_direct(i, set())
    for identity, i in owners.items():
        requirement, required, _ = entries[i]
        candidate, method = direct_choices[i][identity]
        assessments[i] = _skill_result(requirement, candidate, required, method, 1.0 if method == MatchMethod.EXACT else 0.96)
    reserved = set(owners)

    unresolved = [i for i in range(len(entries)) if i not in assessments]
    available = list(candidates.items)
    matrix = []
    for i in unresolved:
        requirement, _, terms = entries[i]
        scores = []
        for candidate in available:
            if candidate.canonical in reserved and not any(reviewed_tool_support(term.normalized, candidate.name) for term in terms):
                scores.append(0.0)
                continue
            option_scores = []
            for term in terms:
                override = overrides.get(term.normalized)
                score = _lexical_similarity(term, candidate.term)
                score = max(score, _reviewed_capability_score(term.normalized, candidate.name))
                proposed = (override.candidate_scores.get(candidate.canonical,
                            override.similarity if canonical_term(override.candidate_skill) == candidate.canonical else 0.0)
                            if override else 0.0)
                if (override
                        and compatible_skills(term.normalized, candidate.name)
                        and math.isfinite(proposed) and 0 <= proposed <= 1):
                    score = max(score, proposed)
                option_scores.append(score)
            scores.append(max(option_scores, default=0.0))
        matrix.append(scores)
    selected = {}
    used_required = set()
    for is_required in (True, False):
        positions = [row for row, i in enumerate(unresolved) if entries[i][1] == is_required]
        group_matrix = [[score if is_required or j not in used_required else 0.0
                         for j, score in enumerate(matrix[row])] for row in positions]
        group_pairs = select_skill_pairs([entries[unresolved[row]][0].name for row in positions],
                                        [candidate.name for candidate in available], group_matrix, semantic_threshold,
                                        requirement_options=[[term.normalized for term in entries[unresolved[row]][2]]
                                                             for row in positions])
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
            assessment.match_reason = pair.reason + _skill_qualification(requirement, available[pair.candidate_index], pair.similarity)[2]
            if any(_reviewed_capability_score(term.normalized, available[pair.candidate_index].name) == 1 for term in entries[i][2]):
                assessment.match_reason = ("Công cụ CV chứng minh loại CSDL theo danh mục đã khai báo; "
                    "không coi các CSDL cụ thể là tương đương." +
                    _skill_qualification(requirement, available[pair.candidate_index], pair.similarity)[2])
        else:
            assessment = SkillAssessment(
                requirement=requirement.name, required=required,
                hard_required=requirement.hard_required,
                similarity=round(max(0.0, max(matrix[row], default=0.0)), 3),
                evidence=requirement.evidence[:2],
                match_reason="Chưa có kỹ năng CV đáp ứng kiểm tra loại, ngưỡng, độ rõ ràng và khớp hai chiều; cần xác minh.",
            )
        assessments[i] = assessment
    ordered = [assessments[i] for i in range(len(entries))]
    return [item for item in ordered if item.required], [item for item in ordered if not item.required]


def _reviewed_capability_score(requirement: str, candidate: str) -> float:
    """Known database membership is documentary proof, not cosine equivalence between products."""
    if not reviewed_tool_support(requirement, candidate):
        return 0.0
    return 1.0 if skill_profile(requirement).group == "database" else 0.95 if canonical_term(requirement) == "bug tracking" else 0.86


def _skill_result(
    requirement: SkillRequirement,
    candidate: _CandidateSkill,
    required: bool,
    method: MatchMethod,
    similarity: float,
) -> SkillAssessment:
    status, credit, note = _skill_qualification(requirement, candidate, similarity)
    return SkillAssessment(
        requirement=requirement.name,
        candidate_skill=candidate.name,
        required=required,
        matched=True,
        method=method,
        similarity=round(similarity, 3),
        evidence=list(candidate.evidence)[:3],
        match_reason=("Khớp chính xác tên kỹ năng." if method == MatchMethod.EXACT else "Khớp alias đã được khai báo.") + note,
        qualification_status=status, credit=credit, hard_required=requirement.hard_required,
    )


def _skill_qualification(requirement: SkillRequirement, candidate: _CandidateSkill, similarity: float) -> tuple:
    from src.services.matching_facts import proficiency_rank

    ratios, unknown = [1.0], False
    if requirement.minimum_years:
        if candidate.years is None:
            unknown = True
        else:
            ratios.append(min(1.0, candidate.years / requirement.minimum_years))
    if requirement.proficiency:
        needed, actual = proficiency_rank(requirement.proficiency), proficiency_rank(candidate.proficiency)
        if needed is None or actual is None:
            unknown = True
        else:
            ratios.append(min(1.0, actual / needed))
    if min(ratios) < 1:
        return "not_met", similarity * min(ratios), " Chưa đáp ứng đủ thời lượng hoặc trình độ được yêu cầu."
    if unknown:
        return "unknown", 0.0, " Chưa xác định thời lượng hoặc trình độ; cần xác minh, không coi là đã đáp ứng."
    return "supported", similarity, ""


def _average_similarity(assessments: list[SkillAssessment], *, optimistic: bool = False) -> float:
    if not assessments:
        return 100.0
    return round(
        sum((item.similarity if optimistic and item.qualification_status == "unknown" else
             item.credit if item.credit is not None else item.similarity) if item.matched else 0.0
            for item in assessments) / len(assessments) * 100,
        2,
    )


def _coverage_explanation(assessments: list[SkillAssessment], label: str) -> str:
    present = sum(item.matched for item in assessments)
    matches = sum(item.matched and item.qualification_status == "supported" for item in assessments)
    unknown = sum(item.qualification_status == "unknown" for item in assessments)
    return f"Ghi nhận {present}/{len(assessments)} {label}; đáp ứng đủ điều kiện {matches}/{len(assessments)}; {unknown} cần xác minh thời lượng/trình độ."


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
    # Keep the named technology attached to its specialization in one phrase.
    # Vietnamese task wording and English titles express the same scoped role.
    text = re.sub(
        r"\b(?:truc tiep )?(?:phat trien|lap trinh) (backend|frontend) "
        r"(?:bang|voi|su dung) ([a-z0-9+#.]+)\b",
        r"\2 \1 development", text,
    )
    text = re.sub(r"\b(?:phat trien|lap trinh) (backend|frontend)\b", r"\1 development", text)
    for area in ("backend", "frontend"):
        text = re.sub(rf"\b{area}\s+(?:developer|engineer|development)\b", area + " development", text)
    return re.sub(r"\b(?:developer|ky su|lap trinh vien)\b", "engineer", text)


def _role_matches(role: str, text: str) -> bool:
    """A role matches when its wording appears, or when all its distinctive words appear with 'engineer'.

    "AI Engineer" matches "Kỹ sư AI/ML"; "NLP Engineer" does not match a sentence that lacks "engineer".
    """
    term = _experience_text(role)
    body = _experience_text(text)
    if term and re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", body):
        return True
    words = [word for word in term.split() if word not in _SENIORITY_WORDS]
    tokens = set(re.findall(r"[a-z0-9+#.]+", body))
    return len(words) >= 2 and "engineer" in words and all(word in tokens for word in words)


def _entry_role_match(role: str, item: WorkExperience) -> bool:
    """A role matches one work entry only inside a single line, never by words spread across the entry."""
    lines = [item.position, item.description, *item.responsibilities, *item.achievements]
    return any(_role_matches(role, line) or _quality_work_scope(role, line) for line in lines if line)


def _quality_work_scope(role: str, text: str) -> bool:
    """Affirmative quality-engineering work can establish scope, never its duration or seniority."""
    if normalize_term(role) not in {"qa", "qc", "qa qc", "quality assurance", "quality control", "qa engineer"}:
        return False
    value = normalize_term(text)
    if re.search(r"\b(?:no|not|never|without|wish|want|hope|plan to|course|tutorial|khong|chua|mong muon)\b", value):
        return False
    from src.services.cv_skill_recovery import work_capability_names

    return "Automation Testing" in work_capability_names(text) or bool(re.search(
        r"\b(?:lead|led|manage|managed|coordinate)\b.{0,70}\b(?:manual testers|qa team|test strategy)\b|"
        r"\b(?:designed|executed|built|maintained)\b.{0,60}\bmanual test (?:plans|cases|suites)\b|"
        r"\b(?:kiem thu|kiem soat chat luong)\b.{0,50}\b(?:phan mem|ung dung)\b", value))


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


def _experience_score(cv: StructuredCV, jd: StructuredJD) -> _CriterionScore | None:
    """Keep each mandatory experience condition, including unresolved generic ones."""
    requirements = [item for item in jd.experience_requirements if item.required]
    if not requirements:
        return None
    outcomes = [_experience_requirement(cv, item) for item in requirements]
    return _CriterionScore(
        min(item.score for item in outcomes),
        " ".join(item.explanation for item in outcomes),
        list({item.model_dump_json(): item for result in outcomes for item in result.evidence}.values()),
        any(item.unknown for item in outcomes),
        min(item.maximum if item.maximum is not None else item.score for item in outcomes),
    )


def _experience_requirement(cv: StructuredCV, requirement: ExperienceRequirement) -> _CriterionScore:
    """Score explicit experience constraints, retaining unknown when scope is absent."""
    terms = {_experience_text(value) for value in [*requirement.relevant_roles, *requirement.relevant_domains]
             if normalize_term(value)}
    if not terms and requirement.minimum_years_total is None and requirement.minimum_years_relevant is None:
        return _CriterionScore(0, _experience_explanation(cv, requirement, (terms, [], 0, [])),
                               [], True, 100)
    work = [item for item in cv.work_experience
            if (not requirement.relevant_roles or any(_entry_role_match(role, item) for role in requirement.relevant_roles))
            and (not requirement.relevant_domains or any(_entry_role_match(domain, item) for domain in requirement.relevant_domains))]
    matched = {term for term in terms if any(_entry_role_match(term, item) for item in cv.work_experience)}
    project_terms = {term for term in terms - matched if any(_role_matches(term, " ".join(filter(None, [
        item.name, item.role, item.description, *item.responsibilities, *item.outcomes,
    ]))) for item in cv.projects)}
    cert_terms = {term for term in terms - matched - project_terms
                  if any(_role_matches(term, item.name) for item in cv.certifications)}
    groups = [{_experience_text(value) for value in values if normalize_term(value)}
              for values in (requirement.relevant_roles, requirement.relevant_domains) if values]
    relevance = 100 * sum(1.0 if group & matched else .65 if group & project_terms else .5 if group & cert_terms else 0
                          for group in groups) / len(groups) if groups else 100.0
    evidence = [quote for item in (work or cv.work_experience)
                for quote in drop_company_lines(item.evidence, item.company)]
    evidence.sort(key=lambda quote: _is_header_line(quote.text))
    evidence += [quote for item in cv.projects for quote in item.evidence] if project_terms else []
    evidence += [quote for item in cv.certifications for quote in item.evidence] if cert_terms else []
    return _experience_duration_score(cv, requirement, (terms, work, relevance, evidence))


def _experience_durations(cv: StructuredCV, context: tuple) -> tuple[float | None, float | None, bool, bool]:
    """Use dated related work for tenure; a declared total never establishes scoped duration."""
    from src.services.matching_facts import timeline_years

    terms, work, _, _ = context
    dated_total = any(item.start_date or item.end_date for item in cv.work_experience)
    dated_related = any(item.start_date or item.end_date for item in work)
    total = timeline_years(cv.work_experience)
    total = cv.total_experience_years if total is None and not dated_total else total
    related = timeline_years(work) if terms else None
    return total, related, dated_total, dated_related


def _experience_years_text(value: float) -> str:
    """Display at most one decimal, without rounding any input used for scoring."""
    return f"{value:.1f}".removesuffix(".0")


def _experience_cv_summary(cv: StructuredCV, total: float | None) -> str:
    """Describe total tenure and declared roles without assigning that tenure to each role."""
    from src.services.matching_facts import complete_timeline

    roles = list(dict.fromkeys(item.position.strip() for item in cv.work_experience if item.position))
    roles_text = ", ".join(role[:100] for role in roles[:4]) + (", …" if len(roles) > 4 else "")
    if total is None:
        summary = (f"CV khai tổng {_experience_years_text(cv.total_experience_years)} năm kinh nghiệm; chưa đối chiếu được đủ mốc thời gian."
                   if cv.total_experience_years is not None else "Chưa xác định được tổng số năm kinh nghiệm từ dữ liệu CV.")
    elif not any(item.start_date or item.end_date for item in cv.work_experience):
        summary = f"CV khai tổng {_experience_years_text(total)} năm kinh nghiệm; chưa có đủ mốc thời gian để kiểm chứng."
    else:
        qualifier = "khoảng" if complete_timeline(cv.work_experience) else "tối thiểu"
        summary = f"Từ mốc thời gian CV, ghi nhận tổng {qualifier} {_experience_years_text(total)} năm kinh nghiệm."
    if roles_text:
        return summary + f"\nVai trò CV nêu: {roles_text}."
    return summary + (" CV có mô tả công việc nhưng chưa rõ chức danh." if cv.work_experience
                      else " Chưa có mục công việc để đối chiếu vai trò và chuyên môn.")


def _experience_scope_note(cv: StructuredCV, requirement: ExperienceRequirement, context: tuple) -> str:
    """Distinguish scope mismatch, partial support and an undefined JD without changing matches."""
    terms, work, relevance, _ = context
    labels = ["vai trò: " + ", ".join(requirement.relevant_roles)] if requirement.relevant_roles else []
    if requirement.relevant_domains:
        labels.append("lĩnh vực: " + ", ".join(requirement.relevant_domains))
    if not terms:
        if requirement.minimum_years_total is None:
            return "JD chưa xác định rõ phạm vi kinh nghiệm liên quan; không dùng tổng số năm để tự thay thế. Cần xác minh."
        return "JD yêu cầu thời lượng kinh nghiệm chung, không nêu vai trò/lĩnh vực cụ thể."
    scope = "JD yêu cầu " + "; ".join(labels) + ".\n"
    if work:
        if requirement.minimum_years_total is None and requirement.minimum_years_relevant is None:
            return scope + "Có mục công việc khớp phạm vi đối chiếu; JD không nêu số năm tối thiểu."
        return scope + "Có mục công việc khớp phạm vi đối chiếu; thời lượng được xét riêng bên dưới."
    note = ("Có bằng chứng khớp một phần, nhưng chưa có mục công việc xác nhận đầy đủ phạm vi này. "
            if relevance > 0 else "Chưa có bằng chứng công việc xác nhận phạm vi chuyên môn này. ")
    if cv.work_experience:
        note += "Tổng thời gian và trích dẫn công việc chỉ là thông tin tham khảo, không tự chứng minh kinh nghiệm JD yêu cầu."
    elif relevance > 0:
        note += "Thông tin dự án/chứng chỉ chưa đủ để xác nhận thời lượng kinh nghiệm công việc chính thức."
    else:
        note += "Thiếu dữ liệu để xác minh, không đồng nghĩa ứng viên không có kinh nghiệm này."
    return scope + note


def _experience_duration_note(value: tuple[float | None, float | None, str, bool]) -> str:
    """Explain a duration, preserving the distinction between a short and an incomplete timeline."""
    minimum, actual, label, incomplete = value
    if minimum is None:
        return ""
    if minimum == 0:
        return f"JD không đặt số năm tối thiểu cho kinh nghiệm {label} (0 năm)."
    if actual is None:
        return f"Yêu cầu {minimum:g} năm {label}; chưa xác định số năm {label} (không đồng nghĩa 0 năm), cần xác minh."
    detail = f"{_experience_years_text(actual)} năm {label} / yêu cầu {minimum:g} năm"
    if incomplete and actual < minimum:
        return "Đã xác định tối thiểu " + detail + "; mốc thời gian chưa đầy đủ nên chưa kết luận thiếu thời lượng."
    if actual < minimum:
        return "Theo dữ liệu CV, " + detail + ": thời lượng có căn cứ hiện chưa đạt yêu cầu."
    return "Theo dữ liệu CV, " + detail + ": đáp ứng mức thời lượng tối thiểu."


def _experience_explanation(cv: StructuredCV, requirement: ExperienceRequirement, context: tuple) -> str:
    """Format existing scoring facts only; never recompute matching or modify score inputs."""
    from src.services.matching_facts import complete_timeline

    _, work, _, _ = context
    total, related, dated_total, dated_related = _experience_durations(cv, context)
    notes = [_experience_cv_summary(cv, total), _experience_scope_note(cv, requirement, context)]
    for item in (
        (requirement.minimum_years_total, total, "tổng", dated_total and not complete_timeline(cv.work_experience)),
        (requirement.minimum_years_relevant, related, "liên quan", dated_related and not complete_timeline(work)),
    ):
        if note := _experience_duration_note(item):
            notes.append(note)
    if _summary_scope_claim(cv, requirement, work):
        notes.append("Summary có khai phạm vi liên quan nhưng chưa được mục công việc xác nhận; cần xác minh, không dùng tổng số năm làm số năm liên quan.")
    return "\n".join(notes[:2]) + (" " + " ".join(notes[2:]) if len(notes) > 2 else "")


def _summary_scope_claim(cv: StructuredCV, requirement: ExperienceRequirement, work: list) -> bool:
    """Recognize self-declared scope without inventing an employment or duration."""
    groups = [values for values in (requirement.relevant_roles, requirement.relevant_domains) if values]
    summary = cv.professional_summary or ""
    return bool(groups) and not work and all(
        any(_role_matches(value, summary) for value in values)
        or any(_entry_role_match(value, item) for value in values for item in cv.work_experience)
        for values in groups
    ) and any(_role_matches(value, summary) for values in groups for value in values)


def _experience_duration_score(cv: StructuredCV, requirement: ExperienceRequirement, context: tuple) -> _CriterionScore:
    """Do not substitute total tenure for unspecified relevant scope."""
    from src.services.matching_facts import complete_timeline

    terms, work, relevance, evidence = context
    total, related, dated_total, dated_related = _experience_durations(cv, context)
    ratios, upper, unknown = [], [], False
    for minimum, actual, label, incomplete in (
        (requirement.minimum_years_total, total, "tổng", dated_total and not complete_timeline(cv.work_experience)),
        (requirement.minimum_years_relevant, related, "liên quan", dated_related and not complete_timeline(work)),
    ):
        if minimum is None:
            continue
        uncertain = minimum > 0 and (actual is None or bool(incomplete and actual < minimum))
        unknown |= uncertain
        ratios.append(100.0 if minimum == 0 else min(100.0, (actual or 0) / minimum * 100))
        upper.append(100.0 if uncertain else ratios[-1])
    score = min(ratios) if ratios else relevance
    maximum = min(upper) if upper else relevance
    if ratios and terms:
        score = .4 * min(score, relevance) + .6 * relevance if relevance else 0.0
        maximum = .4 * min(maximum, relevance) + .6 * relevance if relevance else 0.0
    summary_scope = _summary_scope_claim(cv, requirement, work)
    if (terms and not cv.work_experience) or summary_scope:
        unknown = True
        maximum = .4 * (min(upper) if upper else 100.0) + .6 * 100.0 if ratios else 100.0
    if summary_scope:
        evidence = [SourceEvidence(text=cv.professional_summary, section="professional_summary"), *evidence]
    explanation = _experience_explanation(cv, requirement, context)
    return _CriterionScore(round(score, 2), explanation, evidence, unknown, round(maximum, 2))


def _credential_score(
    cv: StructuredCV, jd: StructuredJD, semantic_threshold: float,
) -> _CriterionScore | None:
    """Each required credential contributes once; use the strongest recorded language level."""
    required_certs = [item for item in jd.certification_requirements if item.required]
    required_langs = [item for item in jd.language_requirements if item.required]
    if not required_certs and not required_langs:
        return None
    scores, maxima, notes, evidence = [], [], [], []
    if required_certs:
        requirements = [SkillRequirement(name=normalize_certification_name(item.name), evidence=item.evidence)
                        for item in required_certs]
        candidates = _index_candidate_skills(_collect_certification_candidates(cv))
        assessments, _ = _assess_skills(requirements, [], candidates, semantic_threshold, {})
        scores.extend(item.similarity * 100 if item.matched else 0.0 for item in assessments)
        maxima.extend(scores)
        evidence.extend(_assessment_evidence(assessments))
        notes.append(f"khớp {sum(item.matched for item in assessments)}/{len(required_certs)} chứng chỉ còn hiệu lực")
    for requirement in required_langs:
        candidates = [item for item in [*cv.languages, *_language_test_candidates(cv)]
                      if _language_key(item.name) == _language_key(requirement.name)]
        score, maximum, note = _language_score(requirement, candidates)
        scores.append(score)
        maxima.append(maximum)
        notes.append(note)
        evidence.extend(quote for item in candidates for quote in item.evidence)
    return _CriterionScore(round(sum(scores) / len(scores), 2), "; ".join(notes) + ".", evidence,
                           scores != maxima, round(sum(maxima) / len(maxima), 2))


def _language_score(requirement, candidates: list[LanguageSkill]) -> tuple[float, float, str]:
    if not candidates:
        return 0.0, 100.0, f"{requirement.name}: chưa có dữ liệu, cần xác minh"
    if not requirement.proficiency:
        return 100.0, 100.0, f"{requirement.name}: có ghi nhận"
    needed = _language_level(requirement.proficiency)
    levels = [_language_level(item.proficiency) for item in candidates]
    actual = max((level for level in levels if level is not None), default=None)
    if needed is None or actual is None:
        return 0.0, 100.0, f"{requirement.name}: trình độ chưa đối chiếu được, cần xác minh"
    score = min(100.0, actual / needed * 100)
    maximum = 100.0 if None in levels else score
    return score, maximum, f"{requirement.name}: đối chiếu mức cao nhất đã ghi nhận"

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
    from src.services.matching_facts import is_current_certificate

    candidates = []
    for item in cv.certifications:
        if not is_current_certificate(item):
            continue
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


def _education_score(cv: StructuredCV, jd: StructuredJD) -> _CriterionScore | None:
    requirements = [item for item in jd.education_requirements if item.required]
    if not requirements:
        return None
    results = [_education_requirement(cv, item) for item in requirements]
    return _CriterionScore(
        min(item.score for item in results), "Đối chiếu bậc học và chuyên ngành trên cùng một bằng cấp.",
        [quote for item in cv.education for quote in item.evidence],
        any(item.unknown for item in results),
        min(item.maximum if item.maximum is not None else item.score for item in results),
    )


def _education_requirement(cv: StructuredCV, requirement: EducationRequirement) -> _CriterionScore:
    """Match degree and field on the same credential, using directed related-field rules only."""
    if not cv.education:
        return _CriterionScore(0, "Chưa có dữ liệu học vấn; cần xác minh.", [], True, 100)
    required_rank = _degree_rank(requirement.minimum_level)
    fields = {normalize_term(value) for value in requirement.fields_of_study}
    options = []
    for item in cv.education:
        rank = _degree_rank(item.degree)
        degree_text = normalize_term(item.degree or "")
        candidate_fields = {normalize_term(item.field_of_study or "")}
        if not item.field_of_study and (match := re.search(r"\b(?:of|in)\s+(.+)", degree_text)):
            candidate_fields.add(match[1])
        candidate_fields.update(field for field in fields if re.search(r"\b" + re.escape(field) + r"\b", degree_text))
        unknown = bool((requirement.minimum_level and (not required_rank or not rank))
                       or (fields and candidate_fields <= {""}))
        level = 100.0 if not requirement.minimum_level or (required_rank and rank >= required_rank) else (
            rank / required_rank * 100 if required_rank else 0)
        field = _education_field_score(candidate_fields, fields, requirement.evidence)
        score = level * .7 + field * .3
        # Absence/unknown is not a documented mismatch or automatic partial credit.
        if unknown:
            score = (level * .7 if rank and required_rank else 0.0)
        options.append(_CriterionScore(round(score, 2), "", item.evidence, unknown, 100.0 if unknown else score))
    best = max(options, key=lambda item: item.score)
    maximum = max(item.maximum if item.maximum is not None else item.score for item in options)
    return _CriterionScore(best.score, best.explanation, best.evidence, maximum > best.score, maximum)


_EDUCATION_FIELD_ALIASES = {
    "cntt": "information technology", "cong nghe thong tin": "information technology",
    "cs": "computer science", "khoa hoc may tinh": "computer science",
    "se": "software engineering", "ky thuat phan mem": "software engineering",
    "cong nghe phan mem": "software engineering", "tin hoc": "informatics",
}
_RELATED_EDUCATION_FIELDS = {
    "information technology": {"computer science", "software engineering", "software and systems engineering", "informatics"},
}


def _education_field_name(value: str) -> str:
    """Canonicalize exact bilingual field names, not degree levels or arbitrary related subjects."""
    normalized = normalize_term(value)
    return _EDUCATION_FIELD_ALIASES.get(normalized, normalized)


def _education_field_score(candidates: set[str], fields: set[str], evidence: list[SourceEvidence]) -> float:
    """Accept reviewed related subjects only when the JD explicitly permits related fields."""
    if not fields:
        return 100.0
    actual = {_education_field_name(value) for value in candidates}
    required = {_education_field_name(value) for value in fields}
    if actual & required:
        return 100.0
    source = normalize_term(" ".join([*fields, *(quote.text for quote in evidence)]))
    if re.search(r"\b(?:related|lien quan)\b", source) and any(
        actual & _RELATED_EDUCATION_FIELDS.get(field, set()) for field in required
    ):
        return 100.0
    return 0.0


def _degree_rank(value: str | None) -> int:
    normalized = normalize_term(value or "")
    return max((rank for label, rank in _DEGREE_RANKS.items() if label in normalized), default=0)


def _preferred_and_projects_score(preferred: list[SkillAssessment]) -> tuple[float, str, list[SourceEvidence]] | None:
    """Only explicit preferred requirements activate a weighted criterion; keywords are search metadata."""
    if not preferred:
        return None
    return (_average_similarity(preferred), _coverage_explanation(preferred, "kỹ năng ưu tiên"),
            _assessment_evidence(preferred))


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
    strengths = [f"Khớp kỹ năng: {item.requirement}" for item in [*required, *preferred]
                 if item.matched and item.qualification_status == "supported"]
    gaps = [f"Thiếu hoặc chưa đủ bằng chứng/điều kiện: {item.requirement}" for item in required
            if not item.matched or item.qualification_status != "supported"]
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
    missing_required = sum(not item.matched or item.qualification_status != "supported" for item in required)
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
    missing = [item.requirement for item in required if not item.matched or item.qualification_status != "supported"]
    missing_text = f" Chưa đủ bằng chứng cho kỹ năng bắt buộc: {', '.join(missing)}; cần HR xác minh." if missing else " Đã phủ toàn bộ kỹ năng bắt buộc."
    return (
        f"Fit Score {fit_score:.2f}/100. Điểm mạnh nhất là {leading.label} ({leading.score:.1f}); "
        f"phần cần xác minh nhất là {weakest.label} ({weakest.score:.1f}).{missing_text}"
    )


SimilarityFunction = Callable[[str, str], float]
