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
    """Weights used by the explainable Fit Score pipeline."""

    required_skills: float = Field(default=0.4, ge=0.0, le=1.0)
    relevant_experience: float = Field(default=0.3, ge=0.0, le=1.0)
    education: float = Field(default=0.15, ge=0.0, le=1.0)
    preferred_projects: float = Field(default=0.15, ge=0.0, le=1.0)
    behavioral_competencies: float = Field(default=0.0, ge=0.0, le=1.0)

    @model_validator(mode="before")
    @classmethod
    def keep_legacy_weights_compatible(cls, value):
        if isinstance(value, dict) and value and "behavioral_competencies" not in value:
            value = {**value, "behavioral_competencies": 0.0}
        return value

    @model_validator(mode="after")
    def validate_total(self) -> Self:
        total = sum(self.model_dump().values())
        if abs(total - 1.0) > 0.001:
            raise ValueError("Matching weights must add up to 1.0")
        return self


class SkillAssessment(BaseModel):
    requirement: str
    candidate_skill: str | None = None
    method: MatchMethod = MatchMethod.NONE
    similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    required: bool = True
    matched: bool = False
    evidence: list[SourceEvidence] = Field(default_factory=list)
    match_reason: str | None = None

    @computed_field
    @property
    def assessment_status(self) -> Literal["supported", "needs_verification"]:
        return "supported" if self.matched else "needs_verification"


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


class BehavioralRubricAssessment(BaseModel):
    key: str
    score: float = Field(ge=0.0, le=100.0)
    explanation: str
    evidence: list[SourceEvidence] = Field(default_factory=list)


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
    behavioral_coverage: float | None = None
    behavioral_assessments: list[BehavioralRubricAssessment] = Field(default_factory=list)
    overall_narrative: str | None = None
    interview_questions: list[InterviewQuestionSuggestion] = Field(default_factory=list)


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
