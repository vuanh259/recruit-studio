# Đăng ký, đăng nhập và phân quyền

Ứng dụng dùng một workspace chung cho một tổ chức. Admin có đầy đủ quyền
Recruiter và thêm màn **Đội ngũ & phân quyền** tại `/admin/users`. Backend kiểm tra
quyền cho từng request; việc ẩn menu không thay thế kiểm tra quyền.

| Chức năng | Recruiter | Admin |
|---|---|---|
| JD, CV, sàng lọc, phỏng vấn, quyết định tuyển dụng, thống kê | Có | Có |
| Xem danh sách tài khoản | Không | Có |
| Duyệt đăng ký, khóa/mở tài khoản | Không | Có |
| Nâng/hạ vai trò thành viên khác | Không | Có |
| Tự đổi vai trò hoặc khóa chính mình | Không | Không |

## Khởi tạo trên Windows

Tại thư mục `P-104`, điền `DATABASE_URL` trong `.env`. Giữ
`DATABASE_SCHEMA=recruit_studio`: bản này dùng vùng dữ liệu riêng trong cùng database.
Không cần `HR_API_TOKEN`, `HR_AUTH_SUBJECT` hay `ALLOW_LEGACY_HR_TOKEN`.

Lần đầu chỉ cần thiết lập workspace và tạo Admin:

```powershell
.\.venv\Scripts\python.exe -m scripts.setup_workspace
cd frontend
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

Lệnh tạo Admin hỏi email, họ tên và mật khẩu (6–128 ký tự, nhập ẩn).
Dùng email chưa đăng ký trong workspace mới; lệnh không ghi đè tài khoản đang tồn tại.
Nếu đã có Admin, setup chỉ kiểm tra migration và không hỏi tạo lại.
Khi cập nhật workspace đang dùng phiên bản cũ, chạy
`.\.venv\Scripts\python.exe -m scripts.migrate` trước khi khởi động backend.
Migration `016_merge_hr_manager_to_admin.sql` chuyển tài khoản `HR_MANAGER`
thành `ADMIN`, giữ nguyên mật khẩu và các phiên đăng nhập hiện có.
Có thể tạo thêm Admin bằng `python -m scripts.create_manager` trên máy chủ.
Không có tài khoản/mật khẩu quản trị mặc định và không tự nâng người đăng ký đầu tiên.

Mở `/login` để đăng nhập Admin. Thành viên đăng ký tại `/register`, chọn vai trò
`RECRUITER` hoặc `HIRING_MANAGER`, được tạo với trạng thái `ACTIVE` và đăng nhập ngay.
Admin có thể cấp quyền quản trị hoặc khóa thành viên trong màn hình đội ngũ.
Đăng ký không cấp quyền quản trị; thành viên không tự đổi vai trò qua API.
Việc sửa vai trò/trạng thái được ghi trong `account_audit` và thu hồi phiên của người đó.

## Dữ liệu cũ và cấu trúc template

Workspace mới bắt đầu trống. Các tài khoản, JD, CV và tổ chức trong schema `public`
của phiên bản cũ giữ nguyên, không được trộn hoặc tự động sao chép vào workspace mới.
Tài khoản cũ không dùng để đăng nhập bản này. Nếu cần chuyển dữ liệu cũ, phải chuyển
có chọn lọc theo tổ chức, giữ đúng quan hệ giữa tài khoản, JD, CV và kết quả.

Ứng dụng chỉ đọc/ghi `DATABASE_SCHEMA`, không tự tìm bảng trong `public` khi thiếu bảng.
Riêng kiểu dữ liệu và toán tử pgvector dùng extension `public.vector`.
Cấu trúc template vẫn giữ `src/agents`, `src/api`, `src/core`, `src/models`,
`src/services`, `frontend`, `migrations`, `scripts`, `tests`.

## Xác thực

- Mật khẩu băm bằng scrypt với salt riêng; database chỉ giữ hash.
- Session token ngẫu nhiên, database giữ SHA-256 của token, hết hạn sau 12 giờ.
- Trình duyệt giữ token trong sessionStorage của tab; đăng xuất xóa phiên ở server.
- Login giới hạn 10 lần thử/email/15 phút, lưu ở PostgreSQL để áp dụng qua nhiều worker.
- Các request luôn kiểm tra trạng thái và quyền hiện tại trong database.
- Cơ chế HR token chung đã được bỏ; mỗi người dùng tài khoản riêng.

API: `POST /api/v1/auth/register`, `POST /api/v1/auth/login`,
`GET /api/v1/auth/me`, `POST /api/v1/auth/logout`,
`GET /api/v1/admin/users`, `PATCH /api/v1/admin/users/{id}`.

Phạm vi hiện tại chưa gồm xác minh email, quên mật khẩu qua email, MFA,
phân tách tổ chức hoặc giới hạn Recruiter theo từng JD. Khi triển khai public,
phục vụ qua HTTPS và bổ sung giới hạn lưu lượng tại reverse proxy cho đăng ký/đăng nhập.
