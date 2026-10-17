"""Experimental, versioned requirement/evidence contract; not a hiring decision."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Group = Literal["required_skills", "preferred_projects", "relevant_experience", "education", "certifications"]


class ContractClause(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    group: Group
    requirement: dict
    source_quotes: list[str] = Field(default_factory=list)
    needs_confirmation: bool = False


class RequirementContract(BaseModel):
    version: str = "evidence-contract-experiment-v2"
    fingerprint: str
    clauses: list[ContractClause]


class EvidenceVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")
    clause_id: str
    presence: Literal["supported", "contradicted", "unknown"]
    qualification: Literal["supported", "contradicted", "unknown"]
    cv_quotes: list[str] = Field(default_factory=list, max_length=8)
    reason: str = Field(min_length=1, max_length=1600)


class EvidenceVerdicts(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verdicts: list[EvidenceVerdict] = Field(max_length=256)


class EvidenceContractResult(BaseModel):
    version: str = "evidence-contract-experiment-v2"
    fingerprint: str
    fit_score: float
    score_maximum: float
    supported_fraction: float
    resolved_fraction: float
    decision: Literal["SUPPORTED", "NOT_SUPPORTED", "REVIEW"]
    verdicts: list[EvidenceVerdict]
    raw_verdicts: list[EvidenceVerdict]
    validation_issues: list[str]
