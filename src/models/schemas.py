from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from src.models.document import DocumentSecurity
from src.models.jd import BehavioralRequirement, StructuredJD
from src.models.matching import MatchWeights


# --- Chat & Agent Models ---
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000, description="Tin nhắn từ user")


class ChatResponse(BaseModel):
    response: str = Field(..., description="Phản hồi từ agent")
    analysis: str = Field(default="", description="Phân tích nội bộ")


# --- Configuration & Weights ---
class WeightsConfig(BaseModel):
    """Khung trọng số linh hoạt tương thích với Step 2 trong Frontend."""

    required_skills: float = Field(0.40, ge=0.0, le=1.0, description="Kỹ năng bắt buộc")
    relevant_experience: float = Field(0.25, ge=0.0, le=1.0, description="Kinh nghiệm liên quan")
    education: float = Field(0.10, ge=0.0, le=1.0, description="Học vấn")
    preferred_projects: float = Field(0.10, ge=0.0, le=1.0, description="Kỹ năng bổ trợ & Dự án")
    certifications: float = Field(0.15, ge=0.0, le=1.0, description="Chứng chỉ & ngoại ngữ")

    @model_validator(mode="before")
    @classmethod
    def keep_legacy_weights_compatible(cls, value):
        if isinstance(value, dict) and any(
            key in value for key in ("certifications", "languages", "behavioral_competencies")
        ):
            return MatchWeights.model_validate(value).scoring_weights()
        if isinstance(value, dict) and value:
            return {"certifications": 0.0, **value}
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
    hiring_manager_id: UUID | str | None = None
    body: str = Field(..., min_length=10, max_length=100_000, description="Mô tả công việc và yêu cầu tuyển dụng")
    status: Literal["DRAFT", "OPEN", "PAUSED", "CLOSED"] = "OPEN"


class JobStatusUpdate(BaseModel):
    status: Literal["DRAFT", "OPEN", "PAUSED", "CLOSED"]


class JobResponse(BaseModel):
    id: UUID
    campaign_number: int | None = None
    title: str
    department: str | None = None
    hiring_manager: str | None = None
    hiring_manager_id: UUID | None = None
    hiring_manager_name: str | None = None
    hiring_manager_email: str | None = None
    recruiter_id: UUID | None = None
    recruiter_name: str | None = None
    recruiter_email: str | None = None
    org_id: UUID | None = None
    org_name: str | None = None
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
    body: str | None = Field(None, max_length=100_000, description="Văn bản JD cần phân tích nếu chưa lưu Job")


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
    certification_requirements: list[str] = Field(default_factory=list)
    language_requirements: list[str] = Field(default_factory=list)
    responsibilities: list[str]
    suggested_weights: WeightsConfig
    criteria_count: int
    structured_jd: StructuredJD | None = None


# --- Candidate & Application Pipeline Models ---
class ApplicationListItemResponse(BaseModel):
    security_status: str | None = None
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
    match_tier: str  # tier-high, tier-interview, tier-potential, tier-low
    recruiter_status: str  # Existing records may retain legacy statuses.
    drive_file_id: str | None = None
    file_name: str | None = None
    cv_processing_status: str | None = None
    cv_error_code: str | None = None
    interview_status: str | None = None  # None, "in_progress", "completed"
    interview_score: float | None = None
    interview_answered: int = 0
    applied_at: datetime
    org_id: UUID | None = None
    forwarded_to_user_id: UUID | None = None
    forwarded_by_user_id: UUID | None = None
    forwarding_notes: str | None = None
    sender_name: str | None = None
    sender_email: str | None = None
    recipient_name: str | None = None
    recipient_email: str | None = None
    forwarded_at: datetime | None = None
    forwarded_to_manager: bool = False
    manager_decision: str = "PENDING"
    manager_notes: str | None = None
    manager_reviewed_at: datetime | None = None
    manager_feedback_notification_id: UUID | None = None
    manager_feedback_read_at: datetime | None = None
    manager_reviewer_name: str | None = None
    screening_stale: bool = False
    decision_reason: str | None = None
    has_hm_rejection_history: bool = False
    hm_rejected_count: int = 0
    has_hm_rejection_risk: bool = False
    hm_risk_factors: list[str] = Field(default_factory=list)
    hm_risk_message: str | None = None
    hm_risk_labels: list[str] = Field(default_factory=list)


