# Gate 2 — MVP Evaluation Evidence

> Bằng chứng đánh giá thủ công cho luồng chính: **nhận JD và CV → Gemini trích xuất dữ liệu → chấm độ phù hợp → trả điểm, nhận xét và câu hỏi phỏng vấn**.

## 1. Thông tin lần đánh giá

| Thuộc tính | Giá trị |
|---|---|
| Ngày chạy | 04/10/2026 |
| Môi trường | Local, cấu hình từ `.env` |
| AI mode | `live` |
| AI provider | Google Gemini |
| LLM | `gemini-3.5-flash-lite` |
| Embedding model | `gemini-embedding-001` |
| Mock/fake provider | Không sử dụng |
| Scoring version | `hybrid-fit-v3-cv-evidence` |
| Người thực hiện | Team P-104 |

Các CV bên dưới là dữ liệu kiểm thử tổng hợp, không chứa thông tin cá nhân thật. Output là kết quả thực tế trả về khi chạy source code của repo với Gemini; không được viết tay hoặc thay thế bằng mock.

## 2. User flow được đánh giá

```text
JD text + CV text
        │
        ▼
Gemini structured extraction
        │
        ├── StructuredJD
        └── StructuredCV
        │
        ▼
Schema + evidence validation
        │
        ▼
CV–JD matching and scoring
        │
        ▼
Fit score + tier + recommendation + gaps + interview questions
```

Đây là luồng cốt lõi mà recruiter sử dụng để sàng lọc CV. Trong 5 case chính, semantic override được tắt (`use_embeddings=false`) đúng như request hiện tại của frontend; Gemini vẫn được gọi thật để parse JD và từng CV.

## 3. Input JD chung

```text
SENIOR BACKEND PYTHON ENGINEER
We are building reliable recruitment services used by HR teams.
Required: Python, FastAPI, PostgreSQL and REST API development.
Candidates need at least three years of backend software engineering experience.
Responsibilities include designing APIs, reviewing code, maintaining database models,
and operating production services. Docker and Redis are preferred. A bachelor's degree
in Computer Science or a related field is preferred.
```

Gemini đã trích xuất thực tế:

- Job title: `Senior Backend Python Engineer`
- Required skills: `Python`, `FastAPI`, `PostgreSQL`, `REST API development`
- Preferred skills: `Docker`, `Redis`
- Thời gian parse JD: `5.47 giây`

## 4. Kết quả tổng hợp 5 manual test case

| ID | Tình huống | Fit score | Coverage bắt buộc | Tier | Recommendation | Thời gian | Kết quả |
|---|---|---:|---:|---|---|---:|---|
| TC-01 | Hồ sơ khớp mạnh | 62.59 | 95.50% | `tier-potential` | `REVIEW` | 5.07s | Pass, có lưu ý |
| TC-02 | Đúng backend nhưng thiếu FastAPI/REST | 32.35 | 50.00% | `tier-low` | `NOT_RECOMMENDED` | 3.96s | Pass |
| TC-03 | Junior, thiếu kinh nghiệm và database production | 23.53 | 50.00% | `tier-low` | `NOT_RECOMMENDED` | 4.04s | Pass |
| TC-04 | Có kinh nghiệm nhưng sai technology stack | 8.82 | 0.00% | `tier-low` | `NOT_RECOMMENDED` | 3.87s | Pass |
| TC-05 | Data engineer có kỹ năng chuyển đổi được | 41.18 | 50.00% | `tier-low` | `NOT_RECOMMENDED` | 4.21s | Pass |

Tổng thời gian của JD và 5 CV là `26.64 giây`; trung bình một CV là `4.23 giây`. Thứ tự điểm thực tế hợp lý với mức phù hợp dự kiến: `TC-01 > TC-05 > TC-02 > TC-03 > TC-04`.

## 5. Chi tiết từng test case và output thực tế

### TC-01 — Hồ sơ khớp mạnh

**Input rút gọn**

```text
NGUYEN MINH ANH
Backend Engineer, January 2020 to present.
Built and operated recruitment APIs with Python, FastAPI, PostgreSQL and REST.
Reviewed code, designed database models and deployed services using Docker and Redis.
Bachelor of Computer Science.
```

**Output thực tế**

```yaml
candidate: NGUYEN MINH ANH
parsed_skills: [Python, FastAPI, PostgreSQL, REST, Docker, Redis]
fit_score: 62.59
required_skills_coverage: 95.50
match_tier: tier-potential
recommendation: REVIEW
matched:
  - Python -> Python (exact)
  - FastAPI -> FastAPI (exact)
  - PostgreSQL -> PostgreSQL (exact)
  - REST API development -> REST (lexical/semantic similarity 0.82)
  - Docker -> Docker (exact)
  - Redis -> Redis (exact)
```

