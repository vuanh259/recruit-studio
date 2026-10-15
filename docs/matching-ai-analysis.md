# Matching & AI Analysis

## Sửa chuẩn hóa ngày tháng và CEFR (15/10/2026)

Scoring version: `hybrid-fit-v16-date-language-normalization`; giữ nguyên bốn nhóm
trọng số của v15. Không sửa `.env`, snapshot DB hay kết quả/đáp án benchmark cũ.

- Bộ đọc ngày hỗ trợ tên tháng tiếng Anh đầy đủ/viết tắt (`October 2022`,
  `Sept. 2026`), tháng tiếng Việt (`Tháng 10 năm 2022`) và định dạng số thông dụng.
  Ngày số đầy đủ theo ngày/tháng/năm hoặc ISO; không tự đoán kiểu tháng/ngày/năm.
  Giữ kiểm tra ngày không hợp lệ/tương lai, cận dưới khi chỉ biết năm, ngày kết
  thúc chưa xác định và hợp các khoảng làm việc để không cộng trùng thời lượng.
- CEFR là mức ngoại ngữ, không phải một ngoại ngữ khác. Các mảnh bị tách như
  `English: Advanced level` + `CEFR B2` được gộp khi chỉ có một ngôn ngữ làm ngữ
  cảnh và không mâu thuẫn required/optional hoặc bằng chứng. Nhiều ngôn ngữ,
  thiếu ngữ cảnh hoặc bằng chứng mâu thuẫn vẫn cần xác minh; không tự gán English.
  Giữ toàn bộ mức trình độ và evidence; không hạ yêu cầu CEFR cao hơn.
- Áp dụng cho JD mới, JD đã xác nhận (cả labels cũ và snapshot typed), matching
  và view tiêu chí trả về UI. Chuẩn hóa trên bản sao khi đọc, không UPDATE dữ
  liệu lịch sử. Form đã giữ dấu phẩy trong từng dòng từ v14.
- Scoring version mới khiến kết quả cũ được đánh dấu cần chấm lại. Không bắt buộc
  gọi parser/LLM lại chỉ để chuyển hai định dạng này; các bước AI tùy chọn của
  luồng sàng lọc vẫn theo cấu hình thông thường.

Các hàm thêm/sửa cho đợt này có docstring, type hints, tối đa 30 dòng và 3 tham
số; regression test kiểm tra quy tắc này qua AST. Khởi động lại backend rồi
chấm lại hồ sơ; không có migration mới riêng cho đợt sửa ngày/CEFR.

## Khôi phục 4 nhóm trọng số (15/10/2026)

Scoring version: `hybrid-fit-v15-four-group-contract`. Mặc định: kỹ năng bắt buộc
**40%**, kinh nghiệm liên quan **30%**, học vấn/chứng chỉ/ngoại ngữ **15%**, kỹ năng
bổ trợ/dự án **15%**. UI và API cấu hình đợt tuyển chỉ xuất bốn trọng số này.
Chứng chỉ/ngoại ngữ vẫn được đối chiếu nhưng nằm trong criterion `education`,
không có criterion hay thanh trọng số thứ năm. Nếu JD có cả yêu cầu bằng cấp và
chứng chỉ/ngoại ngữ, lấy trung bình hai phần kiểm tra trong nhóm này; phần không
được yêu cầu không tham gia điểm. Giữ nguyên các kiểm tra bằng chứng, hiệu lực
chứng chỉ, mức ngoại ngữ và injection của v14.

Đợt tuyển cũ có trọng số riêng cho chứng chỉ được đọc tương thích: cộng trọng số
đó vào học vấn, giữ tỷ lệ các nhóm khác; loại trọng số hành vi khỏi điểm CV và
chuẩn hóa phần còn lại. Không tự ghi đè trọng số tùy chỉnh hoặc kết quả lịch sử.
Migration `021_restore_four_group_weights.sql` chỉ đổi default của đợt tuyển mới;
chạy `python -m scripts.migrate`, rồi restart backend và rebuild frontend.
Kết quả cũ cần chấm lại để có cách nhóm điểm mới.

