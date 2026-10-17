# Bằng chứng AI logs HireBrief

Có **2265 bản ghi duy nhất** trong session và archive local được đối chiếu. Đây là nhật ký dùng trợ lý AI khi phát triển dự án, không tự động tương đương trace runtime của pipeline tuyển dụng.

- [Metadata đã loại nội dung prompt và response](submission/evidence/ai-log-metadata.json): thời gian, công cụ, model, commit nếu bản ghi có, độ dài và hash prompt.
- `.ai-log/` giữ cấu trúc tracked, nội dung JSONL được ignore; không đưa prompt thô hoặc khóa lên repo công khai.
- Pre-push hook local gọi các script thu thập và gửi AI logs. Hook có `|| true`, nên push thành công không chứng minh log đã gửi thành công. Những lần push triển khai trước đó có cảnh báo không tìm được Python qua alias Windows; cần kiểm tra nhận log trên Phoenix trước khi nộp.
- Runtime tracing là tùy chọn qua LangSmith. Chưa xác nhận có bộ 5–10 trace runtime được phép công khai; không đánh dấu yêu cầu này là hoàn tất.

Để kiểm tra hook: đọc `.git/hooks/pre-push`, đối chiếu `scripts/_pyrun.sh`, dùng môi trường Python hợp lệ theo hướng dẫn setup và kiểm tra dashboard AI Logs. Không sửa hook hoặc gửi lại toàn bộ log thô trong lượt đóng gói tài liệu này.
