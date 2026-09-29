from uuid import UUID

from fastapi import APIRouter

from src.models.schemas import (
    InterviewEvaluationResponse,
    InterviewScoreSubmit,
    ScorecardSummaryResponse,
)
from src.services import interview_service

router = APIRouter(tags=["Interviews & Scorecard"])


@router.get("/applications/{application_id}/interviews", response_model=list[InterviewEvaluationResponse])
def get_candidate_interviews(application_id: UUID):
    """Lấy danh sách các câu hỏi phỏng vấn theo 3 cấp độ (Cơ bản, Áp dụng, Nâng cao)."""
    return interview_service.get_interview_questions(application_id=application_id)


@router.post("/applications/{application_id}/interviews/generate", response_model=list[InterviewEvaluationResponse])
def generate_candidate_interviews(application_id: UUID):
    """Sinh bộ câu hỏi phỏng vấn 3 mức dựa trên kỹ năng và gaps đối chiếu giữa CV và JD."""
    return interview_service.generate_interview_questions(application_id=application_id)


@router.post("/interviews/{evaluation_id}/variant", response_model=InterviewEvaluationResponse)
def regenerate_interview_variant(evaluation_id: UUID):
    """Đổi sang biến thể câu hỏi khác (Regenerate variant)."""
    return interview_service.regenerate_question_variant(evaluation_id=evaluation_id)


@router.put("/interviews/{evaluation_id}/score", response_model=InterviewEvaluationResponse)
def submit_question_score(evaluation_id: UUID, payload: InterviewScoreSubmit):
    """Chấm điểm 1–5 và nhập nhận xét đánh giá câu trả lời phỏng vấn."""
    return interview_service.submit_interview_score(evaluation_id=evaluation_id, payload=payload)


@router.get("/applications/{application_id}/scorecard", response_model=ScorecardSummaryResponse)
def get_candidate_scorecard(application_id: UUID):
    """Lấy báo cáo tổng hợp Scorecard phỏng vấn (tổng điểm, điểm trung bình toàn bộ và từng mức)."""
    return interview_service.get_scorecard_summary(application_id=application_id)
