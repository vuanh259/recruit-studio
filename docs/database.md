# Recruit Studio — database

Luồng backend và cách gọi API theo wizard: [Hướng dẫn frontend và chạy thử](backend-frontend-quickstart.md).

## Phạm vi và cách chạy

Schema được xây dựng bằng chuỗi migration trong `migrations/`, từ `001` đến `018`. Migration
`001_recruitment.sql` là **baseline cho database mới**; không dùng baseline để xóa hoặc tạo lại
các bảng đang chạy. Dự án dùng PostgreSQL với extension pgvector.

| Migration | Nội dung chính |
|---|---|
| `001_recruitment.sql` | Baseline: jobs, jds, candidates, CV/application, screening, criteria, evidence |
| `002_hr_current_cv.sql` | CV hiện tại trong kho; cho phép nộp lại cùng job với CV khác |
| `003_recent_talent_pool.sql` | `last_uploaded_at` cho kho ứng viên bị loại |
| `004_interview_and_workflow_enhancements.sql` | Phỏng vấn 3 mức (`interview_evaluations`), `interview_scorecards`, `reason_category`, `campaign_funnel_metrics` |
| `005_connected_workflow.sql`, `005_document_processing_pipeline.sql` | `updated_at`, audit review tiêu chí; trạng thái xử lý tài liệu và chunks |
| `006_jd_processing_state.sql` | Trạng thái xử lý của JD, tách khỏi nội dung JD bất biến |
| `007_job_deletion.sql` | Xóa job khỏi giao diện nhưng giữ bằng chứng chấm điểm |
| `008_behavioral_competency_weights.sql` | Trọng số năng lực hành vi theo cấp bậc |
| `008_user_accounts.sql` | Mở rộng `users` cho email/mật khẩu; tạo `user_sessions` (không còn dùng) |
| `009_account_auth.sql` | `auth_sessions`, `auth_login_limits`, `account_audit` |
| `009_multi_tenant_organizations.sql` | `organizations` và cột `org_id` |
| `010_detach_applications.sql`, `010_direct_manager_delivery.sql` | Giữ lịch sử khi ứng tuyển bị rút; chuyển hồ sơ trực tiếp cho Hiring Manager |
| `011_candidate_names_from_cv.sql`, `011_resume_reapplication.sql` | Sửa tên hiển thị theo CV; cho phép gắn lại CV đã rút |
| `012_hr_manager_role.sql` | Cho phép vai trò Hiring Manager |
| `013_manager_feedback_notifications.sql` | Thông báo phản hồi từ Hiring Manager |
| `014_manager_rejection_reasons.sql` | Lý do từ chối có cấu trúc do Hiring Manager nhập |
| `015_persistent_campaign_numbers.sql` | `campaign_numbers` giữ số đợt tuyển khi JD bị xóa |
| `016_merge_hr_manager_to_admin.sql` | Chuyển tài khoản `HR_MANAGER` thành `ADMIN` |
| `017_hm_normalization_queue.sql` | `hm_normalization_jobs`: hàng đợi chuẩn hóa lý do của Hiring Manager |
| `018_certification_language_criteria.sql` | Chứng chỉ và ngoại ngữ là tiêu chí riêng (`category` mới trong `jd_criteria`) |

Migration đã áp dụng không được sửa để giữ nguyên checksum; thay đổi sau đó nằm trong file mới.
Bản tóm tắt trên lấy từ phần đầu mỗi file; chi tiết ràng buộc xem trong chính file SQL.

```powershell
# DATABASE_URL được đọc từ .env; trỏ tới database mới trước khi chạy.
.venv\Scripts\python.exe -m scripts.migrate
```

Runner chạy trong transaction, khóa migration để tránh chạy đồng thời, lưu checksum trong
`schema_migrations`; chạy lại không tạo trùng. Nếu bảng nghiệp vụ đã tồn tại hoặc migration đã
áp dụng bị sửa, runner dừng. Với database cũ: xuất schema, đối chiếu kiểu ID/tên bảng/dữ liệu,
viết migration chuyển đổi riêng và kiểm thử trên bản sao trước. Không đổi UUID trực tiếp từ
ID văn bản cũ; phải lập bảng ánh xạ nếu cần chuyển kiểu.

## ERD

