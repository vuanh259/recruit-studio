# Sơ đồ kiến trúc Recruit Studio

Tài liệu kiến trúc đầy đủ nằm ở [ARCHITECTURE.md](../ARCHITECTURE.md). Trang này chỉ tóm tắt
sơ đồ thành phần và hai luồng chính. ERD nằm ở [database.md](database.md).

## Thành phần hệ thống

![Kiến trúc tổng thể Recruit Studio](architecture/system-overview.svg)

Sơ đồ SVG xem được trực tiếp trên GitHub hoặc trình duyệt; Mermaid dưới đây là bản nguồn mô tả chi tiết.

```mermaid
graph TB
    User([Recruiter / Admin / Hiring Manager]) --> UI[Frontend<br/>React 19 + Vite]
    UI -->|HTTP JSON, Bearer session token| API[FastAPI<br/>/api/v1]
    API --> Auth[Xác thực và phân quyền<br/>src/core/auth.py, access.py]
    Auth --> Services[Services nghiệp vụ<br/>jobs, resumes, matching, interviews]
    Services --> DB[(PostgreSQL + pgvector<br/>DATABASE_SCHEMA)]
    Services --> Storage[(Supabase Storage<br/>hoặc Google Drive)]
    Services --> AI[OpenAI hoặc Google<br/>LLM + embedding]
    Services --> Outbox[(HM normalization outbox)]
    Worker[Worker nền trong API process] -->|lease / SKIP LOCKED| Outbox
    Worker --> AI
    Worker --> DB
    API --> Chat[LangGraph /chat<br/>analyze → respond]
    Chat -. RAG_AGENT_ENABLED .-> DB
```

| Thành phần | Công nghệ | Vai trò trong mã nguồn |
|---|---|---|
| Frontend | React 19, Vite | `frontend/src`: trang theo route, `context` cho phiên và workspace, `services/api.js` gọi backend |
| API | FastAPI, Pydantic | `src/main.py` mount router tại `/api/v1`; router trong `src/api/routes/` |
| Xác thực | Session token opaque, scrypt | `src/core/auth.py`, `src/api/routes/accounts.py`; bảng `auth_sessions` |
| Nghiệp vụ và AI | Python services | `src/services/`: parse CV/JD, matching, screening, interview, analytics |
| Agent chat | LangGraph `StateGraph` | `src/agents/`: hai node `analyze` và `respond` |
| Database | PostgreSQL + pgvector | Migrations trong `migrations/`, áp dụng bằng `scripts/migrate.py` |
| File gốc | Supabase Storage hoặc Google Drive | Chọn bằng `STORAGE_PROVIDER` (`auto`, `supabase`, `gdrive`) |
| AI provider | OpenAI hoặc Google | Chọn bằng `AI_PROVIDER`; embedding theo `EMBEDDING_PROVIDER` hoặc `AI_PROVIDER` |

## Luồng sàng lọc CV–JD

Đây là luồng nghiệp vụ chính. FastAPI gọi trực tiếp các service; **không** đi qua LangGraph.

```mermaid
graph LR
    Upload[Upload CV<br/>POST /resumes/upload] --> Store[Lưu file gốc<br/>+ application]
    Store --> Pipeline[Pipeline<br/>POST /applications/id/pipeline]
    Pipeline --> Parse[Đọc và parse CV/JD<br/>lấy phiên bản hiện hành]
    Parse --> Rule[Điểm xác định<br/>theo tiêu chí HR xác nhận]
    Pipeline -. embed / use_embeddings .-> Vec[(chunk_embeddings)]
    Pipeline -. enhance_with_llm .-> LLM[LLM giải thích<br/>không sửa điểm]
    Rule --> Result[(screening_results<br/>+ criterion_results)]
    LLM --> Result
    Result --> Read[GET /applications/id/screening]
```

UI gửi `embed=true`, `use_embeddings=true`, `enhance_with_llm=true` và header `Idempotency-Key`.
Điểm số do code xác định và có `SCORING_VERSION` trong `src/services/matching_service.py`.
LLM chỉ viết giải thích và gợi ý phỏng vấn; không sửa điểm hoặc điểm từng tiêu chí.

## Phản hồi HM và cập nhật tiêu chí

```mermaid
flowchart LR
    HM[HM gửi quyết định] --> Tx[Transaction: quyết định + outbox]
    Tx --> Queue[(hm_normalization_jobs)]
    Queue --> Worker[Worker: lease và retry]
    Worker --> AI[Chuẩn hóa lý do bằng AI]
    AI --> Fence[Kiểm tra token và fingerprint]
    Fence --> Flags[Cảnh báo để HR review]
    Criteria[Thay JD / tiêu chí / trọng số] --> Stale[Kết quả cũ stale]
    Stale --> Rerun[Chấm lại với key mới]
```

Worker chạy trong từng API process và phối hợp qua PostgreSQL; chưa có broker riêng. Xem [queue](hm-normalization-queue.md), [đặc tả/thiết kế](specification-and-design.md) và [ERD](database.md).

## Luồng chat (LangGraph)

```mermaid
graph LR
    START((START)) --> Analyze[analyze]
    Analyze -->|có error| END((END))
    Analyze -->|không có error| Respond[respond]
    Respond --> END
    Analyze -. RAG_AGENT_ENABLED=true .-> Knowledge[search_knowledge<br/>knowledge base]
```

`RAG_AGENT_ENABLED=false` (mặc định) chỉ tắt truy xuất knowledge base của **chat**; không ảnh
hưởng RAG dùng trong sàng lọc. Tool `calculate` có trong mã nhưng chưa được nối vào graph.
