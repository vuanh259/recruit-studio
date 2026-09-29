# Worklog — Team P-104

> Ghi lại tất cả công việc đã làm theo ngày. Ai làm gì, kết quả gì.

---

## 2026-09-29

| Member | Task | Status | Output | Time |
|--------|------|--------|--------|------|
| Team P-104 | Xây dựng bộ khung chuẩn thông luồng backend Recruit Studio | ✅ Done | Khung backend hoàn chỉnh (Jobs, Candidates, Screening, Interviews 3-level, Campaign Analytics, Talent Pool) | 4h |
| Team P-104 | Thiết lập Core Services & Pydantic Schemas | ✅ Done | `src/models/schemas.py`, `src/services/` | 2h |
| Team P-104 | Viết kiểm thử tự động toàn diện (60 unit/integration tests) | ✅ Done | `tests/test_api/`, 100% tests passed, ruff lint clean | 1.5h |
| Team P-104 | Cập nhật tài liệu kiến trúc hệ thống | ✅ Done | `ARCHITECTURE.md` | 1h |
| Team P-104 | Hoàn thiện Document & RAG pipeline | ✅ Done | PDF/DOCX extraction → classification → Structured CV/JD revisions → chunks → optional embeddings → pgvector retrieval | — |
| Team P-104 | Tích hợp Document pipeline với Matching | ✅ Done | API process CV/JD, trạng thái xử lý, knowledge ingestion, RAG search và luồng file → Fit Score | — |
| Team P-104 | Bổ sung live integration/evaluation tests | ✅ Done | HTTP staging, OpenAI parser/embedding/LLM, PostgreSQL persistence và HR-labelled quality gates | — |

**Tổng kết ngày:** Hoàn thành bộ khung backend và nối luồng dữ liệu từ file CV/JD đến
structured revisions, document chunks, optional embeddings/RAG, Fit Score, human-in-the-loop
review, phỏng vấn 3 mức, campaign analytics và talent pool. Các lời gọi OpenAI/live
infrastructure được tách thành opt-in để không phát sinh chi phí trong test mặc định.

### Rà soát và nối database thực tế

Bản khung phía trên còn dùng mock cho nhiều service; lượt sửa tiếp theo đã chuyển API nghiệp vụ
sang PostgreSQL, bỏ fallback mock khi DB lỗi, sửa SQL/schema và thống kê, thêm xử lý file
PDF/DOCX, xác nhận tiêu chí, chạy screening, audit HR, lưu scorecard và gắn CV từ kho.
Auth chạy thử dùng Bearer token HR của một tổ chức. Tài liệu tích hợp nằm tại
`docs/backend-frontend-quickstart.md`. Kiểm thử dùng PostgreSQL/pgvector riêng và giả lập Drive;
không áp dụng migration lên Neon hiện tại. Chấm điểm hiện là exact-text evidence có trọng số,
chưa triển khai semantic/LLM matching đầy đủ.

Kết quả xác minh sau sửa: **85 tests passed, không có test skip** khi chạy với PostgreSQL 16
và pgvector riêng; lint `src/`, `tests/` đạt. Migration runner chạy hai lần thành công trên DB test.
Google Drive được giả lập trong tests, không xác nhận kết nối Drive/Neon thật bằng kết quả này.

---

## 2026-09-19

| Member | Task | Status | Output | Time |
|--------|------|--------|--------|------|
| vuanh259 | Clone repo & cài đặt môi trường (.venv, requirements) | ✅ Done | Môi trường Python 3.11 sẵn sàng | 1h |
| vuanh259 | Cấu hình biến môi trường (.env) và cài đặt AI log hooks | ✅ Done | File .env đã cấu hình, pre-push hook hoạt động | 0.5h |
| vuanh259 | Khởi tạo branch `docs` và cập nhật worklog ban đầu | ✅ Done | Branch `docs` được tạo, file `WORKLOG.md` được cập nhật | 0.5h |

**Tổng kết ngày:** Hoàn tất toàn bộ quy trình setup repo, cấu hình môi trường phát triển và khởi tạo branch tài liệu `docs`.

---
