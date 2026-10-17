"""Independent, reviewable benchmark references; never call the product scorer."""
from __future__ import annotations

import math
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.models.matching import MatchAnalysisResponse, MatchWeights

CriterionKey = Literal[
    "required_skills", "relevant_experience", "education", "preferred_projects", "certifications",
]
REFERENCE_ALIASES = {("VueJS", "Vue.js"), ("JS", "JavaScript")}


class ReferenceModel(BaseModel):
    """Reject unknown reference fields rather than silently dropping annotations."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Review(ReferenceModel):
    """Human approval is separate from an AI-authored proposed answer."""

    status: Literal["pending", "approved"] = "pending"
    reviewer: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def approval_has_author(self) -> Self:
        if self.status == "approved" and not (
            self.reviewer and self.reviewer.strip() and self.notes and self.notes.strip()
        ):
            raise ValueError("Approval requires a human reviewer and review notes")
        return self


class SkillGroup(ReferenceModel):
    """One scoring unit; alternatives are OR, separate groups are AND."""

    name: str
    alternatives: list[str] = Field(min_length=1)
    required: bool = True
    assessment_names: list[str] = Field(default_factory=list, max_length=16)


class JDReference(ReferenceModel):
    """Shared structured JD plus semantics not expressible in its flat skill list."""

    jd_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    structured_jd: StructuredJD
    skill_groups: list[SkillGroup]
    decisions_to_review: list[str] = Field(min_length=1)
    review: Review = Field(default_factory=Review)

    @model_validator(mode="after")
    def groups_cover_atomic_requirements(self) -> Self:
        for required in (True, False):
            items = (self.structured_jd.required_skills if required
                     else self.structured_jd.preferred_skills)
            names = [name for item in items for name in (item.alternatives or [item.name])]
            grouped = [name for group in self.skill_groups if group.required == required
                       for name in group.alternatives]
            if len(set(names)) != len(names) or sorted(grouped) != sorted(names):
                raise ValueError("Skill groups must cover each atomic requirement exactly once")
        return self


class SkillExpectation(ReferenceModel):
    """A curated skill pairing, not a model's prediction or an inferred ability."""

    requirement: str
    required: bool
    candidate_skill: str | None = None
    method: Literal["exact", "alias", "documented", "none"] = "none"
    similarity: float = Field(default=0, ge=0, le=1)
    cv_quotes: list[str] = Field(default_factory=list)
    reason: str
    qualification_status: Literal["supported", "not_met", "unknown"] | None = None
    credit_minimum: float | None = Field(default=None, ge=0, le=1)
    credit_maximum: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def qualification_is_consistent(self) -> Self:
        """Separate named-skill presence from credit for a source-bound qualification."""
        bounds = (self.credit_minimum, self.credit_maximum)
        if self.qualification_status is None:
            if bounds != (None, None):
                raise ValueError("Credit bounds require an explicit qualification status")
            return self
        if any(value is None for value in bounds) or bounds[0] > bounds[1]:
            raise ValueError("Qualified skill requires ordered credit bounds")
        if self.method == "none" and bounds != (0, 0):
            raise ValueError("Absent skill cannot receive qualified credit")
        if self.qualification_status == "unknown" and (self.method == "none" or bounds[0] == bounds[1]):
            raise ValueError("Unknown qualification needs an evidenced skill and an open credit interval")
        if self.qualification_status == "unknown" and not self.reason.strip():
            raise ValueError("Unknown qualification requires a source-based explanation")
        if self.qualification_status != "unknown" and bounds[0] != bounds[1]:
            raise ValueError("Known qualification must have fixed credit")
        return self

    @model_validator(mode="after")
    def pairing_is_supported(self) -> Self:
        expected = {"exact": 1.0, "alias": 0.96, "documented": 1.0, "none": 0.0}[self.method]
        if self.similarity != expected:
            raise ValueError("Reference similarity must follow the declared matching policy")
        if self.method == "none" and (self.candidate_skill or self.cv_quotes):
            raise ValueError("Missing skills must not have invented candidates or evidence")
        if self.method != "none" and not (self.candidate_skill and self.cv_quotes):
            raise ValueError("Positive skill labels require a candidate and source quotes")
        pair = (self.requirement, self.candidate_skill)
        if self.method == "exact" and self.requirement.casefold() != self.candidate_skill.casefold():
            raise ValueError("Exact labels require identical skill names")
        if self.method == "alias" and pair not in REFERENCE_ALIASES:
            raise ValueError("Alias is not in the reviewed-proposal allowlist")
        if self.method == "documented" and pair != ("Databases", "MySQL"):
            raise ValueError("Unsupported generic concept pairing")
        return self


