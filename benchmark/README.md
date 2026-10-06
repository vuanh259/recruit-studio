# Benchmark đánh giá Recruit Studio

## Phép đo v3 và tính lại offline

Runner hiện ghi `metric_version=benchmark-metrics-v3`, prompt trực tiếp `benchmark-direct-v3`.
Prompt yêu cầu mỗi kỹ năng JD là một assessment riêng; không gửi nhãn tham chiếu.
Các run cũ vẫn giữ prompt và output gốc khi tính lại.

- Tên kỹ năng được đối chiếu bằng alias nguyên mục trong `metrics.py`, ví dụ Spring Framework/Spring, Hibernate ORM/Hibernate, Postgres/PostgreSQL. Spring Boot vẫn khác Spring. Không tách hoặc suy diễn mục gộp.
- `skill_accuracy` và `skill_accuracy_valid_only` vẫn tính cả nhãn thiếu trong mẫu số. Đọc cùng `skill_assessment_coverage`, `skill_accuracy_assessed_only`, `skill_missing_count`, `skill_conflict_count`; phán đoán trùng tên mâu thuẫn không được tự chọn một giá trị.
- `quote_presence_rate` chỉ tính evidence có nguồn CV; `jd_quote_presence_rate` tính riêng evidence JD. `cv_quote_count` và `jd_quote_count` lưu mẫu số. `quote_count` là tổng cả hai nguồn.
- Nguồn được suy ra theo hợp đồng adapter: evidence của skill không khớp từ Recruit Studio thuộc JD; criteria và skill khớp thuộc CV; LLM-only/Rule-based dùng CV. CSV review ghi `source_document`, `source_attribution=adapter_contract_inferred`, `cv_present`, `jd_present`. Không tự đổi nguồn chỉ vì đoạn trích tìm được ở tài liệu kia. Đây chưa phải đánh giá nội dung bằng chứng hỗ trợ nhận xét.
- Các dataset xây bằng script phải là `provisional`. Muốn đặt `reviewed`, cần `label_reviewers` (danh sách tên người duyệt) và `label_review_notes` (căn cứ/quy trình/ngày duyệt). Schema kiểm tra có hồ sơ, không tự chứng nhận chất lượng người duyệt.

Tính lại các run đã lưu mà không gọi AI:

```powershell
.\.venv\Scripts\python.exe -m benchmark.rescore benchmark/runs/<run_1> benchmark/runs/<run_2> --report benchmark/bao_cao_tinh_lai.md
```

Lệnh tạo `benchmark/runs/rescore_<timestamp>/<run_goc>/` riêng, không ghi đè run gốc.
Lỗi, output, Fit Score, latency và prompt gốc được giữ nguyên; chỉ các phép đo được tính lại.
Snapshot cũ ghi reviewed nhưng thiếu hồ sơ duyệt được đánh giá như provisional trong bản mới,
kèm trạng thái và hash file nguồn trong metadata. CSV review mới để trống; không tự chuyển review cũ
do nguồn/mẫu số đã thay đổi. Chi tiết run vẫn ignored bởi Git, báo cáo tổng hợp có thể commit.

Xem [báo cáo v3 ngày 06/10/2026](BAO_CAO_TINH_LAI_BENCHMARK_V3_20261006.md).

## Mục tiêu và phạm vi

So sánh ba phương pháp trên cùng văn bản CV/JD, không truyền đáp án tham chiếu
cho bất kỳ phương pháp nào:

- **Rule-based**: baseline phụ, không gọi AI, đo độ phủ từ khóa trong từ điển cố định.
- **LLM-only**: model nhận trực tiếp CV/JD, trả điểm, bằng chứng, giải thích và câu hỏi.
- **Recruit Studio**: parse JD/CV → matching/scoring → giải thích và đề xuất câu hỏi
  bằng `LLMMatchAnalyzer` của sản phẩm. Không viết lại pipeline giả cho benchmark.

Hai phương pháp AI dùng cùng provider/model, trọng số `MatchWeights` và schema
`MatchAnalysisResponse`. Rule-based dùng cùng schema nhưng điểm là tỷ lệ từ khóa,
**không phải điểm Fit Score theo trọng số**; chỉ là mốc tham khảo thấp chi phí.

Đây là benchmark **pipeline dịch vụ AI**, không phải toàn bộ hệ thống end-to-end.
Không đo trích xuất PDF/DOCX, upload, database, phân quyền, UI hay luồng phỏng vấn
lưu trong DB. Mỗi lần lặp parse lại, không cache. Mặc định bật giải thích/câu hỏi,
tắt embedding. Bật `--embeddings` nếu cần đo semantic matching; cấu hình được lưu.
Dùng `--no-enhance-with-llm` để làm thí nghiệm loại bỏ bước giải thích, không được
gọi cấu hình đó là full pipeline. Câu hỏi benchmark là đề xuất từ match analyzer.

