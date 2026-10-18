# Triển khai và bàn giao HireBrief

## Địa chỉ chính

**https://c4-app-104.onrender.com** là URL theo mẫu `c4-app-XXX`, dùng mã đội 104. Đăng nhập: https://c4-app-104.onrender.com/login. API docs: https://c4-app-104.onrender.com/docs. Database probe: https://c4-app-104.onrender.com/health/db.

**https://recruit-studio-1.onrender.com/** là **URL backup**, chỉ dùng khi URL chính thức gặp sự cố riêng ở service. Hai service chạy ứng dụng độc lập và dùng chung database/storage; không phải hai bộ dữ liệu tách rời.

## Cấu hình triển khai đã đối chiếu

- Repo deploy: https://github.com/vuanh259/recruit-studio, nhánh `main`.
- Render Free tại Singapore, Dockerfile `./Dockerfile`, Root Directory trống, Docker Build Context `.`.
- Docker build React và chạy FastAPI bằng Uvicorn ở cổng 8000.
- Đã chuyển 17 biến cấu hình từ service cũ và đối chiếu giá trị khớp trong bộ nhớ. Không ghi giá trị secret ra tài liệu hoặc commit.
- Source repo của đội: https://github.com/AI20K-Build-Phase-Cohort-4/P-104. Nhánh local có thể đi trước repo deploy; commit app cần được tích hợp có kiểm soát, không tự coi mọi thử nghiệm local đã chạy production.

## Kiểm tra trước khi nộp

1. Mở `/` và `/login`, xác nhận frontend tải đúng tài nguyên.
2. Gọi `/health/db`, yêu cầu HTTP 200 và JSON `{"status":"ok"}`; `/health` chủ yếu phản ánh cấu hình AI.
3. Dùng tài khoản demo Recruiter/Hiring Manager dành riêng cho BTC; chuyển thông tin đăng nhập qua kênh riêng, không trong README/repo công khai. Tài khoản BTC chưa được tạo hoặc xác minh trong lượt đóng gói này.
4. Tạo JD bằng dữ liệu demo, xác nhận tiêu chí, upload CV mẫu, chạy screening và đọc bằng chứng.
5. Chuyển hồ sơ cho HM, kiểm tra đúng quyền, phản hồi và scorecard; không dùng dữ liệu ứng viên thật khi trình diễn công khai.
6. Khi lỗi AI, phân biệt quota/key/model với lỗi database và storage; không dùng health database để kết luận tất cả dịch vụ đã khỏe.

## Render Free và lịch keep-alive

[Render Free](https://render.com/docs/free) ngủ khi không có inbound request trong 15 phút. Request tiếp theo khởi động service, thường mất khoảng một phút. Render cũng có thể chủ động restart Free instance.

Workflow đặt cron 5 phút nhưng GitHub không bảo đảm thời điểm chạy. Quan sát ngày 18/10/2026: các lượt 01:48, 04:03, 06:04, 07:59 và 12:45 (UTC+7), cách nhau nhiều giờ. Dấu xanh chỉ cho biết health probe thành công trong lần đó. Nó không chứng nhận web hoạt động liên tục giữa hai lần chạy. [GitHub mô tả lịch schedule có thể trễ hoặc bị bỏ](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

- **Giữ Free:** dùng dịch vụ monitor HTTP bên ngoài với chu kỳ 5 phút, kiểm tra `/health/db` đúng URL chính thức và xác thực JSON `status=ok`; theo dõi khoảng cách request thực tế. Đây là biện pháp giảm cold start, không cam kết luôn thức. Monitor cần được cấu hình trong tài khoản của nhóm; repository không tự tạo dịch vụ ngoài.
- **Cần mở ngay ổn định:** chuyển **compute instance của service chính** sang gói trả phí không tự ngủ. Đổi workspace plan không tự thay compute instance. Đây là quyết định có phí của nhóm, chưa thay đổi gói trong đợt này.
- **Trước demo:** mở URL chính sớm, chờ health database đạt, kiểm tra đăng nhập và chuẩn bị video/local deck dự phòng. Không liên tục ping backup để tránh tiêu hao gấp đôi giờ Free.
- **Backup:** dùng chung database/storage nên không phải phương án dự phòng khi database hoặc storage chung gặp lỗi.

## Theo dõi và phục hồi

Workflow `.github/workflows/keep-alive.yml` gọi URL chính mỗi 5 phút và xác thực JSON health. GitHub Actions có thể chậm; gói Render Free có thể ngủ, khởi động lại hoặc hết hạn mức. Hai service chia sẻ 750 giờ Free/workspace/tháng theo [Render](https://render.com/docs/free). Một lần workflow thành công không chứng nhận uptime dài hạn.

Khi lỗi deploy, xem Build/Runtime Logs, so sánh cấu hình biến và bản commit. Chỉ rollback bản ứng dụng sau khi đánh giá tương thích migrations; không xóa dữ liệu hoặc dùng database production cho test phá hủy.

Nhóm cần bảo đảm URL còn truy cập trong thời gian BTC chấm và sau Demo Day; lịch nộp/hạn cụ thể cần theo thông báo Cohort 4. Lượt chuẩn bị tài liệu không thay gói trả phí, không tắt service cũ và không nộp biểu mẫu BTC.
