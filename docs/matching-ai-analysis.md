# Matching & AI Analysis

Module này nối dữ liệu `StructuredCV`/`StructuredJD` từ document-processing với
backend tuyển dụng và tạo Fit Score có thể giải thích.

## Luồng xử lý

```text
Structured CV + Structured JD
  -> exact/alias matching
  -> optional embedding similarity
  -> experience + education rules
  -> weighted Fit Score
  -> ranking + evidence + gaps
  -> interview questions
  -> optional LLM explanation
  -> immutable screening_results record
```

Điểm số được tính bằng code xác định và có version trong `SCORING_VERSION`
(`src/services/matching_service.py`). LLM chỉ được phép viết lại giải thích/câu hỏi,
không được sửa Fit Score hoặc criterion score.

Hai nhóm endpoint có mặc định khác nhau. `POST /api/v1/matching/analyze` mặc định
không gọi embedding hay LLM. Pipeline của UI (`POST /api/v1/applications/{id}/pipeline`)
mặc định bật `embed`, `use_embeddings` và `enhance_with_llm`, nên cần provider AI hoạt động.

## API

### Phân tích một CV

`POST /api/v1/matching/analyze`

Body gồm `cv`, `jd`, `weights`, `semantic_threshold`, `use_embeddings` và
`enhance_with_llm`. Hai cờ AI mặc định là `false`. Khi bật cần khóa của provider đang
dùng (`AI_PROVIDER`: `OPENAI_API_KEY` hoặc `GOOGLE_API_KEY`); model embedding đọc từ `EMBEDDING_MODEL`.

Response chứa:

- Fit Score, match tier và recommendation.
- Điểm từng criterion cùng trọng số thực tế.
- Exact/alias/semantic match cho từng skill.
- Evidence lấy từ Structured CV.
- Strengths, gaps, explanation và câu hỏi phỏng vấn 3 cấp độ.

### Xếp hạng nhiều CV

`POST /api/v1/matching/rank` nhận tối đa 100 CV đã parse, dùng cùng một JD và
trả thứ hạng ổn định theo Fit Score, required-skill coverage, rồi candidate ID.

### Chấm application đã lưu

`POST /api/v1/applications/{application_id}/screening/run` lấy revision CV/JD
mới nhất, chấm điểm và ghi một run `COMPLETED` mới vào `screening_results`.
Không ghi đè kết quả cũ. Endpoint trả `409` nếu CV hoặc JD chưa được parse.

## Công thức

Trọng số mặc định (`MatchWeights` trong `src/models/matching.py`; tổng bằng 1):

| Criterion | Weight |
|---|---:|
| Required skills | 40% |
| Relevant experience | 25% |
| Education | 10% |
| Preferred skills/projects | 10% |
| Certifications và ngoại ngữ | 15% |
| Behavioral competencies | 0%, không chấm từ CV |

Năng lực hành vi được hỏi trong phỏng vấn, không tính vào Fit Score từ CV. Nếu JD không có một
criterion, trọng số còn lại được chuẩn hóa lại về 100%.
Kỹ năng dưới semantic threshold không được cộng điểm. Alias phổ biến như
Postgres/PostgreSQL, K8s/Kubernetes và JS/JavaScript được xử lý mà không gọi API.

## Evaluation

Chuẩn bị JSON theo model `MatchingEvaluationDataset`, trong đó HR gắn nhãn
`relevant` cho từng ứng viên, sau đó chạy:

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_matching eval/datasets/matching.json `
  --output eval/results/matching.json
```

Report gồm accuracy, precision, recall, F1, MRR và NDCG. Không dùng dữ liệu
synthetic làm bằng chứng cuối; dataset đánh giá chính thức cần được HR gắn nhãn.

## Giới hạn hiện tại

- Embedding và LLM là opt-in và cần provider hoạt động.
- Matching không thay thế quyết định của recruiter.
- Evidence tốt hay không phụ thuộc parser giữ đúng trích dẫn nguồn.
- API nghiệp vụ yêu cầu đăng nhập và phân quyền theo vai trò; xem [accounts.md](accounts.md).

## Luồng tích hợp từ file đến Fit Score

Luồng production không còn yêu cầu chèn thủ công `structured_cv`/`structured_jd`:

1. Tạo Job/JD bằng `POST /api/v1/jobs`.
2. Gọi `POST /api/v1/documents/jobs/{job_id}/jd/process` với body
   `{"embed": false}` để parse và lưu JD revision.
