# Triển khai và bàn giao HireBrief

## Địa chỉ chính

**https://c4-app-104.onrender.com** là URL theo mẫu `c4-app-XXX`, dùng mã đội 104. Đăng nhập: https://c4-app-104.onrender.com/login. API docs: https://c4-app-104.onrender.com/docs. Database probe: https://c4-app-104.onrender.com/health/db.

URL cũ https://recruit-studio-1.onrender.com vẫn hoạt động theo yêu cầu cuối cùng của nhóm. Hai service chạy ứng dụng độc lập và dùng chung database/storage; không phải hai bộ dữ liệu tách rời.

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

## Theo dõi và phục hồi

Workflow `.github/workflows/keep-alive.yml` gọi URL chính mỗi 5 phút và xác thực JSON health. GitHub Actions có thể chậm; gói Render Free có thể ngủ, khởi động lại hoặc hết hạn mức. Hai service chia sẻ 750 giờ Free/workspace/tháng theo [Render](https://render.com/docs/free). Một lần workflow thành công không chứng nhận uptime dài hạn.

Khi lỗi deploy, xem Build/Runtime Logs, so sánh cấu hình biến và bản commit. Chỉ rollback bản ứng dụng sau khi đánh giá tương thích migrations; không xóa dữ liệu hoặc dùng database production cho test phá hủy.

Nhóm cần bảo đảm URL còn truy cập trong thời gian BTC chấm và sau Demo Day; lịch nộp/hạn cụ thể cần theo thông báo Cohort 4. Lượt chuẩn bị tài liệu không thay gói trả phí, không tắt service cũ và không nộp biểu mẫu BTC.
