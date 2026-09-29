# Architecture Document — Recruit Studio

> Trạng thái triển khai sau khi nối PostgreSQL: [API và hướng dẫn tích hợp frontend](docs/backend-frontend-quickstart.md).
> Điểm screening hiện dùng bằng chứng văn bản theo tiêu chí HR xác nhận; chưa có semantic/LLM matching đầy đủ.

> Tài liệu kiến trúc toàn diện cho backend Recruit Studio (VinUni AI20K - Cohort 4, Team P-104).
> Chi tiết schema database, migrations và API upload file: xem [Database & Migrations](docs/database.md).

## 1. System Overview

Recruit Studio là nền tảng tuyển dụng thông minh tích hợp AI Agent, cho phép tự động hóa quy trình:
1. Phân tích JD và cấu hình trọng số tiêu chí (Job & JD Setup).
2. Tải lên và đồng bộ CV đa phiên bản với Google Drive (CV Storage & Versioning).
3. Sàng lọc ứng viên, đối chiếu bằng chứng song song CV vs JD kèm Human-in-the-loop review (Screening & Verification).
4. Phỏng vấn chuyên sâu 3 cấp độ (Cơ bản, Áp dụng, Nâng cao) với hệ thống Scorecard 1–5 (3-Level Interview Scorecard).
5. Phân tích phễu chuyển đổi và thống kê lý do từ chối (Campaign Funnel Analytics).
6. Tái đề xuất ứng viên từ kho tài năng cho vị trí mới (Talent Pool & Rediscovery).

## 2. Architecture Diagram

```mermaid
graph TB
    subgraph Frontend["Frontend / UI (Draft: recruit-studio-interactions.html)"]
        UI_Jobs["Jobs & JD Workflow"]
        UI_Candidates["Candidates Hub & Filter"]
        UI_Screening["CV vs JD Evidence Viewer"]
        UI_Interview["Interview Scorecard (Levels 1-3)"]
        UI_Analytics["Campaign Funnel Analytics"]
        UI_Pool["Talent Pool Rediscovery"]
    end

    subgraph Backend["FastAPI Backend Layer (src/api)"]
        R_Jobs["/api/v1/jobs"]
        R_Candidates["/api/v1/jobs/{id}/candidates & decisions"]
        R_Screening["/api/v1/applications/{id}/screening & criteria review"]
        R_Interviews["/api/v1/applications/{id}/interviews & scorecards"]
        R_Analytics["/api/v1/analytics/campaign/{id}"]
        R_Talent["/api/v1/talent-pool & recommendations"]
        R_Resumes["/api/v1/resumes/upload & stream"]
        R_Documents["/api/v1/documents/process & search"]
        R_Agent["/api/v1/chat (LangGraph Agent)"]
    end

    subgraph Services["Core Business Services (src/services)"]
        S_Job["JobService (AI JD Parser & Weights)"]
        S_Screening["ScreeningService (Evidence & Human-in-the-loop)"]
        S_Interview["InterviewService (3-Level Generator & 1-5 Scoring)"]
        S_Analytics["AnalyticsService (Funnel & Rejection Breakdown)"]
        S_Pool["TalentPoolService (Improvement Diff & Rediscovery)"]
        S_Drive["GDriveService (Drive Uploads & Stream)"]
        S_Documents["Document Pipeline (Extract, Parse, Chunk, Embed, RAG)"]
        S_LLM["LLM Service (OpenAI / LangSmith)"]
    end

    subgraph DataLayer["Data Layer & Persistence"]
        DB_PG[("PostgreSQL (Neon / pgvector)")]
        DB_Views["Views: interview_scorecards, campaign_funnel_metrics"]
        DB_Mock["In-Memory Mock Store (Dev / Quick Verification)"]
    end

    UI_Jobs --> R_Jobs
    UI_Candidates --> R_Candidates
    UI_Screening --> R_Screening
    UI_Interview --> R_Interviews
    UI_Analytics --> R_Analytics
    UI_Pool --> R_Talent

    R_Jobs --> S_Job
    R_Candidates --> S_Screening
    R_Screening --> S_Screening
    R_Interviews --> S_Interview
    R_Analytics --> S_Analytics
    R_Talent --> S_Pool
    R_Resumes --> S_Drive
    R_Documents --> S_Documents
    R_Agent --> S_LLM

    S_Job --> DB_PG
    S_Screening --> DB_PG
    S_Interview --> DB_PG
    S_Analytics --> DB_Views
    S_Pool --> DB_PG
    S_Documents --> DB_PG

    S_Job -.-> DB_Mock
    S_Screening -.-> DB_Mock
    S_Interview -.-> DB_Mock
    S_Analytics -.-> DB_Mock
    S_Pool -.-> DB_Mock
```

