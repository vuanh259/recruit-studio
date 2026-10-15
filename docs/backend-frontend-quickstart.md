# Recruit Studio: chạy với dịch vụ thật

Backend dùng PostgreSQL/pgvector và OpenAI cho xử lý ngôn ngữ, embedding và matching. Không có
mock store, dữ liệu mẫu hoặc fallback AI giả lập. Tệp gốc dùng storage provider cấu hình trong
`.env` (Supabase hoặc Google Drive). Không thay đổi database cho đến khi chạy migration.

## 1. Khởi chạy

Cài dependencies trong môi trường Python 3.11+:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Trong `.env`, cấu hình `AI_MODE=live`, `AI_PROVIDER=openai`, `OPENAI_API_KEY`,
`MODEL_NAME=gpt-4o-mini`, `EMBEDDING_MODEL=text-embedding-3-small`, `DATABASE_URL`, storage,
`CORS_ORIGINS=http://localhost:3000,http://localhost:5173`.
Xem [đăng ký, đăng nhập và phân quyền](accounts.md).

```powershell
.venv\Scripts\python.exe -m scripts.setup_workspace
.venv\Scripts\python.exe -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Migration runner chạy các file SQL trong `migrations/` theo thứ tự tên và bỏ qua những
migration đã được ghi nhận trong `schema_migrations`. Migration
`008_behavioral_competency_weights.sql` thêm trọng số năng lực hành vi và cập nhật trọng số
của các job cũ chưa có nhóm này; kiểm tra thay đổi đó trước khi chạy trên database đang dùng.
Nếu database có schema tự tạo, cần migration chuyển đổi riêng; không xóa bảng hay bỏ qua lỗi
để chạy baseline trên dữ liệu thật.

- Swagger: `http://127.0.0.1:8000/docs` → Authorize → nhập session token trả về từ API login.
- OpenAPI: `http://127.0.0.1:8000/openapi.json`.
- Base URL: `http://127.0.0.1:8000/api/v1`.
- Header cho mọi API nghiệp vụ: `Authorization: Bearer <session_token>`.
- `src.api.main:app` là alias cùng ứng dụng; không còn đường dẫn `/api` khác biệt.

Mỗi người dùng đăng nhập bằng email/mật khẩu. Đăng ký tạo tài khoản Recruiter hoặc Hiring Manager
đang hoạt động ngay. Admin quản lý đội ngũ tại `/admin/users` và có thể khóa hoặc đổi vai trò tài khoản;
các tài khoản dùng chung workspace của một tổ chức. Vai trò và quyền chi tiết: [accounts.md](accounts.md).

## 2. Thứ tự gọi API cho wizard

| Bước UI | API | Dữ liệu/chú ý |
|---|---|---|
| Danh sách JD | `GET /jobs` | Danh sách rỗng nếu chưa tạo, không tự thêm JD mẫu |
| Tạo JD bằng text | `POST /jobs` | JSON title, body, department/hiring_manager tùy chọn; trả job `id`, `jd_id`, `jd_version` |
| Tạo JD từ file | `POST /jobs/upload` | Multipart title + file PDF/DOCX; đọc text và lưu file gốc Drive |
| Sửa JD | `PUT /jobs/{job_id}` | Cùng body JSON như tạo; body thay đổi tạo snapshot JD mới |
| Đóng/tạm dừng JD | `PATCH /jobs/{job_id}/status` | DRAFT/OPEN/PAUSED/CLOSED; không xóa lịch sử |
| Gợi ý tiêu chí | `POST /jobs/{job_id}/analyze` | Dùng LLM đã cấu hình để trích kỹ năng, kinh nghiệm, học vấn, trách nhiệm và gợi ý trọng số; HR xác nhận trước khi lưu |
| Chỉnh trọng số | `PUT /jobs/{job_id}/weights` | 5 nhóm 0–1 tổng đúng 1: kỹ năng bắt buộc, kinh nghiệm, học vấn, kỹ năng ưu tiên/dự án, chứng chỉ/ngoại ngữ |
| HR xác nhận tiêu chí | `POST /jobs/{job_id}/criteria` | Tạo structured_jd revision; xem ví dụ phía dưới |
| Upload CV | `POST /resumes/upload` | Multipart candidate_name, candidate_email, job_id, file; trả resume_id và application_id |
| Nhập CV từ Drive | `POST /resumes/import-drive` | JSON url, candidate_name, candidate_email, job_id; đọc file bằng service account, tạo bản sao quản lý riêng |
| Đọc nội dung CV | `POST /resumes/{resume_id}/process` | Trả READY hoặc FAILED/NEEDS_TEXT kèm error; chỉ chạy screening khi READY |
| Chạy sàng lọc | `POST /applications/{application_id}/screening` | Header `Idempotency-Key` là UUID; dùng lại khi retry, tạo UUID mới khi muốn chấm lại |
| Bảng ứng viên | `GET /jobs/{job_id}/candidates` | Hỗ trợ status/search; chưa chấm có fit_score=null, match_tier=unscored |
| Chi tiết & bằng chứng | `GET /applications/{application_id}/screening` | Điểm gốc, điểm đã review, quote và locator dòng; screening_stale nếu JD/parse/trọng số đã thay đổi |
| Review tiêu chí | `POST /applications/{application_id}/criteria/{criterion_key}/review` | accepted/rejected, note; lấy key đúng từ chi tiết screening hiện tại |
| Duyệt/loại | `POST /applications/{application_id}/decision` | status, reason, reason_category tùy chọn; lưu history với HR actor |
| Câu hỏi phỏng vấn | `POST /applications/{application_id}/interviews/generate` | 3 mức; gọi lại không xóa câu hỏi/điểm đã có |
| Đổi câu hỏi | `POST /interviews/{evaluation_id}/variant` | Trả 409 nếu đã có điểm hoặc ghi chú |
| Chấm phỏng vấn | `PUT /interviews/{evaluation_id}/score` | score 1–5, notes |
| Scorecard | `GET /applications/{application_id}/scorecard` | Tổng/điểm trung bình và số câu đã chấm |
| Thống kê | `GET /analytics/campaign/{job_id}` | Đếm application; lý do loại chỉ thuộc job đó |
| Kho hiện tại | `GET /resumes/library` | Một CV hiện tại/người |
| Kho từng bị loại | `GET /talent-pool` | Giữ cả hồ sơ quá một tháng; không gán điểm JD mẫu |
| Đề xuất lại | `GET /jds/{jd_id}/recommendations` | Chỉ CV hiện tại, REJECT ở job khác, upload trong một tháng và điểm >85 |
| Đưa CV kho vào JD | `POST /jobs/{job_id}/applications` | JSON resume_id; không upload lại, không gia hạn last_uploaded_at |

