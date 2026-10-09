"""Replace get_screening_engine to integrate Matching & AI Analysis.

Adapters evaluate a criterion against an immutable CV snapshot. The service owns
transactions, weights, versions and persistence; adapters must not write the DB.
"""
from dataclasses import dataclass
from typing import Protocol

from src.services.document_processing import contains
from src.services.evidence_validator import inspect_cv_security, inspect_document_security


@dataclass(frozen=True)
class CriterionAssessment:
    score: float
    outcome: str
    evidence: list[dict]
    explanation: str

    def validate(self):
        if not 0 <= self.score <= 100:
            raise ValueError("Criterion score must be between 0 and 100")
        if self.outcome not in {"MATCHED", "MISSING", "PARTIAL", "UNKNOWN"}:
            raise ValueError("Invalid criterion outcome")
        if self.outcome in {"MATCHED", "PARTIAL"} and not self.evidence:
            raise ValueError("Positive assessments require source evidence")
        return self


class ScreeningEngine(Protocol):
    version: str
    model: str
    prompt_version: str

    def assess_all(self, cv: dict, jd: dict, criteria: list[dict], weights: dict) -> dict[str, CriterionAssessment]: ...


class TextEvidenceEngine:
    version = "text-evidence-v1"
    model = "deterministic"
    prompt_version = "none"

    def assess_all(self, cv, jd, criteria, weights):
        if inspect_cv_security(cv).status == "INJECTION":
            return {str(c["id"]): CriterionAssessment(0, "MISSING", [], "INJECTION: CV bị chặn.") for c in criteria}
        return {str(c["id"]): self.assess(cv["extracted_text"], c, str(cv["id"])) for c in criteria}

    def assess(self, text, criterion, source_id):
        if inspect_document_security(text).status == "INJECTION":
            return CriterionAssessment(0, "MISSING", [], "INJECTION: CV bị chặn.")
        matched = contains(text, criterion["description"])
        evidence = []
        if matched:
            evidence = [
                {"quote": line, "line": i + 1, "source_id": source_id}
                for i, line in enumerate(text.splitlines())
                if contains(line, criterion["description"])
            ] or [{"quote": text, "source_id": source_id}]
        return CriterionAssessment(
            100 if matched else 0, "MATCHED" if matched else "UNKNOWN", evidence,
            "Exact text evidence" if matched else "Not found in text; HR verification needed",
        )


def get_screening_engine() -> ScreeningEngine:
    return TextEvidenceEngine()
