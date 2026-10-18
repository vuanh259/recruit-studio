---
title: HireBrief
emoji: 🚀
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 8000
---

# HireBrief — P-104

Ứng dụng hỗ trợ tuyển dụng: quản lý mô tả công việc (JD), xử lý CV, đối chiếu CV–JD, giải thích điểm phù hợp và hỗ trợ đánh giá phỏng vấn. Dự án được phát triển trong VinUni AI20K Build Phase.

Backend sử dụng FastAPI, Pydantic và PostgreSQL/pgvector; frontend sử dụng React 19 và Vite. Các bước xử lý AI tích hợp OpenAI hoặc Google theo cấu hình.


## Problem

Recruiter phải đọc nhiều CV với cách trình bày khác nhau, đối chiếu thủ công với JD và tổng hợp nhận xét cho Hiring Manager. Tiêu chí đánh giá dễ thiếu nhất quán, còn một điểm số tổng không đủ giải thích ứng viên đáp ứng hoặc thiếu yêu cầu nào. Phản hồi và quyết định qua nhiều vòng cũng khó theo dõi khi nằm ở nhiều công cụ.

HireBrief (tên kỹ thuật trước đây: Recruit Studio) tập trung JD, CV, tiêu chí, bằng chứng và phản hồi vào một quy trình. AI hỗ trợ đọc và phân tích; recruiter xác nhận tiêu chí, kiểm tra bằng chứng và quyết định tuyển dụng.

## Solution

HireBrief tập trung JD, tiêu chí, CV và quyết định trong một workspace. Recruiter xác nhận tiêu chí, AI hỗ trợ phân tích tài liệu, code tính Fit Score và hệ thống hiển thị bằng chứng để người dùng kiểm tra. Hiring Manager nhận hồ sơ, phản hồi và đánh giá phỏng vấn trên cùng dữ liệu.

1. Tạo JD và xác nhận tiêu chí có trọng số.
2. Upload hoặc tái sử dụng CV; trích xuất nội dung PDF/DOCX.
3. Screening theo JD với điểm, nguồn bằng chứng và giải thích.
4. HR review, chuyển hồ sơ cho HM, lưu phản hồi và scorecard.

AI không tự quyết định tuyển dụng. Chưa có số liệu khảo sát được xác minh về thời gian tiết kiệm, người dùng thật hoặc quy mô thị trường; không dùng số ca benchmark như số người dùng.

![Giao diện đăng nhập HireBrief](docs/assets/hirebrief-login.jpg)

### Kiến trúc hệ thống

![Kiến trúc HireBrief](docs/architecture/system-overview.svg)

React gọi FastAPI; PostgreSQL/pgvector lưu dữ liệu và embedding, storage lưu tệp gốc. Scoring dùng services; LangGraph phục vụ luồng chat riêng. Chi tiết tại [architecture](ARCHITECTURE.md).

## Target user

**Người dùng chính:** Recruiter/HR. **Người dùng phụ:** Hiring Manager; Admin vận hành workspace.

| Người dùng | Nhu cầu | Cách sản phẩm hỗ trợ |
|---|---|---|
| Recruiter / HR | Sàng lọc hồ sơ theo yêu cầu từng vị trí và giải thích shortlist | Phân tích JD/CV, tiêu chí có trọng số, Fit Score và bằng chứng đối chiếu |
| Hiring Manager | Review hồ sơ được chuyển, phản hồi và đánh giá phỏng vấn | Xem hồ sơ, nhận xét theo tiêu chí, câu hỏi phỏng vấn và scorecard |
| Admin | Quản lý tài khoản và quyền truy cập của đội tuyển dụng | Quản trị người dùng và phân quyền theo vai trò |

## Tech Stack

