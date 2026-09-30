# Recruit Studio — Hướng dẫn API và Postman

Bộ này được đối chiếu với backend hiện tại. Bắt đầu tại đây, sau đó tra [chi tiết tất cả API và schema](API_REFERENCE.md). Xem [luồng frontend, quy tắc lưu trữ và cách khởi chạy](../backend-frontend-quickstart.md) để hiểu nghiệp vụ.

## 1. Các file cần dùng

| File | Dùng để làm gì |
|---|---|
| [API_REFERENCE.md](API_REFERENCE.md) | Method, URL, tham số, JSON mẫu, response model và giới hạn trường |
| [Recruit_Studio.postman_collection.json](Recruit_Studio.postman_collection.json) | Request đã cấu hình, tự lưu ID, kiểm tra response |
| [Recruit_Studio.local.postman_environment.json](Recruit_Studio.local.postman_environment.json) | Biến URL, token và thông tin ứng viên thử |
| [openapi.json](openapi.json) | Schema xuất trực tiếp từ FastAPI; có thể import vào công cụ khác |

Bộ này nằm trong `docs/api/`; không thay thế các file Word/Postman khác có sẵn ở `docs/` hoặc Downloads.

## 2. Chuẩn bị backend

Tại thư mục dự án, cấu hình `.env` theo `.env.example`: `DATABASE_URL`, `HR_API_TOKEN`, `HR_AUTH_SUBJECT`, `GDRIVE_KEY_PATH`, `GDRIVE_FOLDER_ID`. Token HR ít nhất 32 ký tự; service account phải có quyền truy cập nơi lưu file Drive.

```powershell
.venv\Scripts\python.exe -m scripts.migrate
.venv\Scripts\python.exe -m scripts.provision_hr
.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Migration và các request ghi dữ liệu tác động vào database đang cấu hình. Dùng database thử khi chạy demo.

- Swagger: <http://127.0.0.1:8000/docs> — bấm **Authorize** rồi nhập token.
- OpenAPI đang chạy: <http://127.0.0.1:8000/openapi.json>.
- `base_url` trong bộ Postman này là `http://127.0.0.1:8000`, **không thêm `/api/v1`**, vì request đã chứa prefix.
- Tất cả `/api/v1/*` dùng `Authorization: Bearer <HR_API_TOKEN>`. `/health` không cần token.
- Chưa có API đăng nhập/JWT; đây là cơ chế token HR cho bản tích hợp thử.

## 3. Import và chạy Postman

1. **Import** hai file JSON collection và environment trong thư mục này.
2. Chọn environment **Recruit Studio Local**. Điền `hr_token` bằng giá trị `HR_API_TOKEN` trên máy bạn, giữ token ở local. Không gửi hoặc commit bản export chứa token.
3. Đổi `candidate_name`, `candidate_email` nếu muốn. Không tạo environment variable trùng tên các ID: collection tự quản lý chúng.
4. Mở folder **01 - Luồng tuyển dụng**, request **05**. Vào **Body → form-data**, dòng `file`, chọn một PDF/DOCX thật trên máy. Các trường còn lại đã có biến.
5. Gửi lần lượt request **01 → 15**, xem **Test Results** sau từng bước. Có thể chạy riêng folder 01 bằng Collection Runner sau khi chọn file; môi trường chạy phải truy cập được file local.
6. Sau khi request quyết định HR đã trả `REJECT`, chạy riêng folder **02 - Đề xuất lại sau khi REJECT**.

**Không Run toàn collection.** Folder 03 chứa tất cả API để gọi riêng; có các request sửa trạng thái, JD và dữ liệu. Mỗi lần chạy lại folder 01 tạo một job mới. Đây là dữ liệu được lưu thật, không tự rollback.

Collection dùng Bearer auth kế thừa từ cấp collection. Upload dùng **form-data**, không dùng raw JSON và không tự đặt header `Content-Type`: Postman cần tự thêm boundary.