## 3. Core Modules & Endpoints

### 3.1 Jobs & JD Management (`/api/v1/jobs`)
- `GET /api/v1/jobs`: Danh sách jobs kèm thống kê số lượng hồ sơ (total, pending, shortlist, reject).
- `POST /api/v1/jobs`: Tạo mới job và snapshot JD.
- `GET /api/v1/jobs/{job_id}`: Chi tiết job và nội dung JD.
- `PATCH /api/v1/jobs/{job_id}/status`: Chuyển trạng thái job (`DRAFT`, `OPEN`, `PAUSED`, `CLOSED`).
- `PUT /api/v1/jobs/{job_id}/weights`: Cấu hình trọng số chấm điểm (required skills, experience, education, preferred).
- `POST /api/v1/jobs/{job_id}/analyze` & `POST /api/v1/jobs/analyze-draft`: AI trích xuất kỹ năng, kinh nghiệm và đề xuất tiêu chí đánh giá.

### 3.2 Candidate Pipeline & Recruiter Decision (`/api/v1/jobs/{job_id}/candidates`)
- `GET /api/v1/jobs/{job_id}/candidates`: Pipeline ứng viên với bộ lọc trạng thái (`PENDING`, `REVIEW`, `SHORTLIST`, `REJECT`, `HIRED`), tìm kiếm theo tên/kỹ năng, điểm fit_score, match tier (`tier-high`, `tier-potential`, `tier-low`).
- `POST /api/v1/applications/{application_id}/decision`: Cập nhật trạng thái tuyển dụng từ Recruiter kèm lý do (`reason`) và danh mục phân loại (`reason_category`: `SKILL_GAP`, `PRODUCTION_CLOUD`, `RAG_LLM`, v.v.).

### 3.3 Screening & Human-in-the-Loop Review (`/api/v1/applications/{id}/screening`)
- `GET /api/v1/applications/{application_id}/screening`: Hiển thị song song CV & JD, danh sách tiêu chí với trạng thái (`match`, `warn`, `err`), trích dẫn bằng chứng (evidence quotes, locators).
- `POST /api/v1/applications/{application_id}/criteria/{criterion_key}/review`: Recruiter duyệt (`accepted`) hoặc phản bác (`rejected`) tiêu chí AI gợi ý, tự động điều chỉnh điểm (`adjusted_score`) theo quy tắc UI draft (-6đ/tiêu chí sai).

### 3.4 3-Level Interview & Scorecard (`/api/v1/applications/{id}/interviews`)
- `GET /api/v1/applications/{application_id}/interviews`: Lấy danh sách câu hỏi phỏng vấn theo 3 mức độ (Level 1: Cơ bản, Level 2: Áp dụng, Level 3: Nâng cao).
- `POST /api/v1/applications/{application_id}/interviews/generate`: Khởi tạo câu hỏi dựa trên skill gaps giữa CV và JD.
- `POST /api/v1/interviews/{evaluation_id}/variant`: Đổi sang biến thể câu hỏi khác (`variant_version` tăng dần).
- `PUT /api/v1/interviews/{evaluation_id}/score`: Chấm điểm câu hỏi thang 1–5 và lưu nhận xét (`notes`).
- `GET /api/v1/applications/{application_id}/scorecard`: Bảng điểm tổng hợp (tổng điểm, điểm trung bình toàn bộ, trung bình Level 1/2/3).