```mermaid
erDiagram
    organizations o|--o{ users : members
    organizations o|--o{ jobs : owns
    users ||--o{ auth_sessions : sessions
    users o|--o| candidates : account
    users o|--o{ jobs : recruiter
    candidates ||--o{ candidate_resumes : versions
    candidates o|--o| candidate_resumes : current_cv
    candidates ||--o{ job_applications : submits
    jobs ||--o{ job_applications : receives
    candidate_resumes ||--o{ job_applications : submitted_cv
    jobs ||--o{ jds : versions
    candidate_resumes ||--o{ structured_cv : parse_revisions
    jds ||--o{ structured_jd : parse_revisions
    structured_jd ||--o{ jd_criteria : criteria
    job_applications ||--o{ screening_results : runs
    jds ||--o{ screening_results : jd_snapshot
    structured_cv ||--o{ screening_results : parsed_cv
    structured_jd ||--o{ screening_results : parsed_jd
    screening_results ||--o{ criterion_results : scores
    jd_criteria ||--o{ criterion_results : evaluated
    screening_results ||--o{ verification_history : reviews
    users ||--o{ verification_history : reviewer
    job_applications ||--o{ application_status_history : transitions
    job_applications ||--o{ interview_evaluations : evaluated_by
    users ||--o{ interview_evaluations : interviewer
    structured_cv o|--o{ document_chunks : cv_source
    structured_jd o|--o{ document_chunks : jd_source
    domain_knowledge o|--o{ document_chunks : knowledge_source
    document_chunks ||--o{ chunk_embeddings : vectors
    embedding_models ||--o{ chunk_embeddings : model
```

`document_chunks` phải có đúng một nguồn trong ba nguồn CV/JD/knowledge. Không có các bảng
`jd_embeddings`, `cv_embeddings` trùng chức năng: vector nằm tại `chunk_embeddings`, nội dung
và vị trí nguồn nằm tại `document_chunks`. `locator` dùng page/section hoặc character offsets.

## Quy tắc dữ liệu

- ID nghiệp vụ là UUID; timestamps dùng `timestamptz`.
- Người dùng hệ thống là Admin, Recruiter hoặc Hiring Manager (xem [accounts.md](accounts.md)); Recruiter
  chủ động tải JD và CV. Ứng viên là dữ liệu do Recruiter quản lý, không cần có tài khoản. Cột user_id cũ
  là tùy chọn và không dùng để nhận diện khi upload.
- Email candidate được trim + lowercase và unique toàn hệ thống. Mỗi tổ chức có
  `org_id` trên users, jobs, candidates và job_applications; dữ liệu cũ có `org_id` rỗng vẫn đọc được,
  nên chưa coi đây là cách ly tenant đầy đủ. Recruiter gửi email ứng viên cùng file; chưa có parser tự đọc email từ CV.
  Không nhận diện bằng tên hoặc số điện thoại. Email khác được xem là ứng viên khác; email dùng
  chung cần người dùng xử lý trước, không dùng làm khóa nhận diện cho hai người khác nhau.
- Tên thống nhất: `candidate_resumes` thay `cv_documents`; `job_applications` thay `applications`.
- `candidates.current_resume_id` trỏ đến CV vừa được HR chọn/upload, thuộc đúng ứng viên.
  View `candidate_library` và API kho chỉ trả một CV hiện tại/người. CV mới thay thế CV cũ
  trong kho; các file và phiên bản lịch sử vẫn được giữ để giải thích kết quả chấm trước đó.
- Một candidate/job/resume có một application. Upload CV khác cho cùng job tạo submission
  mới với trạng thái PENDING, không mang theo điểm và quyết định của lần trước. CV nộp cho
  application cũ không đổi. Retry cùng CV/job trả lại submission đã tồn tại.
- Cùng candidate và SHA-256 dùng lại cùng CV. Nội dung khác được cấp version tăng dần.
  Khóa hàng candidate bảo vệ việc cấp version khi hai request chạy đồng thời.
  Upload lại nội dung của phiên bản cũ sẽ chọn chính phiên bản đó làm CV hiện tại;
  số version biểu thị thứ tự tạo bản nội dung, không phải thời điểm chọn lại.
  CV mới bắt đầu PENDING và cần parse/embedding/chấm mới; không dùng kỹ năng của CV trước.
- Composite foreign key bảo đảm application dùng CV của đúng candidate; screening dùng đúng
  CV của application, đúng JD của job và đúng phiên bản parse; criterion thuộc đúng parsed JD.
