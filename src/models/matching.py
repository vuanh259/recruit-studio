from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, Field, computed_field, model_validator

from src.models.common import SourceEvidence
from src.models.cv import StructuredCV
from src.models.document import DocumentSecurity
from src.models.jd import StructuredJD


class MatchMethod(StrEnum):
    EXACT = "exact"
    ALIAS = "alias"
    SEMANTIC = "semantic"
    NONE = "none"


class MatchWeights(BaseModel):
    """Weights used by the explainable Fit Score pipeline; criteria absent from the JD are excluded."""

    required_skills: float = Field(default=0.40, ge=0.0, le=1.0)
    relevant_experience: float = Field(default=0.30, ge=0.0, le=1.0)
    education: float = Field(default=0.15, ge=0.0, le=1.0)
    preferred_projects: float = Field(default=0.15, ge=0.0, le=1.0)
    # Read legacy five-group inputs, but fold credentials into education when scoring.
    certifications: float = Field(default=0.0, ge=0.0, le=1.0)
    # Kept at 0 for compatibility: behavioral competencies are asked in interviews, not scored from CV.
    behavioral_competencies: float = Field(default=0.0, ge=0.0, le=1.0)

    @model_validator(mode="before")
    @classmethod
    def keep_legacy_weights_compatible(cls, value):
        if isinstance(value, dict) and value:
            value = dict(value)
            # Earlier saves had a separate languages weight; it now belongs to certifications.
            if "languages" in value:
                value["certifications"] = float(value.get("certifications", 0.0)) + float(value.pop("languages"))
            # Jobs saved before these criteria existed keep their old scores: missing keys weigh 0.
            legacy = {"behavioral_competencies": 0.0, "certifications": 0.0}
            value = {**{key: item for key, item in legacy.items() if key not in value}, **value}
        return value

    @model_validator(mode="after")
    def weights_sum_to_one(self) -> Self:
        total = sum(self.model_dump().values())
        if abs(total - 1.0) > 0.001:
            raise ValueError("Matching weights must add up to 1.0")
        if total - self.behavioral_competencies <= 0:
            raise ValueError("At least one CV scoring group must have positive weight")
        return self

    def four_group_weights(self) -> dict[str, float]:
        """Preserve saved ratios, merging credentials into education and dropping behavior."""
        weights = {
            "required_skills": self.required_skills,
            "relevant_experience": self.relevant_experience,
            "education": self.education + self.certifications,
            "preferred_projects": self.preferred_projects,
        }
        total = sum(weights.values())
        if total <= 0:
            raise ValueError("At least one of the four CV scoring groups must have positive weight")
        return {key: weight / total for key, weight in weights.items()}

    def for_scoring(self) -> MatchWeights:
        """Return the four-group configuration used by the scoring core."""
        return MatchWeights(**self.four_group_weights())


class SkillAssessment(BaseModel):
    requirement: str
    candidate_skill: str | None = None
    method: MatchMethod = MatchMethod.NONE
    similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    required: bool = True
    matched: bool = False
    evidence: list[SourceEvidence] = Field(default_factory=list)
    match_reason: str | None = None
    qualification_status: Literal["supported", "unknown", "not_met"] = "supported"
    credit: float | None = Field(default=None, ge=0.0, le=1.0)
    hard_required: bool = False

    @computed_field
    @property
    def assessment_status(self) -> Literal["supported", "needs_verification"]:
        return "supported" if self.matched and self.qualification_status == "supported" and self.evidence else "needs_verification"


class CriterionAssessment(BaseModel):
    key: str
    label: str
    category: str
    weight: float = Field(ge=0.0, le=1.0)
    score: float = Field(ge=0.0, le=100.0)
    state: str
    explanation: str
    evidence: list[SourceEvidence] = Field(default_factory=list)
    # Plain-language reason written by the LLM; never changes ``score``.
    ai_reason: str | None = None
    reason_source: Literal["llm", "deterministic"] | None = None
    score_maximum: float | None = Field(default=None, ge=0.0, le=100.0)


class InterviewQuestionSuggestion(BaseModel):
    level: int = Field(ge=1, le=3)
    criterion: str
    question: str
    reason: str
    priority: str = "Trung bình"


class MatchAnalysisResponse(BaseModel):
    security: DocumentSecurity = Field(default_factory=DocumentSecurity)
    scoring_version: str = "hybrid-fit-v3-cv-evidence"
    fit_score: float = Field(ge=0.0, le=100.0)
    match_tier: str
    recommendation: str
    required_skills_coverage: float = Field(ge=0.0, le=100.0)
    skill_assessments: list[SkillAssessment] = Field(default_factory=list)
    criteria: list[CriterionAssessment] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    explanation: str
    seniority_level: str | None = None
    overall_narrative: str | None = None
    interview_questions: list[InterviewQuestionSuggestion] = Field(default_factory=list)
    score_maximum: float | None = Field(default=None, ge=0.0, le=100.0)
    score_status: Literal["complete", "preliminary"] = "complete"
    narrative_status: Literal["not_requested", "complete", "degraded"] = "not_requested"
    narrative_warnings: list[str] = Field(default_factory=list)
    execution_config: dict = Field(default_factory=dict)
    review_policy: Literal["legacy-fixed-6", "weighted-contribution"] = "legacy-fixed-6"


class MatchAnalysisRequest(BaseModel):
    cv: StructuredCV
    jd: StructuredJD
    weights: MatchWeights = Field(default_factory=MatchWeights)
    semantic_threshold: float = Field(default=0.76, ge=0.5, le=1.0)
    use_embeddings: bool = False
    enhance_with_llm: bool = False


class RankingCandidate(BaseModel):
    candidate_id: str
    display_name: str | None = None
    cv: StructuredCV


class RankingRequest(BaseModel):
    jd: StructuredJD
    candidates: list[RankingCandidate] = Field(min_length=1, max_length=100)
    weights: MatchWeights = Field(default_factory=MatchWeights)
    semantic_threshold: float = Field(default=0.76, ge=0.5, le=1.0)


class PersistMatchRequest(BaseModel):
    weights: MatchWeights = Field(default_factory=MatchWeights)
    semantic_threshold: float = Field(default=0.76, ge=0.5, le=1.0)
    use_embeddings: bool = True
    enhance_with_llm: bool = True


class ApplicationPipelineRequest(BaseModel):
    """Options for the connected upload -> parse -> match workflow."""

    embed: bool = True
    use_embeddings: bool = True
    enhance_with_llm: bool = True
    semantic_threshold: float = Field(default=0.76, ge=0.5, le=1.0)
    force: bool = False


class BatchScreeningRequest(BaseModel):
    """Options for a bounded, streaming job screening batch."""

    application_ids: list[UUID] = Field(min_length=1, max_length=100)
    concurrency: int = Field(default=3, ge=1, le=5)
    embed: bool = True
    use_embeddings: bool = True
    enhance_with_llm: bool = True
    semantic_threshold: float = Field(default=0.76, ge=0.5, le=1.0)

    @model_validator(mode="after")
    def application_ids_are_unique(self) -> Self:
        if len(set(self.application_ids)) != len(self.application_ids):
            raise ValueError("application_ids must be unique")
        return self


class RankedCandidate(BaseModel):
    rank: int = Field(ge=1)
    candidate_id: str
    display_name: str | None = None
    result: MatchAnalysisResponse


class PersistedMatchResponse(BaseModel):
    screening_result_id: str
    application_id: str
    result: MatchAnalysisResponse