Nhận xét trả về:

> Fit Score 62.59/100. Điểm mạnh nhất là Kỹ năng ưu tiên và dự án (100.0); phần cần xác minh nhất là Kinh nghiệm liên quan (0.0). Đã phủ toàn bộ kỹ năng bắt buộc.

Câu hỏi phỏng vấn được tạo:

> Hãy mô tả một tình huống thực tế bạn đã áp dụng Kinh nghiệm liên quan: 0/100, vai trò và kết quả đo được.

**Đánh giá:** Pass vì hệ thống nhận đúng toàn bộ stack và không tự động chấp nhận hồ sơ khi phần kinh nghiệm chưa đủ bằng chứng. Lưu ý: Gemini không điền `total_experience_years` từ khoảng thời gian “2020 to present”, làm tiêu chí kinh nghiệm nhận 0 điểm.

### TC-02 — Backend phù hợp một phần, thiếu framework bắt buộc

**Input rút gọn**

```text
TRAN GIA BINH
Backend Developer, June 2022 to present.
Developed REST services using Python, Django and PostgreSQL.
Used Docker for local development. Bachelor of Information Systems.
```

**Output thực tế**

```yaml
candidate: TRAN GIA BINH
parsed_skills: [Python, Django, PostgreSQL, Docker]
fit_score: 32.35
required_skills_coverage: 50.00
match_tier: tier-low
recommendation: NOT_RECOMMENDED
matched: [Python, PostgreSQL, Docker]
missing_required: [FastAPI, REST API development]
```

Nhận xét trả về:

> Fit Score 32.35/100. Điểm mạnh nhất là Kỹ năng bắt buộc (50.0); phần cần xác minh nhất là Kinh nghiệm liên quan (0.0). Thiếu kỹ năng bắt buộc: FastAPI, REST API development.

**Đánh giá:** Pass. Hệ thống không đánh đồng Django với FastAPI trong cấu hình screening hiện tại và chỉ ra đúng hai yêu cầu chưa đủ bằng chứng.

### TC-03 — Ứng viên junior

**Input rút gọn**

```text
LE MINH CHI
Backend Intern from January 2025 to December 2025.
Implemented small Python and FastAPI endpoints.
Used SQLite for a university project. Final-year Computer Science student.
```

**Output thực tế**

```yaml
candidate: LE MINH CHI
parsed_skills: [Python, FastAPI, SQLite, Git]
fit_score: 23.53
required_skills_coverage: 50.00
match_tier: tier-low
recommendation: NOT_RECOMMENDED
matched: [Python, FastAPI]
missing_required: [PostgreSQL, REST API development]
```

Nhận xét trả về:

> Fit Score 23.53/100. Điểm mạnh nhất là Kỹ năng bắt buộc (50.0); phần cần xác minh nhất là Kinh nghiệm liên quan (0.0). Thiếu kỹ năng bắt buộc: PostgreSQL, REST API development.

**Đánh giá:** Pass. Ứng viên có kỹ năng nền tảng nhưng không đủ yêu cầu production và kinh nghiệm cho vị trí Senior.

### TC-04 — Kinh nghiệm tốt nhưng sai stack

**Input rút gọn**

```text
PHAM QUANG DUNG
Java Backend Engineer, March 2020 to present.
Designed services with Java, Spring Boot, MySQL and Kafka.
Operated Docker workloads in production. No Python, FastAPI or PostgreSQL stated.
```

**Output thực tế**

```yaml
candidate: PHAM QUANG DUNG
parsed_skills: [Java, Spring Boot, MySQL, Kafka, Docker]
fit_score: 8.82
required_skills_coverage: 0.00
match_tier: tier-low
recommendation: NOT_RECOMMENDED
matched_preferred: [Docker]
missing_required: [Python, FastAPI, PostgreSQL, REST API development]
```

Nhận xét trả về:

> Fit Score 8.82/100. Điểm mạnh nhất là Kỹ năng ưu tiên và dự án (50.0); phần cần xác minh nhất là Kỹ năng bắt buộc (0.0). Thiếu kỹ năng bắt buộc: Python, FastAPI, PostgreSQL, REST API development.

**Đánh giá:** Pass. Đây là negative test quan trọng: kinh nghiệm backend tổng quát và Docker không làm hồ sơ sai stack được xếp hạng cao.

