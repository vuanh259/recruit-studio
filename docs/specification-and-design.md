# Đặc tả và thiết kế — Recruit Studio (P-104)

Ngày cập nhật: 13/10/2026. Tài liệu mô tả mã nguồn trên `origin/main` tại commit `8b0aa44`; yêu cầu được đối chiếu với router, service và migrations trong repository.

## 1. Mục tiêu và phạm vi

Recruit Studio hỗ trợ team tuyển dụng quản lý JD, chuẩn hóa CV, đối chiếu yêu cầu với bằng chứng, đánh giá phỏng vấn và phối hợp với Hiring Manager. Điểm phù hợp giúp ưu tiên hồ sơ; người dùng chịu trách nhiệm xác minh bằng chứng và quyết định tuyển dụng.

Phạm vi gồm tài khoản, JD và tiêu chí có phiên bản, upload PDF/DOCX, screening, review bằng chứng, chuyển hồ sơ, phản hồi HM, phỏng vấn, analytics và tái sử dụng CV. Không bao gồm OCR, quyết định tuyển dụng tự động, MFA, xác minh email hay cách ly tenant hoàn chỉnh. Hồ sơ năng lực mục tiêu có API và phiên bản lưu trữ; panel hồ sơ mục tiêu và badge lịch sử HM đã được gỡ khỏi màn screening trong commit `8b0aa44`.

## 2. Người dùng và quyền

| Vai trò | Quyền chính | Phạm vi dữ liệu |
|---|---|---|
| Admin | Quản lý tài khoản; nghiệp vụ tuyển dụng | Toàn workspace |
| Recruiter | JD, CV, screening, review, chuyển hồ sơ, phỏng vấn | JD do mình phụ trách và tài nguyên liên quan |
| Hiring Manager | Đọc hồ sơ được gửi; phản hồi và quyết định HM; thao tác hồ sơ mục tiêu được API cho phép | Hồ sơ được chuyển đích danh |

Backend kiểm tra quyền qua `src/core/auth.py` và `src/core/access.py`. Tài nguyên không được phép truy cập có thể trả 404 để tránh lộ sự tồn tại. Đăng ký chỉ cấp RECRUITER/HIRING_MANAGER; Admin đầu tiên được tạo qua `scripts.setup_workspace`. Chi tiết: [tài khoản](accounts.md).

## 3. Yêu cầu chức năng và tiêu chí nghiệm thu

| ID | Yêu cầu | Kết quả cần quan sát |
|---|---|---|
| FR-01 | Đăng ký, đăng nhập, đăng xuất, quản lý tài khoản | Đăng nhập trả opaque session token; đăng xuất thu hồi phiên; đổi quyền/khóa thu hồi phiên cũ |
| FR-02 | Tạo/sửa JD bằng text hoặc file; phân tích và xác nhận tiêu chí | Có job ID và snapshot JD; tiêu chí AI phải được người dùng xác nhận |
| FR-03 | Upload và đọc CV PDF/DOCX | Lưu metadata, file gốc, resume và application; lỗi đọc file không được coi là READY |
| FR-04 | Screening CV theo JD hiện hành | Trả Fit Score, tiêu chí, nguồn bằng chứng và phiên bản scoring; lưu kết quả truy xuất lại được |
| FR-05 | Retry một lần chấm | Cùng `Idempotency-Key` không tạo hai lần chấm độc lập; chấm lại chủ động dùng UUID mới |
| FR-06 | Review bằng chứng và thay đổi tiêu chí | Giữ điểm/bằng chứng gốc; phản ánh review; kết quả cũ được đánh dấu stale khi đầu vào đổi |
| FR-07 | Chuyển application cho HM và nhận quyết định | Chỉ HM được gửi đích danh truy cập; lưu người thực hiện, phản hồi và thông báo |
| FR-08 | Gợi ý rủi ro từ phản hồi HM | Chuẩn hóa phản hồi qua queue; cảnh báo để HR kiểm tra, không tự loại ứng viên |
| FR-09 | Câu hỏi phỏng vấn và scorecard | Sinh câu hỏi theo hồ sơ/tiêu chí; lưu điểm 1–5, ghi chú và tổng hợp scorecard |
| FR-10 | Analytics và kho CV | Thống kê đúng campaign; chọn CV hiện tại để gắn vào JD mà không upload lại |
| FR-11 | Hồ sơ mục tiêu | Bản nháp có nguồn JD/tiêu chí; duyệt tạo revision tiêu chí mới; chặn duyệt khi nguồn đã đổi |

## 4. Luồng nghiệp vụ

