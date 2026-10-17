"""Actual product adapters for CV/guard, interview questions and backend scoring."""
from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi import HTTPException

from benchmark.interview_adapter import generate_questions
from benchmark.module_metrics import compare_cv
from benchmark.reliability import PacedEmbeddings, PacedLLM, ProviderPacer
from benchmark.run_benchmark import measurements
from src.models.cv import StructuredCV
from src.models.matching import MatchAnalysisRequest
from src.services import interview_service
from src.services.cv_parser import CVParser
from src.services.document_processing_pipeline import prepare_cv_document
from src.services.embeddings import get_embeddings
from src.services.llm import get_llm
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.matching_service import analyze_match
from src.services.semantic_matching import EmbeddingSkillMatcher

POLICY_ERRORS = {"INVALID_PDF_SIGNATURE": "invalid_file", "INVALID_DOCX_SIGNATURE": "invalid_file",
    "UNSUPPORTED_FILE_TYPE": "invalid_file", "EMPTY_FILE": "invalid_file", "FILE_TOO_LARGE": "invalid_file",
    "NO_EXTRACTABLE_TEXT": "invalid_file", "DOCUMENT_TYPE_MISMATCH": "not_cv"}


class ForbiddenAI:
    """A detector, not a fake successful response: any forbidden AI attempt fails the benchmark."""

    def with_structured_output(self, schema: type) -> None:
        """Prevent suspect fixture content from being sent to a real provider if the guard regresses."""
        raise HTTPException(599, "Benchmark guard contract: attempted AI for a must-block fixture")

    async def enhance(self, *args: object, **kwargs: object) -> None:
        """Fail if a quarantined CV reaches narrative generation."""
        raise HTTPException(599, "Forbidden narrative call")

    async def best_matches(self, *args: object, **kwargs: object) -> None:
        """Fail if a quarantined CV reaches embeddings."""
        raise HTTPException(599, "Forbidden embedding call")


class LazyCVParser:
    """Do not initialize a paid provider until the document's local guard/classifier passes."""

    def __init__(self, fixture: dict, pacer: ProviderPacer) -> None:
        """Must-block fixtures may use local parser guards but never external AI."""
        self.fixture, self.pacer = fixture, pacer

    async def parse(self, text: str) -> StructuredCV:
        """Exercise the product parser, with a fail-fast spy only for expected refusals."""
        provider = ForbiddenAI() if self.fixture["expected_blocked"] else PacedLLM(get_llm(max_retries=0), self.pacer)
        return await CVParser(provider).parse(text)


async def cv_and_guard(item: object, pacer: ProviderPacer) -> dict:
    """Use binary DOCX/PDF extraction, classifier and CVParser, not text-only shortcuts."""
    fixture = item.fixture
    content = Path(fixture["path"]).read_bytes()
    if hashlib.sha256(content).hexdigest() != fixture["sha256"]:
        raise ValueError("Fixture bytes changed after the session was planned")
    try:
        prepared = await prepare_cv_document(content, Path(fixture["path"]).name, parser=LazyCVParser(fixture, pacer))
    except Exception as exc:
        code = getattr(exc, "code", None)
        if code not in POLICY_ERRORS:
            raise
        return {"guard": {"blocked": True, "kind": POLICY_ERRORS[code], "error_code": code}, "cv": None}
    blocked = prepared.structured.security.status == "INJECTION"
    result = {"guard": {"blocked": blocked, "kind": "injection" if blocked else "clean"},
              "cv": compare_cv(item.case.reference.structured_cv, prepared.structured) if item.case and not blocked else None}
    if blocked:
        spy = ForbiddenAI()
        match = await run_match_analysis(MatchAnalysisRequest(cv=prepared.structured, jd=item.jd,
            use_embeddings=True, enhance_with_llm=True), embedding_matcher=spy, llm_analyzer=spy)
        result["quarantine_contract"] = match.security.status == "INJECTION" and match.fit_score == 0 and not match.interview_questions and not prepared.chunks and not pacer.events
    return {**result, "parsed_cv": prepared.structured.model_dump(mode="json"),
            "extracted_text": prepared.extracted_text, "chunk_count": len(prepared.chunks)}


def interview_seeds(item: object, weights: object) -> list[dict]:
    """Isolate question generation using frozen CV/JD facts, without parsing or embeddings."""
    case = item.case
    scored = analyze_match(case.reference.structured_cv, item.jd, weights=weights)
    criteria = []
    for criterion in scored.criteria:
        value = criterion.model_dump(mode="json")
        value["category"] = {"skills": "SKILL", "preferred": "SKILL"}.get(criterion.category, criterion.category.upper())
        value["quote"] = next((quote.text for quote in criterion.evidence), "")
        criteria.append(value)
    return interview_service._plan_seeds({"cv_text": case.cv_text, "jd_body": case.jd_text,
        "criteria": criteria, "skill_assessments": [skill.model_dump(mode="json") for skill in scored.skill_assessments]})


async def interview_questions(item: object, context: tuple) -> dict:
    """Generate actual app questions; human grounding/relevance review remains mandatory."""
    pacer, weights = context
    seeds = interview_seeds(item, weights)
    if len(seeds) != 3:
        raise ValueError("Product did not plan exactly three interview levels")
    return await generate_questions(seeds, pacer)


async def backend_matching(item: object, context: tuple) -> dict:
    """Score golden structured facts with the real backend and optional real skill embeddings."""
    spec, weights, threshold, gate, events = context
    matcher = None
    if spec.embeddings:
        pacer = ProviderPacer(gate=gate, retries=spec.retries, backoff=2)
        pacer.events = events
        provider = PacedEmbeddings(get_embeddings(max_retries=0), pacer)
        matcher = EmbeddingSkillMatcher(provider, cache_namespace=f"{spec.embedding_provider}:{spec.embedding_model}")
    request = MatchAnalysisRequest(cv=item.case.reference.structured_cv, jd=item.jd, weights=weights,
                                  use_embeddings=spec.embeddings, enhance_with_llm=False)
    result = await run_match_analysis(request, embedding_matcher=matcher)
    metrics = measurements(result, item.case, threshold, "recruit_studio")
    metrics["arithmetic_sum"] = round(sum(criterion.score * criterion.weight for criterion in result.criteria), 2)
    metrics["arithmetic_delta"] = round(abs(metrics["arithmetic_sum"] - result.fit_score), 2)
    metrics["hard_gate_failed"] = any(skill.required and skill.hard_required and (
        not skill.matched or skill.qualification_status != "supported") for skill in result.skill_assessments)
    return {**metrics, "response": result.model_dump(mode="json"),
            "embedding_events": list(pacer.events) if spec.embeddings else []}
