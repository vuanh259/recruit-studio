# MVP40 v3 — chạy OpenAI hoặc Gemini

Bộ chấm hiện hành có 5 nhóm mặc định 40/25/10/10/15, scoring version
`hybrid-fit-v20-bilingual-development-scope`. Kết quả v3 dùng thư mục riêng và không nối
vào các journal tham khảo.

## 1. Cấu hình .env

Không sửa code để đổi provider. Đặt hai key một lần; key của provider không
được chọn có thể để trống nếu embedding cũng dùng cùng provider:

```dotenv
OPENAI_API_KEY=<key OpenAI của bạn>
GOOGLE_API_KEY=<key Gemini của bạn>
LLM_TEMPERATURE=1
OPENAI_REASONING_EFFORT=none
```

Chỉ bật **một** trong hai khối bốn dòng dưới đây. Không để hai khai báo cùng
biến đang hoạt động. `AI_PROVIDER` dùng giá trị `google`, không phải `gemini`.
Biến môi trường của terminal được ưu tiên hơn `.env`; kiểm tra preflight để
biết cấu hình thực tế đã được chọn.

OpenAI, ví dụ cấu hình Luna bạn dùng:

```dotenv
AI_PROVIDER=openai
MODEL_NAME=gpt-6-luna
EMBEDDING_PROVIDER=openai
EMBEDDING_MODEL=text-embedding-3-small
```

Gemini:

```dotenv
AI_PROVIDER=google
MODEL_NAME=<ID model Gemini tài khoản của bạn hỗ trợ>
EMBEDDING_PROVIDER=google
EMBEDDING_MODEL=models/gemini-embedding-001
```

Thay placeholder MODEL_NAME bằng ID thực trước khi chạy. Runner không tự đoán
model từ key và không tự đổi model khi provider báo lỗi. Temperature được lấy
từ LLM_TEMPERATURE; provider có thể từ chối hoặc bỏ qua sampling không hỗ trợ.
Với model OpenAI không dùng reasoning, có thể để OPENAI_REASONING_EFFORT rỗng
theo khả năng model. Cấu hình reasoning/Responses API được ghi trong manifest;
không truyền tham số reasoning OpenAI sang Gemini.

Có thể phối hợp Gemini chat + OpenAI embedding bằng hai dòng EMBEDDING_* tương ứng.
Khi đó cần cả hai key; kết quả không tương đương cấu hình dùng Gemini embedding.

## 2. Preflight — chưa gọi API

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --smoke
```

Xác nhận provider, model, temperature yêu cầu, embedding model và output budget.
Không có `--live`: không tạo client, không gọi AI, không ghi run.
Đáp án MVP40 v3 đã được Dat duyệt toàn bộ ngày 17/10/2026 và đồng bộ vào JSON;
không cần `--allow-provisional` cho bộ hiện hành. Nếu sửa đáp án hoặc dùng bộ
chưa duyệt, chỉ chạy thăm dò với cờ này, không gọi đó là bằng chứng golden.

## 3. Smoke

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --smoke --live --allow-provisional
```

3 cặp × 3 phương pháp × 1 lần = 9 đánh giá, khoảng 12 lượt gọi chat trước retry,
cộng embedding. Đọc summary, output và lỗi trước khi chạy full.
Muốn kiểm tra độ ổn định trên smoke:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --smoke --repetitions 3 --live --allow-provisional
```

Hai cấu hình số lần lặp có thư mục mặc định riêng. Cùng provider/model nhưng
code hoặc cấu hình khác cũng có fingerprint riêng. Không đổi cấu hình trong
một phiên đang chạy.

## 4. Full — ba lần lặp

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --live --allow-provisional
```

40 cặp × 3 phương pháp × 3 lần = 360 đánh giá; khoảng 480 lượt gọi chat trước
retry, cộng embedding. Không phải 360 request API. Chỉ bỏ
`--allow-provisional` sau khi tất cả review trong JSON được người duyệt xác nhận.

## 5. Quota, tốc độ và output

| Cấu hình runner | OpenAI | Google |
| --- | ---: | ---: |
| Chat RPM preset | 60 | 14 |
| Embedding RPM preset | 120 | 14 |
| TPM preset mỗi lane | 200.000 | 200.000 |
| Headroom | 80% | 80% |
| Worker tối đa mặc định | 3 | 3 |
| Output chat tối đa mỗi call | 16.384 token | 16.384 token |

