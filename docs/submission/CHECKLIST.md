# Bảng kiểm bàn giao HireBrief

Đội Magician, P-104. Cập nhật ngày 18/10/2026. Link chính thức: **https://c4-app-104.onrender.com/**. Link backup: **https://recruit-studio-1.onrender.com/**.

| Hạng mục | Trạng thái | Tài liệu hoặc bằng chứng |
|---|---|---|
| Source code | Đã tích hợp vào main | Có p6, benchmark và báo cáo đánh giá; [nghiệm thu kỹ thuật](VERIFICATION_20261018.md) ghi kết quả và phạm vi |
| README | Có | Problem, Solution, Target user, Tech Stack, Setup, Team và liên kết nộp |
| Architecture | Có | Mermaid, SVG và sơ đồ chỉnh sửa được trong slide |
| AI logs | Nhóm tự quản lý | Giữ hồ sơ hiện có; không rà soát hoặc gửi lại logs trong đợt này |
| Live URL | Có URL chính và backup | Kết quả HTTP, giao diện và giới hạn cold start tại [nghiệm thu](VERIFICATION_20261018.md) |
| Video | Có link demo 3 phút, truy cập ẩn danh được | Request không đăng nhập trả 206, video/mp4; [hồ sơ video](../video-demo.md), thử phát có tiếng trước giờ trình bày |
| Pitch deck | Có | [PowerPoint 10 slide](../../presentation/pitch_deck.pptx), [PDF](../../presentation/HireBrief_P104.pdf) |
| Journal | Có | JOURNAL.md và docs/weekly-logs.md |
| Worklog | Có | WORKLOG.md và docs/worklog.md, ghi đóng góp các thành viên |
| Báo cáo đánh giá | Có | [Báo cáo](../../eval/results/report.md): metrics, test results, 10 phản hồi, phạm vi mẫu và phần còn cần cải thiện |
| Tài khoản BTC | Cần nhóm bàn giao riêng | Không công khai mật khẩu trong repo hoặc slide; phiên đang đăng nhập không thay thế tài khoản BTC |
| Nộp BTC | Nhóm thực hiện | Xuất bản GitHub không đồng nghĩa BTC đã tiếp nhận hồ sơ |

## Kiểm tra cuối trước giờ trình bày

1. Mở URL chính và kiểm tra `/health/db`. Render Free có thể cần khoảng một phút khởi động; mở sớm trước demo. Backup dùng chung database/storage nên không xử lý được sự cố của các thành phần dùng chung.
2. Đăng nhập bằng đúng tài khoản dành cho BTC. Thông tin đăng nhập chuyển qua kênh riêng.
3. Mở video ở phiên chưa đăng nhập và phát có tiếng. Giữ bản local dự phòng.
4. Dùng deck trong `presentation/`, các số đo giữ nguyên phạm vi và nguồn gốc, không công bố thành kết quả tuyển dụng thực tế.
5. Điền biểu mẫu nộp theo thông báo Cohort 4. AI logs do nhóm tự xác nhận ngoài phạm vi đợt hoàn thiện này.

Checklist repo gốc nêu 10 deliverables và cấu trúc pitch deck 10 slide. Khi có khác biệt thang chấm hoặc lịch nộp, dùng thông báo chính thức của Cohort 4; không tự quy đổi hoặc cam kết điểm.
