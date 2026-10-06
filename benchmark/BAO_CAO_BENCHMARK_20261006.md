# Báo cáo kiểm thử và benchmark Recruit Studio

> Đây là báo cáo lịch sử theo phép đo ban đầu. Xem [báo cáo tính lại với phép đo v3](BAO_CAO_TINH_LAI_BENCHMARK_V3_20261006.md) để đọc số đo sau khi chuẩn hóa alias kỹ năng, tách nguồn trích dẫn CV/JD và đánh dấu nhãn chưa có hồ sơ duyệt là provisional. Các bảng bên dưới giữ nguyên để đối chiếu.

**Ngày báo cáo:** 06/10/2026, múi giờ Việt Nam/Thái Lan (UTC+7).
**Nguồn số đo:** ba thư mục kết quả hiện có trong `benchmark/runs/`.
**Mục đích:** giải thích dữ liệu đầu vào, phương pháp đánh giá, kết quả thực đo và mức độ có thể tin cậy khi sử dụng kết quả.

## 1. Kết quả chính và cách hiểu

Đã ghi nhận **18 lượt đánh giá trên 6 cặp CV–JD**, thuộc ba bộ dữ liệu. Mỗi cặp được đánh giá bằng ba phương pháp và chỉ chạy một lần cho mỗi phương pháp. Có **17 lượt trả kết quả hợp lệ, 1 lượt timeout**. Các bộ này là thử nghiệm quy mô nhỏ, chưa đủ để kết luận phương pháp nào tốt hơn trên dữ liệu tuyển dụng nói chung.

LLM-only phân loại phù hợp đúng 6/6 trường hợp theo nhãn hiện có. Recruit Studio phân loại đúng 1/5 trường hợp trả kết quả hợp lệ; một trường hợp khác không hoàn tất. Các số này là kết quả đối chiếu với nhãn do script xây dựng bộ dữ liệu gán, chưa phải nhãn chuyên gia được xác nhận. Cách đo kỹ năng và trích dẫn còn có những hạn chế được giải thích ở mục 8.

Một điểm cần phân biệt: **Fit Score là điểm của một ứng viên; accuracy là tỷ lệ kết luận đúng khi đối chiếu nhãn tham chiếu**. Điểm 42,53 không có nghĩa hệ thống chính xác 42,53%. Tỷ lệ 100% trên hai case chỉ có nghĩa cả hai case đó đúng theo nhãn hiện có.

Báo cáo giữ nguyên số liệu của các lần chạy, không sửa nhãn hoặc tính lại theo một phép đo mới. N/A có nghĩa chưa có số đo hoặc không áp dụng.

## 2. Phạm vi và các lần chạy

Đầu vào được đo là **văn bản CV và JD đã có sẵn**. Benchmark thực hiện parse, matching/scoring, rồi sinh giải thích và câu hỏi nếu bật enhancement. Việc trích văn bản từ PDF/DOCX để tạo dataset diễn ra trước benchmark, không nằm trong thời gian đo. Upload, lưu database, phân quyền, giao diện, ranking nhiều ứng viên và đánh giá câu trả lời phỏng vấn chưa được kiểm thử trong các run này.

| Mã dùng trong báo cáo | Bộ dữ liệu | Thư mục kết quả | Bắt đầu, UTC+7 | Số case | Số lượt |
| --- | --- | --- | --- | ---: | ---: |
| A | Smoke: AI Engineer và Frontend | [run_20261006T132254_663837Z](runs/run_20261006T132254_663837Z/summary.md) | 06/10/2026 20:19:50 | 2 | 6 |
| B | Tiếng Việt: Java và kế toán | [run_20261006T133648_516638Z](runs/run_20261006T133648_516638Z/summary.md) | 06/10/2026 20:32:54 | 2 | 6 |
| C | Tiếng Anh: QA Lead và kế toán | [run_20261006T134508_602148Z](runs/run_20261006T134508_602148Z/summary.md) | 06/10/2026 20:37:00 | 2 | 6 |

Tên thư mục dùng UTC và được tạo sau khi vòng đánh giá hoàn tất; không nên đọc phần giờ trong tên thư mục như giờ bắt đầu tại Việt Nam. Giờ bắt đầu lấy từ `metadata.json`.

Bộ `datasets/real_benchmark.json` có 5 case nhưng không có thư mục run hoàn chỉnh tương ứng trong ba run được kiểm tra. Vì vậy không báo kết quả của cả 5 case đó như đã đo.

## 3. Dữ liệu lấy ở đâu?

### 3.1. Bộ A: tài liệu mẫu trong dự án

Dataset chạy thực tế là [real_benchmark_smoke.json](datasets/real_benchmark_smoke.json), gồm hai cặp:

- `real-ai-engineer-match`: CV AI Engineer đối chiếu JD Senior AI Engineer; nhãn phù hợp `true`.
- `real-frontend-react-match`: CV Frontend đối chiếu JD Frontend React Developer; nhãn phù hợp `true`.

Script [build_real_dataset.py](build_real_dataset.py) lấy văn bản từ các tài liệu trong `data/samples/`: `CV_Nguyen_Van_An_AI_Engineer.pdf`, `CV_Tran_Thi_Bich_Frontend.pdf`, `JD_Senior_AI_Engineer.pdf`, `JD_Frontend_React_Developer.pdf`. Các tài liệu mẫu này được xây dựng bởi [create_sample_files.py](../scripts/create_sample_files.py), với nội dung viết trong code. Vì vậy phải mô tả là **tài liệu mẫu/giả lập của dự án**, dù tên dataset có chữ `real`.