Nếu dùng Postman trên web và không kết nối được localhost, dùng Desktop Agent hoặc ứng dụng desktop.

## 4. Luồng chính và ID cần lấy

| Bước | API (sau `/api/v1`) | Kết quả / điều kiện |
|---|---|---|
| Tạo JD | `POST /jobs` | Lưu `id` thành `job_id`, và `jd_id` |
| Gợi ý tiêu chí | `POST /jobs/{job_id}/analyze` | HR xem và chỉnh; chưa thay bước xác nhận |
| Xác nhận | `POST /jobs/{job_id}/criteria` | Lưu `structured_jd_id`; cần trước khi chấm |
| Upload | `POST /resumes/upload` | Lưu `candidate_id`, `resume_id`, `application_id`, `drive_file_id` |
| Đọc CV | `POST /resumes/{resume_id}/process` | Phải có `status=READY` |
| Chấm | `POST /applications/{application_id}/screening` | Lưu `screening_result_id` |
| Xem chi tiết | `GET /applications/{application_id}/screening` | Điểm, bằng chứng, `criteria[].key`; lưu key đầu để thử review |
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
  "hiring_manager": "HR Demo",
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
  "drive_file_id": "<google-drive-file-id>",
  "cv_version": 1,
  "reused": false
}
```

Process thành công: `{"resume_id":"<uuid>","structured_cv_id":"<uuid>","status":"READY"}`. HTTP 200 với `status=FAILED` hoặc `NEEDS_TEXT` vẫn là xử lý thất bại; đọc trường `error`, không tiếp tục screening. Collection kiểm tra điều kiện này và dừng Runner nếu lỗi.

Screening lần đầu trả `screening_result_id`, `status=COMPLETED`, `fit_score`. Retry với cùng `Idempotency-Key` có thể chỉ trả ID và status; lấy điểm đầy đủ bằng GET screening. Collection giữ `run_key` khi retry; muốn chấm mới sau sửa JD/trọng số, xóa giá trị `run_key` trong collection variables để pre-request sinh UUID mới.

## 5. Thử đề xuất lại: điểm phải trên 85

Folder 02 tạo job mới và xác nhận kỹ năng Python, SQL, dùng riêng `target_job_id` và `target_jd_id`. Nó gọi:

```http
GET /api/v1/jds/{{target_jd_id}}/recommendations?min_score=85&limit=50
```

Điều kiện: CV hiện tại đã xử lý được, có lần `REJECT` ở job khác, upload trong **một tháng theo lịch UTC**, điểm kỹ năng **>85**, chưa có application cho job mới và chưa HIRED. Đúng 85 không được đề xuất. Đây là điểm skill coverage 80/20 required/preferred, không phải fit score screening bốn nhóm.

Để kiểm tra nhánh có kết quả, dùng CV thử có text rõ ràng chứa **Python** và **SQL**. Danh sách rỗng là kết quả hợp lệ nếu không đủ điều kiện. Collection kiểm tra mọi item có điểm >85; nếu rỗng sẽ dừng folder, không gắn nhầm CV cũ.

Response có `items`, `total_matches`, `eligible_count`, `unscorable_count`, `min_score`, `score_comparison`, `window`; mỗi item có `resume_id`, `candidate_id`, `score`, các kỹ năng khớp/thiếu. Request cuối lấy `resume_id` của đề xuất đầu rồi gọi `POST /jobs/{target_job_id}/applications`. Việc gắn CV từ kho **không gia hạn thời gian upload**. Muốn chấm hồ sơ vừa gắn, gọi tiếp POST rồi GET screening với `application_id` mới.

## 6. Quy tắc frontend cần biết

- Chỉ **PDF và DOCX**, tối đa **10 MiB/file**; không nhận ảnh, DOC, TXT. Không OCR: PDF scan cần thay bằng file có text.
- Email HR nhập, sau chuẩn hóa, dùng nhận diện ứng viên; chưa nhận diện tự động bằng số điện thoại trong CV.
- CV nội dung mới cập nhật bản hiện tại trong kho; lịch sử CV/application cũ vẫn giữ. Cùng ứng viên/cùng job nhưng nội dung mới có thể tạo application mới.
- Chưa có upload batch. Mỗi request nhận một file; giao diện nhiều file cần gọi riêng từng file và quản lý lỗi riêng.
- `PUT /jobs/{job_id}` dùng body đầy đủ như tạo job. Đổi nội dung cần xác nhận tiêu chí lại. Tổng bốn trọng số phải bằng 1.
- `screening_stale=true` nghĩa kết quả cần chấm lại. Điểm cao không tự quyết định tuyển.
- UI mapping: chờ → `PENDING`; shortlist → `SHORTLIST`; loại → `REJECT`. `HIRED` là tuyển chính thức.
- Review `rejected` giảm 6 điểm mỗi tiêu chí theo review mới nhất; `accepted` bỏ điều chỉnh đó. Điểm gốc được giữ.
- Đổi câu hỏi đã có điểm/ghi chú trả 409. Demo chỉ chấm một câu, không có nghĩa đã hoàn tất phỏng vấn.
- Xem CV bằng `GET /resumes/stream/{drive_file_id}` cần auth; frontend dùng fetch với token rồi tạo Blob URL.
- Import Drive dùng `POST /resumes/import-drive`: điền `drive_url`, email, tên, job. Service account cần quyền đọc file; backend tạo bản sao quản lý riêng. Không phải link công khai nào cũng đọc được bằng cấu hình hiện có.
- Matching hiện là bằng chứng văn bản, câu hỏi là template; chưa phải semantic matching/LLM đầy đủ. `/chat` không thay thế luồng lưu trữ/screening.

## 7. Tra lỗi khi thử

| Dấu hiệu | Kiểm tra |
|---|---|
| 401 | Đã chọn đúng environment, token có khớp `.env`? |
| 403 | Tài khoản cần role ADMIN/RECRUITER |
| 404 | ID có thật? Đã provision HR? GET screening cần kết quả đã hoàn tất |
| 409 | CV đã READY, tiêu chí đã xác nhận? Câu hỏi đã chấm/ghi chú? |
| 413 | File quá 10 MiB |
| 415 | Loại file/MIME không được hỗ trợ |
| 422 | UUID, field bắt buộc, enum, tổng trọng số hoặc nội dung file sai |
| 502/503 | Kiểm tra backend log, DB, cấu hình và quyền Drive; token chưa cấu hình cũng có thể trả 503 |
| HTTP 200 nhưng process thất bại | Đọc `status` và `error`, không chỉ nhìn HTTP code |
| Không có đề xuất | Kiểm tra REJECT, thời gian upload, kỹ năng, job khác và ngưỡng >85 |
| Biến `{{...}}` chưa có giá trị | Chạy bước sinh ID trước; xem Collection → Variables và response trước |

Lỗi FastAPI thường có `detail` dạng chuỗi hoặc mảng lỗi validation. `GET /health` chỉ kiểm tra ứng dụng phản hồi, không xác nhận kết nối DB/Drive. `/api/v1/status` cũng không phải trạng thái xử lý từng CV.

## 8. Cập nhật tài liệu sau khi sửa backend

```powershell
.venv\Scripts\python.exe -m scripts.export_api_reference
```

Lệnh xuất lại OpenAPI, reference, collection và environment với token trống. README hướng dẫn nghiệp vụ được giữ nguyên. Import lại collection khi API thay đổi; chọn lại file upload nếu cần.

Postman dùng [Collection schema v2.1](https://schema.postman.com/) và [workflow scripts](https://learning.postman.com/docs/tests-and-scripts/running-collections/building-workflows). `setNextRequest(null)` dừng Collection Runner; khi bấm Send từng request, bạn tự dừng nếu Test Results báo lỗi.