- JD, parsed CV/JD, tiêu chí, knowledge/chunks là các bản chụp không sửa/xóa qua thao tác thông
  thường. Muốn chỉnh thông tin parse phải INSERT revision mới. Metadata nguồn của CV cũng bất biến.
- Mỗi screening run có `run_key` unique, bộ cấu hình chấm JSONB (bao gồm trọng số/threshold),
  scoring version, analyzer model, prompt version. `fit_score` trong 0–100; hoàn tất phải có
  điểm và `completed_at`. Run đã COMPLETED/FAILED không sửa; chấm lại tạo run mới.
- Ghi criterion results trước khi đánh dấu run hoàn tất. `evidence` là array, mỗi phần tử nên
  chứa `source_kind`, `source_id`, `quote`, `page`/`section`/`start`/`end`. Service chấm phải kiểm
  tra locator và quote khớp văn bản nguồn; database hiện chỉ ràng buộc hình dạng array.
- `verification_history` append-only, lưu reviewer, before/after và reason; không ghi đè điểm
  AI. UI cần kết hợp kết quả AI với review mới nhất khi hiển thị bản đã duyệt.
- `application_status_history` lưu chuyển trạng thái có actor. API quyết định HR ghi history
  và UPDATE application trong cùng transaction sau khi khóa application.
- Processing status của CV và screening độc lập với recruiter status của application.
- Không lưu ranking cố định: tính từ các run hoàn tất trên cùng JD và cấu hình chấm, chọn
  đúng một run/candidate trước khi xếp hạng để tránh chấm lại tạo nhiều dòng.
- Không cascade xóa hồ sơ tuyển dụng. Chính sách lưu trữ/xóa dữ liệu phải được triển khai riêng;
  các trigger bảo vệ lịch sử không thay thế quy trình xóa dữ liệu có kiểm soát.

## Upload API

`POST /api/v1/resumes/upload` trên entry point `src.main:app` (entry point cũ
`src.api.main:app` hiện là alias cùng ứng dụng và cùng prefix `/api/v1`). Form:

| Field | Giá trị |
|---|---|
| candidate_name | Tên không rỗng |
| candidate_email | Email ứng viên; server chuẩn hóa và tìm/tạo candidate |
| job_id | UUID job tồn tại và OPEN |
| file | PDF/DOCX tối đa 10 MiB |

Không cần gửi `candidate_id` hoặc `cv_version`: server nhận diện qua email và cấp số. Response gồm `candidate_id`, `application_id`,
`resume_id`, `drive_file_id`, `cv_version`, `reused`.

- Retry cùng candidate/job/nội dung trả application cũ, không upload thêm file.
- Cùng CV nộp job khác dùng lại resume và file.
- Email trùng: cập nhật tên theo HR nhập và chuyển CV hiện tại sang file vừa tải lên.
- Application đã có CV khác: tạo submission mới, giữ nguyên kết quả và CV của submission cũ.
- `GET /api/v1/resumes/library?limit=50&offset=0` lấy kho CV hiện tại, mỗi ứng viên một dòng.
- Chỉ nhận PDF/DOCX; từ chối PNG/JPG/WEBP. Ảnh UI tham chiếu ghi nhận các định dạng ảnh cần
  được sửa ở frontend thành “PDF, DOCX · 10 MB/tệp”; repo hiện chưa có source frontend đó.
- Kiểm tra extension, MIME, PDF signature, cấu trúc ZIP cơ bản của DOCX và kích thước.
- Sau upload, gọi `POST /api/v1/documents/resumes/{resume_id}/process`. Pipeline tải file từ
  Drive, trích xuất text, phân loại CV/JD, gọi structured parser, tạo revision `structured_cv`,
  chia chunk và có thể tạo embedding. PDF scan-only chuyển sang `NEEDS_TEXT`; lỗi khác chuyển
  sang `FAILED`. Trạng thái và revision mới nhất đọc qua endpoint `/status` tương ứng.
- Endpoint `POST /resumes/{resume_id}/process` cũ vẫn hỗ trợ đọc nội dung PDF/DOCX. `NEEDS_TEXT`
  dành cho file không có text và chưa hỗ trợ OCR; `FAILED` dành cho file hỏng, có mật khẩu hoặc
  lỗi tải Drive.

Email là khóa nhận diện hồ sơ ứng viên, **không phải xác thực người dùng**. API nghiệp vụ
yêu cầu session token từ đăng nhập email/mật khẩu và kiểm tra role trong users.
Mọi tài khoản dùng chung workspace `DATABASE_SCHEMA=recruit_studio`; quyền được kiểm tra theo vai trò.
Xem [hướng dẫn tài khoản](accounts.md) để tạo Admin và duyệt thành viên.