class CriterionExpectation(ReferenceModel):
    """Separate credited points/intervals from the explicit verification state."""

    key: CriterionKey
    score: float | None = Field(default=None, ge=0, le=100)
    state: Literal["match", "warn", "err", "unknown"] | None = None
    minimum: float = Field(ge=0, le=100)
    maximum: float = Field(ge=0, le=100)
    reason: str
    cv_quotes: list[str] = Field(default_factory=list)
    jd_quotes: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def interval_is_consistent(self) -> Self:
        """Keep numeric bounds valid; uncertainty can coexist with zero credited points."""
        if self.minimum > self.maximum:
            raise ValueError("Score interval is reversed")
        if self.score is not None and not self.minimum == self.maximum == self.score:
            raise ValueError("A point score must have a singleton interval")
        if self.score is None and self.minimum == self.maximum:
            raise ValueError("A singleton interval must have an explicit score")
        if self.state is not None and self.state != "unknown" and self.state != score_state(self.score):
            raise ValueError("A verified criterion state must agree with its numeric score band")
        if self.state == "unknown" and not self.reason.strip():
            raise ValueError("An unknown state requires a source-based uncertainty explanation")
        return self


class ScoreExpectation(ReferenceModel):
    """Technical fit under the proposed rubric, not a hiring decision."""

    fit_score: float | None = Field(default=None, ge=0, le=100)
    minimum: float = Field(ge=0, le=100)
    maximum: float = Field(ge=0, le=100)
    tolerance: float = Field(default=2, ge=0, le=10)
    normalized_weights: dict[CriterionKey, float]


class CaseReference(ReferenceModel):
    """Frozen proposed CV facts, matching answers and independently summed scores."""

    jd_id: str
    cv_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    structured_cv: StructuredCV
    skill_expectations: list[SkillExpectation]
    criterion_expectations: list[CriterionExpectation] = Field(min_length=1)
    expected_score: ScoreExpectation
    legacy_expected_relevant: bool | None = None
    notes: list[str] = Field(min_length=1)
    review: Review = Field(default_factory=Review)


class ReferenceMetadata(ReferenceModel):
    """Identify the source corpus and explicitly disclose proposal limitations."""

    schema_version: Literal["2.0", "3.0"] = "3.0"
    rubric_version: Literal["mvp40-documentary-reference-v2", "mvp40-five-group-v3"]
    created_on: str
    author: str
    source_dataset: str
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    production_scoring_version: str
    policy: list[str] = Field(min_length=1)
    limitations: list[str] = Field(min_length=1)


def expected_score(
    criteria: list[CriterionExpectation], weights: MatchWeights,
) -> ScoreExpectation:
    """Sum annotated criterion intervals; no parsing, fuzzy matching, AI or scorer calls."""
    keys = [item.key for item in criteria]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate reference criterion")
    active = {key: getattr(weights, key) for key in keys}
    total = sum(active.values())
    if total <= 0:
        raise ValueError("Reference criteria require a positive active weight")
    normalized = {key: value / total for key, value in active.items()}
    low = round(sum(item.minimum * normalized[item.key] for item in criteria), 2)
    high = round(sum(item.maximum * normalized[item.key] for item in criteria), 2)
    known = all(item.score is not None or normalized[item.key] == 0 for item in criteria)
    return ScoreExpectation(
        fit_score=low if known else None, minimum=low, maximum=high,
        normalized_weights=normalized,
    )


def skill_group_score(groups: list[SkillGroup], labels: list[SkillExpectation], alias_credit: float = .96) -> float:
    """Average one maximum per explicitly annotated OR group, not per alternative."""
    if not groups:
        raise ValueError("Cannot score an inapplicable skill group")
    scores = {item.requirement: alias_credit if item.method == "alias" else item.similarity for item in labels}
    return round(100 * sum(max(scores[name] for name in group.alternatives)
                           for group in groups) / len(groups), 2)


def skill_group_interval(groups: list[SkillGroup], labels: list[SkillExpectation], alias_credit: float = .96) -> tuple[float, float]:
    """Independently average maximum per OR unit, including documented qualification uncertainty."""
    if not groups:
        raise ValueError("Cannot score an inapplicable skill group")
    values = {}
    for item in labels:
        credit = alias_credit if item.method == "alias" else item.similarity
        values[item.requirement] = (item.credit_minimum if item.credit_minimum is not None else credit,
                                    item.credit_maximum if item.credit_maximum is not None else credit)
    return tuple(round(100 * sum(max(values[name][bound] for name in group.alternatives)
                                for group in groups) / len(groups), 2) for bound in (0, 1))


