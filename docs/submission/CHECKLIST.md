# Bảng kiểm bàn giao HireBrief

Đối chiếu PDF checklist do nhóm cung cấp với [Technical Book chương 13](https://phoenix.note.transformerlabs.ai/technical-book/chapter-13). URL nộp: **https://c4-app-104.onrender.com**. Hai mục tạm hoãn: Pitch deck và Báo cáo đánh giá.

| Hạng mục | Trạng thái | Bằng chứng hoặc việc cần xác nhận |
|---|---|---|
| Source code | Có | `src/`, requirements, Dockerfile, CI; chưa chạy lại toàn bộ regression trong lượt tài liệu |
| README | Đã bổ sung | Đúng chuỗi Problem → Solution → Tech Stack → Setup → Team, kèm Target user, MSSV và screenshot |
| Architecture | Có và đồng bộ tên | `ARCHITECTURE.md`, Mermaid, SVG; phân biệt scoring services với chat LangGraph |
| AI logs | Có bằng chứng phát triển; chưa đủ trace runtime | `docs/ai-logs.md`, metadata; kiểm tra Phoenix nhận log và bộ trace công khai trước khi nộp |
| Live URL | Đã chạy UI/database | https://c4-app-104.onrender.com; BTC demo account và nghiệm thu trọn luồng có đăng nhập còn cần xác nhận |
| Video | Có link, 3 phút | Drive public-by-link; cần xem lại nội dung/audio và quyền truy cập trong phiên chưa đăng nhập |
| Pitch deck | Tạm hoãn | Không tạo/chỉnh theo yêu cầu |
| Journal | Đã tổng hợp | `JOURNAL.md`, `docs/weekly-logs.md`, kết hợp hoạt động nhóm và Git đến 17/10 |
| Worklog | Đã tổng hợp | `WORKLOG.md`, `docs/worklog.md`, 37 ngày lịch 11/09–17/10; ngày thiếu dữ liệu ghi rõ |
| Báo cáo đánh giá | Tạm hoãn | Không sửa `eval/results/report.md`, không tự thêm user feedback/metrics |
| Secret demo | Đã bổ sung ignore | Chặn `.elevenlabs-key`, `.demo-accounts.json`; không đóng gói raw logs/credentials |
| Đồng bộ GitHub | Xuất bản bộ tài liệu lên repo đội | Kiểm tra lịch sử commit và nội dung nhánh main trên GitHub |
| Nộp BTC | Chưa thực hiện | Nhóm nộp link theo biểu mẫu; xuất bản GitHub không đồng nghĩa BTC đã tiếp nhận |

## Điều kiện trước khi đánh dấu sẵn sàng nộp

1. BTC có tài khoản demo phù hợp và đã chạy đủ luồng; thông tin đăng nhập gửi riêng.
2. Video phát được ở phiên chưa đăng nhập, nội dung/audio đạt yêu cầu và không lộ secret.
3. AI log development được nhận trên Phoenix; trace runtime đáp ứng yêu cầu có bằng chứng được phép chia sẻ.
4. Hai hạng mục đang tạm hoãn được nhóm hoàn thiện trước thời điểm nộp cuối cùng.
5. Tài liệu/mã nguồn thực tế xuất hiện ở nhánh remote mà BTC sẽ đọc.

## Khác biệt giữa nguồn

PDF dùng mốc 35/50 từ checklist repo cũ. Technical Book online chương 13 hiện liệt kê sáu tiêu chí, năm mức và yêu cầu đối chiếu thông báo BTC của cohort. Không tự quy đổi hai thang hoặc cam kết điểm. Trang sách mở đầu ghi Cohort 3 trong khi tài khoản đang chọn Cohort 4.
