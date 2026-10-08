# Sửa lỗi vận hành và scoring v9 — 07/10/2026

## Thay đổi

- Chuẩn hóa nhóm tên backend/frontend developer, engineer và development trong cùng chuyên môn. Backend không khớp frontend hoặc sales.
- Nhận chuyên ngành được ghi rõ trong tên bằng, ví dụ Bachelor of Computer Science, khi parser bỏ trống field_of_study. Không suy đoán chuyên ngành từ bằng chung.
- Scoring version mới: `hybrid-fit-v9-reviewed-experience-education`. Không ghi đè screening hay quyết định cũ; cơ chế freshness nhận biết phiên bản cũ.
- Xóa CV khỏi thư viện dùng đúng đối tượng người dùng đã xác thực, kiểm tra quyền sở hữu, chỉ bỏ current_resume_id; application và lịch sử vẫn được giữ.
- Bộ đếm offer-ready yêu cầu hồ sơ SHORTLIST, đủ câu hỏi đã chấm và điểm trung bình ít nhất 4. Một câu trả lời điểm cao không làm hồ sơ sẵn sàng offer; hồ sơ đã REJECT không được đếm.
- Tra cứu người nhận và cộng tác viên dùng session hiện tại, chỉ trả tài khoản ACTIVE. Tra cứu bằng đúng email/UUID, không liệt kê theo email một phần; danh sách cộng tác viên giới hạn theo quan hệ JD/chuyển hồ sơ.
- Giữ đăng ký ACTIVE và đăng nhập ngay theo lựa chọn của người dùng. Quyền quản trị vẫn do Manager cấp; endpoint tự đổi vai trò và Google dev/signup cũ không được bật lại.
- Test dùng auth_sessions hiện tại, kiểm tra quyền thật, tuân thủ một application active cho mỗi ứng viên/JD. Test JD analyzer mock parser, không gọi AI ngoài ý muốn; weights giữ behavioral_competencies mặc định 0.

## Xác minh

- Tái hiện ban đầu: 14 lỗi baseline trong auth/accounts, analytics, library, collaboration và jobs.
- Bản cuối: **522 passed, 12 skipped, 0 failed, 0 errors** cho `tests` và `benchmark/tests`, gồm PostgreSQL/pgvector integration trên database test riêng cổng 55432.
- JUnit local: `tmp/repair-verified-junit.xml`. Các test live AI được skip vì không bật cờ live.
- Ruff `src tests benchmark` và `git diff --check` đạt. Frontend production build đạt; không thay code frontend trong lần sửa này.
- Replay cùng 6 snapshot parser từ lượt benchmark trước: tất cả cho điểm 92,5 với v9 không embedding/enhancement; trước đó dao động 62,5–77,5. Kinh nghiệm được chấm 100 thay vì 0/50; chuyên ngành trong bằng không còn bị mất.
- Replay chỉ đo logic scoring trên dữ liệu parse đã lưu, không phải một benchmark live mới hoặc xác nhận accuracy tuyển dụng. Báo cáo local: `benchmark/runs/enterprise-v9-saved-parser-replay.json`.

## Giới hạn

- Chưa đo lại độ ổn định parser bằng nhiều lượt live, chi phí toàn pipeline hoặc browser QA. Không tuyên bố production-ready chỉ vì test đã xanh.
- Số năm tổng vẫn không phải số năm liên quan đã được xác minh; HR cần kiểm tra thời gian và phạm vi công việc như phần giải thích yêu cầu.
- Không thay khóa API, không commit .env, không migrate/ghi dữ liệu production và không tự chấm lại hồ sơ thật.
- GitHub Actions trước đó bị chặn billing. Kiểm tra local không được trình bày như CI đã chạy thành công.