## Storage và transaction

Tệp gốc đi qua storage đã cấu hình (Supabase hoặc Google Drive). Bảng `drive_uploads` và các trường
`drive_file_id` giữ tên cũ để tương thích; với Supabase, ID có dạng `supabase:<bucket>:<uuid>`.
Chi tiết cấu hình: [Supabase Storage và PostgreSQL](supabase-storage.md).

1. Cấp file ID trước (Drive pre-generated ID hoặc ID Supabase), lưu `drive_uploads(PENDING)` và commit.
2. Khóa hàng journal, kiểm tra job/candidate và trùng application.
3. Upload bằng ID đã đăng ký, ghi resume/application, đổi journal ATTACHED trong cùng transaction.
4. Nếu thất bại: rollback, kiểm tra lại journal và tham chiếu DB trước khi xóa file. Nếu COMMIT
   đã thành công nhưng response bị mất, state ATTACHED ngăn xóa file hợp lệ.
5. Nếu DB/Drive lỗi hoặc process chết, journal còn lại để worker retry. HTTP request vẫn giữ
   transaction khi gọi Drive; phù hợp MVP, cần worker/queue nếu tải lớn.

Chạy theo lịch mỗi giờ (script chỉ xử lý tối đa 100 mục PENDING quá một giờ mỗi lần):

```powershell
.venv\Scripts\python.exe -m scripts.cleanup_uploads
```

Worker kiểm tra lại trạng thái dưới row lock. Drive 404 được coi là đã dọn; lỗi khác giữ PENDING
để retry. Lịch chạy worker chưa được tự động cài vào máy/deployment.

## Đề xuất lại CV chưa đạt cho JD mới

Migration `003_recent_talent_pool.sql` lưu `last_uploaded_at` riêng với thời điểm tạo phiên bản.
Mỗi upload thành công, kể cả upload lại cùng file, cập nhật mốc này. Việc chấm lại, xem CV hoặc
thay trạng thái REJECT không gia hạn. HTTP retry thành công cũng được tính là nhận lại file.
Dữ liệu cũ dùng created_at để backfill vì chưa có lịch sử upload đầy đủ.

- CV bị REJECT vẫn lưu. Một tháng là **một tháng theo lịch UTC**, có tính đúng mốc ranh giới;
  quá hạn chỉ ngừng đề xuất, không xóa CV.
- Chỉ xét CV hiện tại đã từng bị HR đánh dấu REJECT ở job khác, không lấy phiên bản cũ.
- Không đề xuất người đã có application cho job đích hoặc đã HIRED. CV chưa parse/READY hay
  parse sai cấu trúc không được chấm, được tính trong `unscorable_count`.
- `GET /api/v1/jds/{jd_id}/recommendations?min_score=85&limit=50` tính lại trên parsed JD
  được chọn và parsed CV mới nhất mỗi lần gọi; không dùng điểm của JD trước. Không tự tạo
  application, đổi trạng thái hay liên hệ ứng viên. HR xem xét rồi chọn CV để nộp cho job mới.
- MVP chấm **độ phủ kỹ năng**, chưa phải fit score AI đầy đủ: required_skills chiếm 80%,
  preferred_skills 20%; chỉ có một nhóm thì nhóm đó chiếm 100%. Dữ liệu là array chuỗi trong
  structured_cv.data.skills và structured_jd.data.required_skills/preferred_skills. Chuẩn hóa
  hoa/thường và khoảng trắng; chưa xử lý từ đồng nghĩa, kinh nghiệm hay học vấn. Mặc định
  chỉ đề xuất khi điểm **lớn hơn 85/100** (85 bị loại, 85.01 được xét) và trả matched/missing
  skills để HR kiểm tra. API chỉ cho tăng ngưỡng, không cho hạ dưới 85; so sánh luôn là `>`.
- Frontend gọi endpoint sau khi HR xác nhận tiêu chí qua `POST /jobs/{job_id}/criteria`.
  JD có thể được tạo từ text hoặc upload PDF/DOCX; API trả 409 nếu JD chưa sẵn sàng. Không tự nhận định
  một hồ sơ là REJECT chỉ dựa trên điểm AI cũ.