class RecruiterDecisionRequest(BaseModel):
    """Quyết định trạng thái ứng viên từ Recruiter."""

    status: Literal["PENDING", "SHORTLIST", "REJECT"]
    reason: str = Field(default="", max_length=1000, description="Ghi chú quyết định của HR (tùy chọn)")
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


class ForwardToManagerRequest(BaseModel):
    """Yêu cầu chuyển tiếp ứng viên cho Hiring Manager."""

    notes: str | None = Field(default=None, description="Ghi chú đính kèm của Recruiter")
    hiring_manager_id: UUID | None = Field(default=None, description="ID của Hiring Manager phụ trách")


class ManagerRejectionReason(BaseModel):
    category: Literal["SKILL_GAP", "EXPERIENCE_GAP", "OTHER"]
    subject: str = Field(min_length=1, max_length=200)
    evidence: str = Field(default="", max_length=1000)
    evidence_source: Literal["CV", "INTERVIEW", "HM_ASSESSMENT", "LEGACY"] = "LEGACY"
    confirmed: bool = False
    evidence_verified: bool = False
    source_cv_id: UUID | None = None

    @model_validator(mode="after")
    def clean_reason(self):
        self.subject = self.subject.strip()
        self.evidence = self.evidence.strip()
        if not self.subject or (not self.evidence and self.evidence_source != "HM_ASSESSMENT"):
            raise ValueError("Tiêu chí và bằng chứng xác minh không được để trống")
        return self


class ManagerRationale(BaseModel):
    criterion: str = Field(min_length=1, max_length=500)
    evidence_source: Literal['CV', 'INTERVIEW', 'HM_ASSESSMENT']
    evidence: str = Field(min_length=1, max_length=2000)
    interview_id: UUID | None = None
    assessment: str = Field(min_length=1, max_length=2000)
    next_step: str = Field(min_length=1, max_length=1000)
    uncertainty: str = Field(default='', max_length=1000)

    @model_validator(mode='after')
    def validate_content(self):
        for key in ('criterion', 'evidence', 'assessment', 'next_step', 'uncertainty'):
            setattr(self, key, getattr(self, key).strip())
        if any(not getattr(self, key) for key in ('criterion', 'evidence', 'assessment', 'next_step')):
            raise ValueError('Cần ghi tiêu chí, căn cứ, nhận định và bước tiếp theo')
        if self.evidence_source == 'INTERVIEW' and self.interview_id is None:
            raise ValueError('Cần chọn câu hỏi phỏng vấn làm nguồn bằng chứng')
        if self.evidence_source != 'INTERVIEW' and self.interview_id is not None:
            raise ValueError('Chỉ liên kết câu hỏi cho nguồn INTERVIEW')
        return self


class ManagerDecisionRequest(BaseModel):
    """Phản hồi và quyết định của Hiring Manager."""

    decision: Literal["ACCEPTED", "REJECTED", "PENDING"] = Field(..., description="Quyết định: ACCEPTED, REJECTED, PENDING")
    notes: str | None = Field(default=None, max_length=2000, description="Ghi chú nhận xét của Hiring Manager")
    rejection_reasons: list[ManagerRejectionReason] = Field(default_factory=list, max_length=10)
    rationale: ManagerRationale | None = None

    @model_validator(mode="after")
    def validate_rejection(self):
        if any(r.evidence_source == "LEGACY" or not r.confirmed for r in self.rejection_reasons):
            raise ValueError("HM cần chọn nguồn bằng chứng và xác nhận đã đối chiếu tiêu chí")
        if self.decision == "REJECTED" and not (self.notes or "").strip() and not self.rejection_reasons and self.rationale is None:
            raise ValueError("Cần ghi lý do từ chối hoặc tiêu chí đã xác minh")
        if self.decision != "REJECTED" and self.rejection_reasons:
            raise ValueError("Chỉ ghi lý do từ chối cho quyết định REJECTED")
        return self


class ManagerDecisionResponse(BaseModel):
    application_id: UUID
    decision: str
    manager_decision: str | None = None
    notes: str | None = None
    manager_notes: str | None = None
    reviewed_at: datetime
    manager_reviewed_at: datetime | None = None
    recruiter_status: str | None = None
    manager_rationale: dict = Field(default_factory=dict)
    evidence_warnings: list[str] = Field(default_factory=list)