## Cách chạy

Chạy từ thư mục gốc dự án bằng môi trường Python của dự án:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/example.json
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/example.json --live --repetitions 3
```

Lệnh đầu chỉ kiểm tra dữ liệu, không gọi AI. Lệnh có `--live` gửi CV/JD đến
provider trong `.env` và **có thể phát sinh phí**. Chỉ dùng dữ liệu giả lập hoặc
dữ liệu đã được cho phép và ẩn danh. Báo cáo có thể chứa tài liệu và output AI,
cần giữ riêng tư. Benchmark không đọc hoặc ghi database ứng dụng.

## Dữ liệu và đáp án tham chiếu

Nhãn mẫu là **nhãn tạm**, không phải đáp án chuyên gia hay kết quả đã đo.
Nên có hai người gán nhãn độc lập cho tập kiểm thử riêng và thống nhất khác biệt;
chỉ đặt `label_status=reviewed` sau khi duyệt. `expected_relevant=null` loại case
khỏi phép đo độ chính xác phân loại phù hợp, không loại khỏi các chỉ số khác.
Nhãn không được gửi đến LLM. Các biến thể của cùng ứng viên phải ở cùng tập dữ liệu
để tránh rò rỉ giữa tập phát triển và tập kiểm thử.

## File kết quả

Mỗi lần chạy tạo thư mục riêng `benchmark/runs/run_*`:

- `results.csv`: từng lượt chạy, thời gian, schema, chỉ số theo nhãn và số retry.
- `raw_outputs.json`: output gốc, dữ liệu đã parse và phản hồi không hợp lệ.
- `summary.json`, `summary.md`: chỉ số tổng hợp, dao động điểm và recommendation theo case.
- `metadata.json`: commit, hash dữ liệu, model, temperature, phiên bản prompt và cấu hình.
- `dataset_snapshot.json`: bản dữ liệu đầu vào để đối chiếu và tái lập lần chạy.
- `evidence_review.csv`: mẫu kiểm tra thủ công đoạn trích có hỗ trợ nhận xét không.
- `narrative_review.csv`: giải thích và từng câu hỏi, tiêu chí và lý do để người duyệt chấm.
- `human_review_summary.json`: tạo sau khi chạy lệnh tổng hợp đánh giá thủ công.

Thư mục kết quả được bỏ qua khi commit Git để tránh đưa dữ liệu CV/JD lên GitHub.

## Cách hiểu chỉ số

Output thiếu hoặc sai cấu trúc được ghi là lỗi, **không quy thành điểm 0**.
Độ chính xác chỉ tính trên output hợp lệ, nên luôn phải xem cùng tỷ lệ thành công.
Không kết luận phương pháp tốt hơn từ vài lượt thành công.

`quote_presence_rate` chỉ kiểm tra trích dẫn xuất hiện trong CV, **không chứng minh
nó hỗ trợ đúng kết luận**. Chất lượng bằng chứng cần kiểm tra thủ công.
Không có trích dẫn thì là N/A, không phải điểm tuyệt đối.
Độ ổn định là N/A khi có ít hơn hai lượt thành công cho một case.
Số token được lưu khi lời gọi trực tiếp cung cấp; tổng chi phí vẫn N/A cho đến khi
có token toàn pipeline và đơn giá đã xác minh. N/A không có nghĩa là miễn phí.

Thời gian gồm xử lý văn bản, chờ và retry. Thứ tự ba phương pháp được đảo giữa các lần lặp;
mặc định lặp ba lần, tối đa năm lần. Pipeline dùng cơ chế output có cấu trúc của
sản phẩm; LLM-only được yêu cầu cùng schema. Chỉ bỏ một khung Markdown JSON ngoài
cùng, không sửa trường hoặc lấy JSON từ văn xuôi. Output gốc luôn được giữ;
tỷ lệ schema hợp lệ trước và sau bỏ khung được báo cáo riêng.

## Xử lý giới hạn lượt gọi AI

JD và CV được parse tuần tự. Lời gọi trực tiếp và hai parser dùng chung khoảng
cách tối thiểu sáu giây giữa thời điểm bắt đầu request. Retry tối đa ba lần với
thời gian chờ 30/60/120 giây cộng khoảng ngẫu nhiên nhỏ. SDK provider có thể retry riêng.
Chỉ retry lỗi tạm thời như 429/rate limit, một số lỗi máy chủ hoặc kết nối;
không retry output sai cấu trúc. Timeout mỗi lượt của một phương pháp mặc định
360 giây, gồm thời gian chờ. Các lần gọi/backoff được lưu theo kết quả.
Parser, LLM-only và bước giải thích dùng chung cơ chế pacing/retry của benchmark.
Embedding, nếu bật, vẫn dùng cơ chế riêng của sản phẩm.

Nếu quota thấp, tăng khoảng cách request mà không cần sửa `.env`:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/example.json --live --repetitions 3 --request-interval 15 --max-retries 3 --retry-backoff 30 --timeout 600
```

