# Recruit Studio frontend

React 19 + Vite. Mã nguồn được chia theo trách nhiệm:

- `src/app`: khởi tạo ứng dụng và bảng route
- `src/components/landing`: các phần của trang giới thiệu công khai
- `src/components/layout`: thanh điều hướng và khung workspace
- `src/components/workflow`: bước tạo tiêu chí JD và nhập CV
- `src/components/workspace`: panel JD, ứng viên, bằng chứng, phỏng vấn và cài đặt
- `src/components/ui`: nút, hộp thoại, bảng và các thành phần dùng chung
- `src/pages`: màn hình ứng với từng route
- `src/context`: `AuthContext` (đăng nhập, phiên) và `WorkspaceContext` (dữ liệu nghiệp vụ)
- `src/services`: gọi API backend (`api.js`) và lưu bản nháp CV trong IndexedDB (`drafts.js`)
- `src/hooks`, `src/utils`, `src/data`: hook dùng chung, hàm định dạng/lọc/chấm và dữ liệu rubric
- `src/styles`: design token, style trang công khai và workspace

## Chạy

Trong thư mục `frontend/`:

```bash
npm ci
npm run dev
```

Vite dev server chuyển tiếp `/api` và `/health` đến FastAPI tại `127.0.0.1:8000`. Mở địa chỉ Vite in ra để phát triển.

Để FastAPI phục vụ giao diện ở cổng 8000, chạy `npm run build` trước. Backend phục vụ `frontend/dist/index.html` và `/static/dist/*`. Docker tự build bundle.

## Đăng nhập và phiên

- Trang giới thiệu nằm ở `/`; workspace bắt đầu từ `/dashboard`.
- Người dùng đăng nhập ở `/login` (hoặc đăng ký ở `/register`). Backend trả session token; `AuthContext` lưu token này vào `sessionStorage` của tab.
- Đăng xuất xóa token ở trình duyệt và gọi `POST /api/v1/auth/logout`. Phiên hết hạn sau 12 giờ; khi backend trả 401, giao diện xóa phiên và đưa về màn đăng nhập.
- Token không được đưa vào bundle. Màn Đội ngũ `/admin/users` chỉ hiển thị với Admin; backend vẫn kiểm tra quyền ở mọi request.
- Lỗi từ backend được hiển thị trực tiếp. Giao diện không thay bằng dữ liệu mẫu, điểm mẫu hay ứng viên mẫu.

Chi tiết vai trò và quyền truy cập: [accounts.md](../docs/accounts.md). Danh sách API: [API reference](../docs/api/API_REFERENCE.md).
