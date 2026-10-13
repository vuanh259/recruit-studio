# Recruit Studio — Hướng dẫn API và Postman

Bộ này được sinh từ backend hiện tại bằng `scripts/export_api_reference.py` và kiểm tra bằng `scripts/validate_api_reference.py`. Bắt đầu tại đây, sau đó tra [chi tiết tất cả API và schema](API_REFERENCE.md). Luồng nghiệp vụ và quy tắc frontend nằm ở [backend quickstart](../backend-frontend-quickstart.md).

## 1. Các file cần dùng

| File | Dùng để làm gì |
|---|---|
| [API_REFERENCE.md](API_REFERENCE.md) | Method, URL, tham số, JSON mẫu, response model và giới hạn trường |
| [Recruit_Studio.postman_collection.json](Recruit_Studio.postman_collection.json) | Request đã cấu hình, lưu ID tự động, kiểm tra response |
| [Recruit_Studio.local.postman_environment.json](Recruit_Studio.local.postman_environment.json) | Biến URL, tài khoản đăng nhập, session token và thông tin ứng viên thử |
| [openapi.json](openapi.json) | Schema xuất trực tiếp từ FastAPI; có thể import vào công cụ khác |

## 2. Chuẩn bị backend

Tại thư mục dự án, cấu hình `.env` theo `.env.example`, tối thiểu `DATABASE_URL`, `DATABASE_SCHEMA`, storage (`SUPABASE_*` hoặc `GDRIVE_*`) và khóa AI của provider đang chọn.

```powershell
.venv\Scripts\python.exe -m scripts.setup_workspace
.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

`scripts.setup_workspace` áp dụng migration và tạo Admin đầu tiên nếu chưa có. Chi tiết tài khoản: [accounts.md](../accounts.md).

Migration và các request ghi dữ liệu tác động vào database đang cấu hình. Dùng database thử khi chạy demo.

- Swagger: <http://127.0.0.1:8000/docs>. Bấm **Authorize** sau khi đăng nhập và nhập session token.
- OpenAPI đang chạy: <http://127.0.0.1:8000/openapi.json>.
- `base_url` trong bộ Postman này là `http://127.0.0.1:8000`, **không thêm `/api/v1`**, vì request đã chứa prefix.
- API nghiệp vụ dưới `/api/v1/*` dùng `Authorization: Bearer <session_token>`. Token lấy từ `POST /api/v1/auth/login`, hết hạn sau 12 giờ.
- `/health`, `/api/v1/auth/login` và `/api/v1/auth/register` không cần token.

## 3. Import và chạy Postman

1. **Import** hai file JSON collection và environment trong thư mục này.
2. Chọn environment **Recruit Studio Local**. Điền `login_email` và `login_password` của một tài khoản đang hoạt động (Admin hoặc Recruiter). Giữ mật khẩu ở local; không gửi hoặc commit bản export có giá trị thật.
3. Chạy request **01. POST /api/v1/auth/login** trước. Test script lưu `session_token` vào environment; các request sau dùng token này.
4. Đổi `candidate_name`, `candidate_email` nếu muốn. Không tạo environment variable trùng tên các ID: collection tự quản lý chúng.
5. Mở folder **01 - Luồng tuyển dụng**, tìm request upload (`POST /api/v1/resumes/upload`). Vào **Body → form-data**, dòng `file`, chọn một PDF/DOCX thật trên máy. Các trường còn lại đã có biến.
6. Gửi lần lượt các request trong folder 01, xem **Test Results** sau từng bước. Có thể chạy riêng folder này bằng Collection Runner sau khi chọn file; môi trường chạy phải truy cập được file local.
7. Sau khi quyết định của Recruiter đã đặt `REJECT`, chạy riêng folder **02 - Đề xuất lại sau khi REJECT**.

**Không Run toàn collection.** Folder 03 chứa tất cả API để gọi riêng; có các request sửa trạng thái, JD và dữ liệu. Mỗi lần chạy lại folder 01 tạo một job mới. Đây là dữ liệu được lưu thật, không tự rollback.

Collection dùng Bearer auth kế thừa từ cấp collection. Upload dùng **form-data**, không dùng raw JSON và không tự đặt header `Content-Type`: Postman cần tự thêm boundary.

Nếu dùng Postman trên web và không kết nối được localhost, dùng Desktop Agent hoặc ứng dụng desktop.

## 4. Luồng chính và ID cần lấy