Retry không vượt được quota ngày đã hết. Cần dừng, chờ quota phục hồi hoặc dùng
cấu hình provider có quota đủ. Không so thời gian bản có chờ với bản cũ không chờ;
chạy cả hai phương pháp cùng cấu hình. Báo cáo cũ không bị ghi đè.

## Tính nhất quán và giới hạn

Nhóm kết quả theo cùng văn bản JD, yêu cầu kỹ năng và nhãn mong đợi, với ít nhất
hai case khác nhau. Đồng thuận theo đa số không phải độ chính xác: các kết quả
có thể cùng sai. Các nhóm được lưu trong `summary.json`.
Phiên bản này chưa có chỉ số xếp hạng hoặc nhất quán cho mọi tiêu chí như học vấn
và kinh nghiệm. `equivalent_group` chỉ là metadata, chưa được dùng để tính chỉ số.
Không suy rộng nhất quán kỹ năng thành nhất quán toàn bộ đánh giá.

## Năm nhóm đo chính

| Nhóm | Cách đo | Nơi đọc |
| --- | --- | --- |
| Stability | Độ lệch chuẩn, khoảng dao động điểm, số recommendation khác nhau qua 3–5 lần | `summary.json` → `stability` |
| Evidence grounding | Tỷ lệ trích dẫn có trong CV + người duyệt xác minh đoạn trích thực sự hỗ trợ nhận xét | `evidence_review.csv`, báo cáo chấm thủ công |
| Consistency | Đồng thuận giữa ít nhất hai CV cùng JD, kỹ năng và nhãn tham chiếu | `label_conditioned_consistency` |
| Output structure | Tỷ lệ đúng schema trước/sau bỏ khung JSON; số câu hỏi và đủ cấp 1/2/3 | `results.csv`, `summary.json` |
| Latency | Thời gian toàn lượt, bao gồm chờ/retry, tổng hợp mọi lượt và riêng lượt thành công | `summary.json` |

Giải thích/câu hỏi còn cần đánh giá ngữ nghĩa thủ công; đúng schema hoặc đủ ba cấp
không chứng minh câu hỏi hay. Rule-based không sinh câu hỏi, không nên so chất lượng
câu hỏi của baseline này như một model tạo sinh.

## Chấm grounding và chất lượng câu hỏi

Mở CSV trong thư mục kết quả, đối chiếu `dataset_snapshot.json`:

- `evidence_review.csv`: điền `supports_claim=true/false` cho mỗi đoạn trích;
  câu không có trích dẫn không nằm trong bảng này nên cần xem bảng narrative.
- `narrative_review.csv`: `grounded` — không bịa hoặc kết luận vượt CV/JD;
  `relevant` — liên quan tiêu chí tuyển dụng; `useful` — giải thích có ích hoặc
  câu hỏi đủ cụ thể, có thể trả lời, giúp xác minh năng lực.
- Chỉ điền `true` hoặc `false`; chưa duyệt thì để trống. Ghi lý do ở `reviewer_notes`.
  Nên chấm độc lập bởi hai người, thống nhất trước khi tổng hợp.

```powershell
.\.venv\Scripts\python.exe -m benchmark.review benchmark/runs/<thu_muc_run>
```

Lệnh không gọi AI, tạo `human_review_summary.json` theo phương pháp/loại đánh giá.
Luôn báo cả tỷ lệ đã duyệt (`coverage`) và tỷ lệ đạt trên mục đã duyệt.
Chưa chấm thì kết quả N/A, không tự coi là đạt. Đây là tỷ lệ theo mục review,
không phải độ chính xác chuyên gia của toàn bộ ứng viên.

## Giới hạn baseline từ khóa

Từ điển nằm ở `benchmark/rule_based.py`; tìm nguyên từ, tránh Java khớp JavaScript,
và bỏ câu có dấu hiệu phủ định đơn giản. Không đọc nhãn gold. Baseline chưa phân
biệt kỹ năng bắt buộc/ưu tiên, chưa hiểu phủ định phức tạp, kinh nghiệm, học vấn
hay đồng nghĩa. Có thể bỏ cả câu chứa kỹ năng hợp lệ nếu câu cũng có phủ định.
Không dùng baseline này để quyết định tuyển dụng. Khi thay từ điển, chạy lại mọi
phương pháp trên cùng bộ dữ liệu; không tối ưu riêng theo đáp án tập test.

## Kiểm thử offline

```powershell
.\.venv\Scripts\python.exe -m pytest benchmark/tests -q
```