class ManagerFeedbackReadRequest(BaseModel):
    notification_id: UUID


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
    ai_reason: str | None = None
    reason_source: Literal["llm", "deterministic"] | None = None
    score_maximum: float | None = None
    requirement: str | None = None
    candidate_skill: str | None = None
    evidence: list[dict] = Field(default_factory=list)
    is_hm_rejection_risk: bool = False
    hm_risk_labels: list[str] = Field(default_factory=list)


class ScreeningDetailResponse(BaseModel):
    security_status: str = "CLEAN"
    security: DocumentSecurity = Field(default_factory=DocumentSecurity)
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
    overall_narrative: str | None = None
    score_maximum: float | None = None
    score_status: str = "complete"
    narrative_status: str = "not_requested"
    narrative_warnings: list[str] = Field(default_factory=list)
    review_policy: Literal["legacy-fixed-6", "weighted-contribution"] = "legacy-fixed-6"
    hm_rejection_risk: dict | None = None
    hm_learned_guidelines: dict | None = None
    manager_rejection_reasons: list[ManagerRejectionReason] = Field(default_factory=list)
    manager_rationale: dict = Field(default_factory=dict)
    manager_evidence_warnings: list[str] = Field(default_factory=list)
    decision_reason: str | None = None
    forwarded_to_manager: bool = False
    manager_decision: str = "PENDING"
    manager_notes: str | None = None
    manager_reviewed_at: datetime | None = None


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


class InterviewEvidence(BaseModel):
    answer_excerpt: str = Field(default='', max_length=3000)
    observation: str = Field(default='', max_length=2000)
    score_reason: str = Field(default='', max_length=2000)
    follow_up: str = Field(default='', max_length=1000)

    @model_validator(mode='after')
    def trim_fields(self):
        for key in type(self).model_fields:
            setattr(self, key, getattr(self, key).strip())
        return self


class InterviewScoreSubmit(BaseModel):
    """Chấm điểm câu hỏi phỏng vấn thang 1–5."""

    score: int = Field(..., ge=1, le=5, description="Điểm đánh giá từ 1 đến 5")
    notes: str | None = Field(None, max_length=10000, description="Ghi chú thêm của người phỏng vấn")
    evaluation_evidence: InterviewEvidence | None = None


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
    evaluation_evidence: dict = Field(default_factory=dict)
    evidence_warnings: list[str] = Field(default_factory=list)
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
    certification_requirements: list[str] = Field(default_factory=list, max_length=100)
    language_requirements: list[str] = Field(default_factory=list, max_length=32)
    seniority_level: Literal["intern", "junior", "middle", "senior"] | None = None
    behavioral_requirements: list[BehavioralRequirement] = Field(default_factory=list, max_length=10)
    structured_jd: StructuredJD | None = None

    @model_validator(mode="after")
    def validate_criteria(self):
        scored_keys = ("required_skills", "preferred_skills", "experience_requirements", "education_requirements",
                       "certification_requirements", "language_requirements")
        for key in scored_keys:
            values = getattr(self, key)
            if any(not value.strip() or len(value) > 500 for value in values):
                raise ValueError("Criteria must be nonempty and at most 500 characters")
            setattr(self, key, list(dict.fromkeys(value.strip() for value in values)))
        if not any(getattr(self, key) for key in (*scored_keys, "behavioral_requirements")):
            raise ValueError("At least one confirmed criterion is required")
        if not any(getattr(self, key) for key in scored_keys):
            raise ValueError("At least one skill, experience, education, certification, or language criterion is required for scoring")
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


class SignUpRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=1, max_length=200)
    company_name: str | None = Field(default=None, max_length=200, description="Tên công ty hoặc tổ chức")
    role: Literal["RECRUITER", "HIRING_MANAGER"] = "RECRUITER"


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class GoogleAuthRequest(BaseModel):
    credential: str | None = None
    email: str | None = None
    name: str | None = None
    avatar: str | None = None
    is_dev_mode: bool = False
    company_name: str | None = None
    role: Literal["RECRUITER", "HIRING_MANAGER"] = "RECRUITER"


class UserProfile(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    avatar_url: str | None = None
    auth_provider: str
    org_id: str | None = None
    org_name: str | None = None


class OrgMemberResponse(BaseModel):
    id: UUID
    full_name: str
    email: str
    role: str


class AuthResponse(BaseModel):
    status: str = "ok"
    token: str
    user: UserProfile




class RoleSwitchRequest(BaseModel):
    role: Literal["RECRUITER", "HIRING_MANAGER"]