| Bước | API (sau `/api/v1`) | Kết quả / điều kiện |
|---|---|---|
| Đăng nhập | `POST /auth/login` | Lưu `token` thành `session_token` |
| Tạo JD | `POST /jobs` | Lưu `id` thành `job_id`, và `jd_id` |
| Gợi ý tiêu chí | `POST /jobs/{job_id}/analyze` | Recruiter xem và chỉnh; chưa thay bước xác nhận |
| Xác nhận | `POST /jobs/{job_id}/criteria` | Lưu `structured_jd_id`; cần trước khi chấm |
| Upload | `POST /resumes/upload` | Lưu `candidate_id`, `resume_id`, `application_id`, `drive_file_id` |
| Đọc CV | `POST /resumes/{resume_id}/process` | Phải có `status=READY` |
| Chấm | `POST /applications/{application_id}/screening` | Lưu `screening_result_id`; header `Idempotency-Key` là UUID |
| Xem kết quả | `GET /applications/{application_id}/screening` | Điểm, bằng chứng, `criteria[].key`; lưu key đầu để thử review |
| Kiểm định | `POST /applications/{application_id}/criteria/{criterion_key}/review` | `accepted` hoặc `rejected`, ghi chú tùy chọn |
| Sinh câu hỏi | `POST /applications/{application_id}/interviews/generate` | Mảng câu hỏi; lấy `id` thành `evaluation_id` |
| Chấm câu hỏi | `PUT /interviews/{evaluation_id}/score` | `score` từ 1–5; demo chấm câu đầu, UI cần lặp các câu còn lại |
| Tổng kết | `GET /applications/{application_id}/scorecard` | Số câu đã chấm, điểm tổng và trung bình |
| Quyết định | `POST /applications/{application_id}/decision` | Demo đặt `REJECT` để thử đề xuất lại |

`job_id` là đợt tuyển; `jd_id` là phiên bản nội dung JD. `candidate_id` là người; `resume_id` là phiên bản CV; `application_id` là lần ứng tuyển. Không dùng các ID thay thế lẫn nhau.

Ví dụ tạo JD:

```json
{
  "title": "Backend Developer",
  "department": "Engineering",
  "hiring_manager": "Hiring Manager Demo",
  "body": "Backend Developer. Required skills: Python, SQL.",
  "status": "OPEN"
}
```

HTTP 201 trả object có `id`, `jd_id`, `jd_version`, các thông tin job và số lượng hồ sơ. UUID cụ thể do backend tạo.

Upload thành công trả các trường sau (giá trị `<...>` bên dưới là minh họa, không gửi làm ID):

```json
{
  "status": "SUCCESS",
  "candidate_id": "<uuid>",
  "application_id": "<uuid>",
  "resume_id": "<uuid>",
  "drive_file_id": "<storage-file-id>",
  "cv_version": 1,
  "reused": false
}
```

Process thành công: `{"resume_id":"<uuid>","structured_cv_id":"<uuid>","status":"READY"}`. HTTP 200 với `status=FAILED` hoặc `NEEDS_TEXT` vẫn là xử lý thất bại; đọc trường `error`, không tiếp tục chấm. Collection kiểm tra điều kiện này và dừng Runner nếu lỗi.

Chấm trả `screening_result_id` và `status`; retry với cùng `Idempotency-Key` có thể chỉ trả ID và status. Lấy điểm đầy đủ bằng GET screening. Collection giữ `run_key` khi retry; muốn chấm mới sau khi sửa JD hoặc trọng số, xóa giá trị `run_key` trong collection variables để pre-request sinh UUID mới.

## 5. Thử đề xuất lại: điểm phải trên 85

Folder 02 tạo job mới và xác nhận kỹ năng Python, SQL, dùng riêng `target_job_id` và `target_jd_id`. Nó gọi:

```http
GET /api/v1/jds/{{target_jd_id}}/recommendations?min_score=85&limit=50
```

Điều kiện: CV hiện tại đã xử lý được, có lần `REJECT` ở job khác, upload trong **một tháng theo lịch UTC**, điểm kỹ năng **>85**, chưa có application cho job mới và chưa HIRED. Đúng 85 không được đề xuất. `min_score` không thể đặt thấp hơn 85. Đây là điểm skill coverage 80/20 required/preferred, không phải fit score của pipeline screening.

Để kiểm tra nhánh có kết quả, dùng CV thử có text rõ ràng chứa **Python** và **SQL**. Danh sách rỗng là kết quả hợp lệ nếu không đủ điều kiện. Collection kiểm tra mọi item có điểm >85; nếu rỗng sẽ dừng folder, không gắn nhầm CV cũ.

Response có `items`, `total_matches`, `eligible_count`, `unscorable_count`, `min_score`, `score_comparison`, `window`; mỗi item có `resume_id`, `candidate_id`, `score`, các kỹ năng khớp/thiếu. Request cuối lấy `resume_id` của đề xuất đầu rồi gọi `POST /jobs/{target_job_id}/applications`. Việc gắn CV từ kho **không gia hạn thời gian upload**. Muốn chấm hồ sơ vừa gắn, gọi tiếp `POST .../screening` rồi GET screening với `application_id` mới.