1. Recruiter tạo JD, yêu cầu phân tích, kiểm tra và xác nhận tiêu chí cùng trọng số.
2. Upload CV hoặc chọn CV hiện có; backend tạo application riêng cho lần ứng tuyển.
3. Pipeline kiểm tra file, trích text, parse CV/JD, chia đoạn, tạo hoặc dùng lại embedding.
4. Matching tính điểm bằng code từ dữ liệu và bằng chứng; LLM bổ sung giải thích/câu hỏi, không sửa điểm.
5. Lưu screening và kết quả từng tiêu chí. HR đọc quote, xác minh nguồn, review rồi đưa quyết định hoặc chuyển HM.
6. HM phản hồi. Quyết định và outbox chuẩn hóa được ghi trong cùng transaction; worker xử lý sau.
7. Phỏng vấn và analytics đọc dữ liệu đã lưu. Nếu JD/tiêu chí/trọng số hoặc bản parse thay đổi, chấm lại để cập nhật điểm.

### Quy tắc dữ liệu và lỗi

- File đầu vào PDF/DOCX tối đa 10 MiB; PDF scan không có text không được OCR tự động.
- `candidate_id` nhận diện người; `resume_id` nhận diện phiên bản CV; `application_id` nhận diện lần ứng tuyển. UI và quyết định dùng application ID.
- Trạng thái application gồm PENDING, SHORTLIST, REJECT, HIRED. SHORTLIST không đồng nghĩa HIRED; REJECT không xóa CV.
- Fit Score nằm trong 0–100. Nhóm tiêu chí đang hoạt động được chuẩn hóa trọng số; cách tính và phiên bản chuẩn nằm ở `src/services/matching_service.py`, hiện là `hybrid-fit-v13-language-test-certificates`.
- Không tìm thấy bằng chứng không chứng minh người đó thiếu năng lực. Các trường hợp có dấu hiệu injection bị quarantine/đánh dấu INJECTION theo [SECURITY.md](../SECURITY.md).
- 401: phiên không hợp lệ; 403/404: quyền hoặc tài nguyên; 409: xung đột/đầu vào chưa sẵn sàng; 413/415/422: file hoặc payload; 429: giới hạn; lỗi provider/DB/storage được trả rõ thay vì dữ liệu mẫu.

## 5. Thiết kế thành phần

| Lớp | Mã nguồn | Trách nhiệm |
|---|---|---|
| UI | `frontend/src/` | Route, state phiên/workspace, upload, bảng ứng viên, bằng chứng, HM, scorecard |
| API | `src/main.py`, `src/api/routes/` | HTTP, schema Pydantic, auth, quyền truy cập, streaming batch |
| Core | `src/core/` | Settings, database, session và access control |
| Document | `src/services/document_processing_pipeline.py` | Extraction, parse, revision, chunks và embeddings |
| Screening | `application_pipeline.py`, `matching_service.py`, `matching_persistence.py` | Điều phối, tính điểm, evidence và persistence |
| HM worker | `src/services/hm_reason_queue.py`, `hm_reason_normalizer.py` | Queue và chuẩn hóa phản hồi qua outbox; xem [queue](hm-normalization-queue.md) |
| Chat | `src/agents/` | LangGraph `analyze → respond`; knowledge retrieval theo cờ riêng |

Screening gọi Python services trực tiếp. LangGraph chỉ phục vụ chat. `RAG_AGENT_ENABLED` điều khiển knowledge RAG của chat; `embed`, `use_embeddings`, `enhance_with_llm` điều khiển các bước tương ứng của screening.

## 6. Thiết kế dữ liệu và nhất quán

PostgreSQL lưu users/sessions, jobs/JD snapshots, candidates/resume versions, applications, structured CV/JD, tiêu chí, screening/review, phỏng vấn và audit. `document_chunks` và `chunk_embeddings` chứa dữ liệu truy xuất pgvector; Supabase Storage hoặc Google Drive giữ file gốc. ERD và chi tiết cột: [database.md](database.md).

Migrations chạy theo tên file và được ghi nhận trong `schema_migrations`; không dựa vào tiền tố số như một ID duy nhất vì repository có nhiều file trùng tiền tố. Migration `017_hm_normalization_queue.sql` thêm outbox; `018_job_target_profiles.sql` thêm hồ sơ mục tiêu; `018_certification_language_criteria.sql` thêm tiêu chí chứng chỉ/ngoại ngữ.

