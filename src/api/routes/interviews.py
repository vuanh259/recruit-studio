from uuid import UUID

from fastapi import APIRouter, Depends

from src.core.auth import get_hr
from src.core.database import get_db
from src.models.schemas import InterviewEvaluationResponse, InterviewScoreSubmit, ScorecardSummaryResponse
from src.services import interview_service

router = APIRouter(tags=["Interview Scorecards"])


@router.get("/applications/{application_id}/interviews", response_model=list[InterviewEvaluationResponse])
def get_candidate_interviews(application_id: UUID, conn=Depends(get_db, scope="function")):
    return interview_service.get_interview_questions(application_id, conn)


@router.post("/applications/{application_id}/interviews/generate", response_model=list[InterviewEvaluationResponse])
def generate_candidate_interviews(application_id: UUID, conn=Depends(get_db, scope="function")):
    return interview_service.generate_interview_questions(application_id, conn)


@router.post("/applications/{application_id}/interviews/refresh", response_model=list[InterviewEvaluationResponse])
def refresh_candidate_interviews(application_id: UUID, conn=Depends(get_db, scope="function")):
    return interview_service.refresh_unscored_questions(application_id, conn)


@router.post("/interviews/{evaluation_id}/variant", response_model=InterviewEvaluationResponse)
def regenerate_interview_variant(evaluation_id: UUID, conn=Depends(get_db, scope="function")):
    return interview_service.regenerate_question_variant(evaluation_id, conn)


@router.put("/interviews/{evaluation_id}/score", response_model=InterviewEvaluationResponse)
def submit_question_score(
    evaluation_id: UUID,
    payload: InterviewScoreSubmit,
    conn=Depends(get_db, scope="function"),
    actor=Depends(get_hr, scope="function"),
):
    return interview_service.submit_interview_score(evaluation_id, payload, conn, actor)


@router.get("/applications/{application_id}/scorecard", response_model=ScorecardSummaryResponse)
def get_candidate_scorecard(application_id: UUID, conn=Depends(get_db, scope="function")):
    return interview_service.get_scorecard_summary(application_id, conn)