| Thành phần | Công nghệ | Mục đích |
|---|---|---|
| Frontend | React 19, React Router 7, Vite 6, Lucide | Giao diện workspace, điều hướng và build tài nguyên tĩnh |
| Backend | Python 3.11, FastAPI, Uvicorn, Pydantic | API, xác thực dữ liệu và phục vụ frontend |
| Database | PostgreSQL, pgvector, psycopg2 | Dữ liệu tuyển dụng, phiên bản đánh giá và truy hồi vector |
| AI và orchestration | OpenAI / Google Gemini, LangChain, LangGraph | Parse CV/JD, hỗ trợ matching, giải thích và câu hỏi phỏng vấn |
| Xử lý tài liệu | PyMuPDF, python-docx, docx-preview | Đọc PDF/DOCX và xem trước tài liệu |
| Storage | Supabase Storage hoặc Google Drive | Lưu tệp CV/JD theo cấu hình |
| Triển khai | Docker multi-stage, Render | Build frontend/backend và cung cấp HTTPS |
| Kiểm thử và CI | pytest, Ruff, Node test runner, GitHub Actions | Regression, lint, build và kiểm tra định kỳ |
| Tracing tùy chọn | LangSmith | Theo dõi pipeline khi được bật cấu hình |

## Setup instructions

### 1. Yêu cầu

- Python 3.11, Git.
- Node.js 22 và npm (cùng phiên bản Node với Dockerfile).
- PostgreSQL có extension `vector` (pgvector); không hỗ trợ SQLite.
- API key của provider AI nếu dùng phân tích bằng LLM hoặc embedding.
- Supabase Storage hoặc Google Drive nếu tải lên/lưu tệp CV, JD.
- Docker Compose nếu chọn cách chạy bằng Docker.

### 2. Cài dependencies

Clone repository của đội, sau đó mở terminal tại thư mục `P-104`.

**Windows PowerShell:**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Chỉ sao chép `.env.example` khi chưa có `.env`. Điền cấu hình theo phần **Env vars** bên dưới trước khi khởi tạo database.

### 3. Khởi tạo database và tài khoản

Tạo database PostgreSQL trước và đặt `DATABASE_URL` trỏ đến database đó. Tài khoản database cần quyền tạo schema và extension `vector` (hoặc nhờ quản trị viên cài extension trước).

Chạy từ thư mục gốc, trong môi trường Python đã kích hoạt:

```bash
python -m scripts.setup_workspace
```

Lệnh này áp dụng migrations trong `migrations/` và hỏi thông tin để tạo tài khoản **Admin** đầu tiên nếu workspace chưa có Admin đang hoạt động. Giữ `DATABASE_SCHEMA=recruit_studio` để sử dụng workspace mặc định. Các lần chạy sau bỏ qua migrations đã áp dụng.

Khi chỉ cần cập nhật schema:

```bash
python -m scripts.migrate
```

### 4. Build giao diện và chạy backend

```bash
cd frontend
npm ci
npm run build
cd ..
python -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```

| Địa chỉ | Chức năng |
|---|---|
| http://127.0.0.1:8000/ | Giao diện Recruit Studio |
| http://127.0.0.1:8000/login | Đăng nhập |
| http://127.0.0.1:8000/dashboard | Workspace |
| http://127.0.0.1:8000/docs | Swagger UI, thử API |
| http://127.0.0.1:8000/openapi.json | OpenAPI schema |
| http://127.0.0.1:8000/health | Trạng thái ứng dụng và cấu hình AI |

Khi phát triển frontend, mở terminal thứ hai và chạy `npm run dev` trong `frontend/`. Vite chuyển tiếp API đến backend ở cổng 8000; sử dụng URL được Vite in ra.

### 5. Chạy bằng Docker (tùy chọn)

Sau khi cấu hình `.env`, có thể thay các bước cài local/build bằng:

```bash
docker compose build
docker compose run --rm backend python -m scripts.setup_workspace
docker compose up -d
docker compose logs -f backend
```

