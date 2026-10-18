# Accuracy và latency — một lượt HTTP, 10 cặp JD/CV

## Phạm vi và tiêu chí chốt trước chạy

- 4 `fit`, 4 `not_fit`, 2 `insufficient_evidence` từ ba bộ smoke và một ca Data Analyst v3.
  Đây là bộ phát triển đã dùng, **không phải holdout độc lập**, không đại diện chất lượng tuyển dụng.
- DOCX tái dựng từ văn bản sẵn có; không đo OCR, PDF gốc, Drive-link import, browser/CSS.
- API tạo JD → phân tích bằng LLM → xác nhận chính output phân tích → upload CV → pipeline
  với `embed=true`, `use_embeddings=true`, `enhance_with_llm=true`, `force=true` → GET kết quả đã lưu.
  Không gửi đáp án cho AI, không dùng structured gold thay parser, không sửa trọng số/scoring của app.
- Mỗi ca chỉ pass khi kết luận, khoảng điểm, toàn bộ skill/tiêu chí đã chốt đều đúng và phần giải thích
  LLM hoàn tất. Thiếu nhãn không tự thành false; unknown không tự thành ứng viên không phù hợp.
- Accuracy = số ca pass / **10**, giữ lỗi trong mẫu số. Không retry tự động; chạy lại phải dùng phiên mới.

| Mức đối chiếu | Accuracy | Completion | Latency CV |
|---|---|---|---|
| Target gốc trong Evaluation Report | >80% (ít nhất 9/10) | Báo riêng | P95 <3s và đủ 10 ca hoàn tất |
| Đề xuất “khá MVP”, Dat chốt trước chạy | ≥70% (ít nhất 7/10) | ≥90% (ít nhất 9/10) | P95 ≤40s |

Mức khá là tiêu chí nội bộ cho MVP có LLM, **không phải hạ target BTC hay cam kết sẽ đạt**.
Ngưỡng này nằm trong reference, được khóa cùng đáp án; không sửa theo output vừa chạy.
Ngưỡng phân loại mức bằng chứng là 70: toàn khoảng ≥70 → fit; toàn khoảng <70 → not_fit;
khoảng cắt ngưỡng hoặc thiếu biên trên của kết quả preliminary → insufficient_evidence.
Đây không phải quyết định shortlist/hire. Point score được so với khoảng gold ±tolerance đã có;
khoảng rộng chỉ là phép đo tương thích, không chứng minh điểm được hiệu chuẩn tốt.

## 1. Duyệt

Đã tạo [JSON](datasets/api_smoke10.json) và [phiếu duyệt](datasets/API_SMOKE10_REVIEW.md).
Đọc từng JD/CV, kết luận, khoảng điểm và các điều kiện bắt buộc. Có thể chỉnh đề xuất **trước chạy**.
Trong JSON, đổi `reviewed` của cả 10 ca thành `true`; ở đầu file điền:

```json
"status": "approved",
"reviewer": "Dat",
"reviewed_on": "YYYY-MM-DD"
```

Thay bằng ngày duyệt thật dạng ISO. Tick Markdown không tự đồng bộ JSON.
Không chạy `--prepare` lại: script từ chối ghi đè bộ đã tạo.

## 2. Chuẩn bị app

- Backend chạy tại `http://127.0.0.1:8000` với DB, storage/Drive và provider thật như khi bạn dùng app.
  Khởi động lại nếu vừa đổi `.env` hoặc code. Không cần mở frontend để chạy script.
- Dùng tài khoản **RECRUITER hoặc ADMIN dành riêng cho đánh giá**, ưu tiên backend/DB thử nghiệm.
  Script tạo **10 đợt tuyển `[EVAL ...]` và upload 10 DOCX**; không tự xóa dữ liệu.
  Upload dùng logic dedupe thật, có thể dùng lại CV và cập nhật dấu thời gian/kho CV nếu trùng hash.
  Muốn không ảnh hưởng dữ liệu hiện có, phải trỏ backend sang DB/storage thử nghiệm riêng trước chạy.
  Không tự cleanup vì cần giữ job/application IDs để đối chiếu.
- Script chỉ nhận API local, không gọi production Render; không đọc hoặc sửa `.env`, không lưu mật khẩu/token.
  Model/key dùng cấu hình backend. Khoảng 30 chat call cơ sở, thêm embedding/repair/retry tùy app;
  không tắt giới hạn bảo mật, không bỏ quota 300/giờ. 429/timeout được ghi là lỗi thật.

## 3. Kiểm tra kế hoạch — không gọi API

Tại thư mục repo:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_api_evaluation
```

## 4. Chạy một lần

Sau khi đã approved JSON và backend đã chạy:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_api_evaluation --live --email "email-tai-khoan-test-cua-ban" --session-dir benchmark/runs/api_smoke10_r1
```