- Sau khi tạo Job/JD, frontend gọi `POST /api/v1/documents/jobs/{job_id}/jd/process` để tạo
  structured revision và chunks. API recommendation vẫn trả 409 nếu JD chưa sẵn sàng.
  Không tự nhận định một hồ sơ là REJECT chỉ dựa trên điểm AI cũ.

## Phỏng vấn, Scorecard và Campaign Analytics

Migration `004_interview_and_workflow_enhancements.sql` đồng bộ luồng tuyển dụng với UI và bổ sung hệ thống phỏng vấn:

- **Đồng bộ Jobs & Applications:**
  - Thêm `jobs.department` và `jobs.hiring_manager`.
  - Mở rộng `jobs.status` hỗ trợ `PAUSED` (`DRAFT`, `OPEN`, `PAUSED`, `CLOSED`).
  - Mở rộng `job_applications.recruiter_status` hỗ trợ `PENDING` (mặc định khi mới nộp/đưa vào JD).
  - Mapping trạng thái HR: `pending` -> `PENDING`, `approved` -> `SHORTLIST`, `review` -> `REVIEW`, `rejected` -> `REJECT`.
- **Hệ thống phỏng vấn 3 mức độ (`interview_evaluations`):**
  - Lưu từng câu hỏi theo mức (`level` 1: Cơ bản, 2: Áp dụng, 3: Nâng cao).
  - Hỗ trợ đổi câu hỏi sang biến thể khác qua `variant_version`.
  - Recruiter chấm điểm trực tiếp 1–5 điểm (`score BETWEEN 1 AND 5`), ghi chú `notes`.
  - Khóa duy nhất `(application_id, level, question_index)` tránh trùng câu hỏi.
- **View tổng hợp Scorecard (`interview_scorecards`):**
  - Trả về số câu đã chấm, tổng điểm, điểm trung bình toàn bộ (thang 5) và điểm trung bình riêng từng mức (Level 1, Level 2, Level 3).
- **Phân tích chiến dịch (`campaign_funnel_metrics` & `reason_category`):**
  - Phân loại lý do thay đổi trạng thái (`SKILL_GAP`, `EXPERIENCE_GAP`, `PRODUCTION_CLOUD`, `RAG_LLM`, v.v.) trong `application_status_history`.
  - View `campaign_funnel_metrics` cung cấp trực tiếp các chỉ số phễu tuyển dụng cho trang Analytics: tổng ứng tuyển, đã sàng lọc, đã duyệt, đã phỏng vấn, đề xuất nhận (offer-ready >= 4.0).

## Vector search (chi tiết)

Model được định danh bởi name + revision + dimensions. DB kiểm tra vector đúng số chiều.
Query phải lọc cùng `model_id`; cùng số chiều không có nghĩa hai model dùng chung không gian vector.
Pipeline tạo embedding theo chunk khi request đặt `embed=true`; mặc định là `false` để không
vô tình gọi provider trả phí. `POST /api/v1/documents/search` embed query rồi exact-search bằng
cosine distance, luôn lọc đúng model, revision và dimensions. Có thể giới hạn nguồn `cv`, `jd`
hoặc `knowledge`. `POST /api/v1/documents/knowledge` version hóa và chunk hóa tài liệu HR đã
duyệt để đưa vào knowledge base. `POST /api/v1/documents/answer` thực hiện đầy đủ RAG:
retrieve context, sinh câu trả lời grounded và trả lại các chunks nguồn.

Chưa đặt HNSW index cố định vì dự án chưa khóa model/dimensions. Khi chốt model, thêm migration
tạo partial/expression index đúng model và cosine metric. Không dùng vector của model khác dù
có cùng số chiều.

## Kiểm thử

```powershell
.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.venv\Scripts\python.exe -m ruff check . --no-cache
```

Unit tests kiểm tra retry, cập nhật CV hiện tại, email validation, rollback/cleanup và validation. Integration tests
trong `tests/test_database.py` chỉ chạy khi đặt `TEST_DATABASE_URL` đến database test riêng
đã cài pgvector trong schema public. Mỗi test tạo schema ngẫu nhiên rồi xóa chính schema đó.
Không lấy DATABASE_URL ứng dụng làm fallback cho test.

## Tài liệu tham chiếu

- [PostgreSQL constraints](https://www.postgresql.org/docs/18/ddl-constraints.html)
- [pgvector: model dimensions and indexes](https://github.com/pgvector/pgvector)
- [Google Drive: pre-generated file IDs](https://developers.google.com/workspace/drive/api/guides/create-file)