Dockerfile tự build frontend. Compose hiện chỉ có backend, không tạo PostgreSQL hoặc storage. `DATABASE_URL` phải truy cập được từ container; nếu database chạy trên máy host với Docker Desktop, dùng `host.docker.internal` thay cho `localhost`. Nếu dùng Google Drive, cần cung cấp tệp service account vào container và đặt `GDRIVE_KEY_PATH` tương ứng.

## Team

**Magician — T-104 / repository P-104**, VinUni AI20K Build Phase.

| Thành viên | MSSV | Vai trò và đóng góp ghi nhận | Git author |
|---|---|---|---|
| Nguyễn Vũ Anh | 2A202602502 | Đội trưởng; tích hợp backend, database, triển khai và tài liệu | `vuanh259` |
| Trương Việt Anh | 2A202602444 | Frontend, Gemini, benchmark và dữ liệu QA | `Truong Viet Anh` |
| Nguyễn Thành Duy | 2A202602804 | Extraction, parser CV/JD, UI tài khoản và screening freshness | `Duy` |
| Phạm Quang Đạt | 2A202602704 | Matching, scoring, RAG, kiểm thử và bảo mật pipeline | `datpq-alpha` |

Tên/đội trưởng lấy từ activity.txt; tiền tố MSSV được thành viên xác nhận. Đóng góp đối chiếu với Git và [nhật ký tuần](docs/weekly-logs.md), không phải phân công độc quyền.

## Live URL / Deploy

| Hạng mục | Liên kết |
|---|---|
| Sản phẩm đang chạy — URL chính | **https://c4-app-104.onrender.com** |
| Đăng nhập | https://c4-app-104.onrender.com/login |
| Swagger API | https://c4-app-104.onrender.com/docs |
| Kiểm tra kết nối database | https://c4-app-104.onrender.com/health/db |
| URL backup | https://recruit-studio-1.onrender.com |

Cập nhật 17/10/2026: hai service Render chạy ứng dụng độc lập từ repo triển khai `vuanh259/recruit-studio`, nhánh `main`, dùng chung database và storage. Service mới build `Dockerfile` ở thư mục gốc, không còn chuyển tiếp qua service cũ. URL cũ là link backup. URL chính thức dùng trong bài nộp là https://c4-app-104.onrender.com/.