Ví dụ xác nhận tiêu chí (HR nên nhập cụm từ cụ thể, tách riêng từng kỹ năng):

```json
{
  "required_skills": ["Python", "SQL"],
  "preferred_skills": ["Docker"],
  "experience_requirements": [],
  "education_requirements": []
}
```

Sau khi đổi nội dung JD, frontend gọi analyze/criteria lại. Sau khi đổi trọng số, chạy screening
lại với Idempotency-Key mới. Không hiển thị điểm cũ như kết quả của cấu hình mới; dùng
`screening_stale` trong chi tiết. Điểm gốc và bằng chứng cũ vẫn được giữ nguyên.

## 3. Quy tắc nghiệp vụ

- Chỉ PDF/DOCX, tối đa 10 MiB. Frontend phải bỏ PNG/JPG/WEBP/DOC/TXT/MD ở cả accept lẫn nhãn.
- Email HR cung cấp là khóa nhận diện ứng viên; chưa tự đọc email/SĐT từ CV. Cùng nội dung dùng
  lại file. CV mới cập nhật current_resume_id, giữ bản cũ cho lịch sử; cùng job tạo application
  mới khi nội dung CV khác. Các bảng UI phải dùng application_id, không dùng candidate_id làm
  định danh duy nhất của một lần ứng tuyển.
- Upload tối đa 50 file trong UI: gọi endpoint từng file, concurrency thấp (ví dụ 2–3), lưu kết quả
  riêng từng file để retry. Upload CV vẫn là một request cho mỗi file. Chấm nhiều hồ sơ của một JD dùng
  `POST /jobs/{job_id}/screening/batch`, trả luồng NDJSON theo tiến độ.
- File PDF scan/image-only hoặc có mật khẩu không được OCR. UI đọc trạng thái process và yêu
  cầu file có text, không hiển thị như CV đã được sàng lọc.
- REJECT không xóa CV. Một tháng tính theo lịch UTC từ last_uploaded_at, tính cả mốc biên.
  Upload lại cùng file gia hạn mốc; xem, chấm hoặc gắn CV từ kho không gia hạn.
- Chỉ điểm **>85** mới được đề xuất; đúng 85 không được. Người đã có application cho job mới
  hoặc đã HIRED không được đề xuất tự động. HR vẫn có thể chủ động chọn từ kho lưu trữ.
- Map UI: pending → PENDING, approved → SHORTLIST, rejected → REJECT. HIRED là tuyển chính thức,
  không đồng nghĩa SHORTLIST. Điểm cao không tự động duyệt ứng viên.