Văn bản snapshot của bộ A có 879 và 862 ký tự CV; JD có 694 và 613 ký tự. Bộ này chỉ có case được gán nhãn phù hợp, nên không đánh giá được khả năng loại ứng viên không phù hợp.

### 3.2. Bộ B: JD tiếng Việt từ nguồn ngoài, CV giả lập

Dataset là [real_option2_vietnamese.json](datasets/real_option2_vietnamese.json). [build_dual_real_datasets.py](build_dual_real_datasets.py) lấy **hàng đầu tiên của split `train`, config `default`** của [tinixai/vietnamese-job-descriptions trên Hugging Face](https://huggingface.co/datasets/tinixai/vietnamese-job-descriptions). Script ghép `job_title`, `job_description`, `requirements` thành văn bản JD. Trong snapshot, vị trí là Java Software Engineer - MSCV 233-2.

Hai CV được viết trực tiếp trong hàm `build_option2_vietnamese()`:

| Case | Nội dung CV | Nhãn phù hợp | Độ dài CV/JD |
| --- | --- | --- | --- |
| `real-vi-java-developer-match` | Lập trình viên Java, Spring, Hibernate, PostgreSQL, JavaScript | true | 1.390 / 1.634 ký tự |
| `real-vi-accountant-vs-java-mismatch` | Kế toán, MISA/FAST/Bravo, Excel và báo cáo tài chính | false | 1.186 / 1.634 ký tự |

Đây là bộ **JD từ nguồn ngoài + CV giả lập**, không phải hai hồ sơ ứng viên đã xác minh ngoài thực tế. Nhãn kỹ năng gồm Java, Spring, Hibernate, PostgreSQL và JavaScript; cả năm được gán `true` ở CV Java, `false` ở CV kế toán.

### 3.3. Bộ C: CV tiếng Anh từ LiveCareer qua Hugging Face, JD viết trong script

Dataset là [real_option1_english.json](datasets/real_option1_english.json). Script tải dữ liệu từ [opensporks/resumes trên Hugging Face](https://huggingface.co/datasets/opensporks/resumes), split `train`, config `default`, `offset=1710`, `limit=15`, rồi chọn trường `Resume_str` của hai ID:

| Case | ID CV nguồn | Nội dung | Nhãn phù hợp | Độ dài CV/JD trong snapshot |
| --- | --- | --- | --- | --- |
| `real-en-qa-lead-match` | 12472574 | CV QA Engineer/QA Lead | true | 15.000 / 800 ký tự |
| `real-en-accountant-vs-qa-mismatch` | 15906625 | CV kế toán đối chiếu JD QA | false | 6.251 / 800 ký tự |

Dataset card của `opensporks/resumes` mô tả dữ liệu là các ví dụ CV thu thập từ LiveCareer và liên hệ tới nguồn Kaggle. Đường tải trực tiếp trong code hiện tại là Hugging Face, không phải gọi LiveCareer hoặc Kaggle. Các ví dụ CV này không chứng minh danh tính, năng lực hoặc kết quả tuyển dụng thực tế của người trong hồ sơ.

JD **Senior QA Engineer / QA Engineering Lead được viết trực tiếp trong script**, gồm yêu cầu 5 năm kinh nghiệm, Quality Assurance, System Integration, Regression Testing, Test Strategy, Bug Reporting và dẫn dắt nhóm. JD này không được tải từ một tin tuyển dụng bên ngoài. CV QA được cắt còn tối đa 15.000 ký tự trước khi gửi tới các phương pháp; kết quả chỉ phản ánh phần văn bản đó.

### 3.4. Nhãn tham chiếu được tạo như thế nào?

Các trường `expected_relevant` và `expected_skill_matches` được gán trong script/dataset của dự án. Chúng không được gửi cho các phương pháp đánh giá. Sau khi có output, benchmark mới dùng nhãn để tính đúng/sai.

Cả ba snapshot ghi `label_status=reviewed`. Tuy nhiên script đặt sẵn giá trị này và không lưu người duyệt, thời điểm duyệt hay bất đồng giữa người chấm. **Chưa có bằng chứng trong các file đã kiểm tra rằng đây là nhãn được chuyên gia duyệt độc lập.** Việc một CV thuộc đúng ngành không tự động bảo đảm đáp ứng toàn bộ JD ở ngưỡng 70.

Snapshot trong mỗi run là tài liệu cần dùng khi kiểm tra lại, vì dataset bên ngoài hoặc file dataset hiện tại có thể thay đổi sau lần chạy.

## 4. Ba phương pháp đang được so sánh

| Phương pháp | Cách xử lý | Cách tạo điểm | Giải thích/câu hỏi |
| --- | --- | --- | --- |
| Rule-based | Dò nguyên từ trong JD và CV; bỏ câu CV có dấu hiệu phủ định đơn giản | Tỷ lệ từ khóa trong JD có mặt ở CV × 100 | Giải thích cố định, không tạo câu hỏi |
| LLM-only | Gemini nhận nguyên văn CV/JD, schema output và trọng số | Model tự đánh giá, trả điểm 0–100 | Model sinh bằng chứng, giải thích và câu hỏi |
| Recruit Studio | Gemini parse JD → Gemini parse CV → matching/scoring bằng code → Gemini giải thích | Code sản phẩm tính theo từng tiêu chí | Gemini viết giải thích/câu hỏi từ dữ liệu đã parse và kết quả matching |

Rule-based dùng từ điển 13 mục: Python, PostgreSQL, SQL, Docker, JavaScript, TypeScript, React, FastAPI, Java, Git, AWS, Photoshop, Illustrator. Không tính riêng kinh nghiệm, học vấn hoặc mức độ bắt buộc/ưu tiên. Điểm baseline là **độ phủ từ khóa**, không tương đương hoàn toàn với Fit Score của hai phương pháp AI. Khi JD không có từ khóa nào trong từ điển, baseline trả 0.

Hai phương pháp AI dùng cùng provider/model và cùng trọng số yêu cầu. Tuy nhiên một phương pháp chấm bằng LLM, phương pháp kia chấm bằng code trên dữ liệu đã parse. Cùng schema không có nghĩa cùng công thức tính điểm. Recruit Studio thường có ba lời gọi AI chính mỗi lượt (parse JD, parse CV, giải thích), còn LLM-only có một lời gọi chính; retry/SDK có thể tăng số lần gọi thực tế.

Các lượt parse không dùng cache. Các phương pháp nhận cùng văn bản trong từng case; nhãn đáp án được giữ ngoài prompt. Thứ tự có thể đảo qua các vòng lặp trong code, nhưng cả ba run chỉ có một vòng nên thực tế luôn là **Rule-based → LLM-only → Recruit Studio**.

Embeddings đều tắt. Do đó kết quả Recruit Studio phản ánh cấu hình matching từ vựng/alias và giải thích bằng LLM; chưa đánh giá cấu hình có semantic matching bằng embedding hoặc toàn bộ khả năng retrieval/RAG.

## 5. Cấu hình đo

| Tham số | Giá trị |
| --- | --- |
| Provider / model | Google / `gemini-2.5-flash` |
| Temperature | 0,7 |
| Số lần lặp/case/phương pháp | 1 |
| Ngưỡng phân loại phù hợp | Fit Score ≥ 70 |
| Embeddings | Tắt |
| Sinh giải thích/câu hỏi | Bật |
| Khoảng cách tối thiểu giữa request | 4 giây |
| Retry tối đa của benchmark | 3 lần sau lần gọi đầu |
| Backoff cấu hình | 30 giây, tăng theo cấp số nhân, giới hạn 120 giây, cộng jitter nhỏ |
| Timeout mỗi lượt | A/B: 180 giây; C: 240 giây |
| Phiên bản prompt trực tiếp | `benchmark-direct-v2` |
| Commit ghi nhận | `de073ba0c9520da48281088e941584f50c899a2b` |

| Tiêu chí Fit Score | Trọng số cấu hình |
| --- | ---: |
| Kỹ năng bắt buộc | 40% |
| Kinh nghiệm liên quan | 30% |
| Học vấn | 15% |
| Kỹ năng ưu tiên/dự án | 15% |
| Năng lực hành vi | 0% |

Recruit Studio phân bổ lại trọng số giữa các tiêu chí có áp dụng. Ví dụ JD Java không yêu cầu học vấn nên ba trọng số còn lại xấp xỉ 47,06%, 35,29%, 17,65%. Điểm hành vi ở cấu hình này không ảnh hưởng tổng điểm.

## 6. Các chỉ số được tính và cách đọc

| Chỉ số trong file | Cách tính thực tế | Ý nghĩa và giới hạn |
| --- | --- | --- |
| `fit_score` | Điểm 0–100 do phương pháp trả về | Mức phù hợp theo phương pháp; không phải accuracy |
| `predicted_relevant` | `fit_score >= threshold` | Quyết định dùng để chấm; không dựa vào câu chữ `recommendation` |
| `relevance_correct` | So quyết định với `expected_relevant` | Đúng/sai một case theo nhãn hiện có |
| `relevance_accuracy_valid_only` | Số case đúng / số output hợp lệ có nhãn phù hợp | Loại lượt lỗi khỏi mẫu số; phải xem cùng tỷ lệ thành công |
| `skill_accuracy` | Số nhãn kỹ năng có mục dự đoán cùng tên và cùng true/false / số nhãn kỹ năng | Chỉ chuẩn hóa hoa/thường và khoảng trắng; tên khác hoặc gộp kỹ năng có thể bị tính sai |
| `skill_accuracy_valid_only` | Tổng số nhãn kỹ năng đúng / tổng số nhãn kỹ năng ở output hợp lệ | Tính theo từng nhãn, không phải trung bình accuracy của case khi số nhãn khác nhau |
| `schema_valid` | Output cuối kiểm tra được theo `MatchAnalysisResponse` | Chỉ xác nhận cấu trúc/types/range được schema quy định |
| `raw_schema_valid` | Output không cần bỏ khung Markdown JSON để kiểm tra | LLM trả JSON trong ```json bị ghi false dù JSON bên trong có thể hợp lệ |
| `quote_presence_rate` | Số đoạn trích tìm được trong CV / tổng đoạn trích, sau chuẩn hóa chữ và khoảng trắng | Kiểm tra sự xuất hiện, chưa kiểm tra đoạn trích hỗ trợ đúng nhận xét; hiện còn trộn bằng chứng JD |
| `latency_seconds` | Thời gian toàn lượt, từ bắt đầu đến output hoặc lỗi | Gồm pacing, gọi AI, chờ/retry/backoff và xử lý nội bộ |
| `mean_latency_all_attempts` | Trung bình thời gian mọi lượt, kể cả lỗi | Phản ánh thời gian phải chịu trong thử nghiệm |
| `mean_latency_successes` | Trung bình thời gian lượt thành công | Không phản ánh thời gian lượt timeout |
| `retry_count` | Số sự kiện benchmark ghi nhận có backoff > 0 | Không bảo đảm bao quát retry nội bộ SDK; backoff có thể bị timeout ngắt |
| `question_count` | Số câu hỏi trả về | Nhiều câu không đồng nghĩa câu hỏi chất lượng |
| `question_levels_complete` | Tập level câu hỏi đúng bằng {1,2,3} | Đủ ba cấp theo nhãn level; chưa đánh giá nội dung phù hợp với cấp |
| `explanation_present` | Giải thích có chuỗi không rỗng | Chưa xác nhận giải thích đúng hoặc hữu ích |
| `score_stddev`, `score_range` | Độ lệch chuẩn tổng thể và max−min qua các lượt thành công cùng case | N/A nếu có ít hơn hai lượt thành công |
| `distinct_recommendations` | Số chuỗi recommendation khác nhau | Chuỗi văn xuôi khác nhau có thể cùng quyết định; cần chuẩn hóa khi đo độ ổn định |
| `label_conditioned_consistency` | Đồng thuận đa số ở cùng JD/kỹ năng/nhãn, cần ≥2 case khác nhau | Đồng thuận không chứng minh đúng; các run hiện không có nhóm đủ điều kiện |
| `cost_usd` | Chưa tính | N/A vì chưa có token toàn pipeline và đơn giá xác minh |

Schema có một số trường mặc định/rỗng được phép. Vì vậy “đúng schema” không đồng nghĩa đủ bằng chứng, đủ kỹ năng hay đúng công thức điểm. Recruit Studio trả object sản phẩm đã qua các schema nội bộ; trường `raw_schema_valid` của nó không phải phép kiểm tra raw text của mọi phản hồi parser. So sánh cấu trúc giữa hai phương pháp cần xét khác biệt này.

Tỷ lệ trích dẫn tổng hợp cộng số trích dẫn đúng rồi chia tổng số trích dẫn, **không lấy trung bình phần trăm của hai CV**. Ví dụ bộ B của Recruit Studio là (26 + 7)/(35 + 31) = 50%, không phải trung bình 74,29% và 22,58%.

## 7. Số đo thực tế

Các bảng dưới đây được lấy từ `raw_outputs.json` và đối chiếu lại `summary.json`, `results.csv`. Dấu ✓ nghĩa đúng nhãn tham chiếu theo ngưỡng 70; ✗ nghĩa sai; N/A ở lượt lỗi không được quy thành điểm 0. Thời gian làm tròn đến hai chữ số, tỷ lệ làm tròn đến hai chữ số phần trăm.

### 7.1. Bộ A

| Phương pháp | Thành công | Đúng schema sau chuẩn hóa | Đúng schema trước chuẩn hóa | Đúng nhãn phù hợp | Đúng nhãn kỹ năng | Trích dẫn có trong CV | TB mọi lượt (s) | TB lượt thành công (s) | Retry |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rule-based | 2/2 | 100,00% | 100,00% | 50,00% | 60,00% | 100,00% | 0,0023 | 0,0023 | 0 |
| LLM-only | 2/2 | 100,00% | 0,00% | 100,00% | 90,00% | 92,31% | 40,97 | 40,97 | 0 |
| Recruit Studio | 2/2 | 100,00% | 100,00% | 0,00% | 90,00% | 75,36% | 50,48 | 50,48 | 0 |

**Từng lượt đánh giá:**

| CV | Phương pháp | Fit Score | Đúng nhãn phù hợp | Kỹ năng đúng/nhãn | Trích dẫn có trong CV/tổng | Thời gian (s) | Số câu hỏi | Đủ cấp 1/2/3 | Retry / lỗi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AI Engineer | Rule-based | 80,00 | ✓ | 4/6 | 4/4 | 0,0029 | 0 | Không | 0 / không lỗi |
| AI Engineer | LLM-only | 85,00 | ✓ | 5/6 | 22/25 | 30,78 | 3 | Có | 0 / không lỗi |
| AI Engineer | Recruit Studio | 43,80 | ✗ | 5/6 | 27/37 | 47,15 | 5 | Không | 0 / không lỗi |
| Frontend React | Rule-based | 66,67 | ✗ | 2/4 | 2/2 | 0,0018 | 0 | Không | 0 / không lỗi |
| Frontend React | LLM-only | 91,00 | ✓ | 4/4 | 26/27 | 51,15 | 3 | Có | 0 / không lỗi |
| Frontend React | Recruit Studio | 42,53 | ✗ | 4/4 | 25/32 | 53,80 | 5 | Không | 0 / không lỗi |

[Output đầy đủ bộ A](runs/run_20261006T132254_663837Z/raw_outputs.json) · [Snapshot bộ A](runs/run_20261006T132254_663837Z/dataset_snapshot.json).

### 7.2. Bộ B

| Phương pháp | Thành công | Đúng schema sau chuẩn hóa | Đúng schema trước chuẩn hóa | Đúng nhãn phù hợp | Đúng nhãn kỹ năng | Trích dẫn có trong CV | TB mọi lượt (s) | TB lượt thành công (s) | Retry |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rule-based | 2/2 | 100,00% | 100,00% | 100,00% | 60,00% | 100,00% | 0,0130 | 0,0130 | 0 |
| LLM-only | 2/2 | 100,00% | 0,00% | 100,00% | 50,00% | 97,62% | 53,46 | 53,46 | 0 |
| Recruit Studio | 2/2 | 100,00% | 100,00% | 50,00% | 80,00% | 50,00% | 61,45 | 61,45 | 0 |

**Từng lượt đánh giá:**

| CV | Phương pháp | Fit Score | Đúng nhãn phù hợp | Kỹ năng đúng/nhãn | Trích dẫn có trong CV/tổng | Thời gian (s) | Số câu hỏi | Đủ cấp 1/2/3 | Retry / lỗi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Java Developer | Rule-based | 100,00 | ✓ | 3/5 | 5/5 | 0,0249 | 0 | Không | 0 / không lỗi |
| Java Developer | LLM-only | 70,66 | ✓ | 5/5 | 32/32 | 59,41 | 3 | Có | 0 / không lỗi |
| Java Developer | Recruit Studio | 42,53 | ✗ | 3/5 | 26/35 | 64,49 | 3 | Có | 0 / không lỗi |
| Kế toán / JD Java | Rule-based | 0,00 | ✓ | 3/5 | N/A | 0,0011 | 0 | Không | 0 / không lỗi |
| Kế toán / JD Java | LLM-only | 0,00 | ✓ | 0/5 | 9/10 | 47,50 | 3 | Có | 0 / không lỗi |
| Kế toán / JD Java | Recruit Studio | 2,89 | ✓ | 5/5 | 7/31 | 58,41 | 3 | Có | 0 / không lỗi |

[Output đầy đủ bộ B](runs/run_20261006T133648_516638Z/raw_outputs.json) · [Snapshot bộ B](runs/run_20261006T133648_516638Z/dataset_snapshot.json).

### 7.3. Bộ C

| Phương pháp | Thành công | Đúng schema sau chuẩn hóa | Đúng schema trước chuẩn hóa | Đúng nhãn phù hợp | Đúng nhãn kỹ năng | Trích dẫn có trong CV | TB mọi lượt (s) | TB lượt thành công (s) | Retry |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rule-based | 2/2 | 100,00% | 100,00% | 50,00% | 0,00% | N/A | 0,0015 | 0,0015 | 0 |
| LLM-only | 2/2 | 100,00% | 0,00% | 100,00% | 20,00% | 84,78% | 32,99 | 32,99 | 0 |
| Recruit Studio | 1/2 | 50,00% | 50,00% | 0,00% | 80,00% | 77,27% | 210,10 | 180,17 | 4 |

**Từng lượt đánh giá:**

| CV | Phương pháp | Fit Score | Đúng nhãn phù hợp | Kỹ năng đúng/nhãn | Trích dẫn có trong CV/tổng | Thời gian (s) | Số câu hỏi | Đủ cấp 1/2/3 | Retry / lỗi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QA Lead | Rule-based | 0,00 | ✗ | 0/5 | N/A | 0,0018 | 0 | Không | 0 / không lỗi |
| QA Lead | LLM-only | 92,50 | ✓ | 0/5 | 33/40 | 39,39 | 3 | Có | 0 / không lỗi |
| QA Lead | Recruit Studio | 39,64 | ✗ | 4/5 | 17/22 | 180,17 | 6 | Có | 1 / không lỗi |
| Kế toán / JD QA | Rule-based | 0,00 | ✓ | 0/5 | N/A | 0,0012 | 0 | Không | 0 / không lỗi |
| Kế toán / JD QA | LLM-only | 0,00 | ✓ | 2/5 | 6/6 | 26,59 | 3 | Có | 0 / không lỗi |
| Kế toán / JD QA | Recruit Studio | N/A | N/A | N/A | N/A | 240,02 | N/A | N/A | 3 / TimeoutError |

[Output đầy đủ bộ C](runs/run_20261006T134508_602148Z/raw_outputs.json) · [Snapshot bộ C](runs/run_20261006T134508_602148Z/dataset_snapshot.json).

### 7.4. Tổng số đếm trên ba bộ (chỉ để mô tả mẫu đã chạy)

Các bộ khác ngành, độ dài CV khác nhau và timeout khác nhau. Bảng tổng này không phải phép so sánh thống kê hay kết luận hiệu năng chung. Accuracy chỉ tính trên output hợp lệ; tổng thời gian là tổng các lượt của từng phương pháp.

| Phương pháp | Thành công | Đúng nhãn phù hợp/output hợp lệ | Đúng nhãn kỹ năng | Trích dẫn có trong CV/tổng | Đủ cấp câu hỏi/output hợp lệ | Có giải thích/output hợp lệ | Retry | Tổng thời gian (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rule-based | 6/6 | 4/6 | 12/30 | 11/11 | 0/6 | 6/6 | 0 | 0,0337 |
| LLM-only | 6/6 | 6/6 | 16/30 | 128/140 | 6/6 | 6/6 | 0 | 254,83 |
| Recruit Studio | 5/6 | 1/5 | 21/25 | 102/157 | 3/5 | 5/5 | 4 | 644,04 |

Tất cả 17 output hợp lệ đều có giải thích không rỗng. LLM-only có 3 câu hỏi mỗi lượt và đủ cấp 1/2/3 ở 6/6 lượt. Recruit Studio bộ A có 5 câu hỏi mỗi case nhưng không đủ ba cấp; bộ B có 3 câu mỗi case và đủ ba cấp; bộ C có 6 câu ở lượt QA thành công và đủ ba cấp. Rule-based không sinh câu hỏi nên “không đủ cấp” là giới hạn chức năng của baseline, không dùng để chấm chất lượng tạo sinh.

LLM-only cả 6 lượt trả JSON trong khung Markdown: trước bỏ khung tỷ lệ hợp lệ được ghi 0%, sau bỏ khung là 100%. Benchmark chỉ bỏ khung ngoài cùng, không sửa trường hoặc suy ra dữ liệu thiếu.

Thời gian dưới 0,1 giây được hiển thị bốn chữ số thập phân để tránh nhầm thành 0 giây.

## 8. Vì sao kết quả có những chênh lệch lớn?

### 8.1. Tên kỹ năng làm accuracy bị lệch

Ở bộ B, CV Java được Recruit Studio đánh giá `Spring Framework=True`, `Hibernate ORM=True`. Nhãn tham chiếu lại là `Spring`, `Hibernate`. Code benchmark không coi các tên này là tương đương, nên hai nhãn bị tính sai và accuracy kỹ năng là 3/5 = 60%.

Ở CV kế toán của bộ B, LLM-only trả các mục gộp như `javascript, jquery`, `frameworks như spring hay struts, seasar2, hibernate`, `ngôn ngữ: java` và đều đánh dấu không khớp. Vì không có tên mục đúng bằng năm tên nhãn, benchmark tính 0/5 = 0%. Điều này không chứng minh model tưởng CV kế toán có các kỹ năng đó.

Ở bộ C, LLM-only chấm CV QA 92,5 nhưng accuracy kỹ năng bằng 0% cũng chịu vấn đề tên yêu cầu dài/gộp khác tên nhãn ngắn. Cần tách chất lượng phán đoán khỏi khả năng tuân thủ tên mục khi diễn giải.

### 8.2. Nguồn trích dẫn đang bị trộn

Trong `matching_service.py`, khi kỹ năng không khớp, output có thể mang bằng chứng yêu cầu từ **JD**. Benchmark lấy tất cả evidence của `criteria` và `skill_assessments`, rồi chỉ tìm trong **CV**. Ví dụ câu “Có kinh nghiệm Automation test: Jmeter, JUnit, Selenium” nằm trong JD, nên không tìm được trong CV Java là bình thường.

Do đó tỷ lệ trích dẫn hiện tại của Recruit Studio vừa phản ánh trích dẫn CV, vừa chịu ảnh hưởng của evidence JD. Không dùng tỷ lệ 50% ở bộ B để khẳng định một nửa nội dung là bịa. Evidence cũng có thể xuất hiện lặp ở criteria và skill_assessments, nên đơn vị đếm là mục trích dẫn trong output, không phải số câu duy nhất.

### 8.3. Điểm thấp có liên quan công thức matching và kết quả parse

| CV | Điểm thành phần Recruit Studio | Tổng Fit Score |
| --- | --- | ---: |
| A: AI Engineer | Bắt buộc 72 × 40%; kinh nghiệm 0 × 30%; học vấn 100 × 15%; ưu tiên 0 × 15% | 43,80 |
| A: Frontend | Bắt buộc 56,83 × 40%; kinh nghiệm 0 × 30%; học vấn 82 × 15%; ưu tiên 50 × 15% | 42,53 |
| B: Java | Bắt buộc 65,38 × 47,06%; kinh nghiệm 33,33 × 35,29%; ưu tiên 0 × 17,65% | 42,53 |
| B: Kế toán | Bắt buộc 0; kinh nghiệm 0; ưu tiên 16,4 × 17,65% | 2,89 |
| C: QA Lead | Bắt buộc 53,83 × 47,06%; kinh nghiệm 0 × 35,29%; ưu tiên/dự án 81,1 × 17,65% | 39,64 |

Trọng số/điểm trong output đã được làm tròn; tính lại từ số hiển thị có thể lệch nhỏ so với tổng được sản phẩm tính.

Bốn CV được gán nhãn phù hợp đều có Fit Score Recruit Studio dưới 70. Trong đó AI Engineer, Frontend và QA Lead đều có điểm kinh nghiệm bằng 0, dù CV có số năm kinh nghiệm tổng vượt mức yêu cầu. Code đo kinh nghiệm tìm tên vai trò/lĩnh vực đã chuẩn hóa như một chuỗi con trong mô tả công việc/dự án; cùng ý nhưng khác cách diễn đạt có thể không khớp. Đây là dấu hiệu cần kiểm tra parser và phép so kinh nghiệm, chưa đủ để kết luận CV thực sự thiếu kinh nghiệm.

Ở bộ B, **cùng một JD** được parse lại cho hai CV nhưng output khác nhau: CV Java có 16 kỹ năng bắt buộc và 3 nhóm kinh nghiệm, CV kế toán có 20 kỹ năng bắt buộc và 1 nhóm kinh nghiệm. Temperature 0,7 và parse lại mỗi lượt khiến tập tiêu chí đầu vào có thể thay đổi. Đây là khác biệt quan sát được trong output, cần kiểm tra độ ổn định parser bằng nhiều lượt chạy.

### 8.4. Baseline từ khóa chưa phù hợp bộ QA

JD QA tiếng Anh không chứa mục phù hợp trong từ điển 13 kỹ năng, nên Rule-based trả 0 điểm cho cả QA Lead và kế toán. Baseline đúng nhãn ở case kế toán nhưng sai ở QA Lead, accuracy phù hợp 50%; không có skill assessments nên accuracy kỹ năng 0%. Đây là hạn chế độ phủ từ điển, không phải bằng chứng mọi baseline dựa trên luật đều yếu.

### 8.5. Timeout ở bộ tiếng Anh

Recruit Studio trên CV kế toán tiếng Anh không hoàn tất sau **240,02 giây**. Nhật ký benchmark ghi ba lần backoff sau `GoogleRateLimitError` ở một bước parser: khoảng 30,221; 60,999; 120,337 giây được lên lịch. Timeout có thể ngắt lần chờ cuối, nên không cộng toàn bộ các khoảng backoff này thành thời gian đã chờ.

Lượt QA Lead hoàn tất sau 180,17 giây và có một retry sau `ReadError`. Vì vậy trung bình Recruit Studio bộ C là 210,10 giây khi tính cả lượt lỗi, và 180,17 giây nếu chỉ tính lượt thành công. Chênh lệch này chịu ảnh hưởng lỗi kết nối/quota và chờ retry, không thể xem là tốc độ tính matching thuần túy. Hai bộ A/B không ghi retry benchmark.

## 9. Những phép đánh giá chưa có kết quả

**Độ ổn định:** tất cả case chỉ được chạy một lần. Độ lệch chuẩn và khoảng dao động là N/A; `distinct_recommendations=1` không chứng minh ổn định. Lượt timeout có 0 output nên số chuỗi recommendation là 0.

**Nhất quán giữa các CV:** các `label_conditioned_consistency` đều rỗng. Bộ A có JD khác nhau, bộ B/C có nhãn kỹ năng đối lập giữa hai CV, nên không đủ nhóm cùng JD/kỹ năng/nhãn theo cách code yêu cầu. `equivalent_group` hiện chỉ là metadata, chưa dùng để tính consistency.

**Grounding và chất lượng giải thích/câu hỏi:** mọi cột chấm thủ công hiện còn trống:

| Bộ | Mục bằng chứng chờ duyệt | Mục giải thích/câu hỏi chờ duyệt | Mức hoàn tất chấm thủ công |
| --- | ---: | ---: | ---: |
| A | 127 | 22 | 0% |
| B | 113 | 18 | 0% |
| C | 68 | 17 | 0% |
| Tổng | 308 | 57 | 0% |

Bộ A có `human_review_summary.json`, nhưng reviewed=0, coverage=0 và tỷ lệ đạt N/A. File tổng hợp đã tồn tại không có nghĩa việc review đã hoàn tất.

Khi chấm, `supports_claim` xác nhận evidence có hỗ trợ nhận xét; `grounded` xác nhận không bịa/kết luận vượt CV/JD; `relevant` xác nhận liên quan tuyển dụng; `useful` xác nhận giải thích/câu hỏi đủ cụ thể và có ích. Để trống khi chưa duyệt, chỉ điền `true` hoặc `false` khi đã kiểm tra. Sau đó dùng `python -m benchmark.review <thư_mục_run>` để tổng hợp coverage và tỷ lệ đạt trên mục đã duyệt.

**Chi phí:** cả ba run có `cost_usd=null`. LLM-only có thể lưu usage nếu provider trả về; pipeline chưa tổng hợp token của mọi bước. N/A không có nghĩa miễn phí.

**Các phép đo khác chưa có:** precision/recall/F1, confusion matrix trong file báo cáo mặc định, đánh giá xếp hạng ứng viên, khoảng tin cậy, kiểm thử fairness/bias và đánh giá bảo mật prompt injection có hệ thống. Không được suy các kết quả này từ accuracy hiện có.

## 10. Kiểm thử code benchmark

Trong lần rà soát trước khi lập báo cáo, đã chạy test offline `python -m pytest benchmark/tests -q -p no:cacheprovider`: **20 passed**. Test dùng dữ liệu/mock, không gọi AI và không thay thế benchmark live.

Các test kiểm tra những hành vi như: thiếu assessment không được tính là âm tính đúng; output lỗi được giữ lại và không đổi thành điểm 0; đảo thứ tự phương pháp giữa các vòng; xử lý khung Markdown JSON; ghi báo cáo; retry/pacing; baseline không đọc nhãn; review trống không được coi là đạt.

20 test đạt chứng minh các hành vi được test đang đúng theo cách triển khai. Nó không xác nhận nhãn chuyên gia, chất lượng chấm tuyển dụng, sự tương đương tên kỹ năng hoặc việc phân biệt nguồn evidence CV/JD.

## 11. Kết luận sử dụng và việc cần làm tiếp

Có thể kết luận rằng bộ benchmark đã chạy được ba phương pháp trên cùng văn bản, lưu chi tiết đầu vào/output/cấu hình, và phát hiện được chênh lệch điểm, hạn chế matching, vấn đề tên kỹ năng và một lỗi rate limit dẫn tới timeout. LLM-only trùng nhãn phù hợp hiện có ở 6/6 case; Recruit Studio chấm thấp cả bốn CV gán nhãn phù hợp. Đây là các quan sát cụ thể để điều tra sản phẩm.

Chưa thể kết luận LLM-only tốt hơn Recruit Studio trong tuyển dụng thực tế. Mẫu chỉ có 6 cặp, dữ liệu phần lớn được xây dựng để thử nghiệm, nhãn chưa có hồ sơ duyệt độc lập, mỗi phương pháp chỉ chạy một lần và một số phép đo còn sai lệch khi diễn giải. Không nên công bố tỷ lệ trích dẫn là tỷ lệ không bịa, hoặc tuyên bố ổn định từ các run này.

Thứ tự cải thiện đề xuất:

1. Chuẩn hóa ID/tên kỹ năng, quản lý alias và yêu cầu mỗi kỹ năng là một assessment; báo riêng trường hợp thiếu assessment thay vì để lẫn với sai phán đoán.
2. Gắn nguồn CV/JD cho evidence; chấm sự xuất hiện theo đúng nguồn và chấm thủ công khả năng hỗ trợ nhận xét.
3. Duyệt nhãn phù hợp/kỹ năng độc lập, ghi người duyệt và lý do; chỉ đặt `reviewed` sau khi có quy trình duyệt.
4. Kiểm tra parser cùng JD, phép đo kinh nghiệm theo chuỗi và các trường hợp tương đương cách diễn đạt; giữ riêng phép đo parser và kết quả toàn pipeline.
5. Bổ sung CV gần ngưỡng, thiếu một phần yêu cầu, mức seniority khác nhau và cùng tiêu chí nhưng khác cách viết; xây baseline đủ độ phủ trên bộ phát triển trước khi đóng bộ test.
6. Chạy lặp 3–5 lần trên bộ test đã đóng; đảm bảo quota và cấu hình pacing/timeout nhất quán. Nếu thử embeddings bật/tắt, báo thành hai cấu hình thí nghiệm riêng.
7. Hoàn tất review bằng chứng, giải thích/câu hỏi, rồi mới tổng hợp thành báo cáo chất lượng để trình bày.

## 12. Mở file nào để xem chi tiết?

| Cần xem | File trong từng thư mục run |
| --- | --- |
| Bảng tổng hợp nhanh | `summary.md` |
| Từng lượt: điểm, thời gian, lỗi, câu hỏi | `results.csv` |
| Bằng chứng, điểm tiêu chí, parse CV/JD, giải thích, câu hỏi, retry | `raw_outputs.json` |
| CV/JD và nhãn đã dùng ở thời điểm chạy | `dataset_snapshot.json` |
| Model, trọng số, temperature, timeout, hash, commit | `metadata.json` |
| Số đo đầy đủ dạng máy đọc | `summary.json` |
| Chấm evidence | `evidence_review.csv` |
| Chấm giải thích/câu hỏi | `narrative_review.csv` |
| Tổng hợp chấm thủ công, sau khi tạo | `human_review_summary.json` |

Trong `raw_outputs.json`, tìm `case_id`, rồi bản ghi có `method` cần xem. Với Recruit Studio, `raw.response.criteria` chứa điểm và lý do từng tiêu chí; `raw.parsed_jd` và `raw.parsed_cv` cho thấy parser đã hiểu tài liệu thế nào; `provider_events` ghi lỗi/retry benchmark. Lượt timeout có thể không có `raw`, nên không có dữ liệu parse từng bước được giữ trong bản ghi đó.

Các liên kết trực tiếp tới output chi tiết:

- [Bộ A: raw_outputs.json](runs/run_20261006T132254_663837Z/raw_outputs.json)
- [Bộ B: raw_outputs.json](runs/run_20261006T133648_516638Z/raw_outputs.json)
- [Bộ C: raw_outputs.json](runs/run_20261006T134508_602148Z/raw_outputs.json)

## 13. Tài liệu làm căn cứ

- [Runner và phép tính benchmark](run_benchmark.py), [retry/pacing và chuẩn hóa output](reliability.py), [baseline từ khóa](rule_based.py), [tổng hợp review](review.py), [hướng dẫn benchmark](README.md).
- [Script tạo bộ dữ liệu A và bộ tổng](build_real_dataset.py), [script tạo bộ B/C](build_dual_real_datasets.py), [script tạo tài liệu mẫu](../scripts/create_sample_files.py).
- [Pipeline sản phẩm](../src/services/match_analysis_pipeline.py), [công thức matching](../src/services/matching_service.py), [LLM giải thích](../src/services/llm_match_analyzer.py), [schema và trọng số](../src/models/matching.py).
- [Nguồn CV tiếng Anh và mô tả xuất xứ LiveCareer](https://huggingface.co/datasets/opensporks/resumes), [nguồn JD tiếng Việt](https://huggingface.co/datasets/tinixai/vietnamese-job-descriptions). Nguồn trực tuyến được kiểm tra khi lập báo cáo; số đo lấy từ snapshot và output đã lưu, không lấy lại dữ liệu mới để thay thế run cũ.

**Báo cáo này mô tả các lần chạy đã lưu ngày 06/10/2026. Khi chạy bộ dữ liệu hoặc cấu hình mới, cần lập kết quả riêng và cập nhật kết luận theo bằng chứng mới.**
