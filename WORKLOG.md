# Worklog — Team P-104

> Ghi lại tất cả công việc đã làm theo ngày. Ai làm gì, kết quả gì.

Cập nhật đến **17/10/2026**. Các mục hồi cứu dẫn commit hoặc bản xuất hoạt động nhóm `activity.txt` do nhóm cung cấp (11–20/09). Stand-up phân biệt việc đã báo cáo với kế hoạch trong ngày; không tự thêm thời lượng hoặc kết luận mọi kế hoạch đã hoàn thành. Các mục lịch sử bên dưới được giữ nguyên.

Bảng theo ngày 11/09–17/10 cùng toàn bộ commit đối chiếu: [docs/worklog.md](docs/worklog.md).

## 2026-10-18 ? H?p nh?t main v? ki?m th? t?ch h?p

| Ng??i th?c hi?n | C?ng vi?c | K?t qu? / b?ng ch?ng |
|---|---|---|
| V? Anh + Codex | H?p nh?t c?c nh?nh c?n thi?u, k?t h?p s?a scoring, evidence contract, b?o m?t, giao di?n v? health probe | C?c merge commit `c440a1e`, `3e62eb6`, `7504fdf`, `884bc67`, `cb7a9e1`, `7a21431`, `bad3160`, `91b55eb`; [quy?t ??nh v? ki?m th?](docs/integration-main-20261018.md) |

## 2026-10-17 — Evidence contract, triển khai và hoàn thiện bàn giao

| Người thực hiện | Công việc | Kết quả / bằng chứng |
|---|---|---|
| vuanh259 | Cải thiện bằng chứng screening và thêm thử nghiệm evidence contract | `3b6d966`; [bằng chứng commit của nhánh thử nghiệm](docs/submission/evidence/commits.json), opt-in, chưa đạt mốc pilot; không tự coi đã tích hợp main hoặc production |
| vuanh259 + Codex | Thêm health probe database và lịch ping Render | `19f4320`, `8f278d8` trong repo triển khai `vuanh259/recruit-studio`; hai tests endpoint đạt, Ruff đạt; workflow ping chạy thử thành công |
| vuanh259 + Codex | Deploy `c4-app-104.onrender.com` và chuyển cấu hình từ service cũ | Ban đầu dùng proxy, sau đó chuyển sang build ứng dụng từ Dockerfile gốc; 17 biến cấu hình đối chiếu khớp, service mới báo Live |
| vuanh259 + Codex | Kiểm tra hai địa chỉ và giữ service cũ | Trang đăng nhập mới hiển thị; `/health/db` trên cả URL mới và `recruit-studio-1.onrender.com` trả `status=ok`; không tắt service cũ theo yêu cầu cuối cùng |
| vuanh259 + Codex | Bổ sung README, journal và worklog | Thêm Problem, Target user, Tech Stack, Team, live URL và thư mục chứa `Demo_Project.mp4`; cập nhật nhật ký đến 17/10 |

Phạm vi kiểm tra deploy: giao diện đăng nhập, khởi động ứng dụng và truy vấn database. Không dùng kết quả này để xác nhận upload/storage, lời gọi AI hoặc toàn bộ quy trình tuyển dụng. Render Free và lịch GitHub Actions không bảo đảm uptime liên tục. Không ghi secret vào tài liệu hay Git.

## 2026-10-16 — Matching tiếng Việt và bộ dữ liệu QA

| Người thực hiện | Công việc | Kết quả / bằng chứng |
|---|---|---|
| datpq-alpha | Harden grounded scoring, parsing CV/JD; cải thiện matching Java; phục hồi bằng chứng frontend và loại yêu cầu trùng | `521fb57`, `e564ab6`, `579782f` |
| Trương Việt Anh | Thêm và mở rộng bộ JD/CV kiểm thử | `be6c5b5`, `295fe53` |
| vuanh259 | Tích hợp các cải tiến và sửa phạm vi kinh nghiệm tiếng Việt đối chiếu chức danh tiếng Anh | `b2d0612`, `4e1a475`, `1d65f72`; chuẩn hóa route tests tại `e4f9f90` |

Đây là tổng hợp thay đổi từ Git, không phải một lần chạy lại toàn bộ test suite trong lượt cập nhật tài liệu.

## 2026-10-15 — Benchmark MVP40 v2 và sửa scoring

| Người thực hiện | Công việc | Kết quả / bằng chứng |
|---|---|---|
| datpq-alpha | Ghi kết quả benchmark MVP40 v2 Gemini | `c1def1f`; [báo cáo 15/10](benchmark/BAO_CAO_BENCHMARK_MVP40_V2_20261015.md), 360 lượt theo protocol của báo cáo |
| datpq-alpha | Sửa grounded scoring, hồi quy ví dụ CV injection và chuẩn hóa scoring | `3e1d62d`, `28a297a`; khôi phục bốn nhóm tính điểm, chuẩn hóa ngày và CEFR |

Không so trực tiếp benchmark v1/v2 để kết luận cải thiện vì bộ nhãn và protocol khác nhau; phạm vi duyệt nhãn được nêu trong [benchmark README](benchmark/README.md).

## 2026-10-14 — Báo cáo benchmark và sửa giao diện

| Người thực hiện | Công việc | Kết quả / bằng chứng |
|---|---|---|
| vuanh259 | Hoàn thiện báo cáo chất lượng benchmark MVP40 và analytics tùy chọn | `c2d6945`, `2aaf9f1`; [báo cáo 14/10](benchmark/BAO_CAO_BENCHMARK_MVP40_20261014.md) |
| vuanh259 | Sửa lỗi chi tiết ứng viên và điều chỉnh điều hướng | `320b023`, `f4056bb` |

