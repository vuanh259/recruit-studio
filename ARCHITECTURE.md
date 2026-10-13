# Architecture Document — Recruit Studio (HireBrief)

## System Overview

Recruit Studio là ứng dụng tuyển dụng gồm giao diện React/Vite và API FastAPI. Dữ liệu nghiệp vụ, các bản phân tích CV/JD và vector được lưu trong PostgreSQL với pgvector; tệp gốc nằm ở Supabase Storage hoặc Google Drive. Luồng chấm CV dùng các service xử lý tài liệu, matching và RAG để tạo điểm phù hợp cùng lời giải thích có bằng chứng; LangGraph phục vụ riêng endpoint chat.

## Architecture Diagram

![Kiến trúc tổng thể](docs/architecture/system-overview.svg)

Xem [các luồng và worker nền](docs/architecture_diagram.md), [đặc tả/thiết kế](docs/specification-and-design.md) và [ERD](docs/database.md). HM normalization dùng PostgreSQL outbox cùng transaction với quyết định; worker trong mỗi API process dùng lease, retry và token fencing, không cần broker riêng.

```mermaid
graph TB
    subgraph Browser[Trình duyệt]
        UI[React 19 + Vite]
        State[AuthContext / WorkspaceContext]
        UI --- State
    end

    subgraph Backend[FastAPI]
        API[REST API /api/v1]
        Auth[Session token và phân quyền]
        Jobs[JD và tiêu chí]
        Pipeline[Document + application pipeline]
        Match[Scoring và giải thích]
        Chat[LangGraph /chat]
        API --> Auth
        Auth --> Jobs
        Auth --> Pipeline
        Pipeline --> Match
        Auth --> Chat
    end

    subgraph Data[PostgreSQL + pgvector]
        Records[(Hồ sơ, JD, screening, đánh giá)]
        Vectors[(document_chunks + chunk_embeddings)]
    end

    Files[(Supabase Storage / Google Drive)]
    AI[OpenAI hoặc Google: LLM + embeddings]

    UI -->|HTTP/JSON, Bearer token| API
    Jobs --> Records
    Pipeline --> Files
    Pipeline --> Records
    Pipeline --> AI
    Pipeline --> Vectors
    Match --> Records
    Match --> Vectors
    Match --> AI
    Chat -. knowledge RAG khi bật .-> Vectors
    Chat -. khi bật .-> AI
```

## Components

### 1. Frontend (React + Vite)

- **Purpose:** Giao diện cho Admin, Recruiter và Hiring Manager quản lý JD, ứng viên, sàng lọc, phỏng vấn và báo cáo.
- **Key Features:** Tạo/xác nhận tiêu chí JD; upload hoặc dùng lại CV; xem Fit Score, bằng chứng và câu hỏi phỏng vấn; quản lý trạng thái ứng viên, kho ứng viên và analytics.
- **State Management:** React Context (`AuthContext`, `WorkspaceContext`) và hooks. Dữ liệu nghiệp vụ được tải từ API; token phiên và khóa idempotency lưu trong `sessionStorage`, bản nháp lượt CV lưu trong IndexedDB.

### 2. Backend (FastAPI)

- **Purpose:** Xác thực, kiểm tra quyền truy cập, điều phối các service tuyển dụng và trả dữ liệu từ PostgreSQL.
- **API Design:** REST dưới `/api/v1`; request/response được kiểm tra bằng Pydantic. Có API streaming NDJSON cho batch screening và `/health` để kiểm tra trạng thái cấu hình.
- **Authentication:** Đăng nhập email/mật khẩu (scrypt) rồi cấp Bearer token phiên dạng opaque (`rs_...`), chỉ lưu bản băm SHA-256 trong `auth_sessions`, hết hạn sau 12 giờ; không dùng JWT. Không còn token HR dùng chung.
- **Vai trò:** `ADMIN` (quản trị đội ngũ, xem toàn bộ dữ liệu của workspace), `RECRUITER` (làm việc trên JD và hồ sơ do mình phụ trách) và `HIRING_MANAGER` (chỉ đọc và quyết định trên hồ sơ được chuyển trực tiếp cho mình). Quyền được kiểm tra ở backend (`src/core/access.py`) theo vai trò và quyền sở hữu, không dựa vào việc ẩn menu ở frontend.
- **Tổ chức:** Bảng `organizations`; `users`, `jobs`, `candidates` và `job_applications` có cột `org_id`, và truy vấn JD lọc theo tổ chức. Dữ liệu cũ có `org_id` rỗng vẫn đọc được nên đây chưa phải cách ly tenant đầy đủ.

