from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse

from src.core.database import get_db
from src.models.matching import (
    ApplicationPipelineRequest,
    BatchScreeningRequest,
    MatchAnalysisRequest,
    MatchAnalysisResponse,
    MatchWeights,
    PersistedMatchResponse,
    PersistMatchRequest,
    RankedCandidate,
    RankingRequest,
)
from src.services.ai_provider import AIProviderConfigurationError
from src.services.application_pipeline import run_application_pipeline
from src.services.async_worker import run_async_workflow
from src.services.batch_screening import stream_batch_screening
from src.services.document_processing_pipeline import DocumentProcessingError
from src.services.llm_match_analyzer import LLMAnalysisError
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.matching_persistence import (
    ApplicationNotFoundError,
    ParsedDocumentNotReadyError,
    ScreeningRunConflictError,
    run_and_persist_application_match_ai,
)
from src.services.matching_service import MatchingInputError, analyze_match, apply_behavioral_assessments
from src.services.semantic_matching import EmbeddingConfigurationError

router = APIRouter(tags=["Matching & AI Analysis"])


@router.post("/jobs/{job_id}/screening/batch")
async def run_job_screening_batch(job_id: UUID, payload: BatchScreeningRequest):
    """Screen stale/new applications with bounded workers and NDJSON progress."""
    return StreamingResponse(
        stream_batch_screening(job_id, payload),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.post("/matching/analyze", response_model=MatchAnalysisResponse)
async def analyze_cv_against_jd(payload: MatchAnalysisRequest):
    """Explainable CV–JD matching with optional embedding and LLM enhancement."""
    try:
        return await run_match_analysis(payload)
    except MatchingInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (AIProviderConfigurationError, EmbeddingConfigurationError, LLMAnalysisError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/matching/rank", response_model=list[RankedCandidate])
def rank_cv_candidates(payload: RankingRequest):
    """Rank up to 100 parsed CVs with deterministic, reproducible scoring."""
    try:
        weights = payload.weights or MatchWeights()
        ranked = []
        for candidate in payload.candidates:
            result = analyze_match(candidate.cv, payload.jd, weights, payload.semantic_threshold)
            if payload.jd.behavioral_requirements:
                result = apply_behavioral_assessments(result, payload.jd, weights, [])
            ranked.append((candidate, result))
        ranked.sort(key=lambda item: (-item[1].fit_score, -item[1].required_skills_coverage, item[0].candidate_id))
        return [RankedCandidate(rank=i, candidate_id=candidate.candidate_id, display_name=candidate.display_name, result=result)
                for i, (candidate, result) in enumerate(ranked, start=1)]
    except MatchingInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post(
    "/applications/{application_id}/screening/run",
    response_model=PersistedMatchResponse,
    status_code=201,
)
async def run_application_screening(
    application_id: UUID,
    payload: PersistMatchRequest,
    idempotency_key: UUID | None = Header(None),
    conn=Depends(get_db),
):
    """Score the latest parsed snapshots and store an immutable screening run."""
    try:
        return await run_async_workflow(run_and_persist_application_match_ai,
            conn,
            application_id,
            weights=payload.weights,
            semantic_threshold=payload.semantic_threshold,
            use_embeddings=payload.use_embeddings,
            enhance_with_llm=payload.enhance_with_llm,
            run_key=idempotency_key,
        )
    except ApplicationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ParsedDocumentNotReadyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except MatchingInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ScreeningRunConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (AIProviderConfigurationError, EmbeddingConfigurationError, LLMAnalysisError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/applications/{application_id}/pipeline")
async def run_connected_application_pipeline(
    application_id: UUID,
    payload: ApplicationPipelineRequest,
    idempotency_key: UUID | None = Header(None),
    conn=Depends(get_db),
):
    """Upload-connected parse, embed, match and persistence workflow."""
    try:
        return await run_async_workflow(run_application_pipeline,
            conn,
            application_id,
            run_key=idempotency_key,
            embed=payload.embed,
            use_embeddings=payload.use_embeddings,
            enhance_with_llm=payload.enhance_with_llm,
            semantic_threshold=payload.semantic_threshold,
            force=payload.force,
        )
    except ApplicationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ParsedDocumentNotReadyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ScreeningRunConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except DocumentProcessingError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message}, headers=exc.headers) from exc
    except MatchingInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (AIProviderConfigurationError, EmbeddingConfigurationError, LLMAnalysisError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