Script hỏi mật khẩu qua ô nhập ẩn; không đưa mật khẩu lên command line. Có thể dùng token đã cấp
qua biến môi trường **của terminal** `EVAL_API_TOKEN` thay cho `--email`. Token do script đăng nhập
được thu hồi sau chạy; token bạn tự cung cấp không bị thu hồi. Không chia sẻ token hay sửa `.env`.

Chạy tuần tự, nghỉ 5s giữa ca, timeout mỗi request 180s. Thêm `--pause-seconds 10` nếu cần giãn,
nhưng đây không phải bộ điều tiết RPM của provider. Không tự chạy lại ca fail để thay kết quả.
Thư mục phiên phải chưa tồn tại; nếu muốn thử lại, dùng `api_smoke10_r2` và giữ nguyên r1.

### Chẩn đoán một ca trước khi chạy cả bộ

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_api_evaluation --live --limit 1 --email "email-tai-khoan-test-cua-ban" --session-dir benchmark/runs/api_smoke10_diagnostic_r1
```

Chỉ thử ca đầu tiên ở phiên riêng, vẫn dùng đăng nhập và API/LLM thật. Không kết luận accuracy
hay P95 của bộ 10 từ phiên này. Khi API lỗi, terminal và `raw_outputs.jsonl` có `error_detail`:
nhóm lỗi, đường dẫn trường và kiểu validation; chỉ thông báo bất biến trong danh sách cho phép được giữ.
Không ghi `input`, `ctx`, header/token, traceback hay nội dung thông báo tùy ý từ server.

Tiêu chí HTTP dùng UUID bản ghi ở `key`, không phải mã nhóm chấm điểm. Benchmark đối chiếu
bằng `label` nhóm cố định và `category` tương ứng; không đoán theo thứ tự, điểm hay chỉ riêng category
(hai nhóm kỹ năng cùng có category `SKILL`). Thiếu, trùng hoặc mâu thuẫn tiêu chí vẫn không đạt.
Log mới giữ `label`/`category` để đối chiếu lại offline; không ghi đè kết quả phiên đã chạy.

## 5. Đọc kết quả

- `benchmark/runs/api_smoke10_r1/results.csv`: bảy cột cơ bản
  `case_id,expected,actual,pass,elapsed_seconds,error,reviewer`, thêm score/lý do fail và timing JD/toàn ca.
- `raw_outputs.jsonl`: từng lần thử và HTTP stage/status/timing, không chứa header/token/full CV.
- `reference.json`: snapshot đáp án trước chạy; `metadata.json`: ngày chạy và hash reference.
- `summary.json`, `summary.md`: kết quả tổng; báo cáo ngắn tại `benchmark/BAO_CAO_API_api_smoke10_r1.md`.
- DOCX đã gửi tại `data/benchmark-api-smoke10/api_smoke10_r1/`, hash được ghi trong từng kết quả.

`elapsed_seconds` bắt đầu trước preflight CV và kết thúc sau GET kết quả cuối, không lấy thời gian ACK.
Chuẩn bị JD được đo riêng; `full_case_elapsed_seconds` gồm cả JD và CV.
Median/P95 chỉ lấy ca hoàn tất và luôn công bố số ca, lỗi giữ thời gian tới lỗi trong CSV.
P95 nearest-rank của 10 ca là ca chậm nhất; không cộng percentile của các bước riêng.
Chỉ có đủ 10 dòng kết quả mới kết luận mức đạt; lần bị ngắt vẫn giữ output từng ca đã chạy.

Sau chạy, gửi tên thư mục kết quả để cập nhật `eval/results/report.md` bằng **số thực tế**.
Runner không tự sửa báo cáo tổng, không đổi target, không tự duyệt các nhãn còn thiếu.

## 6. So sánh snapshot cache và batch trên cùng 10 ca

Khởi động lại backend sau khi cập nhật code. Giữ nguyên `.env`, model, embedding và reference đã duyệt.
Không chạy các lệnh dưới đồng thời trên cùng hồ sơ. Các lần thử ghi phiên/báo cáo riêng, không ghi đè r1/r2.

| Chế độ | Thao tác thật | Có gọi AI? | Phạm vi thời gian |
|---|---|---|---|
| Xử lý mới — runner cũ | Upload, `force=true`, parse CV/chấm/giải thích mới | Có | Preflight → upload → pipeline → GET; JD riêng |
| `warm` | Dùng application/snapshot cũ, `force=false`, idempotency key mới | Có, vẫn chấm/giải thích mới | POST pipeline → GET; không gồm upload/JD setup |
| `batch` | Tạo JD theo nhóm, upload CV, gọi batch API thật | Có | Gửi batch → stream kết thúc → GET; gồm queue và chờ cả nhóm |
| `batch-cache` | Gọi batch trên application đã chấm, kiểm tra `skipped`, GET kết quả | Không chấm lại nếu cache hit; miss có thể gọi AI | Batch kiểm tra freshness → GET; không đo ACK |

### Tùy chọn — lấy breakdown cho xử lý mới tuần tự

Không bắt buộc chạy thêm lượt cold này: lượt `batch` bên dưới cũng ghi breakdown CV.
Nếu muốn đo lại đúng giao thức tuần tự `force=true`, chạy phiên mới (không phục hồi được bước con từ lượt cũ):

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_api_evaluation --live --email "email-cua-ban" --session-dir benchmark/runs/api_smoke10_full_r3
```

