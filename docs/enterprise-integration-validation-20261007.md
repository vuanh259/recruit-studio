# Kiểm tra tích hợp benchmark và guarded matching — 07/10/2026

## Thay đổi

- Benchmark v4 có readiness theo case/lượt và so sánh saved run với cấu hình tương thích.
- Scoring v8 chặn sai stack nhưng nhận cùng công nghệ khác suffix đã duyệt.
- Quan hệ công cụ/năng lực chỉ được mở qua registry, required trước preferred;
  nhiều công cụ hợp lệ không bị coi là ambiguity. Các quan hệ khác vẫn dùng margin/mutual-best.
- Kỹ năng chưa có bằng chứng khớp giữ nguồn JD, trạng thái `needs_verification`, UI yêu cầu HR xác minh.
- Model Google do cấu hình chọn, không tự thay model. Bổ sung cấu hình GOOGLE_CLIENT_ID còn thiếu.
- Sửa thừa tham số SQL trong truy vấn talent pool; không thay phạm vi quyền truy cập.
- Test integration đăng nhập bằng session thật; fixture migration dùng runner có lịch sử checksum.
- Test thay CV tuân thủ một application đang hoạt động mỗi ứng viên/JD: rút hồ sơ rõ ràng
  trước khi nộp phiên bản mới, giữ submission cũ. Upload khác bytes vào application đang
  hoạt động vẫn trả 409; không tự ghi đè quyết định hoặc screening lịch sử.

## Đã xác minh

- 36 test benchmark trước merge PR benchmark.
- 424 test mục tiêu pass: `tests/test_services`, `benchmark/tests`, `tests/test_database`,
  API screening/matching/resumes/resume_reuse_db/manager_insights_access/manager_query_access/talent_pool.
- Các test screening kiểm tra idempotency, provenance, revision và stale khi đổi tài liệu.
- PostgreSQL/pgvector riêng qua compose project `p104-enterprise-review`, cổng 55432;
  các bài test tạo và dọn schema riêng. Storage/provider được mock trong integration tests.
- Ruff `src tests` pass; 34 frontend utility tests pass; frontend production build pass.
- Lần chạy toàn repo cuối: **495 passed, 14 failed, 12 skipped**. Các test failed
  trùng nhóm baseline đã đối chiếu bên dưới; 12 live tests được skip vì không bật
  cờ gọi AI thật. Đây không phải một lần chạy toàn bộ thành công.
- Năm ca structured scoring giả lập: v5 đạt 3/5, v8 đạt 5/5. Mỗi case chạy 3 lượt,
  cùng default weights, không parser/embedding/LLM. Tỷ lệ này không phải accuracy tuyển dụng.
- Báo cáo local ignored: `benchmark/runs/enterprise-before`, `enterprise-after`,
  `enterprise-comparison.json` và `enterprise-comparison.md` trong workspace gốc.

## Giới hạn và việc cần xử lý tiếp

- Nhãn provisional, chưa có HR duyệt. Chưa chạy lại benchmark AI live cùng provider/model,
  chưa đo token/chi phí và chưa có kiểm thử giao diện bằng trình duyệt.
- Bộ test toàn repo còn các lỗi baseline ngoài phạm vi matching: test auth dùng endpoint
  signup/dev/legacy đã thay đổi, kỳ vọng pending/active không đồng nhất với account flow,
  fixture role/session cũ, analytics funnel, xóa khỏi candidate library, direct collaboration,
  so sánh weights thiếu behavioral_competencies, JD analyze không mock provider.
- Đối chiếu bản sao main trước scoring với cùng fixture xác nhận 14 test thất bại trong
  nhóm API accounts/auth/auth_and_failures/analytics/candidates/direct_collaboration/jobs.
  Không coi tất cả là lỗi test: analytics và library deletion cần điều tra hành vi sản phẩm.
- GitHub Actions bị chặn billing/spending limit, không thực thi lint/test. Merge dựa trên
  kiểm tra local theo chấp thuận của người dùng; không bỏ qua branch protection.
- Không triển khai production hoặc chấm lại hồ sơ thật trong lần tích hợp này.

## Triển khai và rollback

1. Xác minh MODEL_NAME/EMBEDDING_MODEL/provider và quota; giữ nguyên cấu hình cho phép so sánh.
2. HR duyệt bộ CV/JD ẩn danh; chạy live 3–5 lượt và review evidence/narrative.
3. Kiểm tra UI và storage thật trên staging; giải quyết các vấn đề baseline ở trên.
4. Khi deploy v8, giữ các run/feedback/quyết định cũ; chạy screening mới cho nhóm pilot bằng
   run key mới. Không tự động reject ứng viên dựa vào `needs_verification`.
5. Mở rộng sau khi HR duyệt kết quả pilot. Nếu rollback code, giữ các run v8 để audit;
   scoring version hiện tại quyết định kết quả nào stale, không xóa lịch sử.
