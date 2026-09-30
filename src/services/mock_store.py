from datetime import UTC, datetime
from uuid import UUID, uuid4

DEFAULT_AI_JOB_ID = UUID("11111111-1111-1111-1111-111111111111")
DEFAULT_BACKEND_JOB_ID = UUID("22222222-2222-2222-2222-222222222222")

# In-memory Mock Data Store reflecting recruit-studio-interactions.html
INITIAL_JOBS = [
    {
        "id": DEFAULT_AI_JOB_ID,
        "title": "AI / LLM Engineer",
        "department": "Công nghệ",
        "hiring_manager": "Minh",
        "body": "- Thành thạo Python, PyTorch, LangChain, LlamaIndex\n- Kinh nghiệm triển khai RAG (Vector DB: Qdrant/Chroma), finetune LLM\n- Kinh nghiệm thực tế trên Production (Docker, Kubernetes, AWS ECS)\n- Tối thiểu 2 năm kinh nghiệm thực chiến",
        "status": "OPEN",
        "weights": {
            "required_skills": 0.40,
            "relevant_experience": 0.30,
            "education": 0.15,
            "preferred_projects": 0.15,
        },
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    },
    {
        "id": DEFAULT_BACKEND_JOB_ID,
        "title": "Senior Backend Engineer",
        "department": "Công nghệ",
        "hiring_manager": "Tuấn",
        "body": "- Thành thạo Golang / Python / Node.js\n- Kinh nghiệm thiết kế Microservices, gRPC, Kafka, Redis, PostgreSQL\n- Tối thiểu 3 năm kinh nghiệm phát triển hệ thống backend phân tán",
        "status": "OPEN",
        "weights": {
            "required_skills": 0.40,
            "relevant_experience": 0.30,
            "education": 0.15,
            "preferred_projects": 0.15,
        },
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    },
]