def score_state(score: float | None) -> str:
    """Use the documented criterion bands, preserving unknown values."""
    if score is None:
        return "unknown"
    return "match" if score >= 80 else "warn" if score >= 50 else "err"


def criterion_states(criteria: list[CriterionExpectation]) -> dict[str, str]:
    """Prefer explicit verification labels; retain legacy interval omission for old snapshots."""
    return {item.key: item.state if item.state is not None else score_state(item.score)
            for item in criteria if item.state is not None or item.score is not None}


def technical_label(score: ScoreExpectation, threshold: float) -> bool | None:
    """Only label technical relevance when the whole expected interval agrees."""
    if score.minimum >= threshold:
        return True
    return False if score.maximum < threshold else None


class ReferenceScoring(ReferenceModel):
    """Bundle rubric choices so validation keeps the three-argument contract."""

    weights: MatchWeights
    modern: bool = True


def validate_reference(reference: CaseReference, jd: JDReference, weights: MatchWeights | ReferenceScoring) -> None:
    """Check all curated labels, one-to-one assignments and independent score arithmetic."""
    policy = weights if isinstance(weights, ReferenceScoring) else ReferenceScoring(weights=weights)
    weights, modern = policy.weights, policy.modern
    _validate_skill_pairings(reference, jd)
    labels = reference.skill_expectations
    by_key = {item.key: item for item in reference.criterion_expectations}
    if set(by_key) != _applicable_criteria(jd, modern=modern):
        raise ValueError("Reference criteria must cover exactly the applicable JD groups")
    for required, key in ((True, "required_skills"), (False, "preferred_projects")):
        groups = [group for group in jd.skill_groups if group.required == required]
        if groups:
            _validate_skill_interval(by_key.get(key), (groups, labels), 1 if modern else .96)
    calculated = expected_score(reference.criterion_expectations, weights)
    actual = reference.expected_score.model_copy(update={"tolerance": calculated.tolerance})
    if actual != calculated:
        raise ValueError("Expected total score does not agree with independent arithmetic")


def _validate_skill_interval(criterion: CriterionExpectation | None, data: tuple, alias_credit: float) -> None:
    """Reject references whose credited score/bounds disagree with source-annotated skill units."""
    groups, labels = data
    low, high = skill_group_interval(groups, labels, alias_credit)
    point = low if low == high else None
    if criterion is None or (criterion.score, criterion.minimum, criterion.maximum) != (point, low, high):
        raise ValueError("Skill criterion does not agree with the annotated group arithmetic")
    if low != high and criterion.state != "unknown":
        raise ValueError("Unresolved skill qualifications require an unknown criterion state")


def _applicable_criteria(reference: JDReference, *, modern: bool = True) -> set[str]:
    jd = reference.structured_jd
    applicability = {
        "required_skills": bool(jd.required_skills),
        "preferred_projects": bool(jd.preferred_skills),
        "relevant_experience": any(item.minimum_years_total is not None
                                   or item.minimum_years_relevant is not None
                                   or item.relevant_roles or item.relevant_domains
                                   for item in jd.experience_requirements),
        "education": any(item.required for item in jd.education_requirements),
        "certifications": any(item.required for item in jd.certification_requirements)
        or any(item.required for item in jd.language_requirements),
    }
    if modern:
        applicability["relevant_experience"] = any(item.required for item in jd.experience_requirements)
    return {key for key, applies in applicability.items() if applies}


def _validate_skill_pairings(reference: CaseReference, jd: JDReference) -> None:
    """Check source-backed one-to-one identities and their independently annotated conditions."""
    requirements = {name: required for required, items in (
        (True, jd.structured_jd.required_skills), (False, jd.structured_jd.preferred_skills),
    ) for item in items for name in (item.alternatives or [item.name])}
    labels = reference.skill_expectations
    if len(labels) != len(requirements) or {item.requirement for item in labels} != requirements.keys():
        raise ValueError("Reference labels must cover all JD skills exactly once")
    used = [item.candidate_skill.casefold() for item in labels if item.candidate_skill]
    if len(set(used)) != len(used):
        raise ValueError("A CV skill cannot satisfy multiple reference requirements")
    candidates = {item.name: item for item in reference.structured_cv.skills}
    for label in labels:
        _validate_skill_qualification(label, jd)
        if label.required != requirements[label.requirement]:
            raise ValueError("Required/preferred label differs from the JD reference")
        if label.candidate_skill and label.candidate_skill not in candidates:
            raise ValueError("Reference candidate does not exist in the structured CV")
        if label.candidate_skill:
            sources = {item.text for item in candidates[label.candidate_skill].evidence}
            if not set(label.cv_quotes) <= sources:
                raise ValueError("Pairing quotes do not support the selected candidate skill")