HM queue dùng `FOR UPDATE SKIP LOCKED`, lease 90 giây và token fencing. Worker thu hồi lease hết hạn; retry tối đa năm lần với backoff rồi giữ FAILED để kiểm tra. Không đảm bảo provider được gọi đúng một lần khi process chết, nhưng chặn worker cũ ghi đè kết quả mới. Chi tiết vận hành: [hm-normalization-queue.md](hm-normalization-queue.md).

Hồ sơ mục tiêu lưu nguồn và revision; duyệt được tuần tự hóa theo job và cập nhật tiêu chí trong cùng transaction. CV mẫu minh họa không chứa thông tin liên hệ hay quote CV thật, không phải đầu vào chấm điểm. Chi tiết: [target-profiles.md](target-profiles.md).

## 7. Hợp đồng API

| Luồng | Endpoint tiêu biểu |
|---|---|
| Phiên | `POST /api/v1/auth/login`, `GET /api/v1/auth/me` |
| JD | `POST /api/v1/jobs`, `POST /api/v1/jobs/{job_id}/analyze`, `POST /api/v1/jobs/{job_id}/criteria` |
| CV | `POST /api/v1/resumes/upload`, `POST /api/v1/resumes/{resume_id}/process` |
| Pipeline | `POST /api/v1/applications/{application_id}/pipeline` |
| Kết quả | `GET /api/v1/applications/{application_id}/screening` |
| HM | `POST /api/v1/applications/{application_id}/manager-decision` |
| Hồ sơ mục tiêu | `GET/POST /api/v1/jobs/{job_id}/target-profiles` |
| Thống kê | `GET /api/v1/analytics/campaign/{job_id}` |

Payload, response và toàn bộ endpoint theo [API reference](api/API_REFERENCE.md), [OpenAPI](api/openapi.json) và Swagger `/docs` của ứng dụng đang chạy. API nghiệp vụ gửi `Authorization: Bearer <token>`; pipeline/screening gửi `Idempotency-Key` khi API yêu cầu.

## 8. Yêu cầu phi chức năng và triển khai

| Nội dung | Thiết kế hiện tại | Cách kiểm tra |
|---|---|---|
| Bảo mật | scrypt; hash token; quyền theo resource; kiểm tra file/injection; giới hạn AI/API | Tests auth/access/security và kiểm tra request ngoài phạm vi |
| Riêng tư | Secrets trong môi trường; tracing opt-in; hạn chế dữ liệu nhạy cảm | Rà `.env.example`, SECURITY và tests tracing; không commit `.env` |
| Khả năng phục hồi | Idempotency, version/stale, lỗi provider rõ, queue có lease/retry | Tests persistence, freshness, quota và HM queue |
| Hiệu năng | Connection pool, offload tác vụ chặn, batch/stream và tái sử dụng embedding | Đo trên môi trường cụ thể; chưa tuyên bố SLA latency/throughput |
| Triển khai | Docker build React rồi FastAPI phục vụ SPA + API; DB/storage/AI bên ngoài | Build image, migrate, setup tài khoản, smoke test |
| Quan sát | `/health`, timing/log và LangSmith khi bật | `/health` không thay thế kiểm tra kết nối DB/storage/provider thật |

Compose có một service backend; môi trường local có thể chạy Vite riêng. Hướng dẫn cài đặt và cấu hình nằm trong [README](../README.md). Môi trường production cần HTTPS, backup PostgreSQL và chính sách lưu/xóa CV do đơn vị triển khai xác định.

## 9. Kế hoạch kiểm thử và nghiệm thu

Cài runtime từ `requirements.txt`, công cụ kiểm thử từ `requirements-dev.txt`. Chạy Ruff, pytest với PostgreSQL/pgvector test riêng, `npm test`, `npm run test:session` và `npm run build`. CI thực hiện các nhóm kiểm tra này và dependency audit; xem [workflow](../.github/workflows/ci.yml).

Nghiệm thu luồng đầy đủ trên môi trường thử: tạo tài khoản → JD → xác nhận tiêu chí → upload CV → pipeline → kiểm tra quote → chuyển HM → phản hồi → phỏng vấn → analytics. Kiểm tra thêm hai tài khoản Recruiter không đọc chéo JD, HM không đọc hồ sơ chưa gửi, retry không tạo kết quả trùng và thay JD làm kết quả cũ stale.

Live AI/DB tests là opt-in và cần credentials/test DSN riêng. Báo cáo benchmark lưu ở [benchmark](../benchmark/README.md); kết quả từng bộ dữ liệu không đại diện cho toàn bộ nghề nghiệp hoặc chất lượng tuyển dụng thực tế. Tài liệu này không tuyên bố đã chạy lại regression hay benchmark trong lượt cập nhật tài liệu.