### 3.5 Campaign Analytics (`/api/v1/analytics/campaign/{job_id}`)
- `GET /api/v1/analytics/campaign/{job_id}`: Thống kê phễu tuyển dụng (Total applications -> Screened -> Approved -> Interviewed -> Offer-ready) và phân bố tỷ lệ lý do từ chối.

### 3.6 Talent Pool & Rediscovery (`/api/v1/talent-pool`)
- `GET /api/v1/talent-pool`: Danh sách ứng viên trong kho tài năng từ các đợt tuyển trước.
- `GET /api/v1/talent-pool/{candidate_id}/insight`: Phân tích tiến bộ năng lực và so sánh CV cũ vs CV mới khi ứng viên nộp lại (`reapplied: true`).
- `GET /api/v1/jds/{jd_id}/recommendations`: Tái đề xuất CV cũ chưa đạt (> 85 điểm skill coverage) cho JD mới.

### 3.7 Matching & AI Analysis (`/api/v1/matching`)
- `POST /api/v1/matching/analyze`: Chấm một Structured CV với Structured JD bằng exact/alias matching, luật kinh nghiệm–học vấn, optional embedding và optional LLM explanation.
- `POST /api/v1/matching/rank`: Xếp hạng tối đa 100 CV theo Fit Score và độ phủ kỹ năng bắt buộc.
- `POST /api/v1/applications/{application_id}/screening/run`: Chấm revision CV/JD mới nhất và lưu immutable run vào PostgreSQL.
- Fit Score luôn do pipeline xác định phiên bản `hybrid-fit-v1`; LLM chỉ tăng chất lượng diễn giải và câu hỏi, không được sửa điểm.
- Chi tiết công thức, contract và evaluation: [Matching & AI Analysis](docs/matching-ai-analysis.md).

### 3.8 Document Processing & RAG (`/api/v1/documents`)
- `POST /resumes/{resume_id}/process`: tải CV từ Drive, extract PDF/DOCX, phân loại, parse
  thành `StructuredCV`, lưu revision, chunk và optional embedding.
- `POST /jds/{jd_id}/process` hoặc `/jobs/{job_id}/jd/process`: parse snapshot JD mới nhất
  thành `StructuredJD`, lưu revision, chunk và optional embedding.
- `POST /knowledge`: version hóa, chunk và optional embed tài liệu nghiệp vụ do HR duyệt.
- `POST /search`: semantic retrieval trên CV/JD/knowledge chunks bằng pgvector cosine search.
- `POST /answer`: retrieve context rồi gọi LLM để trả lời có `sources`; prompt cấm suy đoán
  ngoài context và cấm đưa ra quyết định tuyển dụng cuối cùng.
- LangGraph chat chỉ dùng RAG tool khi đặt `RAG_AGENT_ENABLED=true`; mặc định tắt để local
  development và unit tests không tự gọi PostgreSQL/OpenAI.
- Các lời gọi parser/embedding chỉ xảy ra khi endpoint xử lý được gọi; upload thông thường
  không tự phát sinh chi phí OpenAI.

## 4. Dual Persistence Architecture

Hệ thống được thiết kế với cơ chế kép:
1. **Production Mode (PostgreSQL + pgvector)**: Sử dụng các bảng chuẩn hóa theo migrations `001_recruitment.sql` đến `005_document_processing_pipeline.sql`, view tổng hợp `interview_scorecards` và `campaign_funnel_metrics`.
2. **Scaffold / Rapid Dev Mode (`mock_store`)**: Cung cấp in-memory data store nạp sẵn toàn bộ dữ liệu mẫu thực tế trích xuất từ `recruit-studio-interactions.html` (các ứng viên Trần Quốc Hùng, Vũ Khánh Linh, Lê Minh Tuấn, Phạm Minh Đức, Nguyễn Hải Yến, Hoàng Minh Tuấn). Giúp frontend hoặc các sub-teams có thể thông luồng backend ngay lập tức mà không bị gián đoạn khi chưa kết nối database server.