Dataset/kết quả benchmark MVP40 v2 vẫn giữ policy năm nhóm đã duyệt.
Không tái sinh/ghi đè đáp án v2 theo default app mới.
Không so trực tiếp MAE/criterion của v15 với gold năm nhóm; cần bản gold bốn nhóm
riêng được duyệt trước lượt benchmark mới. Chưa chạy benchmark hoặc live AI.

## Cập nhật v14 — hợp đồng JD và bằng chứng (15/10/2026)

Scoring version: `hybrid-fit-v14-grounded-contract`. Parser version:
`document-pipeline-v3-grounded-contract`. Không sửa dataset, đáp án hoặc kết quả
benchmark đã lưu; chưa chạy lại benchmark/live AI cho phiên bản này.

### Thay đổi

- UI xác nhận JD gửi kèm `structured_jd`, giữ số năm, proficiency, chuyên ngành,
  vai trò/domain, điều kiện bắt buộc/ưu tiên. Label không sửa giữ dữ liệu typed;
  label đã sửa được parse lại, không giữ điều kiện cũ một cách âm thầm.
- AND/và/danh sách kỹ năng đơn giản tách thành điều kiện riêng; OR/hoặc thành một
  nhóm lựa chọn. Giữ nguyên CI/CD. Biểu thức lồng nhau/phức tạp chưa có expression
  evaluator: cần recruiter viết lại thành điều kiện rõ ràng, không suy đoán.
- Số năm và proficiency của kỹ năng tham gia điểm; thiếu dữ liệu không được coi
  là đủ điều kiện. OR ưu tiên lựa chọn đáp ứng qualification. Điều kiện lặp cùng
  kỹ năng giữ ràng buộc chặt nhất. Không nới taxonomy, negative pairs hay ngưỡng
  embedding để làm đẹp điểm.
- Khi có text nguồn, skill và technologies trong work/project phải truy lại
  được tên/alias trong câu khẳng định; quote bịa, không liên quan hoặc phủ định
  không chứng minh kỹ năng. API nhận structured JSON không kèm text nguồn chỉ
  đối chiếu các khai báo được cung cấp, không xác thực độc lập toàn bộ sự thật.
- Timeline dùng hợp các khoảng làm việc, không cộng trùng việc đồng thời. Tổng
  kinh nghiệm không thay cho kinh nghiệm liên quan. Vai trò và domain phải phù
  hợp trên cùng work entry để tính thời lượng liên quan; role không khớp substring
  như Java/JavaScript. Ngày thiếu/không đọc được không mặc nhiên là 0 năm.
- Bậc học và chuyên ngành đối chiếu trên cùng bằng cấp. Ngoại ngữ dùng mức cao
  nhất ghi nhận; chứng chỉ hết hạn không chứng minh yêu cầu hiện hành.
- Giữ toàn bộ semantic score matrix đến bước phân bổ: required trước preferred,
  exact/alias trước fuzzy, một identity CV không bị preferred chiếm trước required.
  Quan hệ công cụ hỗ trợ capability đã được whitelist vẫn giữ chính sách riêng.
- `score_status=preliminary`, `score_maximum` và state `unknown` biểu thị điều kiện
  chưa xác minh. `fit_score` là phần điểm đã có căn cứ theo các rule; khoảng tới
  `score_maximum` là cận giả định, **không phải xác suất/khoảng tin cậy thống kê**.
  Unknown có khả năng thay đổi quyết định đưa về REVIEW; `hard_required` chưa đạt
  cũng đưa về REVIEW. Không tự coi tất cả required skills là điều kiện loại trực tiếp.
- Lỗi/JSON rỗng ở bước viết nhận xét AI giữ điểm và giải thích deterministic,
  kèm `narrative_status=degraded`/warnings; thiếu reason chỉ fallback tiêu chí đó.
  Lỗi quota HTTP và chặn security vẫn được trả ra, không bị che bởi fallback.
  Lỗi embedding chấm kỹ năng vẫn báo lỗi, không lặng lẽ đổi mode.
- Persistence giữ đúng category/state, tái sử dụng immutable criterion identities
  bằng INSERT/DO NOTHING + SELECT (không UPDATE snapshot). Mỗi run giữ weight riêng.
  API detail trả cả `ai_reason`, provenance và các thông tin uncertainty.