`timings_seconds.cv_processing_breakdown` có extraction/local guard, classification, parser/repair/validation,
post-parse security, chunking, embedding, DB begin/persistence, overhead và subtotal/total.
State dùng ContextVar riêng theo CV để batch không ghi lẫn số. Không ghi text/key/token trong timing.
Cache trích xuất/embedding process vẫn có thể tồn tại; đây là force reparse, không phải xóa sạch mọi cache.

### Bước 1 — dùng snapshot nhưng chấm lại

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_api_performance --mode warm --source-run benchmark/runs/api_smoke10_full_r2 --session-dir benchmark/runs/api_smoke10_warm_r1 --live --email "email-cua-ban"
```

Cần đủ 10 ca nguồn hoàn tất, **không yêu cầu cả 10 pass**; không bỏ ca sai khỏi mẫu.
Runner kiểm tra cùng reference/model/embedding, dùng lại ID thật và đánh giá cùng đáp án.
Nếu CV bị parse lại hoặc backend chưa có trường kiểm chứng cache thì ghi mode chưa được xác nhận,
không gọi đó là cache hit. `warm` tạo screening mới và cập nhật kết quả hiện tại của application.
Có thể thay source bằng `full_r3` nếu đã chạy cold mới; vẫn cần restart backend để có timing flags mới.

### Bước 2 — batch các CV mới và lấy breakdown

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_api_performance --mode batch --source-run benchmark/runs/api_smoke10_full_r2 --session-dir benchmark/runs/api_smoke10_batch_r1 --concurrency 3 --live --email "email-cua-ban"
```

Tạo campaign mới cho từng nhóm JD + trọng số giống nhau, upload CV và gọi
`POST /jobs/{id}/screening/batch`. Các nhóm chạy lần lượt, worker mỗi nhóm tối đa 3.
**Bộ này có 7 nhóm JD, lớn nhất 2 CV/nhóm**, nên không đạt 3 CV đồng thời thực tế;
không tự nhân bản/đổi JD để có số đẹp. Đây không phải đối chứng hoàn toàn giống 10 campaign của lượt cold.
Setup JD/upload và wall xử lý được ghi riêng; per-CV batch latency gồm thời gian xếp hàng/chờ stream.
Nếu upload dedupe khiến tái sử dụng bản parse thì ghi cache miss đối với yêu cầu "CV mới", không gọi đó là cold.

### Bước 3 — kiểm tra batch dùng lại kết quả

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_api_performance --mode batch-cache --source-run benchmark/runs/api_smoke10_batch_r1 --session-dir benchmark/runs/api_smoke10_batch_cache_r1 --live --email "email-cua-ban"
```

Dùng đúng job/application của lượt batch; phải nhận terminal item `skipped` để kiểm chứng cache kết quả.
Nếu backend chấm lại vì stale/config khác thì log đầy đủ và báo không đúng chế độ cache mong đợi.
Đây không phải tiết kiệm thời gian xử lý CV mới; chỉ là lấy lại kết quả còn mới.

Các runner mặc định **chỉ in plan**, bỏ `--live` để kiểm tra trước; thêm `--limit 1` nếu thử một ca.
`batch-cache` chỉ nhận source đủ 10 ca hoàn tất. Lỗi provider/quota không retry tự động; không nới giới hạn bảo mật.
Giữ tài khoản, DB/storage thử nghiệm; đăng nhập hỏi mật khẩu ẩn như runner cũ.

### Output và cách đọc

- `runs/<phiên>/raw_outputs.jsonl`, `results.csv`, `summary.json`, `summary.md`, `reference.json`, `metadata.json`.
- Batch có `batch_events.jsonl` để xem tiến độ và terminal event thật, không lưu thông báo lỗi worker tùy ý.
- Báo cáo: `benchmark/BAO_CAO_API_PERFORMANCE_<phiên>.md`; baseline xử lý mới vẫn là `BAO_CAO_API_<phiên>.md`.
- Median/P95 chỉ lấy ca hoàn tất; lỗi giữ trong mẫu số 10. Thiếu timing là —, không điền 0.
- Báo cả tổng wall, setup từng nhóm, throughput xử lý và throughput toàn phiên gồm pause/setup.
- Giữ phạm vi khác nhau khi so cold/warm/batch; không lấy trung bình ba chế độ hay tuyên bố cache đạt target CV mới.
- Báo cáo eval đã có 5 mục latency theo chức năng. Cache/batch để trống cho đến khi có số chạy thực tế.