### TC-05 — Kỹ năng data platform có thể chuyển đổi

**Input rút gọn**

```text
HOANG THU EM
Data Platform Engineer, February 2021 to present.
Built Python data services and Apache Airflow pipelines.
Created Flask APIs, optimized Postgres queries and maintained Docker deployments.
Delivered a Redis-backed job queue.
```

**Output thực tế**

```yaml
candidate: HOANG THU EM
parsed_skills: [Python, Apache Airflow, Flask, Postgres, Docker, Redis]
fit_score: 41.18
required_skills_coverage: 50.00
match_tier: tier-low
recommendation: NOT_RECOMMENDED
matched: [Python, PostgreSQL, Docker, Redis]
missing_required: [FastAPI, REST API development]
```

Nhận xét trả về:

> Fit Score 41.18/100. Điểm mạnh nhất là Kỹ năng ưu tiên và dự án (100.0); phần cần xác minh nhất là Kinh nghiệm liên quan (0.0). Thiếu kỹ năng bắt buộc: FastAPI, REST API development.

**Đánh giá:** Pass. Điểm cao hơn các hồ sơ yếu nhờ Python/PostgreSQL/Docker/Redis, nhưng hệ thống vẫn giữ trạng thái không đề xuất vì thiếu FastAPI và bằng chứng REST đúng yêu cầu.

## 6. Live automated evidence bổ sung

Lệnh PowerShell đã chạy:

```powershell
$env:RUN_LIVE_TESTS='1'
$env:RUN_LIVE_AI_TESTS='1'
.\.venv\Scripts\python.exe -m pytest -q -vv tests/live/test_live_ai_matching.py
```

Kết quả thực tế:

```text
test_real_llm_parses_cv_and_jd_into_matching_contracts PASSED
test_real_embedding_provider_returns_semantic_match PASSED
test_real_llm_enriches_analysis_without_changing_score PASSED

3 passed, 3 warnings in 12.22s
```

Các warning chỉ cho biết `gemini-3.5-flash-lite` dùng sampling mặc định cố định và bỏ qua `temperature`; không có test nào thất bại.

## 7. Phát hiện và giới hạn thực tế

1. **MVP chạy được end-to-end với LLM thật:** Gemini nhận text, trả `StructuredCV`/`StructuredJD`, hệ thống validate và tạo output chấm điểm có ý nghĩa cho cả 5 case.
2. **Thứ tự xếp hạng hợp lý:** hồ sơ khớp nhất đứng đầu; hồ sơ Java/MySQL sai stack đứng cuối.
3. **Không tự động che giấu thiếu sót:** output liệt kê skill thiếu và tạo câu hỏi phỏng vấn để recruiter xác minh.
4. **Cần cải thiện tính năm kinh nghiệm:** cả 5 CV dùng khoảng thời gian dạng “... to present”; parser giữ `total_experience_years=null`, khiến tiêu chí kinh nghiệm bằng 0. Đây là lỗi chất lượng cần sửa sau Gate 2.
5. **Semantic matching chưa nên bật mặc định:** một lần chạy thăm dò với `use_embeddings=true` đã gán nhầm Java→Python, MySQL→PostgreSQL và SQLite→Redis ở ngưỡng `0.76`. Riêng TC-04 tăng từ `8.82` lên `56.87`, coverage từ `0%` lên `86.20%`. Vì vậy 5 kết quả chính dùng cấu hình frontend hiện tại `use_embeddings=false`.
6. **Latency phù hợp demo nhưng chưa đạt mục tiêu dưới 3 giây:** trung bình `4.23 giây/CV`, chưa tính lần parse JD đầu tiên `5.47 giây`.

## 8. Kết luận Gate 2

| Điều kiện | Bằng chứng | Trạng thái |
|---|---|---|
| Nhận input | JD và 5 CV text khác nhau | Đạt |
| Xử lý bằng LLM thật | Gemini live, không mock | Đạt |
| Output có ý nghĩa | Score, tier, recommendation, strengths, gaps, câu hỏi | Đạt |
| Ít nhất một user flow chính | Recruiter sàng lọc CV theo JD | Đạt |
| Ít nhất 5 manual test case | TC-01 đến TC-05, có input và output thực tế | Đạt |

**Kết luận:** luồng sàng lọc CV đáp ứng định nghĩa MVP của Gate 2. Hai ưu tiên sau Gate 2 là chuẩn hóa thời gian kinh nghiệm và hiệu chỉnh semantic threshold/dataset trước khi bật embedding matching mặc định.
