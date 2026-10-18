# Video demo HireBrief

## Liên kết nộp

- Video: [Demo_Project.mp4](https://drive.google.com/file/d/1Vzb-zsfsRHuBOFR3gpQENfUVDdMD0tqb/view).
- Thư mục: https://drive.google.com/drive/folders/1JhcX5xND3m75_W5fjc0xeRTE0oqjQcq3.
- Sản phẩm: https://c4-app-104.onrender.com.

## Kiểm tra đã thực hiện

Ngày 18/10/2026, request tải video **không dùng cookie hoặc tài khoản đăng nhập** trả HTTP **206**, `Content-Type: video/mp4`, dải byte `0-16383/74770607`, không chuyển sang trang đăng nhập Google. Điều này xác nhận tệp public-by-link truy cập được bằng phiên chưa đăng nhập; không thay cho việc xem toàn bộ nội dung và nghe âm thanh trước giờ trình bày.

Trang Drive hiển thị tên Demo_Project.mp4 và thông báo bất kỳ ai có đường liên kết có thể truy cập, không yêu cầu đăng nhập. Không đổi quyền chia sẻ trong lượt kiểm tra.

Bản local cùng tên và kích thước 74.770.607 byte: 03:00, 1920×1080, 30 fps, video H.264, audio AAC stereo 48 kHz. Thời lượng nằm trong giới hạn tối đa 5 phút của checklist. Chưa đối chiếu hash bản Drive với bản local.

## Trước buổi demo

- Mở link bằng cửa sổ chưa đăng nhập và thử phát có tiếng.
- Kiểm tra video kể đủ vấn đề, luồng chính, kết quả AI và kết luận; thông số tệp không chứng nhận chất lượng nội dung.
- Kiểm tra không có API key, mật khẩu hoặc hồ sơ tuyển dụng thật không được phép chia sẻ trong khung hình.
- Giữ bản local làm phương án dự phòng; không commit video lớn vào Git.

Chỉ xuất và kiểm tra hồ sơ video trong lượt này; không dựng lại nội dung hoặc thay tệp Drive.
