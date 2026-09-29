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

**Tổng kết ngày:** Hoàn thành toàn bộ bộ khung chuẩn backend kết nối thông suốt từ khâu quản lý JD, sàng lọc CV, human-in-the-loop review, phỏng vấn 3 mức với scorecard 1–5, phễu tuyển dụng đến kho ứng viên, sẵn sàng tích hợp với frontend.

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
