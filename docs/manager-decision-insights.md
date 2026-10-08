# Kinh nghiệm từ quyết định Hiring Manager

Database là nguồn dữ liệu gốc. Bản tổng hợp riêng tư nằm tại
`data/<DATABASE_SCHEMA>/hiring_manager_decisions_summary.json` (version 2.0).
Không commit thư mục data. Các file version 1.0 ở `data/` không còn được đọc.

## Sử dụng

1. HM ghi nhận xét, chọn nhóm lý do, nhập tiêu chí chính và bằng chứng đã xác minh khi từ chối.
2. Quyết định và lý do có cấu trúc được lưu cùng transaction. Nhật ký trạng thái giữ cả lý do và bằng chứng khi quyết định được sửa lại.
3. Sau khi commit, hệ thống xuất lại JSON từ một kết nối mới. PostgreSQL advisory lock tuần tự hóa các lượt xuất; ghi file tạm rồi thay thế nguyên tử.
4. HR xem checklist tại Kinh nghiệm từ HM, phần giải thích hồ sơ và trước khi chuyển tiếp. Các tiêu chí trùng tiền lệ được nhắc xác minh, không tự trừ điểm hoặc loại ứng viên.
5. HM có thể cập nhật lại lý do. Duyệt lại hoặc chuyển sang chờ xem xét sẽ xóa lý do từ chối hiện hành; nhật ký vẫn giữ quyết định trước đó.

Ghi chú cũ được hiển thị nguyên văn để tham khảo. Không suy ra lý do HM từ các khoảng trống AI hoặc từ trạng thái REJECT của recruiter. API vẫn nhận phản hồi cũ chỉ có notes để tương thích, nhưng không biến chúng thành quy tắc tự động.

HR có thể duyệt hoặc loại CV mà không nhập lý do. Ghi chú quyết định của HR là
tùy chọn; khi để trống, hệ thống không tự điền lý do. Ghi chú HR không tham gia
checklist hoặc cảnh báo tiền lệ HM. Cảnh báo chỉ giúp HR xác minh các tiêu chí
từng được HM xác nhận là lý do từ chối, không thay đổi điểm hoặc tự loại CV.

HM có thể chọn tiêu chí từ chối mà không nhập bằng chứng. Thao tác **Từ chối**
xác nhận lý do và lưu `confirmed=true`; giao diện không có checkbox xác nhận riêng.
Nếu không nhập bằng chứng, nguồn là `HM_ASSESSMENT`, nội dung bằng chứng để trống.
Đổi tiêu chí sẽ xóa bằng chứng cũ. Khi chỉ sửa nhận xét, các lý do đã lưu được giữ lại.
Mỗi lý do có cấu trúc có `evidence_source` (CV, INTERVIEW hoặc HM_ASSESSMENT).
Gợi ý AI chỉ điền tiêu chí, không tạo bằng chứng hoặc kết luận thiếu kinh nghiệm.
Với nguồn CV, gửi nguyên văn câu trích dẫn: backend kiểm tra với CV của hồ sơ,
tự ghi `evidence_verified` và `source_cv_id`. Nguồn khác được ghi nhận theo xác nhận
của HM, không gắn nhãn đã xác minh bằng văn bản CV. Các lý do cũ thiếu nguồn/xác nhận
vẫn được giữ trong lịch sử nhưng cần HM cập nhật trước khi dùng làm tiền lệ tự động.

## Phạm vi và độ tin cậy

- Recruiter chỉ xem JD của mình; HM chỉ xem hồ sơ được chuyển trực tiếp cho mình. ADMIN dùng quyền hiện có của hệ thống.
- Gom và đối chiếu theo job_id, không theo chuỗi con tên vị trí; hai JD cùng tên không bị trộn. Đợt tuyển mới chưa có quyết định sẽ báo chưa có tiền lệ, không tự kế thừa tiêu chuẩn JD khác.
- Không dùng hồ sơ đang xem làm tiền lệ cho chính nó. Tiêu chí HR đã xác nhận đạt được bỏ khỏi cảnh báo. Kết quả screening cũ cần chạy lại trước khi đối chiếu.
- Chỉ so khớp nhãn tiêu chí chuẩn hóa chính xác cho kỹ năng/kinh nghiệm. Các lý do khác vẫn nằm trong checklist để HR xem xét thủ công.
- Không dùng điểm của hồ sơ bị loại làm điểm tối thiểu. Không tuyên bố hồ sơ an toàn chỉ vì chưa tìm thấy tiền lệ trùng.
- API đọc dữ liệu hiện tại từ database, không trả file toàn workspace cho người dùng. Bản JSON riêng tư chỉ phục vụ lưu trữ/xuất tổng hợp.
- Nếu xuất file lỗi, quyết định vẫn đã được lưu; hệ thống ghi log và thử xuất lại khi mở phần tổng hợp. Nút cập nhật trả lỗi rõ ràng nếu chưa xuất được. Dữ liệu gợi ý trực tiếp không bị cũ theo file.
- File là snapshot có thể dựng lại, không thay thế backup database. Khi triển khai nhiều máy, mỗi máy có bản xuất cục bộ; muốn một bản xuất vật lý dùng chung cần mount volume chung.

## Cập nhật database

Chạy `python -m scripts.migrate` bằng môi trường Python của dự án.
Migration `013_manager_rejection_reasons.sql` thêm cột JSONB, giữ nguyên các ghi chú cũ.
Sau đó mở phần Kinh nghiệm từ HM hoặc gọi tác vụ `sync_and_save_decisions()` để xuất snapshot mới.
