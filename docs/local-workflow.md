# Chạy luồng tuyển dụng với dữ liệu thật

## Cấu hình bắt buộc

Điền các giá trị thật vào `.env`: `AI_MODE=live`, `AI_PROVIDER=openai`, `OPENAI_API_KEY`,
`DATABASE_URL` trỏ tới PostgreSQL có extension `pgvector`
và thông tin storage. Không dùng các giá trị placeholder trong `.env.example`.

## Khởi động

Trong PowerShell tại thư mục project:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m scripts.setup_workspace
Push-Location frontend
npm ci
npm run build
Pop-Location
.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Mở `http://127.0.0.1:8000/login` và đăng nhập tài khoản vừa tạo. Xem [phân quyền](accounts.md). Ứng dụng tải danh sách JD
và ứng viên từ backend; nếu một dịch vụ chưa sẵn sàng, lỗi sẽ hiển thị thay vì tạo hồ sơ giả.

## Luồng thao tác

1. Tạo đợt tuyển bằng JD thật.
2. Phân tích JD, chỉnh tiêu chí và trọng số, chọn cấp bậc, rồi xác nhận.
3. Tải CV PDF/DOCX thật lên hoặc nhập từ Google Drive.
4. Chạy pipeline để phân tích tài liệu, tạo embedding, đánh giá và lưu kết quả vào PostgreSQL.
5. Mở hồ sơ, xem phần giải thích và đối chiếu từng trích dẫn với JD/CV.
6. Lưu review, quyết định recruiter và scorecard phỏng vấn.

Vite dev server có thể chạy bằng `npm run dev` trong `frontend/`; proxy API đến cổng 8000.
