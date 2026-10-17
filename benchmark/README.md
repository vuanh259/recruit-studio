# Benchmark đánh giá Recruit Studio

Thử nghiệm mới: [Evidence contract ngày 17/10/2026](BAO_CAO_EVIDENCE_CONTRACT_20261017.md)
và [cách chạy/policy](../docs/evidence-contract-experiment.md). Đây là nhánh thử nghiệm opt-in,
chưa đạt các mốc pilot; không trộn điểm với protocol benchmark lịch sử.

Chạy Gemini bằng **hai key thuộc hai project**, chia 20 + 20 case, giãn chung 20 giây và ghi nối tiếp: [hướng dẫn hai lượt](TWO_PROJECTS.md). Runner mới có checkpoint/chạy tiếp, không sửa `.env` hay reset quota nội bộ.

Dataset tham chiếu mới: [MVP40 v2 — structured CV/JD và điểm kỳ vọng](datasets/MVP40_V2.md), kèm [phiếu duyệt 40 case](datasets/MVP40_V2_REVIEW.md). **Dat chấp thuận toàn bộ ngày 15/10/2026 sau khi đọc khoảng 50% phiếu**; JSON đã ghi `reviewed`, không chứng nhận kiểm tra độc lập mọi mục. V1 và báo cáo cũ được giữ nguyên.

Kết quả v2: [Benchmark MVP40 v2 ngày 15/10/2026](BAO_CAO_BENCHMARK_MVP40_V2_20261015.md), đủ 360 lượt, bật embedding và chạy nối tiếp bằng hai project Gemini. Báo cáo tách lỗi, MAE điểm cụ thể, khoảng điểm và coverage; có [hướng dẫn duyệt output](reports/mvp40-v2-20261015/REVIEW_NEXT.md). Không so trực tiếp v1/v2 để kết luận cải thiện vì nhãn và protocol khác nhau.

Kết quả mới: [Benchmark MVP40 ngày 14/10/2026](BAO_CAO_BENCHMARK_MVP40_20261014.md), hoàn tất 360 lượt trên commit `c2d6945`. Báo cáo có dashboard, tỷ lệ thành công, Precision/Recall/F1 và giới hạn của bộ nhãn provisional.

## Fallback khi Gemini hết quota

Ứng dụng hỗ trợ `AI_QUOTA_FALLBACK_ENABLED=true` và
`OPENAI_FALLBACK_MODEL=gpt-6-luna`: khi Gemini báo quota/429, lượt gọi được
thử lại qua `OPENAI_API_KEY`/`OPENAI_BASE_URL`, dùng cấu hình Responses API và
reasoning hiện có. Áp dụng cho chat, parse CV/JD, matching và câu hỏi;
embedding vẫn dùng provider riêng. Nếu fallback cũng lỗi, lỗi vẫn được trả về.
Khởi động lại backend sau khi đổi `.env`.

Khi benchmark so sánh cùng model, đặt `AI_QUOTA_FALLBACK_ENABLED=false`
để tránh trộn kết quả của hai model; metadata hiện chưa ghi model fallback
thực tế cho từng lượt gọi.

## Phép đo v4 và tính lại offline

Runner hiện ghi `metric_version=benchmark-metrics-v4`, prompt trực tiếp `benchmark-direct-v4`.
V4 bổ sung đo tiêu chí, cặp CV tương đương và báo cáo mức hoàn thiện bằng chứng.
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

Xem [báo cáo lịch sử v3 ngày 06/10/2026](BAO_CAO_TINH_LAI_BENCHMARK_V3_20261006.md).
Báo cáo lịch sử không phải kết quả chạy lại bằng code v4.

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

### Bộ MVP 8 JD x 5 CV