def _validate_skill_qualification(label: SkillExpectation, jd: JDReference) -> None:
    """Allow qualification intervals only for a condition explicitly represented in the JD."""
    if label.qualification_status is None:
        return
    items = jd.structured_jd.required_skills if label.required else jd.structured_jd.preferred_skills
    requirement = next(item for item in items if label.requirement in (item.alternatives or [item.name]))
    if label.qualification_status == "unknown" and not (requirement.minimum_years or requirement.proficiency):
        raise ValueError("Unknown skill qualification requires a JD years/level condition")


def validate_source_quotes(value: object, source: str) -> None:
    """Recursively check exact source membership (normalizing whitespace only)."""
    if isinstance(value, BaseModel):
        validate_source_quotes(value.model_dump(), source)
    elif isinstance(value, dict):
        for key, child in value.items():
            if key == "evidence":
                for evidence in child:
                    _check_quote(evidence["text"], source)
            else:
                validate_source_quotes(child, source)
    elif isinstance(value, list):
        for child in value:
            validate_source_quotes(child, source)


def _check_quote(quote: str, source: str) -> None:
    if not quote.strip() or " ".join(quote.split()) not in " ".join(source.split()):
        raise ValueError(f"Reference quote is not present in its source: {quote[:100]!r}")


def validate_pair_sources(reference: CaseReference, jd_text: str, cv_text: str) -> None:
    """Validate the CV hash and separate CV/JD evidence without interchanging sources."""
    from hashlib import sha256

    if sha256(cv_text.encode()).hexdigest() != reference.cv_sha256:
        raise ValueError("Reference CV hash does not match its source text")
    validate_source_quotes(reference.structured_cv, cv_text)
    for item in reference.skill_expectations:
        for quote in item.cv_quotes:
            _check_quote(quote, cv_text)
    for item in reference.criterion_expectations:
        for quote in item.cv_quotes:
            _check_quote(quote, cv_text)
        for quote in item.jd_quotes:
            _check_quote(quote, jd_text)


def _within_tolerance(error: float | None, tolerance: float) -> bool | None:
    """Avoid binary-float rejection exactly at a decimal tolerance boundary."""
    if error is None:
        return None
    return error <= tolerance or math.isclose(error, tolerance, rel_tol=0, abs_tol=1e-9)


def reference_metrics(
    result: MatchAnalysisResponse, reference: CaseReference | None,
) -> dict[str, object]:
    """Report point error separately from interval compatibility and missing criteria."""
    if reference is None:
        return {}
    target = reference.expected_score
    error = abs(result.fit_score - target.fit_score) if target.fit_score is not None else None
    predictions = {}
    for item in result.criteria:
        predictions.setdefault(item.key, []).append(item.score)
    errors = {item.key: abs(predictions[item.key][0] - item.score)
              for item in reference.criterion_expectations
              if item.score is not None and len(predictions.get(item.key, [])) == 1}
    return {
        "reference_review_status": reference.review.status,
        "expected_fit_score": target.fit_score,
        "expected_score_minimum": target.minimum, "expected_score_maximum": target.maximum,
        "score_absolute_error": round(error, 4) if error is not None else None,
        "score_within_tolerance": _within_tolerance(error, target.tolerance),
        "score_in_reference_interval": target.minimum - target.tolerance <= result.fit_score
        <= target.maximum + target.tolerance,
        "criterion_score_errors": errors,
        "reference_criterion_assessed_count": len(errors),
        "reference_criterion_point_count": sum(item.score is not None
                                               for item in reference.criterion_expectations),
    }


def reference_summary(rows: list[dict]) -> dict[str, object]:
    """Aggregate comparable point scores; intervals do not count as point accuracy."""
    import statistics

    points = [row for row in rows if row.get("score_absolute_error") is not None]
    intervals = [row for row in rows if "score_in_reference_interval" in row]
    return {
        "reference_point_count": len(points),
        "reference_interval_count": len(intervals) - len(points),
        "score_mae": statistics.mean(row["score_absolute_error"] for row in points) if points else None,
        "score_within_tolerance_rate": sum(row["score_within_tolerance"] for row in points)
        / len(points) if points else None,
        "score_interval_compatibility_rate": sum(row["score_in_reference_interval"] for row in intervals)
        / len(intervals) if intervals else None,
    }
