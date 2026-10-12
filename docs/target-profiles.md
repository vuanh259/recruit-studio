# Hồ sơ năng lực mục tiêu

Nhánh này thêm mục **Hồ sơ năng lực mục tiêu & CV mẫu** ở bước xác nhận tiêu chí JD và tab **Hồ sơ mục tiêu** trong chi tiết ứng viên, bao gồm chế độ Hiring Manager.

Chạy migration trước khi dùng: `python -m scripts.migrate`, sau đó khởi động lại backend và build frontend.

1. Xác nhận tiêu chí JD như bình thường.
2. Tạo bản nháp. Hệ thống lưu nguồn JD/phiên bản tiêu chí và tổng hợp lý do HM đã xác nhận có bằng chứng. Nội dung CV và ghi chú tự do không được đưa vào CV mẫu.
3. Xem các tiền lệ, chỉnh từng nhóm tiêu chí nếu cần, lưu thành phiên bản mới.
4. Duyệt và áp dụng. Chỉ tiêu chí có cấu trúc được ghi thành phiên bản JD xác nhận mới; luồng chấm hiện có sử dụng chúng ở lần chấm tiếp theo. Điểm đã lưu cần chấm lại.

CV mẫu là bản minh họa năng lực giả lập, không phải hồ sơ người thật và không phải đầu vào chấm điểm. Hệ thống không tự biến một lần từ chối thành tiêu chí bắt buộc, không sao chép tên, email hoặc đoạn CV thật. Việc tổng hợp không gọi thêm LLM nên không tăng số lượt AI trên luồng chấm CV.

Bản nháp bị chặn duyệt nếu JD, tiêu chí hoặc trọng số đã thay đổi. Mỗi lần sửa tạo phiên bản mới. Duyệt được tuần tự hóa theo job và thực hiện cùng transaction với tiêu chí; chỉ có một phiên bản được duyệt tại một thời điểm. Recruiter chỉ truy cập job của mình; HM chỉ truy cập job có hồ sơ được gửi đích danh. Feedback của bản nháp là ảnh chụp tại thời điểm tạo, cần tạo lại để cập nhật feedback mới.

API: `GET/POST /api/v1/jobs/{job_id}/target-profiles`, `POST /api/v1/jobs/{job_id}/target-profiles/{profile_id}/approve`. POST tạo bản nháp có thể nhận `ConfirmedCriteria` để lưu bản chỉnh sửa; không có body sẽ dùng tiêu chí hiện tại.