INITIAL_CANDIDATES = [
    {
        "id": UUID("aaaaaaaa-1111-1111-1111-111111111111"),
        "full_name": "Trần Quốc Hùng",
        "email": "hung.tran@example.com",
        "cv_version": 1,
        "fit_score": 94.0,
        "match_tier": "tier-high",
        "status": "SHORTLIST",  # approved
        "history_text": "Ứng tuyển lần đầu · Kinh nghiệm 5 năm",
        "gaps": ["AWS rollback & disaster recovery chưa rõ chi tiết"],
        "strengths": ["RAG architecture xuất sắc", "Traffic thực tế 1.2M", "Ownership cực mạnh"],
        "cv_text": "TRẦN QUỐC HÙNG - SENIOR AI / MACHINE LEARNING ENGINEER\nEmail: hung.tran@example.com\nKinh nghiệm: DataFlow (2022 - Nay) — Kiến trúc và triển khai RAG pipeline với Qdrant và LangChain, phục vụ 1.2M request/ngày trên AWS ECS & K8s. Python, PyTorch, Docker, Kubernetes.",
        "criteria": [
            {"key": "hung_py", "label": "Python & PyTorch", "category": "skills", "state": "match", "weight": 0.25, "score": 98.0, "quote": "Python, PyTorch chuyên sâu trong các dự án LLM", "locator": "page 1"},
            {"key": "hung_rag", "label": "RAG & Qdrant", "category": "skills", "state": "match", "weight": 0.35, "score": 96.0, "quote": "Kiến trúc và triển khai RAG pipeline với Qdrant và LangChain", "locator": "page 1"},
            {"key": "hung_aws", "label": "AWS ECS & K8s Production", "category": "prod", "state": "match", "weight": 0.25, "score": 92.0, "quote": "Triển khai trên AWS ECS & K8s phục vụ 1.2M req/ngày", "locator": "page 2"},
            {"key": "hung_owner", "label": "Ownership & System Leadership", "category": "soft", "state": "match", "weight": 0.15, "score": 90.0, "quote": "Lead team 4 kỹ sư, chịu trách nhiệm uptime 99.9%", "locator": "page 2"},
        ],
    },
    {
        "id": UUID("bbbbbbbb-2222-2222-2222-222222222222"),
        "full_name": "Vũ Khánh Linh",
        "email": "linh.vu@example.com",
        "cv_version": 1,
        "fit_score": 82.0,
        "match_tier": "tier-potential",
        "status": "REVIEW",
        "history_text": "Ứng tuyển lần đầu · Kinh nghiệm 3 năm",
        "gaps": ["Chưa có kinh nghiệm scale Kubernetes lớn", "Cần xác minh kinh nghiệm Vector DB"],
        "strengths": ["Nền tảng Python và LangChain tốt", "Finetuning Llama thành công"],
        "cv_text": "VŨ KHÁNH LINH - AI ENGINEER\nEmail: linh.vu@example.com\nKinh nghiệm: AI Solution Corp (2023 - Nay) — Xây dựng chatbot chăm sóc khách hàng bằng LangChain và ChromaDB. Finetuning Llama-3 trên custom dataset.",
        "criteria": [
            {"key": "linh_py", "label": "Python & AI Frameworks", "category": "skills", "state": "match", "weight": 0.30, "score": 88.0, "quote": "LangChain, Python, PyTorch", "locator": "page 1"},
            {"key": "linh_rag", "label": "RAG & Vector DB", "category": "skills", "state": "warn", "weight": 0.30, "score": 75.0, "quote": "Dùng ChromaDB ở quy mô prototype", "locator": "page 1"},
            {"key": "linh_prod", "label": "Production & DevOps", "category": "prod", "state": "warn", "weight": 0.25, "score": 70.0, "quote": "Docker containerized, deploy trên VM đơn lẻ", "locator": "page 2"},
            {"key": "linh_soft", "label": "Giao tiếp & Làm việc nhóm", "category": "soft", "state": "match", "weight": 0.15, "score": 85.0, "quote": "Phối hợp với Product Manager và QA", "locator": "page 2"},
        ],
    },
    {
        "id": UUID("cccccccc-3333-3333-3333-333333333333"),
        "full_name": "Lê Minh Tuấn",
        "email": "tuan.le@example.com",
        "cv_version": 1,
        "fit_score": 68.0,
        "match_tier": "tier-potential",
        "status": "PENDING",
        "history_text": "Ứng tuyển lần đầu · Kinh nghiệm 2 năm",
        "gaps": ["Thiếu kinh nghiệm Kubernetes và Cloud AWS", "Chưa có dự án LLM Production"],
        "strengths": ["Python vững, có kiến thức Data Science"],
        "cv_text": "LÊ MINH TUẤN - JUNIOR DATA SCIENTIST / AI ENGINEER\nEmail: tuan.le@example.com\nKinh nghiệm: TechHub (2024 - Nay) — Huấn luyện mô hình phân loại văn bản, nghiên cứu prompt engineering với OpenAI API.",
        "criteria": [
            {"key": "tuan_py", "label": "Python & Data Science", "category": "skills", "state": "match", "weight": 0.35, "score": 80.0, "quote": "Python, Pandas, Scikit-learn, OpenAI API", "locator": "page 1"},
            {"key": "tuan_rag", "label": "RAG Pipeline", "category": "skills", "state": "warn", "weight": 0.30, "score": 65.0, "quote": "Thực hiện đồ án tốt nghiệp về RAG", "locator": "page 1"},
            {"key": "tuan_prod", "label": "Production & Cloud", "category": "prod", "state": "err", "weight": 0.25, "score": 50.0, "quote": None, "locator": None},
            {"key": "tuan_soft", "label": "Học hỏi nhanh", "category": "soft", "state": "match", "weight": 0.10, "score": 75.0, "quote": "Chủ động nghiên cứu các công nghệ mới", "locator": "page 1"},
        ],
    },
    {
        "id": UUID("dddddddd-4444-4444-4444-444444444444"),
        "full_name": "Phạm Minh Đức",
        "email": "duc.pham@example.com",
        "cv_version": 1,
        "fit_score": 54.0,
        "match_tier": "tier-low",
        "status": "REJECT",
        "history_text": "Ứng tuyển lần đầu · Kinh nghiệm 1 năm",
        "gaps": ["Chưa đáp ứng yêu cầu 2 năm kinh nghiệm", "Thiếu hoàn toàn kinh nghiệm RAG và Production"],
        "strengths": ["Cơ bản về Python và HTML/CSS"],
        "cv_text": "PHẠM MINH ĐỨC - JUNIOR DEVELOPER\nEmail: duc.pham@example.com\nKinh nghiệm: Sinh viên mới ra trường, làm web developer cơ bản với Django và React.",
        "criteria": [
            {"key": "duc_py", "label": "Python căn bản", "category": "skills", "state": "match", "weight": 0.30, "score": 65.0, "quote": "Python Django cơ bản", "locator": "page 1"},
            {"key": "duc_rag", "label": "RAG & LLM", "category": "skills", "state": "err", "weight": 0.35, "score": 40.0, "quote": None, "locator": None},
            {"key": "duc_prod", "label": "Production Cloud", "category": "prod", "state": "err", "weight": 0.25, "score": 45.0, "quote": None, "locator": None},
            {"key": "duc_soft", "label": "Tinh thần cầu thị", "category": "soft", "state": "warn", "weight": 0.10, "score": 65.0, "quote": "Sẵn sàng học hỏi", "locator": "page 1"},
        ],
    },
]

