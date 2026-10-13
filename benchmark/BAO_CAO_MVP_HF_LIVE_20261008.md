# Báo cáo benchmark AI MVP trên OpenAI thật — 08/10/2026

## Kết luận

Đã chạy thật các dịch vụ AI cốt lõi trên **10 JD, 27 CV và 30 cặp JD–CV**. Toàn bộ lượt parse và ghép cặp hoàn tất, nhưng kết quả cho thấy hai điểm cần xử lý trước khi dùng số liệu làm bằng chứng chất lượng MVP: đường **phân tích JD nhanh** bỏ trống `required_skills` ở 7/10 JD, và phần **giải thích matching** chỉ trả đủ câu hỏi ở cả ba cấp độ cho 2/10 cặp được thử. Nhãn cặp hiện chỉ dựa trên nhóm nghề, nên không có cơ sở công bố “accuracy phù hợp ứng tuyển”.

Đây là benchmark thử nghiệm đủ để phát hiện hồi quy và điểm yếu của luồng MVP. Kích thước mẫu và nguồn nhãn chưa đủ để ước lượng độ chính xác tuyển dụng cho người dùng thực tế.

## Dữ liệu, cấu hình và tính tái lập

| Mục | Cấu hình |
| --- | --- |
| Mã nguồn | `f7b370ea2978f1154bfbe24fa07899761640215f` (`origin/main` ngày chạy) |
| LLM | OpenAI `gpt-4o-mini`, khóa trong `.env` của dự án, endpoint chính thức; không ghi khóa vào kết quả |
| Embedding | OpenAI `text-embedding-3-small` |
| Mẫu | 5 JD validation + 5 JD test, thuộc 10 nhóm nghề; với mỗi JD chọn 1 CV cùng nhóm, 1 nhóm gần, 1 nhóm khác |
| Tập nguồn | [tinixai/vietnamese-job-descriptions](https://huggingface.co/datasets/tinixai/vietnamese-job-descriptions) và [sukhrobnurali/resume-parsing-vision](https://huggingface.co/datasets/sukhrobnurali/resume-parsing-vision); revision và SHA-256 trong [SOURCES.md](../eval/datasets/SOURCES.md) |
| Đầu ra chi tiết | `benchmark/runs/hf_20261008_small_live_product/` (Git ignore vì chứa CV và JD) |

Danh sách **chính xác từng JD, CV và 30 cặp**: [sample_manifest.md](runs/hf_20261008_small_live_product/sample_manifest.md). Bấm vào ID JD/CV trong bảng để mở văn bản đã gửi cho parser. [sample_manifest.csv](runs/hf_20261008_small_live_product/sample_manifest.csv) còn ghi file JSONL nguồn và số dòng. Cả hai manifest và các văn bản gốc được giữ cục bộ, không commit.

CV trong tập nguồn là dữ liệu tổng hợp tiếng Anh; JD là tiếng Việt. Các cặp được chọn có chủ đích, không phải mẫu ngẫu nhiên. Mỗi tài liệu được parse một lần; 30 cặp dùng lại dữ liệu cấu trúc để đo matching, tránh đếm chi phí parser lặp lại thành lỗi của matching. Chạy `gpt-4o-mini` thật cho CV/JD parser, narrative matching và bộ tạo câu hỏi phỏng vấn riêng. Cả 30 cặp gọi bước embedding thật; cache kỹ năng có thể giảm số HTTP request. Chức năng phân tích JD của ứng dụng chọn đường parse nhanh cho 10 mẫu này nên kết quả chức năng đó **không phải** 10 lần gọi LLM.

## Kết quả đo được

| Chức năng | Kết quả | Cách hiểu |
| --- | --- | --- |
| Parse JD bằng OpenAI | 10/10 thành công; title trùng chuỗi chuẩn hóa 8/10 | Hai title còn lại bỏ phần bổ nghĩa trong tiêu đề nguồn; không tự coi là sai ngữ nghĩa |
| Parse CV bằng OpenAI | 27/27 thành công | Tỷ lệ hoàn tất và đúng schema, chưa phải độ chính xác mọi trường |
| Tên / email / điện thoại CV | 27/27 mỗi trường | So với `ground_truth` của bộ CV tổng hợp, chuẩn hóa chữ hoa và ký tự điện thoại |
| Kỹ năng CV | Precision **96,59%**, recall **98,95%**, F1 **97,76%** | 283 đúng, 10 mục thêm, 3 mục thiếu; đối chiếu tên kỹ năng sau chuẩn hóa alias |
| Tổ chức học vấn CV | F1 **74,51%** | Trường yếu nhất trong các thực thể CV đã so với `ground_truth` |
| Bằng cấp / chứng chỉ CV | F1 **94,12%** / **90,91%** | So tên thực thể chuẩn hóa; chưa đối chiếu ngày và quan hệ giữa các mục |
| Công ty / chức danh công việc CV | F1 **100%** / **100%** | Trên CV tổng hợp của mẫu này; không suy rộng cho CV thật |
| Tên dự án / ngôn ngữ CV | F1 **100%** / **100%** | Cùng giới hạn như trên |
| Trích dẫn còn giữ sau validator | CV 308/308; JD 124/124 xuất hiện trong văn bản nguồn | Validator loại trích dẫn không có trong nguồn; chỉ đo sự hiện diện, chưa chứng minh trích dẫn hỗ trợ đúng nhận định |
| Ghép cặp và chấm điểm | 30/30 thành công; 0/30 sai lệch phép cộng trọng số quá 0,1 điểm | Chỉ kiểm tra công thức trên output. Bộ 7 tình huống điểm kỳ vọng tính tay cũng đạt 7/7 với scoring v9 |
| Embedding kỹ năng | Bước embedding chạy 30/30 cặp; **0/30 thay đổi Fit Score** so với điểm deterministic trước enhancement | Không thấy giá trị gia tăng về điểm trong mẫu này; không kết luận embedding hỏng vì bộ cặp chưa có nhãn semantic skill đủ chi tiết |
| Giải thích và câu hỏi từ matching | 10/10 có giải thích; 2/10 đủ cấp câu hỏi 1–2–3; 8/10 có lý do cho mọi tiêu chí | 8/10 bộ câu hỏi thiếu ít nhất một cấp; hai tiêu chí thiếu lý do đều là tiêu chí hành vi |
| Bộ tạo câu hỏi phỏng vấn riêng | 10/10 trả 3 câu; 0/10 bộ bị bộ kiểm tra quy tắc của sản phẩm đánh dấu lỗi | Đã gọi OpenAI thật. Chưa có chấm chất lượng nội dung bởi người dùng |
| Phân tích JD ở dịch vụ ứng dụng | 10/10 trả về; **7/10 có `required_skills=[]`** | Cùng 10 JD, parser OpenAI trực tiếp tìm được 5–23 kỹ năng bắt buộc/JD. Đây là chênh lệch độ phủ giữa hai đường xử lý, chưa phải kết luận parser nào đúng |

Median latency quan sát: JD parser **19,21 giây**, CV parser **15,31 giây**, matching **0,57 giây/cặp** (bao gồm thời gian chờ của phần giải thích ở 10 cặp). Riêng phân tích JD nhanh median **0,013 giây**. Thời gian theo mỗi tác vụ chạy đồng thời, không cộng thành thời gian người dùng chờ trong UI. Log hiện chưa thu đủ token usage toàn pipeline, nên **không báo chi phí USD**.

### Tín hiệu từ nhóm nghề, không phải nhãn phù hợp chuẩn

| Nhóm cặp | Số cặp | Điểm trung bình | Trung vị | Khoảng |
| --- | ---: | ---: | ---: | ---: |
| Cùng nhóm nghề | 10 | 22,58 | 20,80 | 0–52,74 |
| Nhóm nghề gần | 10 | 12,15 | 10,55 | 0–44,02 |
| Nhóm nghề khác | 10 | 14,13 | 12,30 | 0–44,04 |

Ở 20 phép so cùng JD, điểm CV cùng nhóm cao hơn CV còn lại 10 lần và hòa 10 lần; không có lượt thấp hơn. **Hai cặp cùng nhóm nhận 0 điểm**. Một CV cùng nghề vẫn có thể thiếu mọi kỹ năng bắt buộc cụ thể mà JD nêu; vì vậy nhóm nghề chỉ là tín hiệu phân tầng mẫu, không phải nhãn “ứng viên phù hợp”. Không tính accuracy, precision hay recall của quyết định tuyển dụng từ bảng này.

**Vì sao điểm cặp cùng nghề thấp?** Tên bucket gốc `positive_candidate` chỉ dựa vào chức danh, không kiểm tra từng yêu cầu trước khi chọn. Trong 10 cặp cùng nghề, hệ thống chỉ đánh dấu khớp **12/111** kỹ năng bắt buộc do JD parser trích; **5/10** cặp không khớp kỹ năng bắt buộc nào, **9/10** cặp dưới 50 điểm. Đây là lỗi thiết kế mẫu nếu xem chúng là “CV phù hợp”, không phải bằng chứng sản phẩm chấm sai 9 cặp.

Mẫu QA `JD 604904` – `CV r00003` minh họa thêm một lỗi đầu cuối có thể làm điểm thấp giả: JD được parse thành 12 kỹ năng bắt buộc và yêu cầu hai năm kiểm thử; CV có ba vị trí `Software Test Engineer`, `QA Engineer`, `Junior QA Analyst` kèm mốc thời gian, nhưng `total_experience_years` bị để `null`. Bộ chấm điểm không nhận ra vai trò kiểm thử tiếng Anh từ yêu cầu tiếng Việt và ghi 0 cho cả kinh nghiệm lẫn kỹ năng, nên Fit Score bằng 0. Cần kiểm tra bằng chứng công việc, chuẩn hóa ngôn ngữ và suy năm từ mốc thời gian trước khi kết luận CV này không phù hợp. Ở `JD 1373` – `CV r00183`, JD parser còn giữ yêu cầu gộp như `HTML, CSS, JavaScript/TypeScript` thành một skill; CV có `JavaScript` nhưng matching không ghi nhận phần khớp đó. Đây là rủi ro tách kỹ năng và đối chiếu, cần test riêng.

## Phạm vi chức năng

Benchmark này thực sự chạy: parse CV, parse JD, phân tích JD nhanh, skill matching bằng embedding, Fit Score, narrative matching và bộ tạo câu hỏi phỏng vấn riêng. `RAG_AGENT_ENABLED=false` trong cấu hình hiện tại; agent chat vì thế không gọi AI/RAG. Kho knowledge có **0 tài liệu**, nên chưa có bộ câu hỏi–đáp án để đo RAG retrieval hoặc grounded answer. Upload PDF/DOCX, lưu database, phân quyền, UI và luồng chấm phỏng vấn có DB không nằm trong run này. Không ghi chúng là đã đạt.

## Việc nên làm tiếp theo cho MVP

1. Sau benchmark, đường `quick_parse_jd` đã được loại khỏi chức năng phân tích JD; chức năng này dùng parser đầy đủ. Cần chạy lại đúng 10 JD để xác nhận mức độ cải thiện trên luồng ứng dụng.
2. Ràng buộc đầu ra của `LLMMatchAnalyzer` để câu hỏi có đúng ba cấp 1, 2, 3 và có lý do cho mọi tiêu chí cần giải thích; chạy lại đúng 10 cặp sau khi sửa.
3. Gán nhãn trường cho một tập JD nhỏ từ văn bản nguồn, nhất là required/preferred skills, kinh nghiệm, học vấn. Sau đó đo precision/recall JD và lỗi lan từ parser sang điểm; không dùng parser OpenAI làm đáp án cho chính nó.
4. Với MVP hiện tại, chỉ kết luận về trích xuất, đối chiếu và phép tính điểm. Không công bố độ chính xác tuyển dụng khi chưa có nhãn phù hợp độc lập.
5. Khi cần mẫu CV “phù hợp”, chọn theo bằng chứng yêu cầu cụ thể trong JD và CV, không chọn chỉ bằng chức danh. Nếu hai tập dữ liệu độc lập không có cặp đủ yêu cầu, ghi nhận thiếu mẫu dương thay vì gán nhãn dương giả.

Chạy lại: `python -m scripts.eval.run_live_product_benchmark --stage all --concurrency 4`, `python -m scripts.eval.benchmark_live_interview_questions`, `python -m scripts.eval.benchmark_live_job_analyzer`, rồi `python -m scripts.eval.report_live_product_benchmark`. Script lưu tiến độ và từ chối resume nếu commit, model, tập input hoặc cách chọn mẫu thay đổi. Muốn chạy lại sau khi sửa code, dùng thư mục run mới để giữ kết quả gốc.