---

## 2026-10-13 — Hồ sơ bàn giao dự án

| Người thực hiện | Công việc | Kết quả |
|---|---|---|
| vuanh259 | Hoàn thiện README và liên kết bốn hạng mục bàn giao | Tổng quan tính năng, setup hiện có và mục lục tài liệu |
| vuanh259 | Bổ sung kiến trúc thành phần/worker | `docs/architecture/system-overview.svg`, cập nhật ARCHITECTURE và sơ đồ Mermaid |
| vuanh259 | Viết đặc tả và thiết kế từ main `8b0aa44` | `docs/specification-and-design.md`: quyền, yêu cầu, nghiệm thu, dữ liệu, API, phục hồi và giới hạn |
| vuanh259 | Tổng hợp nhật ký tuần từ Git/worklog | `docs/weekly-logs.md`, JOURNAL dẫn đến bản chính; bổ sung giai đoạn brainstorm, draft và demo HTML theo thông tin nhóm cung cấp |

Kiểm tra lượt này: sáu file Markdown có liên kết local hợp lệ; SVG parse XML thành công; `git diff --check` đạt. Không chạy lại application regression hoặc live benchmark vì chỉ thay đổi tài liệu. Chưa render PNG của SVG trong lượt này (môi trường không có CairoSVG). Làm trên worktree/nhánh riêng từ origin/main, không đưa file local chưa tracked vào commit.

---

## 2026-10-08

| Member | Task | Status | Output | Time |
|--------|------|--------|--------|------|
| QuangDat + Codex | Phủ CV injection quarantine trên các đường chấm điểm | ✅ Done | Commit `59be064`: matching/persistence, legacy evidence engine, rediscovery/recommendations và response/UI giữ nhãn INJECTION | — |
| QuangDat + Codex | Bảo vệ JD/tiêu chí trước xử lý, giới hạn API/AI và harden file/privacy | ✅ Done | Guard các đường JD; budget shared SQLite theo host; parser subprocess có RAM/CPU/timeout; optional ClamAV fail-closed; Drive redirect/stream limits; contact minimization, tracing opt-in, cache TTL/deep copy, Docker/CI hardening | — |

Xác minh: **563 Python tests passed, 75 skipped**; Ruff pass; **37 frontend tests
passed**, production build pass. Có test parser PDF/DOCX, hidden-text verdict và
RAM/CPU limits chạy thật trên Windows; có test quota liên tiến trình. Provider,
malware scanner trong regression được giả lập. Không gọi LLM/embedding/ClamAV
thật, không chạy live DB tests thiếu opt-in/test DSN; chưa chạy dependency audit
qua mạng. Không sửa `.env` thật, không push, không áp dụng migration production.
Các thay đổi riêng ở hooks/logging của người dùng không đưa vào commit.
Hướng dẫn và giới hạn còn lại được ghi ở `SECURITY.md`, cấu hình mẫu `.env.example`.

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

### Hoạt động nhóm tháng 09 bổ sung từ stand-up

Nguồn: bản xuất `activity.txt` do nhóm cung cấp; không coi thông báo nhắc hạn hoặc hướng dẫn của bot là công việc đã hoàn thành. Không tính lại số giờ từ các thông báo này.

| Ngày | Thành viên được ghi nhận | Hoạt động / kết quả và trạng thái |
|---|---|---|
| 11/09/2026 | Nguyễn Vũ Anh, Trương Việt Anh | Đội Magician (104) được tạo, Nguyễn Vũ Anh là đội trưởng; Trương Việt Anh tham gia đội |
| 12/09/2026 | Nguyễn Thành Duy, Phạm Quang Đạt | Hai thành viên tham gia, đội đủ 4/4 thành viên |
| 14/09/2026 | Cả bốn thành viên | Stand-up ghi tìm hiểu/đề xuất các đề tài và phạm vi MVP; kế hoạch tiếp tục nghiên cứu tính khả thi để chốt với nhóm |
| 15/09/2026 | Cả bốn thành viên | Báo cáo đã khoanh vùng các đề tài; kế hoạch tìm dataset, yêu cầu kỹ thuật và thông tin liên quan. Có thông báo Nguyễn Vũ Anh đã nộp mentor duty cho 16/09 |
| 16/09/2026 | Cả bốn thành viên | Nghiên cứu hướng triển khai và họp chọn đề tài; thông báo lúc 22:13 xác nhận nhóm chọn BO-01 — AI Agent sàng lọc và chấm điểm CV theo JD |
| 17/09/2026 | Cả bốn thành viên | Báo cáo đã chốt đề tài; kế hoạch nghiên cứu các phần việc, dataset và hướng triển khai đầu tiên |
| 18/09/2026 | Cả bốn thành viên | Tiếp tục tìm hiểu đề tài; các stand-up nêu kế hoạch tham khảo sản phẩm/tài liệu tương tự và triển khai bước đầu |
| 19/09/2026 | Cả bốn thành viên | Tiếp tục chuẩn bị hướng triển khai và Gate G1; Trương Việt Anh được ghi nhận đã nộp mentor duty ngày 19/09. Hoạt động setup repo của vuanh259 được ghi riêng phía trên |
| 20/09/2026 | Trương Việt Anh, Nguyễn Thành Duy | Stand-up ghi đã trình bày ý tưởng với mentor; kế hoạch trao đổi phân vai/feedback và khảo sát thị trường/người dùng. Bản xuất chưa đủ bằng chứng xác nhận khảo sát hoặc phân vai đã hoàn tất |

---
