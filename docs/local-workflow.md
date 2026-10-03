# Chạy thử toàn bộ luồng local

Backend chạy local; Neon và Supabase vẫn là dịch vụ cloud, cần kết nối Internet.
Trong `.env`, đặt `AI_MODE=demo`. Các khóa dịch vụ chỉ nằm ở backend.

```powershell
.venv\Scripts\python.exe -m scripts.create_local_demo_files
.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 8001
```

Mở <http://127.0.0.1:8001/static/local-test.html>:

1. Tạo JD trên Neon → Xử lý JD + embedding.
2. Bấm **Dùng CV mẫu** hoặc chọn PDF/DOCX → Xử lý CV + embedding.
3. Chạy matching và lưu. Kết quả được ghi vào Neon.
4. Duyệt hồ sơ mẫu → Tạo câu hỏi → Lưu điểm từng mức.
5. Hỏi tài liệu qua RAG. Chế độ demo trả trích đoạn từ dữ liệu truy xuất.
6. Đọc lại từ Neon; tải lại trang và kiểm tra lần nữa.

Mở <http://127.0.0.1:8001/> để xem cùng việc làm và ứng viên trong giao diện chính.
Các hồ sơ `LOCAL E2E ...` / `LOCAL DEMO ...` là dữ liệu thử hư cấu; được giữ lại
để người dùng kiểm tra. Trang walkthrough giữ ID phiên test trong sessionStorage;
dữ liệu nghiệp vụ và file nằm trên Neon / Supabase.

Chạy kiểm tra tự động qua HTTP (tạo thêm một bộ dữ liệu thử):

```powershell
.venv\Scripts\python.exe -m scripts.check_local_workflow --base-url http://127.0.0.1:8001
```

Script kiểm tra upload/download đúng byte, parse CV/JD, vector search, matching,
review tiêu chí, shortlist, điểm phỏng vấn và analytics. Kết quả tóm tắt ghi vào
`local-workflow-result.json`, không chứa khóa bí mật.

`AI_MODE=demo` dùng parser từ khóa, embedding hash và phản hồi mẫu; không gọi model thật.
Khi sẵn sàng kết nối model, đặt `AI_MODE=live`, cấu hình provider rồi khởi động lại.
Embedding demo có tên riêng `demo-hash-v1`; khi đổi sang live cần xử lý lại tài liệu
để tạo embedding đúng model. Điểm demo chỉ dùng xác nhận luồng vận hành.

Sơ đồ: [PNG](architecture/recruit-studio-architecture.png) ·
[SVG có thể chỉnh sửa](architecture/recruit-studio-architecture.svg).
