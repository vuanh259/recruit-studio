# Weekly Journal — Team P-104

Nhật ký tuần chính thức: [docs/weekly-logs.md](docs/weekly-logs.md).

Bao phủ 14/09–17/10/2026, tổng hợp từ commit, worklog, bản xuất hoạt động nhóm và các lần kiểm tra triển khai. Tuần 21–27/09 ghi lại brainstorm, bản draft dự án và demo HTML để xin feedback cải thiện. Mỗi tuần có mục tiêu, kết quả, khó khăn/giải pháp, bài học và kế hoạch. Tuần 12–18/10 ghi nhận đến 17/10; chưa ghi nhận công việc ngày 18/10.

## Tuần 12–18/10/2026 cập nhật đến 17/10

- **Mục tiêu:** hoàn thiện bằng chứng screening, kiểm thử matching, video demo và hồ sơ bàn giao.
- **Kết quả:** bổ sung benchmark MVP40 và MVP40 v2; sửa scoring, grounding và parsing; mở rộng bộ JD/CV kiểm thử; thêm thử nghiệm evidence contract opt-in. Nguồn và giới hạn từng phép đo nằm trong [benchmark](benchmark/README.md).
- **Triển khai 17/10:** đưa `https://c4-app-104.onrender.com` lên Render, sao chép và đối chiếu 17 biến cấu hình để service mới chạy độc lập. Giữ `https://recruit-studio-1.onrender.com` hoạt động; cả hai `/health/db` trả `status=ok`. Lịch ping 5 phút có thể trễ, không phải bảo đảm uptime.
- **Bàn giao:** README có Problem, Target user, Tech Stack, Team, URL sản phẩm và [video demo trên Drive](https://drive.google.com/drive/folders/1JhcX5xND3m75_W5fjc0xeRTE0oqjQcq3), tệp `Demo_Project.mp4`.
- **Khó khăn và giải pháp:** quota AI ảnh hưởng benchmark nên giữ checkpoint/phạm vi đánh giá; Render Free ngủ khi không có truy cập nên thêm kiểm tra database và lịch ping. Đối chiếu cấu hình trước khi chuyển ứng dụng sang service mới.
- **Bài học:** một health endpoint chỉ phản ánh đúng phần nó kiểm tra; kiểm tra database không chứng nhận AI/storage. Không so trực tiếp hai benchmark có nhãn/protocol khác nhau.
- **Kế hoạch tiếp:** nhóm review video và tài liệu, nghiệm thu đủ luồng upload → screening → HM review với tài khoản hợp lệ; theo dõi quota và giờ Free của hai service.

Nhật ký theo ngày và kết quả kiểm thử lịch sử: [WORKLOG.md](WORKLOG.md).


## B? sung ng?y 18/10/2026

- H?p nh?t c?c nh?nh c?n thi?u v?o main theo y?u c?u c?a V? Anh, x? l? xung ??t d?a tr?n ch?c n?ng v? ki?m th? h?i quy.
- Gi? evidence contract ? ch? ?? opt-in; b?o to?n c?c c?i ti?n ??c t?i li?u, grounding, phi?n ??ng nh?p v? giao di?n.
- Ghi l?i ngu?n nh?nh, quy?t ??nh x? l? xung ??t v? k?t qu? ki?m th? t?i [b?n ghi t?ch h?p main](docs/integration-main-20261018.md). Kh?ng th?c hi?n b?o c?o ??nh gi? m?i ho?c pitch deck.