- Lỗi 401/403: phiên đăng nhập hết hạn hoặc vai trò không đủ quyền; 404: ID không tồn tại hoặc không thuộc quyền truy cập; 409: bước xử lý/phiên bản chưa sẵn sàng;
  413/415/422: file/input; 502/503: Drive/DB/cấu hình. Không coi lỗi là danh sách mẫu hợp lệ.

## 4. Giới hạn chấm điểm của bản chạy thử

Screening v1 là **độ phủ bằng chứng văn bản theo tiêu chí HR xác nhận**. So khớp cụm từ chuẩn hóa
hoa/thường/khoảng trắng, lưu quote thực tế. Trọng số lấy từ jobs và snapshot vào từng run;
nhóm không có tiêu chí được bỏ, các nhóm còn lại chuẩn hóa tổng thành 1. Không tìm thấy bằng
chứng dùng UNKNOWN và 0 điểm; không khẳng định ứng viên không có năng lực đó.

Matching gồm so khớp chính xác và alias đã khai báo; semantic matching bằng embedding chỉ chạy khi bật cờ tương ứng và qua chính sách kiểm soát của `skill_matching_policy.py`. Chưa suy luận số năm kinh nghiệm, bằng cấp tương đương hay kỹ năng đồng nghĩa ngoài registry.
Ví dụ yêu cầu “3 năm” không được tự suy từ ngày bắt đầu/kết thúc; HR cần xác minh. Review bị bác
giảm 6 điểm/tiêu chí theo draft, giữ nguyên điểm gốc; review accepted khôi phục phần điều chỉnh.

Rediscovery vẫn là skill coverage 80/20 required/preferred, không phải tổng fit_score 4 nhóm.
CV được đối chiếu trên extracted_text với kỹ năng của JD mới để tránh thiếu kỹ năng vừa được
thêm sau lần parse trước. Frontend phải ghi rõ “độ khớp kỹ năng” cho điểm đề xuất lại.

Câu hỏi phỏng vấn là template theo tiêu chí/gaps đã xác nhận, không phải LLM tự sinh. Không
trả dữ liệu cải thiện CV/confidence mẫu; endpoint insight mock cũ đã được bỏ.

## 5. Kiểm thử database riêng

```powershell
docker compose -f compose.test.yml up -d --wait
$env:TEST_DATABASE_URL='postgresql://recruit_test:local-test-only@127.0.0.1:55432/recruit_test'
.venv\Scripts\python.exe -c "import os, psycopg2; c=psycopg2.connect(os.environ['TEST_DATABASE_URL']); c.autocommit=True; c.cursor().execute('CREATE EXTENSION IF NOT EXISTS vector'); c.close()"
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.venv\Scripts\python.exe -m ruff check src tests
docker compose -f compose.test.yml stop
```

Tests dùng PostgreSQL/pgvector thật, mỗi test có schema riêng, parse PDF/DOCX thật; chỉ Google
Drive được giả lập trong test. Không dùng DATABASE_URL ứng dụng làm fallback. CI cũng chạy
PostgreSQL service để không âm thầm bỏ qua integration tests.

Transaction kết thúc trước khi trả response thành công bằng dependency scope="function".
Tham chiếu: [FastAPI yield scope](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/).

## 6. Đọc CV và cảnh báo chất lượng

- DOCX: đọc paragraph, bảng lồng nhau, header/footer và text box Word; không đếm hai lần các nhánh modern/legacy của cùng một box. Kiểm tra bảo mật vẫn xét cả nhánh không hiển thị.
- PDF: sắp xếp text layer theo tọa độ, ưu tiên đọc từng cột khi có khoảng cách cột rõ ràng; đây là heuristic, không bảo đảm mọi bảng/bố cục phức tạp.
- Cảnh báo riêng cho văn bản quá ít, ký tự lỗi, trang có ảnh lớn nhưng ít text, chữ xoay/bố cục phức tạp và nội dung Word chưa hỗ trợ. Cảnh báo không phải nhãn INJECTION, không tự trừ điểm và không tự bổ sung năng lực.
- Upload mới hiển thị cảnh báo từ preflight; sau sàng lọc, cảnh báo được lưu trong structured CV và hiện cùng cảnh báo ở phần kết quả đánh giá. Luồng Drive nhận cảnh báo khi xử lý/sàng lọc.
- Chưa có OCR: chữ nằm trong ảnh vẫn không được đọc. Tệp hoàn toàn không có text dùng được tiếp tục bị từ chối.
- Restart backend, refresh frontend (build lại nếu phục vụ bản production), rồi sàng lọc lại hoặc tải lại CV để áp dụng extractor mới. Bản snapshot/kết quả cũ không bị ghi đè tự động. Benchmark dùng text dataset không đo bước đọc PDF/DOCX; thay đổi code cần thư mục session mới.
