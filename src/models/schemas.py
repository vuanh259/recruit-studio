from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000, description="Tin nhắn từ user")


class ChatResponse(BaseModel):
    response: str = Field(..., description="Phản hồi từ agent")
    analysis: str = Field(default="", description="Phân tích nội bộ")


class WeightsConfig(BaseModel):
    """Khung trọng số linh hoạt tương thích với Step 2 trong Frontend."""

    required_skills: float = Field(0.40, ge=0.0, le=1.0, description="Kỹ năng bắt buộc (Required Skills)")
    relevant_experience: float = Field(0.30, ge=0.0, le=1.0, description="Kinh nghiệm liên quan (Relevant Experience)")
    education: float = Field(0.15, ge=0.0, le=1.0, description="Học vấn & Chứng chỉ (Education / Cert)")
    preferred_projects: float = Field(0.15, ge=0.0, le=1.0, description="Kỹ năng bổ trợ & Dự án (Preferred / Projects)")


class InterviewQuestionCreate(BaseModel):
    """Câu hỏi phỏng vấn được khởi tạo theo 3 mức độ (Level 1: Cơ bản, 2: Áp dụng, 3: Nâng cao)."""

    level: int = Field(..., ge=1, le=3, description="Mức độ phỏng vấn (1: Cơ bản, 2: Áp dụng, 3: Nâng cao)")
    question_index: int = Field(..., ge=0, description="Thứ tự câu hỏi trong mức")
    criterion: str = Field(..., min_length=1, description="Tiêu chí cần đối chiếu")
    question: str = Field(..., min_length=1, description="Nội dung câu hỏi phỏng vấn")
    priority: str | None = Field(None, description="Mức độ ưu tiên: Cao, Trung bình, Thấp")
    reason: str | None = Field(None, description="Mục tiêu xác minh của câu hỏi")
    variant_version: int = Field(0, ge=0, description="Phiên bản câu hỏi khi recruiter bấm tạo lại")


class InterviewScoreSubmit(BaseModel):
    """Chấm điểm câu hỏi phỏng vấn thang 1–5."""

    score: int = Field(..., ge=1, le=5, description="Điểm đánh giá từ 1 đến 5")
    notes: str | None = Field(None, description="Ghi chú thêm của người phỏng vấn")


class InterviewEvaluationResponse(BaseModel):
    id: UUID
    application_id: UUID
    interviewer_id: UUID | None
    level: int
    question_index: int
    criterion: str
    question: str
    variant_version: int
    priority: str | None
    reason: str | None
    score: int | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ScorecardSummaryResponse(BaseModel):
    application_id: UUID
    job_id: UUID
    candidate_id: UUID
    candidate_name: str
    job_title: str
    total_questions: int
    answered_questions: int
    total_score: int
    average_score: float
    level1_average: float
    level2_average: float
    level3_average: float
    last_evaluated_at: datetime | None


class RecruiterDecisionRequest(BaseModel):
    """Quyết định trạng thái ứng viên từ Recruiter."""

    status: str = Field(..., description="Trạng thái: PENDING, REVIEW, SHORTLIST, REJECT, HIRED, WITHDRAWN")
    reason: str = Field(..., min_length=1, description="Lý do đưa ra quyết định")
    reason_category: str | None = Field(
        None,
        description="Phân loại lý do phục vụ Analytics: SKILL_GAP, EXPERIENCE_GAP, PRODUCTION_CLOUD, RAG_LLM, INTERVIEW_SCORE, CULTURE_FIT, OTHER",
    )