Render dùng gói Free nên lần mở đầu có thể cần chờ khởi động. Workflow [keep-alive trong repo triển khai](https://github.com/vuanh259/recruit-studio/blob/main/.github/workflows/keep-alive.yml) đặt lịch gọi `/health/db` mỗi 5 phút trên URL chính; lịch GitHub Actions thực tế ngày 18/10 có khoảng cách nhiều giờ, không bảo đảm dịch vụ luôn thức. Render Free ngủ sau 15 phút không có request, nên mở lần đầu có thể phải chờ khoảng một phút. Xem [giải thích và phương án vận hành](docs/deployment.md#render-free-và-lịch-keep-alive). Các service Free dùng chung hạn mức giờ chạy của workspace. Không lưu API key hay thông tin đăng nhập trong README.

## Video demo

**[Demo_Project.mp4 — video demo 3 phút](https://drive.google.com/file/d/1Vzb-zsfsRHuBOFR3gpQENfUVDdMD0tqb/view)**.

[Thư mục Drive](https://drive.google.com/drive/folders/1JhcX5xND3m75_W5fjc0xeRTE0oqjQcq3). Trang Drive xác nhận bất kỳ ai có liên kết đều truy cập được, không yêu cầu đăng nhập. Bản local cùng tên/kích thước có thời lượng 03:00, Full HD 1920×1080, H.264/AAC. Xem [hồ sơ video và checklist](docs/video-demo.md).

## Deliverables Checklist

| # | Hạng mục | Hồ sơ và trạng thái |
|---|---|---|
| 1 | Source code | [src](src/), [dependencies](requirements.txt), Dockerfile và CI hiện có; hướng dẫn setup bên dưới |
| 2 | README | Đã bổ sung Problem, Solution, Target user, Tech Stack, Setup, Team và link sản phẩm |
| 3 | Architecture | [Mermaid và thành phần](docs/architecture_diagram.md), [SVG](docs/architecture/system-overview.svg) |
| 4 | AI logs | [Hồ sơ AI logs](docs/ai-logs.md); nhóm tự quản lý và xác nhận, không rà soát trong đợt hoàn thiện này |
| 5 | Live URL | [URL chính thức](https://c4-app-104.onrender.com/), [backup](https://recruit-studio-1.onrender.com/); đã kiểm tra UI/database và luồng QA từ JD đến chuyển HM; tài khoản BTC bàn giao riêng |
| 6 | Video demo | [Demo_Project.mp4](https://drive.google.com/file/d/1Vzb-zsfsRHuBOFR3gpQENfUVDdMD0tqb/view), 3 phút; [hồ sơ video](docs/video-demo.md) |
| 7 | Pitch deck | [PowerPoint 10 slide](presentation/pitch_deck.pptx), [PDF](presentation/HireBrief_P104.pdf); có sơ đồ, kết quả pilot, vai trò và URL chính/backup |
| 8 | Weekly journal | [JOURNAL](JOURNAL.md), [nhật ký tuần](docs/weekly-logs.md), [điểm vào trong docs](docs/journal.md) |
| 9 | Worklog | [WORKLOG](WORKLOG.md), [bảng theo ngày và commit](docs/worklog.md) |
| 10 | Báo cáo đánh giá | [Metrics, test results và 10 phản hồi](eval/results/report.md); có kết quả HTTP, coverage và giới hạn mẫu đo |

[Báo cáo bàn giao PDF](docs/submission/HireBrief_P104_Bao_cao_ban_giao.pdf), [bản Markdown](docs/submission/BAO_CAO_BAN_GIAO.md) và [bảng kiểm trước khi nộp](docs/submission/CHECKLIST.md) ghi rõ các phần cần xác nhận. Việc xuất bản hồ sơ trên GitHub không thay thế bước nộp cho BTC.

## Hồ sơ bàn giao dự án

| Hạng mục | Tài liệu |
|---|---|
| Tổng quan, cài đặt và chạy thử | README này; [backend quickstart](docs/backend-frontend-quickstart.md) |
| Kiến trúc hệ thống | [Architecture](ARCHITECTURE.md), [sơ đồ và luồng](docs/architecture_diagram.md), [SVG tổng thể](docs/architecture/system-overview.svg) |
| Đặc tả và thiết kế | [Yêu cầu, nghiệp vụ, dữ liệu, API và nghiệm thu](docs/specification-and-design.md) |
| Nhật ký tuần | [Weekly logs](docs/weekly-logs.md), [journal](JOURNAL.md), [worklog theo ngày](WORKLOG.md) |
| Kiểm chứng chất lượng | [Báo cáo đánh giá](eval/results/report.md), [nghiệm thu 18/10](docs/submission/VERIFICATION_20261018.md), [CI](.github/workflows/ci.yml) |

### Chức năng chính

- Quản lý JD và xác nhận tiêu chí trước khi chấm; upload hoặc tái sử dụng CV PDF/DOCX.
- Screening có Fit Score, bằng chứng đối chiếu từng yêu cầu và lịch sử phiên bản; HR review và quyết định.
- Chuyển hồ sơ cho Hiring Manager, ghi phản hồi, phỏng vấn và scorecard.
- Theo dõi campaign, analytics, kho CV và quản trị tài khoản theo vai trò.

AI hỗ trợ phân tích và giải thích; điểm được tính bằng code, người dùng quyết định tuyển dụng. PostgreSQL/pgvector, storage và AI provider là các dịch vụ cần cấu hình riêng. Phạm vi và giới hạn chi tiết nằm trong tài liệu đặc tả.

## Env vars

Cấu hình trong `.env` ở thư mục gốc. Không commit `.env`, API key hoặc tệp service account. Các giá trị dưới đây là ví dụ, cần thay bằng cấu hình của bạn.

### Cấu hình tối thiểu cho luồng AI và lưu file bằng Supabase

```dotenv
AI_MODE=live
AI_PROVIDER=openai
OPENAI_API_KEY=your-openai-api-key
MODEL_NAME=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small

# Hoặc là nếu bạn dùng model gemini
AI_PROVIDER=google
GOOGLE_API_KEY=
MODEL_NAME=gemini-2.5-flash
EMBEDDING_MODEL=models/gemini-embedding-001

DATABASE_URL=postgresql://user:password@localhost:5432/recruit_studio
DATABASE_SCHEMA=recruit_studio

STORAGE_PROVIDER=supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-backend-secret-key
SUPABASE_BUCKET=recruit-documents

APP_ENV=development
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
LANGSMITH_TRACING=false
```

### Các biến chính

| Biến | Mặc định / ví dụ | Ý nghĩa |
|---|---|---|
| `DATABASE_URL` | Không có mặc định hợp lệ | Kết nối PostgreSQL, cần cho đăng nhập và dữ liệu nghiệp vụ |
| `DATABASE_SCHEMA` | `recruit_studio` | Schema workspace |
| `AI_MODE` | `live` | Chỉ hỗ trợ provider thật |
| `AI_PROVIDER` | `openai` | `openai` hoặc `google` |
| `OPENAI_API_KEY` | Trống | Key khi dùng OpenAI |
| `GOOGLE_API_KEY` | Trống | Key khi dùng Google; đặt model/embedding tương ứng với provider |
| `MODEL_NAME` | `gpt-4o-mini` | Model dùng cho LLM |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Model embedding |
| `LLM_TEMPERATURE` | `0.7` | Temperature của LLM |
| `LLM_THINKING_LEVEL` | `low` | Mức thinking khi provider/model hỗ trợ |
| `LLM_TIMEOUT_SECONDS` | `120` | Thời gian chờ LLM, tính bằng giây |
| `LLM_MAX_RETRIES` | `2` | Cấu hình số lần retry |
| `RAG_AGENT_ENABLED` | `false` | Bật luồng RAG agent |
| `STORAGE_PROVIDER` | `auto` | `auto`, `supabase`, `gdrive`; `auto` chọn Supabase khi có `SUPABASE_URL`, còn lại chọn Drive |
| `SUPABASE_URL` | Trống | URL project lưu file |
| `SUPABASE_KEY` | Trống | Backend secret key hoặc legacy service-role key |
| `SUPABASE_BUCKET` | Trống | Bucket lưu tài liệu |
| `GDRIVE_KEY_PATH` | `service_account.json` | Đường dẫn credentials cho Google Drive |
| `GDRIVE_FOLDER_ID` | Trống | Folder Drive cho lưu tài liệu; cần chia sẻ quyền với service account |
| `APP_ENV` | `development` | `development`, `production` hoặc `test` |
| `APP_HOST`, `APP_PORT` | `0.0.0.0`, `8000` | Settings ứng dụng; lệnh Uvicorn và mapping cổng Compose ở trên đặt host/port riêng |
| `CORS_ORIGINS` | Xem `.env.example` | Các origin được phép, phân cách bằng dấu phẩy |
| `LOG_LEVEL` | `INFO` | Mức log ứng dụng |
| `API_REQUESTS_PER_MINUTE`, `AI_CALLS_PER_HOUR`, `PARSER_TIMEOUT_SECONDS`, ... | Xem `.env.example` | Giới hạn lưu lượng, ngân sách AI và sandbox parser; chi tiết ở [SECURITY.md](SECURITY.md) |

### Tracing và log AI20K (tùy chọn)

| Biến | Ý nghĩa |
|---|---|
| `LANGSMITH_TRACING` | Bật/tắt tracing LangSmith; đặt `false` nếu chưa cấu hình. Tên `LANGCHAIN_TRACING_V2` cũ vẫn được đọc như alias |
| `LANGSMITH_API_KEY` | API key LangSmith |
| `LANGSMITH_PROJECT` | Tên project tracing |
| `TRACE_CAPTURE_CONTENT` | Mặc định `false`; khi `false`, input/output không được gửi lên trace |
| `AI_TRACING_ENABLED` | Mặc định `false`; tắt tracing của provider ở các boundary AI của ứng dụng |
| `AI_LOG_SERVER` | Endpoint nhận log của khóa học, có sẵn trong `.env.example` |
| `AI_LOG_API_KEY` | Key cá nhân từ dashboard Phoenix |
| `AI_LOG_DIR` | Thư mục log, mặc định `.ai-log` |

Nếu cần ghi log cho khóa học, cài hook một lần sau khi clone:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_hooks.ps1
```

Linux/macOS/Git Bash: `bash scripts/setup_hooks.sh`. Hook ghi log sử dụng AI và gửi log ở bước pre-push. Hướng dẫn gốc của khóa học nằm trong [Technical Guidebook](docs/guide/).

## Sample queries

Các ví dụ dưới đây dùng **PowerShell**, gọi backend local. Thực hiện đăng nhập trước các API nghiệp vụ; dùng tài khoản Admin hoặc tài khoản Recruiter/Hiring Manager đang hoạt động và có quyền truy cập dữ liệu.

### 1. Kiểm tra ứng dụng và đăng nhập

```powershell
$baseUrl = 'http://127.0.0.1:8000'
Invoke-RestMethod "$baseUrl/health"

$credential = Get-Credential -Message 'Nhập email và mật khẩu Recruit Studio'
$loginBody = @{
    email = $credential.UserName
    password = $credential.GetNetworkCredential().Password
} | ConvertTo-Json
$session = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/v1/auth/login" -ContentType 'application/json' -Body $loginBody
$headers = @{ Authorization = "Bearer $($session.token)" }
Invoke-RestMethod "$baseUrl/api/v1/auth/me" -Headers $headers
```

`/health` trả thông tin cấu hình; `status=ok` không xác nhận database, storage hay API key đã kết nối thành công. Login trả `token` để gửi trong header `Authorization: Bearer ...`. Với Swagger, chọn **Authorize** và nhập token này.

### 2. Tạo JD và xem danh sách công việc

```powershell
$jobBody = @{
    title = 'Python Backend Developer'
    department = 'Engineering'
    body = 'Build backend APIs with Python, FastAPI and PostgreSQL. Require Python and SQL; Docker is preferred.'
    status = 'OPEN'
} | ConvertTo-Json
$job = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/v1/jobs" -Headers $headers -ContentType 'application/json' -Body $jobBody
$jobId = $job.id
Invoke-RestMethod "$baseUrl/api/v1/jobs" -Headers $headers
```

Lệnh POST tạo dữ liệu thật. Giữ `$jobId` cho các truy vấn tiếp theo.

### 3. Tìm ứng viên và xem thống kê theo JD

```powershell
Invoke-RestMethod "$baseUrl/api/v1/jobs/$jobId/candidates?status=SHORTLIST&search=Nguyen" -Headers $headers
Invoke-RestMethod "$baseUrl/api/v1/analytics/campaign/$jobId" -Headers $headers
```

`search` là chuỗi tìm kiếm, `status=SHORTLIST` lọc ứng viên được đưa vào danh sách chọn. JD mới chưa có ứng viên sẽ trả danh sách rỗng. Có thể bỏ query parameters để xem tất cả ứng viên được phép truy cập của JD.

### 4. Phân tích CV–JD từ dữ liệu có cấu trúc

```powershell
$matchBody = @{
    cv = @{
        personal_info = @{ full_name = 'Nguyen Van A' }
        skills = @(@{ name = 'Python' }, @{ name = 'SQL' })
    }
    jd = @{
        job_title = 'Python Backend Developer'
        required_skills = @(@{ name = 'Python' }, @{ name = 'SQL' })
        preferred_skills = @(@{ name = 'Docker' })
    }
    use_embeddings = $false
    enhance_with_llm = $false
} | ConvertTo-Json -Depth 10
$result = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/v1/matching/analyze" -Headers $headers -ContentType 'application/json' -Body $matchBody
$result | ConvertTo-Json -Depth 10
```

Kết quả gồm `fit_score`, `match_tier`, `required_skills_coverage`, `skill_assessments`, `strengths`, `gaps` và `explanation`. Ví dụ dùng scoring trực tiếp trên dữ liệu đầu vào, không gọi LLM/embedding và không lưu một screening run. Đặt `use_embeddings` hoặc `enhance_with_llm` thành `$true` để bật xử lý AI tương ứng; cần key hợp lệ.

### 5. Các API cho luồng upload và screening

Thử multipart upload trong Swagger UI và lấy ID từ response của từng bước:

| Bước | Request | Đầu vào |
|---|---|---|
| Gợi ý tiêu chí JD | `POST /api/v1/jobs/{job_id}/analyze` | ID của JD đã tạo |
| Xác nhận tiêu chí | `POST /api/v1/jobs/{job_id}/criteria` | JSON tiêu chí HR đã kiểm tra |
| Upload CV | `POST /api/v1/resumes/upload` | Multipart: `candidate_name`, `candidate_email`, `job_id`, `file` |
| Xử lý CV | `POST /api/v1/resumes/{resume_id}/process` | `resume_id` trả về từ upload |
| Chạy screening | `POST /api/v1/applications/{application_id}/screening` | `application_id`; header `Idempotency-Key` là UUID |
| Xem kết quả | `GET /api/v1/applications/{application_id}/screening` | `application_id` đã chấm |

CV cần xử lý thành công trước khi screening. Dùng lại `Idempotency-Key` khi retry cùng một lần chấm; tạo UUID mới khi muốn chấm lại. Xem payload chi tiết trong [API reference](docs/api/README.md) hoặc Swagger của backend đang chạy.

## Cấu trúc dự án

```text
frontend/           React + Vite
src/main.py         FastAPI entry point, frontend và health endpoint
src/api/routes/     API tuyển dụng, tài liệu và tài khoản
src/core/           Cấu hình database, xác thực và phân quyền
src/services/       Parsing, matching, storage, screening và analytics
src/models/         Pydantic request/response và dữ liệu CV/JD
src/agents/         LangGraph agent
migrations/         PostgreSQL migrations
scripts/            Setup workspace, migration, evaluation và logging
tests/              Tests API, services, database và agent
docs/               Hướng dẫn kỹ thuật và API
```

## Kiểm tra và tài liệu

```bash
python -m ruff check src tests
python -m pytest -q -p no:cacheprovider
```

Các bài kiểm tra database cần `TEST_DATABASE_URL` trỏ đến PostgreSQL/pgvector riêng. Xem cách khởi chạy database test bằng `compose.test.yml` trong [backend quickstart](docs/backend-frontend-quickstart.md); không dùng database ứng dụng làm database test.

- [Kiến trúc hệ thống](ARCHITECTURE.md)
- [AI, matching và screening](docs/mvp-ai-integration.md)
- [Tài khoản và phân quyền](docs/accounts.md)
- [Database, ERD và migration](docs/database.md)
- [Supabase Storage và PostgreSQL](docs/supabase-storage.md)
- [API reference và Postman](docs/api/README.md)
- [Bảo mật và giới hạn](SECURITY.md)
- [Hướng dẫn đóng góp](CONTRIBUTING.md)
- [Giấy phép MIT](LICENSE)
