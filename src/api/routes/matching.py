from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from src.core.database import get_db
from src.models.matching import (
    MatchAnalysisRequest,
    MatchAnalysisResponse,
    PersistedMatchResponse,
    PersistMatchRequest,
    RankedCandidate,
    RankingRequest,
)
from src.services.llm_match_analyzer import LLMAnalysisError
from src.services.match_analysis_pipeline import run_match_analysis
from src.services.matching_persistence import (
    ApplicationNotFoundError,
    ParsedDocumentNotReadyError,
    run_and_persist_application_match,
)
from src.services.matching_service import MatchingInputError, rank_candidates
from src.services.semantic_matching import EmbeddingConfigurationError

router = APIRouter(tags=["Matching & AI Analysis"])


@router.post("/matching/analyze", response_model=MatchAnalysisResponse)
async def analyze_cv_against_jd(payload: MatchAnalysisRequest):
    """Explainable CV–JD matching with optional embedding and LLM enhancement."""
    try:
        return await run_match_analysis(payload)
    except MatchingInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (EmbeddingConfigurationError, LLMAnalysisError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/matching/rank", response_model=list[RankedCandidate])
def rank_cv_candidates(payload: RankingRequest):
    """Rank up to 100 parsed CVs with deterministic, reproducible scoring."""
    try:
        return rank_candidates(
            payload.candidates,
            payload.jd,
            weights=payload.weights,
            semantic_threshold=payload.semantic_threshold,
        )
    except MatchingInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post(
    "/applications/{application_id}/screening/run",
    response_model=PersistedMatchResponse,
    status_code=201,
)
def run_application_screening(
    application_id: UUID,
    payload: PersistMatchRequest,
    conn=Depends(get_db),
):
    """Score the latest parsed snapshots and store an immutable screening run."""
    try:
        return run_and_persist_application_match(
            conn,
            application_id,
            weights=payload.weights,
            semantic_threshold=payload.semantic_threshold,
        )
    except ApplicationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ParsedDocumentNotReadyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except MatchingInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