`benchmark/datasets/mvp40_8jd_40cv.json` là bộ chính theo hướng dẫn chuẩn bị:
8 JD (4 tiếng Việt, 4 tiếng Anh), mỗi JD đi kèm 5 CV; tổng 40 case, cân bằng
20 phù hợp và 20 không phù hợp. Bốn JD tiếng Việt lấy từ Tinix (row ID 1, 19,
7096, 34); bốn JD tiếng Anh và các CV ghép tiếng Anh lấy từ Candidate-Job
Matching Synthetic (job ID `J_000003`, `J_000025`, `J_000029`, `J_000033`).

CV là dữ liệu synthetic, không chứa tên hoặc thông tin liên hệ: 15 CV đầu vào
dựa trên các trường đã cấu trúc của [Resume Parsing (Vision, Synthetic)](https://huggingface.co/datasets/sukhrobnurali/resume-parsing-vision)
(CC-BY-4.0), 25 CV dựa trên [Candidate-Job Matching Synthetic](https://huggingface.co/datasets/michaelozon/candidate-matching-synthetic)
(MIT, revision `178ab864dcad9910c5670d43e4bdbbb901a11f18`). Ba cặp equivalent
giữ nguyên dữ kiện CV và chỉ đổi thứ tự trình bày; do đó 40 văn bản tương ứng
với 37 hồ sơ synthetic nguồn. CV trong các case tiếng Việt vẫn có phần mô tả
kinh nghiệm bằng tiếng Anh, nên đây là benchmark đa ngôn ngữ/mixed-language,
không phải phép đo CV tiếng Việt thuần. JD Tinix sử dụng theo CC-BY-NC-4.0,
chỉ cho mục đích phi thương mại. Yêu cầu độ tuổi và thông tin liên hệ nếu có
được loại bỏ khỏi JD.

`expected_skill_matches` ghi nhận 4–6 kỹ năng theo case. Với bốn JD tiếng Anh,
CV phù hợp phải có trong danh sách matching nguồn và đạt tối thiểu 60% kỹ năng
bắt buộc đã chọn; với JD tiếng Việt, nhãn provisional dựa trên tỷ lệ kỹ năng
CV/JD tối thiểu 60%. CV không phù hợp có tỷ lệ dưới 60%; mỗi JD có một hard
negative được chọn theo kỹ năng gần ngưỡng và vai trò liên quan hoặc ngành/cấp
bậc tương đồng khi nguồn có các trường đó. Ba nhóm `equivalent_group` dùng để
đo tính nhất quán khi thay đổi cách trình bày cùng một CV. Các nhãn là
**provisional**, chưa được HR gán nhãn độc lập hoặc xác nhận chuyên gia; tiêu
chí chưa đủ bằng chứng được ghi `unknown`, không tự đoán.

Kiểm tra schema và số case mà không gọi AI:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/mvp40_8jd_40cv.json
.\.venv\Scripts\python.exe -m pytest benchmark/tests -q
```

Để đánh giá theo ba phương pháp của benchmark, trước hết chạy smoke trên 2–3
case trong một bản sao nhỏ của JSON (đọc hướng dẫn phần D trong file hướng dẫn
chuẩn bị), sau đó mới chạy ba lần lặp trên toàn bộ 40 case. Lệnh live gửi dữ liệu
tới provider và có thể phát sinh phí; với cấu hình mặc định ước lượng khoảng
480 lượt gọi mô hình và ít nhất 48 phút điều tiết request. Chỉ bắt đầu khi smoke
đạt và thời gian/quota cho phép:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/mvp40_8jd_40cv.json --live --repetitions 3
```

Bộ 10 JD x 2 CV bên dưới được giữ lại làm smoke/regression rút gọn:

`benchmark/datasets/candidate_matching_synthetic_10x2.json` gồm 10 JD và 20 CV
synthetic bằng tiếng Anh từ revision MIT nói trên. Mỗi JD ghép với một CV trong
danh sách phù hợp của nguồn và một CV không phù hợp theo matching nguồn/tỷ lệ kỹ
năng. Nhãn vẫn provisional; không dùng kết quả trên bộ nhỏ này để tuyên bố độ
chính xác sản phẩm. Lệnh kiểm tra dữ liệu, không gọi AI:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/candidate_matching_synthetic_10x2.json
```

### Đánh giá các nguồn dataset được đề xuất

| Nguồn | Đánh giá sử dụng |
| --- | --- |
| [resume-parsing-vision](https://huggingface.co/datasets/sukhrobnurali/resume-parsing-vision) | Dùng được cho kiểm thử parse CV: 1.000 CV hoàn toàn synthetic, CC-BY-4.0; tiếng Anh, không có JD hay nhãn ghép CV-JD. |
| [resume-data-pdf trên Kaggle](https://www.kaggle.com/datasets/hadikp/resume-data-pdf/data) | Chưa đưa vào: trang công khai chưa xác nhận được giấy phép tái sử dụng/phân phối và nguồn CV có thể chứa PII. Cần kiểm tra điều khoản và ẩn danh trước khi dùng. |
| [Vietnamese Job Descriptions](https://huggingface.co/datasets/tinixai/vietnamese-job-descriptions) | Có thể dùng riêng cho JD tiếng Việt; giấy phép CC-BY-NC-4.0 (chỉ phi thương mại), không kèm CV. |
| [resume-skill-extractor-dataset](https://huggingface.co/datasets/keerthanshetty/resume-skill-extractor-dataset) | Dùng được cho trích xuất JD/kỹ năng tiếng Anh (3.050 JD, MIT); tên có chữ resume nhưng nội dung là JD, không phải CV. |
| [candidate-matching-synthetic](https://huggingface.co/datasets/michaelozon/candidate-matching-synthetic) | Được chọn cho file 10x2: CV, JD và danh sách resume phù hợp đều synthetic, tiếng Anh, MIT; cùng URL người dùng gửi hai lần chỉ tính một nguồn. |
| [VietJobs](https://github.com/VinNLP/VietJobs) | Có 48.092 tin tuyển dụng tiếng Việt. README repo ghi MIT nhưng Hugging Face dataset không khai báo license riêng; chưa đưa dữ liệu vào cho tới khi giấy phép của chính dataset được xác nhận. Không có CV. |
| [datasetmaster/resumes](https://huggingface.co/datasets/datasetmaster/resumes) | Có JSON đã chuẩn hóa, tiếng Anh, MIT theo dataset card, nhưng trộn CV thật và synthetic; chưa dùng vì chưa xác minh độc lập nguồn gốc, quyền sử dụng CV thật và mức ẩn danh. |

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
Ngoài kỹ năng, phiên bản bổ sung đo theo bốn key tiêu chí chuẩn:
`required_skills`, `relevant_experience`, `education`, `preferred_projects`.
Case có thể khai báo `expected_criterion_states` với trạng thái `match`, `warn`,
`err`, `unknown`; không có nhãn thì không tính accuracy. Nhãn mẫu vẫn tạm thời.
Key bị lặp được đánh dấu, không tự chọn một phán đoán. Mục thiếu làm giảm coverage.

`criterion_label_conditioned_consistency` so sánh cùng JD/key/nhãn trong **cùng
lần lặp**, với ít nhất hai CV khác nhau. Đồng thuận không chứng minh đúng.
`equivalent_group` dành cho các bản CV có **cùng dữ kiện**, khác bố cục/thứ tự.
`equivalent_cv_pairs` báo chênh lệch điểm và recommendation, trạng thái/điểm của
các tiêu chí chung. Chỉ ghép cùng JD và lần lặp; cặp có lượt lỗi được giữ với
delta N/A. Tiêu chí không có ở cả hai bản không được suy đoán là đồng thuận.
Chưa có chỉ số xếp hạng hoặc đánh giá năng lực hành vi đầy đủ.

## Năm nhóm đo chính

| Nhóm | Cách đo | Nơi đọc |
| --- | --- | --- |
| Stability | Độ lệch chuẩn, khoảng dao động điểm, số recommendation khác nhau qua 3–5 lần | `summary.json` → `stability` |
| Evidence grounding | Tỷ lệ trích dẫn có trong CV + người duyệt xác minh đoạn trích thực sự hỗ trợ nhận xét | `evidence_review.csv`, báo cáo chấm thủ công |
| Consistency | Đồng thuận kỹ năng/tiêu chí theo nhãn; độ lệch giữa CV có cùng dữ kiện | `label_conditioned_consistency`, `criterion_label_conditioned_consistency`, `equivalent_cv_pairs` |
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
Đồng thời cập nhật `readiness.json` và `readiness.md` để phản ánh mục còn chờ duyệt.
Luôn báo cả tỷ lệ đã duyệt (`coverage`) và tỷ lệ đạt trên mục đã duyệt.
Chưa chấm thì kết quả N/A, không tự coi là đạt. Đây là tỷ lệ theo mục review,
không phải độ chính xác chuyên gia của toàn bộ ứng viên.

## Chạy đủ vòng và kiểm tra mục còn thiếu

Bộ `consistency_example.json` có năm CV giả lập, gồm hai cặp cùng dữ kiện khác
thứ tự trình bày, cùng JD có yêu cầu kinh nghiệm/học vấn/kỹ năng ưu tiên.
Đây là smoke test có nhãn tạm, không thay thế tập kiểm thử thực tế đã được duyệt.

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/consistency_example.json
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/consistency_example.json --live --repetitions 3
# Đổi thành --repetitions 5 nếu quota và ngân sách cho phép.
.\.venv\Scripts\python.exe -m benchmark.readiness benchmark/runs/<thu_muc_run>
```

Sau mỗi lần chạy có `review_context.md` chứa CV/JD để đối chiếu CSV, và báo cáo
`readiness.json`/`readiness.md`: case/phương pháp chưa đủ ba lượt thành công, lượt
lỗi, tiêu chí chưa có nhãn/chưa được trả về, và nhóm review chưa hoàn tất.
Ba lượt thành công là mức tối thiểu kiểm tra tính ổn định, không đảm bảo kết luận
thống kê. Bộ chỉ có một lượt vẫn N/A; rescore không thể tạo thêm lượt chạy.
Không có evidence/câu hỏi không được tính là đã hoàn thành review.

### Chi tiết bổ sung cho v4

- `readiness.json` → `criterion_coverage_gaps` kiểm tra từng phương pháp/case/lượt
  thành công: tiêu chí chưa có nhãn, tiêu chí có nhãn nhưng thiếu phán đoán và key
  trùng. `criterion_coverage_overview` giữ tổng quan toàn bộ dữ liệu; một case đủ
  tiêu chí không xóa thiếu sót của case khác. Tiêu chí chưa có nhãn cần người duyệt
  xác nhận, không tự hiểu là không áp dụng. Lượt lỗi nằm trong `failed_attempts`
  và `missing_repetitions`, không được coi là output đủ tiêu chí.
- `review_case_gaps` ghi từng phương pháp/case/lượt/loại review chưa có mục,
  nội dung rỗng, chưa duyệt hoặc output lỗi. Duyệt hết các dòng của case khác
  không làm case thiếu evidence/câu hỏi trở thành hoàn tất. Coverage của CSV
  vẫn chỉ là tỷ lệ trên các dòng đã sinh; đọc cùng danh sách này.
- `equivalent_cv_pairs` bổ sung `missing_left`, `missing_right` theo thứ tự
  `cases`, và `common_criterion_coverage` trên bốn tiêu chí chuẩn cộng tiêu chí
  được gán nhãn. Tiêu chí thiếu ở cả hai bản vẫn được báo thiếu, không coi là
  đồng thuận. Với cặp có output lỗi, coverage và delta là N/A.
- `equivalent_cv_summary` tổng hợp số cặp thành công/lỗi, chênh lệch điểm lớn
  nhất và tỷ lệ đổi recommendation trên cặp thành công. Các cặp có chung CV
  không phải mẫu độc lập; tỷ lệ này chỉ phục vụ phát hiện hồi quy.

Chạy lại `python -m benchmark.readiness <thu_muc_run>` để cập nhật readiness
trên output đã lưu, không gọi AI và không sửa CSV review. Dùng `benchmark.rescore`
để tạo bản tính lại các chỉ số consistency trong thư mục mới; CSV review của bản
tính lại cần được duyệt lại theo quy trình ở trên.

Muốn đánh giá end-to-end, cần test riêng upload PDF/DOCX → lưu DB → pipeline →
hiển thị/phân quyền trong môi trường test. Không đổi tên benchmark dịch vụ AI
thành benchmark toàn hệ thống, không ghi nhận test đầu-cuối khi chưa chạy.

## Giới hạn baseline từ khóa

Từ điển nằm ở `benchmark/rule_based.py`; tìm nguyên từ, tránh Java khớp JavaScript,
và bỏ câu có dấu hiệu phủ định đơn giản. Không đọc nhãn gold. Baseline chưa phân
biệt kỹ năng bắt buộc/ưu tiên, chưa hiểu phủ định phức tạp, kinh nghiệm, học vấn
hay đồng nghĩa. Có thể bỏ cả câu chứa kỹ năng hợp lệ nếu câu cũng có phủ định.
Không dùng baseline này để quyết định tuyển dụng. Khi thay từ điển, chạy lại mọi
phương pháp trên cùng bộ dữ liệu; không tối ưu riêng theo đáp án tập test.

## Kiểm thử offline

So sánh hai run cùng dữ liệu/cấu hình (không gọi AI):

```powershell
python -m benchmark.compare benchmark/runs/<before> benchmark/runs/<after> --output benchmark/runs/comparison.json
python -m benchmark.policy_regression benchmark/datasets/skill_policy_regression.json --output benchmark/runs/policy.json
```

Compare từ chối cấu hình thiếu/khác model, prompt, weights hoặc dữ liệu; commit
có thể khác để kiểm tra thay đổi code. Metadata mới lưu model thực sự được dùng.
Run cũ thiếu metadata cần chạy lại hoặc bổ sung từ căn cứ xác minh, không đoán.
Policy regression dùng input có cấu trúc và override giả lập; không đo parser,
embedding thật hoặc chất lượng tuyển dụng. Nhãn vẫn provisional.

Mặc định benchmark chạy 3 lượt, tối đa 5. Chỉ tính độ lệch chuẩn/khoảng điểm khi
có ít nhất 2 lượt thành công cho một case/phương pháp. Đây không phải yêu cầu
chấm lặp mỗi hồ sơ trong production. Test upload, DB, phân quyền và UI là riêng.

```powershell
.\.venv\Scripts\python.exe -m pytest benchmark/tests -q
```

### OpenAI-compatible gateway and independent embeddings

Set `OPENAI_BASE_URL` to the endpoint delivered with your key. Keep `MODEL_NAME`
as an exact model ID supported by that key; a gateway key is not necessarily valid
at the official OpenAI endpoint. Responses/reasoning are opt-in through
`OPENAI_USE_RESPONSES_API` and `OPENAI_REASONING_EFFORT`. When reasoning is set,
no temperature parameter is sent. Gateway access does not imply embedding access.
`EMBEDDING_PROVIDER` can independently select `google` or `openai`; blank follows
`AI_PROVIDER`. Set `EMBEDDING_MODEL` for that provider. Switching embedding models
requires new vectors; retain historical screening results and do not mix dimensions.
Saved-run comparison checks provider/model and gateway/reasoning configuration.
Do not compare runs with embeddings enabled to runs with them disabled.