## 6. Quy tắc frontend cần biết

- Chỉ **PDF và DOCX**, tối đa **10 MiB/file**; không nhận ảnh, DOC, TXT. Không OCR: PDF scan cần thay bằng file có text.
- Email Recruiter nhập, sau chuẩn hóa, dùng nhận diện ứng viên; chưa nhận diện tự động bằng số điện thoại trong CV.
- CV nội dung mới cập nhật bản hiện tại trong kho; lịch sử CV/application cũ vẫn giữ. Cùng ứng viên/cùng job nhưng nội dung mới có thể tạo application mới.
- Chưa có upload batch cho CV. Mỗi request nhận một file; giao diện nhiều file cần gọi riêng từng file và quản lý lỗi riêng. Chấm nhiều hồ sơ của một JD dùng `POST /jobs/{job_id}/screening/batch` (NDJSON).
- `PUT /jobs/{job_id}` dùng body đầy đủ như tạo job. Đổi nội dung cần xác nhận tiêu chí lại. Năm nhóm trọng số phải có tổng bằng 1.
- `screening_stale=true` nghĩa kết quả cần chấm lại. Điểm cao không tự quyết định tuyển.
- Map trạng thái UI: chờ → `PENDING`; shortlist → `SHORTLIST`; loại → `REJECT`. `HIRED` là tuyển chính thức.
- Mỗi review `rejected` trừ 6 điểm khỏi điểm đã điều chỉnh (có sàn 0) cho tiêu chí đó; `accepted` bỏ điều chỉnh đó. Điểm gốc được giữ.
- Đổi câu hỏi đã có điểm/ghi chú trả 409. Demo chỉ chấm một câu, không có nghĩa đã hoàn tất phỏng vấn.
- Xem CV bằng `GET /resumes/stream/{drive_file_id}` cần auth; frontend dùng fetch với token rồi tạo Blob URL.
- Import Drive dùng `POST /resumes/import-drive`: điền `drive_url`, email, tên, job. Service account cần quyền đọc file; backend tạo bản sao quản lý riêng.
- Chấm điểm là đối chiếu bằng chứng văn bản theo tiêu chí. Embedding và LLM chỉ chạy khi bật cờ tương ứng và chỉ giải thích, không sửa điểm. `/chat` không thay thế luồng lưu trữ/screening.

## 7. Tra lỗi khi thử

| Dấu hiệu | Kiểm tra |
|---|---|
| 401 | Đã chạy request đăng nhập? `session_token` còn hạn 12 giờ? |
| 403 | Tài khoản đang hoạt động và có vai trò đủ quyền; xem bảng quyền trong [accounts.md](../accounts.md) |
| 404 | ID có thật? Có quyền truy cập JD/hồ sơ đó? GET screening cần kết quả đã hoàn tất |
| 409 | CV đã READY, tiêu chí đã xác nhận? Câu hỏi đã chấm/ghi chú? |
| 413 | File quá 10 MiB |
| 415 | Loại file/MIME không được hỗ trợ |
| 422 | UUID, field bắt buộc, enum, tổng trọng số hoặc nội dung file sai |
| 429 | Vượt giới hạn lưu lượng hoặc ngân sách AI; đọc `Retry-After`. Đăng nhập sai quá 10 lần/15 phút cũng trả 429 |
| 502/503 | Kiểm tra backend log, DB, cấu hình provider AI và storage |
| HTTP 200 nhưng process thất bại | Đọc `status` và `error`, không chỉ nhìn HTTP code |
| Không có đề xuất | Kiểm tra REJECT, thời gian upload, kỹ năng, job khác và ngưỡng >85 |
| Biến `{{...}}` chưa có giá trị | Chạy bước sinh ID trước; xem Collection → Variables và response trước |

Lỗi FastAPI thường có `detail` dạng chuỗi hoặc mảng lỗi validation. `GET /health` chỉ kiểm tra ứng dụng phản hồi, không xác nhận kết nối DB/storage/API key.

## 8. Cập nhật tài liệu sau khi sửa backend

```powershell
.venv\Scripts\python.exe -m scripts.export_api_reference
.venv\Scripts\python.exe -m scripts.validate_api_reference
```

Lệnh export xuất lại OpenAPI, API reference, collection và environment với mọi secret để trống. Script không cần kết nối database. README hướng dẫn nghiệp vụ được giữ nguyên. Import lại collection khi API thay đổi; chọn lại file upload nếu cần.

Postman dùng [Collection schema v2.1](https://schema.postman.com/) và [workflow scripts](https://learning.postman.com/docs/tests-and-scripts/running-collections/building-workflows). `setNextRequest(null)` dừng Collection Runner; khi bấm Send từng request, bạn tự dừng nếu Test Results báo lỗi.