### 3. AI và luồng xử lý

**Screening CV–JD (luồng nghiệp vụ chính):** FastAPI gọi trực tiếp các service, không đi qua LangGraph. `JDParser` và `CVParser` dùng LLM để tạo bản dữ liệu có cấu trúc; pipeline chia đoạn và nhúng tài liệu, sau đó tính điểm kỹ năng/kinh nghiệm bằng quy tắc xác định cùng semantic matching. Khi `embed=true` và `enhance_with_llm=true`, RAG truy xuất các đoạn thuộc đúng CV và JD đang chấm rồi gửi cùng bằng chứng cho LLM giải thích. Giao diện hiện gửi `embed=true`, `use_embeddings=true`, `enhance_with_llm=true`, nên RAG screening **đang bật**. Kết quả được lưu thành screening run có version và hỗ trợ `Idempotency-Key`.

**LangGraph chat (luồng riêng):** Graph tùy biến `analyze → respond` phục vụ `POST /api/v1/chat`; đây không phải ReAct agent hay bộ điều phối screening. `AgentState` có `query`, `context`, `analysis`, `response`, `error`, `metadata`. Node `analyze` có thể gọi tool `search_knowledge` để hỏi trên knowledge base; node `respond` trả lời từ kết quả đó. Tool `calculate` có trong mã nhưng chưa được nối vào graph. `RAG_AGENT_ENABLED=false` chỉ tắt truy xuất knowledge base của **chat**, không tắt RAG screening.

```mermaid
graph LR
    START --> Analyze[analyze]
    Analyze -->|Có error| END
    Analyze -->|Không có error| Respond[respond]
    Respond --> END
    Analyze -. RAG_AGENT_ENABLED=true .-> Knowledge[search_knowledge]
```

### 4. Database

- **Type:** PostgreSQL với extension `pgvector`, dùng schema workspace cấu hình qua `DATABASE_SCHEMA`.
- **Core tables:** `users`, `auth_sessions`, `auth_login_limits`, `account_audit`, `organizations`, `jobs`, `jds`, `candidates`, `candidate_resumes`, `job_applications`, `structured_cv`, `structured_jd`, `jd_criteria`, `screening_results`, `criterion_results`, `criterion_reviews`, `interview_evaluations`, `application_deliveries`, `hm_normalization_jobs` và các bảng lịch sử/audit. Bảng `user_sessions` từ migration 008 vẫn tồn tại nhưng không còn được code sử dụng.
- **Migrations:** 18 file SQL trong `migrations/` (`001` đến `018`) được áp dụng bởi `scripts/migrate.py`, có lưu tên và checksum trong `schema_migrations`; dự án không dùng Alembic. Chi tiết và quy tắc dữ liệu ở [database.md](docs/database.md).

### 5. Vector Store và lưu tệp

- **Vector Store:** pgvector trong cùng PostgreSQL, qua `document_chunks`, `embedding_models` và `chunk_embeddings`; không dùng ChromaDB, FAISS hay Pinecone trong luồng hiện tại.
- **Embeddings:** Provider cấu hình bằng `AI_PROVIDER` và `EMBEDDING_MODEL`; mặc định là OpenAI `text-embedding-3-small`. Vector tài liệu phục vụ truy xuất RAG, còn semantic matching kỹ năng dùng embedding riêng và cache trong tiến trình.
- **File Storage:** Supabase Storage hoặc Google Drive lưu PDF/DOCX gốc. PostgreSQL lưu metadata, bản trích xuất và kết quả xử lý.