INITIAL_TALENT_POOL = [
    {
        "id": "p1",
        "name": "Đỗ Hoàng Long",
        "email": "long.do@test.vn",
        "skills": "Go, Redis, PostgreSQL",
        "previous_role": "Backend Lead",
        "last_applied": "10 tháng trước",
        "outcome": "Không được nhận",
        "reapplied": False,
        "current_application": None,
        "ai_match": 38,
        "backend_match": 78,
        "improvements": [],
        "gaps": ["Chưa thấy kinh nghiệm LLM/RAG nếu xét vị trí AI"],
    },
    {
        "id": "p2",
        "name": "Nguyễn Hải Yến",
        "email": "yen.nguyen@test.vn",
        "skills": "Python, PyTorch, TensorRT, FastAPI, Docker, AWS",
        "previous_role": "Computer Vision Engineer",
        "last_applied": "1.5 năm trước",
        "outcome": "Không được nhận",
        "reapplied": True,
        "current_application": "AI / LLM Engineer · đợt hiện tại",
        "ai_match": 86,
        "backend_match": 44,
        "improvements": [
            {
                "title": "Bổ sung TensorRT và FastAPI",
                "before": "CV cũ chỉ nêu Python, PyTorch và OpenCV; chưa có inference service.",
                "after": "CV mới bổ sung TensorRT và FastAPI cho inference service.",
                "impact": "Tiến gần hơn tới năng lực triển khai mô hình thành dịch vụ thực tế.",
            },
            {
                "title": "Có thêm Docker và AWS",
                "before": "CV cũ chưa có bằng chứng cloud hoặc container.",
                "after": "CV mới có Docker và AWS trong kỹ năng triển khai.",
                "impact": "Giảm gap về production deployment so với yêu cầu JD.",
            },
            {
                "title": "Mô tả kinh nghiệm thực tế rõ hơn",
                "before": "CV cũ thiên về nghiên cứu thuật toán.",
                "after": "CV mới nhấn mạnh deployment, inference và API serving.",
                "impact": "Tăng độ liên quan với vai trò AI Engineer production.",
            },
        ],
        "gaps": ["Chưa thấy dự án RAG/Vector DB rõ ràng", "Cần làm rõ kinh nghiệm Kubernetes"],
    },
    {
        "id": "p4",
        "name": "Hoàng Minh Tuấn",
        "email": "tuan.hm@test.vn",
        "skills": "Python, LangChain, OpenAI API, Qdrant, FastAPI",
        "previous_role": "AI Intern",
        "last_applied": "6 tháng trước",
        "outcome": "Không được nhận",
        "reapplied": True,
        "current_application": "AI / LLM Engineer · đợt hiện tại",
        "ai_match": 89,
        "backend_match": 48,
        "improvements": [
            {
                "title": "Bổ sung LangChain và Qdrant",
                "before": "CV cũ chỉ ghi Python và OpenAI API đơn thuần.",
                "after": "CV mới có LangChain, Qdrant và mô tả dự án RAG hoàn chỉnh.",
                "impact": "Khớp trực tiếp với yêu cầu RAG / Vector DB của JD.",
            },
            {
                "title": "Có thêm FastAPI phục vụ backend",
                "before": "CV cũ chưa cho thấy cách đóng gói LLM thành API.",
                "after": "CV mới bổ sung FastAPI để gói backend cho chatbot / RAG.",
                "impact": "Chứng minh khả năng chuyển đổi prototype sang service.",
            },
        ],
        "gaps": ["Chưa rõ kinh nghiệm production ở quy mô lớn", "AWS/Kubernetes chưa cụ thể"],
    },
]