3. Upload CV bằng `POST /api/v1/resumes/upload`, nhận `resume_id` và `application_id`.
4. Gọi `POST /api/v1/documents/resumes/{resume_id}/process` với body
   `{"embed": false}` để extract PDF/DOCX, phân loại, parse, chunk và lưu CV revision.
5. Gọi `POST /api/v1/applications/{application_id}/screening/run` để chấm và lưu kết quả.

Đặt `embed=true` ở bước 2/4 nếu cần semantic retrieval. Tài liệu nghiệp vụ HR được đưa vào
RAG qua `POST /api/v1/documents/knowledge`; truy vấn bằng `POST /api/v1/documents/search`.
Endpoint `POST /api/v1/documents/answer` thực hiện retrieve + generate và trả kèm chunks nguồn.
Parser dùng provider AI đã cấu hình. Embedding chỉ được gọi khi `embed=true` (với
endpoint `documents`, mặc định là `false`). Đặt
`RAG_AGENT_ENABLED=true` nếu muốn endpoint chat dùng knowledge RAG; mặc định cờ này tắt.

## Live tests

Bộ test trong `tests/live/` là opt-in. Test thường (`pytest tests/`) chỉ thu thập
rồi bỏ qua chúng nếu chưa đặt `RUN_LIVE_TESTS=1`; vì vậy không tự gọi staging,
PostgreSQL hay OpenAI. Chạy toàn bộ live suite bằng PowerShell:

```powershell
$env:RUN_LIVE_TESTS = "1"
.venv\Scripts\python.exe -m pytest tests/live -m live -v
```

### API staging

Nhóm này gọi HTTP thật, kiểm tra health, analyze, rank và validation. Nếu staging
có Bearer authentication thì đặt thêm token:

```powershell
$env:RUN_LIVE_TESTS = "1"
$env:STAGING_API_URL = "https://staging.example.com"
$env:STAGING_API_TOKEN = "<token>"  # bỏ qua nếu staging không yêu cầu
.venv\Scripts\python.exe -m pytest tests/live/test_live_matching_api.py -v
```

Có thể tăng timeout bằng `LIVE_HTTP_TIMEOUT` (giây), mặc định là `30`.

### Persistence PostgreSQL

`TEST_DATABASE_URL` phải trỏ tới database test có extension `pgvector`. Mỗi test
tạo schema ngẫu nhiên, chạy toàn bộ migration, kiểm tra hai screening run bất biến
và rollback khi thiếu parsed CV, rồi xóa đúng schema vừa tạo.

```powershell
$env:RUN_LIVE_TESTS = "1"
$env:TEST_DATABASE_URL = "postgresql://user:password@localhost:5432/recruitment_test"
.venv\Scripts\python.exe -m pytest tests/live/test_live_matching_persistence.py -v
```

Không trỏ biến này vào database production.

### OpenAI thật

Hai cờ là bắt buộc để tránh vô tình phát sinh chi phí. Nhóm này gọi CV/JD parser,
embedding và LLM structured output thật, đồng thời xác nhận LLM không sửa Fit Score:

```powershell
$env:RUN_LIVE_TESTS = "1"
$env:RUN_LIVE_AI_TESTS = "1"
$env:OPENAI_API_KEY = "<real-key>"  # hoặc GOOGLE_API_KEY nếu AI_PROVIDER=google
.venv\Scripts\python.exe -m pytest tests/live/test_live_ai_matching.py -v
```

### Evaluation có nhãn HR

Copy `eval/datasets/matching.example.json`, thay toàn bộ CV và nhãn `relevant`
bằng dữ liệu đã được HR duyệt. File mẫu chỉ dùng kiểm tra định dạng, không phải bằng
chứng chất lượng cuối cùng. Quality gate mặc định là precision/recall/F1 >= 0.70,
MRR >= 0.80 và NDCG >= 0.75:

```powershell
$env:RUN_LIVE_TESTS = "1"
$env:LIVE_EVALUATION_DATASET = "eval/datasets/matching.hr-labelled.json"
$env:EVAL_MIN_PRECISION = "0.70"
$env:EVAL_MIN_RECALL = "0.70"
$env:EVAL_MIN_F1 = "0.70"
$env:EVAL_MIN_MRR = "0.80"
$env:EVAL_MIN_NDCG = "0.75"
.venv\Scripts\python.exe -m pytest tests/live/test_live_matching_evaluation.py -v
```

Nếu thiếu resource tương ứng, pytest báo `SKIPPED` kèm đúng tên biến môi trường;
nếu đã bật live nhưng cấu hình hoặc quality gate sai, test báo `FAILED`.