## Data Flow

1. Người dùng đăng nhập; frontend gửi Bearer token trong các request API nghiệp vụ.
2. Recruiter tạo JD; LLM gợi ý tiêu chí, sau đó người dùng chỉnh sửa và xác nhận. Hệ thống chuẩn bị embedding của JD đã xác nhận.
3. Người dùng upload CV PDF/DOCX, import từ Drive hoặc chọn CV đã lưu. Tệp gốc vào storage; application và metadata vào PostgreSQL.
4. Pipeline lấy bản CV/JD hiện hành, trích xuất và phân tích phần chưa có, tạo/tái sử dụng embedding, rồi tính Fit Score và kiểm tra bằng chứng.
5. RAG screening truy xuất đoạn CV/JD liên quan; LLM tạo lời giải thích và câu hỏi phỏng vấn. Screening run được lưu trong PostgreSQL; thời gian từng bước được ghi log và trả trong response của pipeline.
6. Frontend tải kết quả để HR xem bằng chứng, ghi quyết định/phỏng vấn; analytics và kho ứng viên đọc cùng dữ liệu đã lưu.

## Deployment Architecture

```mermaid
graph LR
    Browser[Trình duyệt] -->|HTTP/HTTPS| App[Container FastAPI :8000]
    subgraph AppImage[Docker image của ứng dụng]
        Build[Build React/Vite bằng Node 22] -. tạo static assets .-> App
    end
    App --> DB[(PostgreSQL + pgvector bên ngoài)]
    App --> Storage[(Supabase Storage hoặc Google Drive)]
    App --> Provider[OpenAI hoặc Google AI]
```

`Dockerfile` build frontend rồi chép `frontend/dist` vào image Python; FastAPI phục vụ cả SPA/static assets lẫn API. `docker-compose.yml` hiện khai báo **một service backend** và nạp `.env`; không tạo container frontend hoặc database riêng. Có thể chạy frontend Vite và backend Uvicorn riêng khi phát triển local.

## Security

- API keys và thông tin kết nối nằm trong biến môi trường/`.env`, không commit vào Git.
- Pydantic kiểm tra input; API nghiệp vụ yêu cầu phiên đăng nhập và kiểm tra quyền theo vai trò, JD, application.
- Token phiên được băm trong database; mật khẩu tài khoản hiện hành được băm bằng scrypt. API đăng nhập có giới hạn số lần thử theo email; API nghiệp vụ có giới hạn số request theo IP và theo token, cùng giới hạn lượt gọi AI.
- CORS lấy từ `CORS_ORIGINS` và các origin local được khai báo trong ứng dụng. Tệp gốc được truy cập qua backend và storage provider đã cấu hình.

## Design Decisions

| Decision | Choice | Reason |
|---|---|---|
| Frontend | React 19 + Vite | SPA cho các bước tuyển dụng; build thành static assets do FastAPI phục vụ. |
| Backend | FastAPI + Pydantic | API có schema rõ, hỗ trợ async/streaming và Swagger. |
| Screening orchestration | Python services | Các bước parse, embedding, matching và persistence có thứ tự rõ; LangGraph không nằm trên đường chấm CV. |
| Chat agent | LangGraph `StateGraph` | Luồng chat riêng với hai node `analyze` và `respond`; knowledge RAG được bật bằng cờ riêng. |
| Database và vector | PostgreSQL + pgvector | Lưu dữ liệu nghiệp vụ, bản snapshot và vector trong cùng hệ thống, hỗ trợ truy xuất theo CV/JD. |
| File storage | Supabase Storage hoặc Google Drive | Lưu tệp gốc tách khỏi metadata và kết quả phân tích trong PostgreSQL. |
| Authentication | Opaque bearer session | Cho phép thu hồi phiên và kiểm tra quyền từ database. |

Xem thêm [README](README.md), [AI/matching runtime](docs/mvp-ai-integration.md) và [tài liệu tài khoản](docs/accounts.md).
