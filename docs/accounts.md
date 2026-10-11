# Đăng ký, đăng nhập và phân quyền

Ứng dụng dùng một workspace chung (`DATABASE_SCHEMA`) cho một tổ chức. Có ba vai trò:
**ADMIN**, **RECRUITER** và **HIRING_MANAGER**. Backend kiểm tra quyền ở từng request
(`src/core/access.py`); việc ẩn menu ở frontend không thay thế kiểm tra này.

| Chức năng | Admin | Recruiter | Hiring Manager |
|---|---|---|---|
| Tạo JD, tải CV, chấm điểm, phỏng vấn, thống kê trên JD của mình | Có | Có (JD do mình phụ trách) | Không |
| Xem kho CV hiện tại (`/resumes/library`) | Có | Có | Không |
| Xem hồ sơ được chuyển trực tiếp cho mình và đưa quyết định | Có | Không | Có |
| Quản lý tài khoản: xem danh sách, tạo, đổi vai trò, khóa/mở | Có | Không | Không |
| Thêm tài khoản Admin mới | Có | Không | Không |
| Tự đổi vai trò hoặc khóa chính mình | Không | Không | Không |

Admin xem toàn bộ JD và hồ sơ của workspace. Recruiter chỉ thao tác trên JD có `recruiter_id` là mình.
Hiring Manager chỉ đọc và quyết định trên hồ sơ được Recruiter chuyển trực tiếp cho mình.

## Khởi tạo workspace

Tại thư mục `P-104`, điền `DATABASE_URL` trong `.env` và giữ `DATABASE_SCHEMA=recruit_studio`.

```powershell
.\.venv\Scripts\python.exe -m scripts.setup_workspace
cd frontend
npm.cmd run build
cd ..
.\.venv\Scripts\python.exe -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

`scripts.setup_workspace` áp dụng migration, rồi hỏi email, họ tên và mật khẩu (6–128 ký tự, nhập ẩn)
để tạo Admin đầu tiên nếu chưa có Admin đang hoạt động. Lệnh không ghi đè tài khoản đã tồn tại.

Có thể tạo thêm Admin trên máy chủ bằng `python -m scripts.create_manager`. Không có tài khoản
hay mật khẩu quản trị mặc định, và không tự nâng người đăng ký đầu tiên.

Khi cập nhật workspace từ phiên bản cũ, chạy `.\.venv\Scripts\python.exe -m scripts.migrate` trước khi khởi động backend.
Migration `016_merge_hr_manager_to_admin.sql` chuyển tài khoản `HR_MANAGER` thành `ADMIN`, giữ nguyên
mật khẩu và các phiên đăng nhập hiện có.

## Đăng ký và đăng nhập

- Mở `/register` để tạo tài khoản **RECRUITER** hoặc **HIRING_MANAGER**. Tài khoản được tạo với trạng thái
  `ACTIVE` và có thể đăng nhập ngay. Đăng ký không cấp quyền Admin.
- Mở `/login` để đăng nhập. Mật khẩu được băm bằng scrypt có salt riêng; database không lưu mật khẩu gốc.
- Đăng nhập trả session token dạng `rs_...`. Database chỉ lưu SHA-256 của token, hết hạn sau **12 giờ**.
- Trình duyệt giữ token trong `sessionStorage` của tab; đăng xuất xóa phiên ở server.
- Mỗi email chỉ được thử đăng nhập **tối đa 10 lần trong 15 phút**; lần thứ 11 trả `429` kèm `Retry-After: 900`.
  Bộ đếm tính mọi lần thử và được xóa khi đăng nhập thành công. Bộ đếm nằm trong PostgreSQL (`auth_login_limits`)
  nên áp dụng được qua nhiều worker.
- Mỗi request nghiệp vụ kiểm tra lại trạng thái tài khoản và vai trò trong database.

## Quản lý đội ngũ (Admin)

Màn **Đội ngũ & phân quyền** tại `/admin/users` dùng các API dưới đây:

- `GET /api/v1/admin/users`: danh sách tài khoản.
- `POST /api/v1/admin/users`: tạo tài khoản với vai trò và trạng thái chọn trước.
- `PATCH /api/v1/admin/users/{user_id}`: đổi vai trò hoặc trạng thái (`ACTIVE`, `PENDING`, `DISABLED`).
  Thao tác này thu hồi toàn bộ phiên đăng nhập cũ của người đó và ghi vào `account_audit`.
  Admin không thể tự đổi quyền hoặc khóa chính mình.

Khi Recruiter chuyển hồ sơ cho Hiring Manager, các API tra cứu sau giới hạn kết quả trong phạm vi được phép:

- `GET /api/v1/auth/members`: tài khoản hiện tại và các cộng tác viên đã có liên kết JD hoặc hồ sơ được chuyển. Không phải danh bạ toàn công ty.
- `GET /api/v1/auth/users/search?q=`: tìm Recruiter/Hiring Manager đang hoạt động theo email chính xác hoặc UUID.

## Session và API xác thực

| API | Mô tả |
|---|---|
| `POST /api/v1/auth/register` | Tạo tài khoản RECRUITER hoặc HIRING_MANAGER |
| `POST /api/v1/auth/login` | Đăng nhập, trả `token` và thông tin `user` |
| `GET /api/v1/auth/me` | Thông tin tài khoản đang đăng nhập |
| `POST /api/v1/auth/logout` | Xóa phiên hiện tại |

Các API nghiệp vụ dùng header `Authorization: Bearer <session_token>`. Token HR dùng chung cũ đã được bỏ;
không còn biến `HR_API_TOKEN`, `HR_AUTH_SUBJECT` hay `ALLOW_LEGACY_HR_TOKEN`.

## Dữ liệu cũ

Workspace mới bắt đầu trống. Dữ liệu trong schema `public` của phiên bản cũ không được trộn hoặc tự động
sao chép vào workspace mới, và tài khoản cũ không dùng để đăng nhập bản này. Nếu cần chuyển dữ liệu cũ,
phải làm có chọn lọc theo tổ chức và giữ đúng quan hệ giữa tài khoản, JD, CV và kết quả.

Ứng dụng chỉ đọc/ghi `DATABASE_SCHEMA`, không tự tìm bảng trong `public` khi thiếu bảng. Riêng kiểu
dữ liệu và toán tử pgvector dùng extension `public.vector`.

## Phạm vi chưa có

Chưa có xác minh email, quên mật khẩu qua email, MFA hoặc giới hạn Recruiter theo từng JD ngoài quyền sở hữu hiện tại.
Khi triển khai công khai, phục vụ qua HTTPS và đặt thêm giới hạn lưu lượng ở reverse proxy cho đăng ký và đăng nhập.
Chi tiết giới hạn của ứng dụng: [SECURITY.md](../SECURITY.md).
