from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from src.models.jd import BehavioralRequirement


# --- Chat & Agent Models ---
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000, description="Tin nhắn từ user")


class ChatResponse(BaseModel):
    response: str = Field(..., description="Phản hồi từ agent")
    analysis: str = Field(default="", description="Phân tích nội bộ")


# --- Configuration & Weights ---
class WeightsConfig(BaseModel):
    """Khung trọng số linh hoạt tương thích với Step 2 trong Frontend."""

    required_skills: float = Field(0.4, ge=0.0, le=1.0, description="Kỹ năng bắt buộc")
    relevant_experience: float = Field(0.3, ge=0.0, le=1.0, description="Kinh nghiệm liên quan")
    education: float = Field(0.15, ge=0.0, le=1.0, description="Học vấn & Chứng chỉ")
    preferred_projects: float = Field(0.15, ge=0.0, le=1.0, description="Kỹ năng bổ trợ & Dự án")
    behavioral_competencies: float = Field(0.0, ge=0.0, le=1.0, description="Giữ để tương thích với dữ liệu cũ; không chấm từ CV")

    @model_validator(mode="before")
    @classmethod
    def keep_legacy_weights_compatible(cls, value):
        if isinstance(value, dict) and value and "behavioral_competencies" not in value:
            value = {**value, "behavioral_competencies": 0.0}
        return value

    @model_validator(mode="after")
    def total_is_one(self):
        if abs(sum(self.model_dump().values()) - 1) > 0.000001:
            raise ValueError("Weights must sum to 1")
        return self


# --- Job & JD Models ---
class JobCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255, description="Tiêu đề vị trí tuyển dụng")
    department: str | None = Field(None, max_length=100, description="Phòng ban tuyển dụng")
    hiring_manager: str | None = Field(None, max_length=100, description="Hiring Manager phụ trách")
    body: str = Field(..., min_length=10, description="Mô tả công việc và yêu cầu tuyển dụng")
    status: Literal["DRAFT", "OPEN", "PAUSED", "CLOSED"] = "OPEN"


class JobStatusUpdate(BaseModel):
    status: Literal["DRAFT", "OPEN", "PAUSED", "CLOSED"]


class JobResponse(BaseModel):
    id: UUID
    title: str
    department: str | None = None
    hiring_manager: str | None = None
    body: str
    status: str
    created_at: datetime
    updated_at: datetime
    total_applications: int = 0
    pending_count: int = 0
    approved_count: int = 0
    rejected_count: int = 0
    jd_id: UUID | None = None
    jd_version: int | None = None
    weights: WeightsConfig = Field(default_factory=WeightsConfig)


class JDAnalysisRequest(BaseModel):
    body: str | None = Field(None, description="Văn bản JD cần phân tích nếu chưa lưu Job")


class JDAnalysisResponse(BaseModel):
    title: str
    department: str | None = None
    role_overview: str
    required_skills: list[str]
    preferred_skills: list[str]
    experience_years: str
    experience_requirements: list[str] = Field(default_factory=list)
    seniority_level: str | None = None
    education_requirements: list[str] = Field(default_factory=list)
    responsibilities: list[str]
    suggested_weights: WeightsConfig
    criteria_count: int


# --- Candidate & Application Pipeline Models ---
class ApplicationListItemResponse(BaseModel):
    application_id: UUID
    screening_result_id: UUID | None = None
    resume_id: UUID | None = None
    candidate_id: UUID
    candidate_name: str
    candidate_email: str
    job_id: UUID
    job_title: str
    cv_version: int
    fit_score: float | None
    scoring_version: str | None = None
    adjusted_score: float | None = None
    match_tier: str  # tier-high, tier-potential, tier-low
    recruiter_status: str  # Existing records may retain legacy statuses.
    drive_file_id: str | None = None
    file_name: str | None = None
    cv_processing_status: str | None = None
    cv_error_code: str | None = None
    interview_status: str | None = None  # None, "in_progress", "completed"
    interview_score: float | None = None
    applied_at: datetime


class RecruiterDecisionRequest(BaseModel):
    """Quyết định trạng thái ứng viên từ Recruiter."""

    status: Literal["PENDING", "SHORTLIST", "REJECT"]
    reason: str = Field(..., min_length=1, description="Lý do đưa ra quyết định")
    reason_category: (
        Literal[
            "SKILL_GAP",
            "EXPERIENCE_GAP",
            "EDUCATION_GAP",
            "PRODUCTION_CLOUD",
            "RAG_LLM",
            "INTERVIEW_SCORE",
            "CULTURE_FIT",
            "OTHER",
        ]
        | None
    ) = Field(
        None,
        description="Phân loại lý do phục vụ Analytics: SKILL_GAP, EXPERIENCE_GAP, PRODUCTION_CLOUD, RAG_LLM, INTERVIEW_SCORE, CULTURE_FIT, OTHER",
    )


class RecruiterDecisionResponse(BaseModel):
    application_id: UUID
    old_status: str
    new_status: str
    reason: str
    reason_category: str | None
    updated_at: datetime