Đây là preset **cục bộ**, không phải xác nhận quota/tier tài khoản. Chat và
embedding có gate riêng; số lần gọi/chi phí phụ thuộc provider, model, cache và retry.
Với headroom 80%, chat Google được điều tiết tối đa 11 request/phút theo preset.
Quota ngày/project hoặc ứng dụng khác dùng chung key vẫn có thể làm provider từ chối.

Có thể chỉnh `--rpm`, `--tpm`, `--embedding-rpm`, `--embedding-tpm`,
`--headroom`, `--workers`, `--timeout`, `--max-retries` và
`--max-output-tokens` (256–32.768). Ví dụ smoke với quota do bạn xác nhận:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --smoke --rpm 14 --workers 2 --max-output-tokens 16384 --live --allow-provisional
```

Output budget áp dụng cho SDK và token reservation cùng lúc. JSON bị cắt vẫn
được ghi là lỗi, không tự vá nội dung hoặc sửa điểm. Giới hạn output có thể gồm
reasoning token tùy API/model; xem [OpenAI API reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create).
Chọn model/budget theo khả năng tài khoản, không bảo đảm mọi output đều vừa giới hạn.

Giới hạn 300 lượt/giờ của app được miễn **chỉ trong CLI benchmark**. API app vẫn
giữ guard, input/output limits và quota của nó. Không tự bỏ quota provider.
SDK retry tắt; runner chịu trách nhiệm retry lỗi tạm thời, backoff và Retry-After.
Lỗi auth/billing/model hoặc quota chưa khắc phục sẽ dừng nhận việc mới.
Fallback và tracing bị tắt riêng trong tiến trình, cấu hình được hoàn trả khi kết thúc.

## 6. Tiếp tục và retry

- Ctrl+C: giữ journal đã hoàn thành. Chạy lại đúng lệnh để tiếp tục phần chưa có.
- Đã ghi đủ nhưng có lỗi: kiểm tra nguyên nhân, sau đó thêm `--retry-failed`.
- Đổi model/provider/code/dataset/quota: dùng phiên mới, không nối vào journal khác.
- Đổi key cùng provider/project quota: manifest không lưu key; vẫn phải bảo đảm
  không trộn các quyền truy cập hoặc khả năng model khác nhau trong cùng thí nghiệm.

Ví dụ retry smoke, giữ nguyên cấu hình của lệnh đã chạy:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --smoke --retry-failed --live --allow-provisional
```

Muốn chỉ định nơi ghi: thêm `--session-dir benchmark/runs/<ten_phien>` từ đầu
và giữ nguyên tham số này khi resume. Lock mồ côi chỉ xử lý sau khi xác nhận PID
không còn chạy; không chạy hai tiến trình cùng ghi một phiên.

## 7. Review

Mở thư mục được runner in ra và kiểm tra `summary.md`, `results.csv`,
`raw_outputs.jsonl`, `readiness.md`. Duyệt bằng chứng và giải thích/câu hỏi
trong hai CSV review, rồi tổng hợp offline:

```powershell
.\.venv\Scripts\python.exe -m benchmark.review benchmark/runs/<thu_muc_run>
```

Thành công về schema không đồng nghĩa đúng về nghiệp vụ. Ba lần lặp đo ổn định,
không chứng minh chất lượng tổng quát. Đọc success rate, coverage, số mẫu được
gán nhãn, khoảng điểm và kết quả review cùng nhau.

## 8. Chạy ứng dụng với policy hiện hành

Benchmark không dùng PostgreSQL của app và không cần migration bổ sung.
App tạo đợt tuyển mới với 5 nhóm được ghi rõ từ code, không phụ thuộc default DB.
Persistence dùng UUID tiêu chí ổn định và lease trong SQLite security đã có;
worker cùng máy phải chia sẻ `SECURITY_STATE_PATH`. Với nhiều máy/container có
file riêng, DB vẫn ngăn lưu trùng `run_key`, nhưng có thể gọi AI trùng.
Không chỉnh DB hay lịch sử migration đã áp dụng trên máy.
Đợt tuyển đã lưu giữ nguyên trọng số tùy chỉnh. Muốn áp dụng năm nhóm cho đợt cũ,
chỉnh và lưu năm trọng số trên giao diện, rồi chấm lại để tạo kết quả mới.
Khởi động lại backend; rebuild frontend nếu đang phục vụ bản build.
Các kết quả screening cũ bất biến và có thể được đánh dấu stale theo scoring version.