class MockDataStore:
    """Singleton in-memory store ensuring full flow execution even without active PostgreSQL."""

    def __init__(self):
        self.jobs: dict[UUID, dict] = {job["id"]: dict(job) for job in INITIAL_JOBS}
        self.applications: dict[UUID, dict] = {}
        self.reviews: dict[UUID, dict[str, dict]] = {}  # app_id -> criterion_key -> review dict
        self.status_history: list[dict] = []
        self.interview_evaluations: dict[UUID, list[dict]] = {}  # app_id -> list of questions
        self.talent_pool: list[dict] = list(INITIAL_TALENT_POOL)

        # Seed initial applications for DEFAULT_AI_JOB_ID
        for cand in INITIAL_CANDIDATES:
            app_id = cand["id"]
            self.applications[app_id] = {
                "application_id": app_id,
                "candidate_id": cand["id"],
                "candidate_name": cand["full_name"],
                "candidate_email": cand["email"],
                "job_id": DEFAULT_AI_JOB_ID,
                "job_title": "AI / LLM Engineer",
                "cv_version": cand["cv_version"],
                "fit_score": cand["fit_score"],
                "adjusted_score": cand["fit_score"],
                "match_tier": cand["match_tier"],
                "recruiter_status": cand["status"],
                "drive_file_id": f"drive-{cand['full_name'].lower().replace(' ', '-')}",
                "interview_status": "in_progress" if cand["status"] == "SHORTLIST" else None,
                "interview_score": 4.5 if cand["status"] == "SHORTLIST" else None,
                "history_text": cand["history_text"],
                "gaps": cand["gaps"],
                "strengths": cand["strengths"],
                "cv_text": cand["cv_text"],
                "criteria": [dict(c) for c in cand["criteria"]],
                "applied_at": datetime.now(UTC),
            }

            # Seed default interview questions for each candidate
            self.interview_evaluations[app_id] = self._generate_default_questions(app_id, cand["full_name"], cand["gaps"])

        # Seed initial status history for analytics
        self.status_history.append({
            "application_id": INITIAL_CANDIDATES[3]["id"],
            "old_status": "PENDING",
            "new_status": "REJECT",
            "reason": "Chưa có kinh nghiệm production và RAG",
            "reason_category": "PRODUCTION_CLOUD",
            "timestamp": datetime.now(UTC),
        })

    def _generate_default_questions(self, app_id: UUID, name: str, gaps: list[str]) -> list[dict]:
        gap_summary = gaps[0] if gaps else "Kinh nghiệm thực chiến"
        return [
            {
                "id": uuid4(),
                "application_id": app_id,
                "interviewer_id": None,
                "level": 1,
                "question_index": 0,
                "criterion": "Nền tảng Python & AsyncIO",
                "question": "Anh/chị có thể trình bày cách Event Loop hoạt động trong AsyncIO khi xử lý nhiều request streaming LLM đồng thời không?",
                "variant_version": 0,
                "priority": "Cao",
                "reason": "Kiểm tra kỹ năng nền tảng lập trình async",
                "score": 5 if name == "Trần Quốc Hùng" else None,
                "notes": "Trả lời rành mạch, hiểu sâu event loop" if name == "Trần Quốc Hùng" else None,
                "created_at": datetime.now(UTC),
                "updated_at": datetime.now(UTC),
            },
            {
                "id": uuid4(),
                "application_id": app_id,
                "interviewer_id": None,
                "level": 2,
                "question_index": 0,
                "criterion": f"Xử lý {gap_summary}",
                "question": "Trong dự án trước, anh/chị đã thiết kế chiến lược chunking và index vector như thế nào để giảm thiểu hallucination?",
                "variant_version": 0,
                "priority": "Cao",
                "reason": f"Làm rõ điểm nghi vấn: {gap_summary}",
                "score": 4 if name == "Trần Quốc Hùng" else None,
                "notes": "Có kinh nghiệm thực tế với Qdrant" if name == "Trần Quốc Hùng" else None,
                "created_at": datetime.now(UTC),
                "updated_at": datetime.now(UTC),
            },
            {
                "id": uuid4(),
                "application_id": app_id,
                "interviewer_id": None,
                "level": 3,
                "question_index": 0,
                "criterion": "Kiến trúc hệ thống & High Availability",
                "question": "Giả sử vector database bị nghẽn CPU khi lưu lượng tăng đột biến gấp 5 lần trên Kubernetes, anh/chị sẽ xử lý caching và scaling ra sao?",
                "variant_version": 0,
                "priority": "Trung bình",
                "reason": "Đánh giá khả năng giải quyết sự cố production",
                "score": 4 if name == "Trần Quốc Hùng" else None,
                "notes": "Nêu được giải pháp read-replica và Redis semantic caching" if name == "Trần Quốc Hùng" else None,
                "created_at": datetime.now(UTC),
                "updated_at": datetime.now(UTC),
            },
        ]


mock_store = MockDataStore()