# --- Screening & Evidence Verification Models ---
class CriterionEvidence(BaseModel):
    key: str
    label: str
    category: str  # skills, prod, soft, edu
    state: str  # match, warn, err
    weight: float
    score: float
    quote: str | None = None
    locator: str | None = None
    recruiter_review: str | None = None  # None, "accepted", "rejected"
    review_note: str | None = None
    explanation: str | None = None
    requirement: str | None = None
    candidate_skill: str | None = None
    evidence: list[dict] = Field(default_factory=list)


class ScreeningDetailResponse(BaseModel):
    application_id: UUID
    screening_result_id: UUID
    scoring_version: str
    scoring_config: dict
    screening_stale: bool
    candidate_name: str
    candidate_email: str
    job_title: str
    fit_score: float
    adjusted_score: float
    match_tier: str
    recruiter_status: str
    cv_text: str
    jd_body: str
    criteria: list[CriterionEvidence]
    gaps: list[str]
    strengths: list[str]
    history_note: str | None = None
    explanation: str | None = None
    recommendation: str | None = None
    required_skills_coverage: float | None = None
    skill_assessments: list[dict] = Field(default_factory=list)
    seniority_level: str | None = None
    behavioral_coverage: float | None = None
    overall_narrative: str | None = None


class CriterionReviewRequest(BaseModel):
    review: Literal["accepted", "rejected"]
    note: str | None = Field(None, description="Ghi chú phản biện hoặc xác nhận")


class CriterionReviewResponse(BaseModel):
    application_id: UUID
    criterion_key: str
    review: str
    note: str | None = None
    original_score: float
    adjusted_score: float
    updated_at: datetime


# --- Interview Evaluation & Scorecard Models ---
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
    interviewer_id: UUID | None = None
    level: int
    question_index: int
    criterion: str
    question: str
    variant_version: int = 0
    priority: str | None = None
    reason: str | None = None
    score: int | None = None
    notes: str | None = None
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
    last_evaluated_at: datetime | None = None


# --- Campaign Analytics Models ---
class CampaignFunnelResponse(BaseModel):
    job_id: UUID
    job_title: str
    total_applications: int
    screened_count: int
    approved_count: int
    interviewed_count: int
    offer_ready_count: int


class RejectionReasonBreakdown(BaseModel):
    category: str
    count: int
    percentage: float


class CampaignAnalyticsResponse(BaseModel):
    job_id: UUID
    job_title: str
    funnel: CampaignFunnelResponse
    rejection_reasons: list[RejectionReasonBreakdown]


# --- Talent Pool Models ---
class ReapplicationImprovement(BaseModel):
    title: str
    before: str
    after: str
    impact: str


class TalentPoolCandidateResponse(BaseModel):
    id: str
    resume_id: UUID | None = None
    candidate_id: UUID | None = None
    name: str
    email: str
    skills: str
    previous_role: str | None = None
    last_applied: str | None = None
    outcome: str | None = None
    reapplied: bool = False
    current_application: str | None = None
    ai_match: int | None = None
    backend_match: int | None = None
    gaps: list[str] = []
    improvements: list[ReapplicationImprovement] = []


class ReapplicationInsightResponse(BaseModel):
    candidate_id: str
    name: str
    email: str
    current_job_title: str
    previous_role: str | None = None
    last_applied: str | None = None
    improvements: list[ReapplicationImprovement] = []
    gaps: list[str] = []
    ai_match_score: int | None = None


class ConfirmedCriteria(BaseModel):
    required_skills: list[str] = Field(default_factory=list, max_length=100)
    preferred_skills: list[str] = Field(default_factory=list, max_length=100)
    experience_requirements: list[str] = Field(default_factory=list, max_length=100)
    education_requirements: list[str] = Field(default_factory=list, max_length=100)
    seniority_level: Literal["intern", "junior", "middle", "senior"] | None = None
    behavioral_requirements: list[BehavioralRequirement] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def validate_criteria(self):
        for key in ("required_skills", "preferred_skills", "experience_requirements", "education_requirements"):
            values = getattr(self, key)
            if any(not value.strip() or len(value) > 500 for value in values):
                raise ValueError("Criteria must be nonempty and at most 500 characters")
            setattr(self, key, list(dict.fromkeys(value.strip() for value in values)))
        if not any(getattr(self, key) for key in ("required_skills", "preferred_skills", "experience_requirements", "education_requirements", "behavioral_requirements")):
            raise ValueError("At least one confirmed criterion is required")
        if not any(getattr(self, key) for key in ("required_skills", "preferred_skills", "experience_requirements", "education_requirements")):
            raise ValueError("At least one skill, experience, or education criterion is required for scoring")
        if self.behavioral_requirements and not self.seniority_level:
            raise ValueError("A seniority level is required for behavioral criteria")
        return self


class AttachResumeRequest(BaseModel):
    resume_id: UUID


class DriveResumeImport(BaseModel):
    url: str = Field(min_length=1, max_length=2000)
    candidate_name: str = Field(default="", max_length=200)
    candidate_email: str = Field(default="", max_length=320)
    job_id: UUID

