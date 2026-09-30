# Lưu CV/JD trên Supabase Storage

Database vẫn là Neon PostgreSQL qua `DATABASE_URL`. Supabase chỉ lưu file gốc.

```dotenv
STORAGE_PROVIDER=auto
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-backend-secret-key
SUPABASE_BUCKET=documents
```

`auto` chọn Supabase khi có `SUPABASE_URL`. Có thể đặt `supabase` hoặc `gdrive`
để chọn rõ nơi lưu file mới. Bucket phải tồn tại và tên phải khớp chính xác.
Dùng khóa backend `sb_secret_...` hoặc `service_role` cũ; không đưa khóa vào frontend.
Nên dùng bucket private cho CV; backend đọc file qua endpoint authenticated.
Tham khảo [API keys của Supabase](https://supabase.com/docs/guides/getting-started/api-keys).

Khởi động lại backend sau khi đổi `.env`:

```powershell
.venv\Scripts\python.exe -m uvicorn src.main:app --reload --port 8000
```

Upload CV/JD mới, xem file, xử lý CV và cleanup đều đi qua bộ định tuyến storage.
Các trường API/database `drive_file_id` và bảng `drive_uploads` giữ tên cũ để tương thích.
File Supabase dùng ID dạng `supabase:documents:<uuid>`; không cần đổi schema Neon.
Tên bucket được lưu trong ID nên đổi bucket mặc định không làm sai đường dẫn file cũ.

ID Google Drive cũ vẫn đọc/xóa qua Drive, cần giữ cấu hình service account nếu còn dùng
các file đó. Thay đổi này không tự sao chép file cũ sang Supabase. Upload lại nội dung
đã có có thể tái sử dụng bản Drive do cơ chế chống trùng nội dung.
Endpoint `import-drive` vẫn đọc nguồn từ Google Drive rồi lưu bản mới vào storage
đã chọn; nguồn Drive vẫn cần quyền đọc cho service account.

Kiểm tra tự động (không gọi Supabase thật):

```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

Test tích hợp database cần `TEST_DATABASE_URL` trỏ đến database test riêng.
Không dùng database Neon đang chạy làm database test.