- Cache/fingerprint lưu provider/model, embedding provider/model, threshold,
  temperature cấu hình và các cờ pipeline. Thay cấu hình không được skip như kết
  quả còn mới. Vector cache hiện có tiếp tục tái sử dụng embedding của JD.
- Hai worker cùng `run_key` dùng DB lease trước AI: worker sau nhận conflict và
  retry cùng key, không gọi AI trùng. Lease 30 phút, invocation tối đa 25 phút,
  cleanup khi hoàn tất/lỗi/cancel; không giữ row/session lock qua AI. Đây không
  phải hàng đợi bền vững hay exactly-once cho các request dùng key khác nhau.
- Recruiter bác bỏ tiêu chí của v14: loại đúng `score × weight` của tiêu chí;
  không tự cộng điểm khi accepted. Run lịch sử giữ chính sách -6 cũ. Tier không
  giữ INTERVIEW/STRONG_MATCH khi điểm sau review xuống dưới ngưỡng tương ứng.
- Pipeline, ranking deterministic và hai persistence adapters dùng chung scoring
  core. API legacy `POST /applications/{id}/screening` vẫn giữ plugin contract,
  được đánh dấu deprecated và trả `scoring_mode=legacy-adapter`; không dùng kết
  quả legacy để khẳng định tương đương pipeline có embeddings.

### Áp dụng trên máy

1. Dừng backend đang chạy và sao lưu DB theo quy trình của nhóm.
2. Dùng đúng `.env`/`DATABASE_SCHEMA`, chạy migration (chỉ thêm column/constraint
   và bảng lease, không viết lại snapshot/kết quả cũ):

   ```powershell
   .\.venv\Scripts\python.exe -m scripts.migrate
   ```

3. Khởi động lại backend, rebuild/restart frontend như README của dự án.
4. JD đã xác nhận bằng schema cũ có thể đã mất metadata: quét JD lại, kiểm tra và
   xác nhận tiêu chí trước khi chấm. Parser/scoring version đổi nên lần chấm đầu
   có thể parse lại CV/JD và dùng thêm quota. Đừng tự sửa version của snapshot cũ.
5. Chấm lại một số hồ sơ đã biết; giữ embeddings theo cấu hình pipeline hiện tại.
   Run cũ không bị ghi đè. Chưa có bằng chứng mới rằng precision/recall tăng cho
   đến khi chạy đánh giá riêng trên dataset đã chốt.

### Kiểm thử và giới hạn

Regression cases độc lập ở `tests/test_services/test_matching_contract_regressions.py`
không dùng benchmark labels hay gọi provider. Live DB contracts về tái sử dụng
criteria và cạnh tranh lease ở `tests/live/test_live_matching_persistence.py` chỉ
chạy khi chủ động bật live tests với `TEST_DATABASE_URL` disposable.

Validation bằng rule không chứng minh mọi metadata LLM trích là đúng. Chưa thêm
global matching optimizer cho biểu thức logic lồng nhau, bộ calibration threshold,
durable queue hay retry độc lập chỉ cho narrative. Không đổi trọng số mặc định
hoặc các ngưỡng recommendation để nâng recall một cách cơ học. Security guard
INJECTION vẫn đứng trước provider và giữ quy tắc 0 điểm/không gọi AI cho CV bị chặn.

Kết quả kiểm tra local: 847 tests Python pass khi tách 2 test frontend-router cũ
khỏi lượt xác nhận; 78 tests có điều kiện DB/live được skip. Chạy nguyên suite
cho thấy 2 lỗi không thuộc matching: test còn đòi title `Recruit Studio` trong khi
source đã dùng `HireBrief`, và test đòi `/analytics` trong khi backend không có
route đó. Không sửa các file router/test này trong lượt nâng cấp matching.
Frontend: 67 tests utility/workflow và 4 tests API-session pass; production build
thành công. Ruff phần code thay đổi pass; toàn repo còn lỗi import-order có sẵn
ở `tests/test_services/test_quota_fallback.py` (đã đối chiếu với HEAD).
Migration mới và live DB contracts **chưa được chạy trên DB thật**.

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
(`src/services/matching_service.py`). LLM chỉ được phép viết lại giải thích,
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
