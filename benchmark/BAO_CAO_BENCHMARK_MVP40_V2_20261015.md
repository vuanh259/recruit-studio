# Benchmark MVP40 v2 — 15/10/2026

Đã hoàn tất **360/360 lượt**: 40 cặp CV–JD × 3 phương pháp × 3 lần lặp. Kiểm tra offline xác nhận không thiếu/trùng lượt, toàn bộ metric tính lại khớp báo cáo gốc. **352 output hợp lệ, 8 output lỗi; đủ lượt không đồng nghĩa tất cả thành công.**

**Kết luận chính:** Recruit Studio chạy ổn định về cấu trúc (120/120 output hợp lệ), nhưng chấm thấp so với rubric đã duyệt: MAE 21,29 điểm, recall 20% ở ngưỡng 70. Chưa đủ cơ sở dùng để tự động loại ứng viên. LLM-only bám điểm tham chiếu hơn trên các output hợp lệ, nhưng có lỗi JSON/schema và nhiều false positive; chưa thể kết luận phương pháp nào tối ưu production từ bộ này.

[Số liệu tổng hợp](reports/mvp40-v2-20261015/report.json) · [Kiểm tra dữ liệu](reports/mvp40-v2-20261015/verification.json) · [Điểm từng case](reports/mvp40-v2-20261015/case_scores.csv) · [Đối chiếu parse](reports/mvp40-v2-20261015/parsing_diagnostics.csv) · [Các bước review tiếp](reports/mvp40-v2-20261015/REVIEW_NEXT.md)

## 1. Nguồn gốc và cấu hình

- Nguồn gốc giữ nguyên: `benchmark/runs/mvp40_v2_gemini_two_projects/`. Chỉ kiểm tra, tính lại metric và tạo báo cáo mới offline; không gọi AI, không chạy lại benchmark, không sửa output/điểm/gold.
- Dataset: `benchmark/datasets/mvp40_8jd_40cv_v2.json`; SHA-256 `f1ea236eed90b7ff9943d5ff7f0854b1149964b33089f5d699d7757ec9080748`.
- 8 JD, 40 văn bản CV tương ứng 37 nguồn CV; 3 cặp chỉ đổi layout. 20 case nhóm JD Việt/mixed-language và 20 case Anh.
- Nhãn `reviewed`: Dat chấp thuận toàn bộ ngày 15/10/2026 sau khi đọc trực tiếp khoảng 50% phiếu. Không khẳng định mọi mục đã được HR/chuyên gia kiểm tra độc lập.
- 10 case phù hợp, 30 case không phù hợp theo rubric v2, threshold 70. **Cả 20 case nhóm tiếng Việt đều có nhãn không phù hợp**; không đo được recall tiếng Việt.
- 27 case có điểm gold cụ thể, 13 case có khoảng điểm vì thiếu dữ kiện. Không biến unknown thành 0 hoặc lấy trung điểm.
- Google `gemini-3.5-flash-lite`, embedding Google `gemini-embedding-001`; bật embedding và giải thích/câu hỏi. Fallback tắt theo runner; không trộn model.
- Hai project slot khai báo, mỗi phần 180 lượt; có 3 segment: phần 1, phần 2 trước ngắt và phần 2 chạy tiếp. Không có ID project được xác minh qua API.
- Khoảng cách tối thiểu 20 giây; rolling cap 14/phút và 300/giờ; SDK retry 0, retry runner tối đa 3, backoff tối thiểu 60 giây. Timeout provider 120 giây, output limit 4096.
- Metadata ghi `temperature=0.7`, nhưng model/SDK bỏ qua sampling tùy chỉnh. Metadata cũng ghi `thinking_level=low`; nhánh Gemini trong `src/services/llm.py` chỉ truyền tham số này khi tên model có `thinking` hoặc `3.7`. Tên model của run này không thỏa: **không coi low là cấu hình thực sự được áp dụng**.
- Production scoring version thực tế ở cả 120 output Recruit Studio: `hybrid-fit-v13-language-test-certificates`; metric `benchmark-metrics-v4`, direct prompt `benchmark-direct-v4`.
- HEAD lúc audit: `f4056bbbd5ebe34b9e9acb007a93954aaa9a3496`. Worktree có thay đổi chưa commit phục vụ benchmark; nguồn gốc chính xác là **124 hash file Python trong session**, không chỉ Git HEAD.

## 2. Kiểm tra tính toàn vẹn

Tất cả 16 phép kiểm tra đều đạt: đủ/đúng/không trùng tuple; JSON, JSONL và ID CSV đồng nhất; snapshot khớp bộ v2 đã duyệt; hash dataset/124 source Python/cấu hình khớp manifest; part/slot/segment hợp lệ; mọi output được kiểm tra lại schema; metric từng lượt và summary tính lại khớp; metadata hoàn tất; không còn lock.

Bản review mới được sinh bằng `benchmark.rescore` tại:

`benchmark/runs/mvp40_v2_gemini_two_projects_review_20261015/`

Bản mới giữ nguyên output, Fit Score, lỗi, latency và prompt; không thay thế 8 output thất bại bằng lần chạy khác. CSV review mới để trống phần kết luận thủ công. Hash của cả 14 file kết quả gốc được kiểm tra trước/sau xử lý và không đổi. Bộ kiểm thử offline `python -m pytest benchmark/tests -q`: **81 passed**.

## 3. Phân loại phù hợp ở ngưỡng 70

| Phương pháp | Output hợp lệ | Precision | Recall | F1 | Accuracy | TP / TN / FP / FN |
| --- | --- | --- | --- | --- | --- | --- |
| Rule-based | 120/120 | 58.33% | 70.00% | 63.64% | 80.00% | 21 / 75 / 15 / 9 |
| LLM-only | 112/120 | 63.04% | 96.67% | 76.32% | 83.93% | 29 / 65 / 17 / 1 |
| Recruit Studio | 120/120 | 100.00% | 20.00% | 33.33% | 80.00% | 6 / 90 / 0 / 24 |

Precision/Recall/F1/Accuracy chỉ tính output hợp lệ có nhãn, không tính lỗi như điểm 0. Nếu đo số lượt trả nhãn đúng trên **toàn bộ 120 lượt**, kể cả lỗi như lượt không trả kết quả đúng: Rule-based 80%; LLM-only 78,33%; Recruit Studio 80%. Đây là chỉ số delivery, không thay cho accuracy valid-only.

Recruit Studio chỉ nhận ra **6/30 lượt positive**, bỏ sót **24/30** và không nhận nhầm negative nào. Precision 100% có mẫu số chỉ 6 dự đoán positive, **không phải hệ thống đúng 100%**. Bộ nhãn có 75% negative, nên dự đoán tất cả negative cũng đạt accuracy 75%; cần đọc accuracy cùng recall.

Ở nhóm JD Việt, Recruit Studio trả negative đúng 60/60 lượt, nhưng không có positive để kiểm tra khả năng tìm ứng viên phù hợp. Ở nhóm tiếng Anh, accuracy chỉ **60%**, recall **20%**. Các lần lặp và cặp layout không độc lập thống kê; không coi 360 lượt là 360 ứng viên.

## 4. Điểm tổng so với gold đã chốt

### Điểm gold cụ thể

| Phương pháp | Output có điểm gold cụ thể | MAE (điểm) | Bias (điểm) | Trong ±2 điểm |
| --- | --- | --- | --- | --- |
| Rule-based | 81/81 | 27.46 | -4.26 | 12/81 (14.81%) |
| LLM-only | 76/81 | 13.66 | 11.47 | 17/76 (22.37%) |
| Recruit Studio | 81/81 | 21.29 | -21.21 | 3/81 (3.70%) |

MAE và bias chỉ tính 27 case có điểm cụ thể: tối đa 81 output/phương pháp. Bias âm là chấm thấp hơn gold. **Recruit Studio chỉ có 3/81 output nằm trong ±2 điểm**; điểm cao nhất thực tế là **83,33**, dù có case gold 100.

### Gold dạng khoảng

| Phương pháp | Output gold dạng khoảng hợp lệ | Nằm trong khoảng ±2 |
| --- | --- | --- |
| Rule-based | 39/39 | 12/39 (30.77%) |
| LLM-only | 36/39 | 14/36 (38.89%) |
| Recruit Studio | 39/39 | 29/39 (74.36%) |

Tính tương thích với khoảng có cộng tolerance 2 ở hai đầu. Chỉ số này **không phải chấm đúng một điểm duy nhất**, nhất là khoảng rộng. Chỉ số `score_interval_compatibility_rate` trong summary gốc gộp cả point và interval: lần lượt 20%; 27,68%; 26,67%. Hai bảng trên tách rõ mẫu số để tránh hiểu nhầm.

Sai lệch criterion trung bình ở Recruit Studio: required skills **6,45** điểm (120 mục so sánh); relevant experience **55,51** (85); education **18,00** (12); preferred **3,17** (105); certifications **0,00** (15). Trường không có gold cụ thể hoặc thiếu output criterion không được ép vào MAE.

Rule-based dùng tỷ lệ từ khóa, không phải công thức Fit Score có trọng số; MAE của baseline chỉ để tham khảo.

## 5. Kỹ năng, parse và bằng chứng

| Phương pháp | Đúng / nhãn cần trả | Coverage | Đúng trên mục đã đánh giá | Mục thiếu |
| --- | --- | --- | --- | --- |
| Rule-based | 285/1080 (26.39%) | 26.39% | 100.00% | 795 |
| LLM-only | 542/990 (54.75%) | 57.47% | 95.25% | 421 |
| Recruit Studio | 743/1080 (68.80%) | 68.98% | 99.73% | 335 |

Coverage tính trên full-name/alias nguyên mục của metric hiện có. Mục thiếu hoặc gộp không được tự suy nhãn. Recruit Studio đúng **743/745 mục đã đánh giá rõ ràng**, nhưng **335/1080 mục gold không có assessment đối chiếu được**. Không dùng 99,73% để bỏ qua coverage thấp.

Đối chiếu riêng đầu ra parser của 120 lượt Recruit Studio với structured gold:

| Trường đối chiếu ở Recruit Studio | Số tên/số giá trị khôi phục đúng | Tỷ lệ |
| --- | --- | --- |
| CV skill name | 980/1005 | 97.51% |
| JD required skill name | 625/915 | 68.31% |
| JD preferred skill name | 120/165 | 72.73% |
| CV total_experience_years | 117/120 | 97.50% |

Đây là **khớp tên đầy đủ sau alias giới hạn**, không phải độ chính xác ngữ nghĩa toàn bộ parser. Ví dụ `HTML/CSS/JS` không bằng ba mục atomic; `Automation test` và `Automation Testing` chưa có alias trong metric. Tên ngoài annotation cần review, không tự coi là hallucination. CSV diagnostics lưu riêng tên thiếu/khác; không sửa phép đo hay gold để tăng điểm.

Trích dẫn có trong nguồn: Recruit Studio **860/860 evidence CV**, **781/781 evidence JD**; LLM-only **807/823 evidence CV** (98,06%). **Có đoạn trích đúng không chứng minh nhận xét được đoạn trích hỗ trợ đúng.** Nguồn CV/JD được suy theo hợp đồng adapter, chưa phải provenance xác minh độc lập.

Các output hợp lệ của hai phương pháp AI đều có đủ câu hỏi level 1/2/3 theo schema. Nội dung giải thích, câu hỏi và grounding vẫn chưa được duyệt thủ công.

## 6. Những nguyên nhân đã khoanh vùng

| Case | Gold cụ thể | Điểm Recruit Studio (lượt 1 / 2 / 3) | Nhận định đối chiếu |
| --- | --- | --- | --- |
| `en-j_000003-R_007527-match` | 100.00 | 66.67 / 66.67 / 66.67 | Đủ required/preferred, kinh nghiệm 0 thay vì 100. |
| `en-j_000003-R_008183-match-format-a` | 100.00 | 66.67 / 66.67 / 83.33 | Role trong work entry thay đổi theo lượt; vượt ngưỡng ở lượt 3. |
| `en-j_000003-R_008183-match-format-b` | 100.00 | 83.33 / 83.33 / 83.33 | Cùng nguồn với format-a; role được đưa vào work entry cả 3 lượt. |
| `en-j_000025-R_005403-match` | 82.22 | 48.89 / 48.89 / 48.89 | Sai khác kinh nghiệm làm tổng thấp hơn gold khoảng 33,33 điểm. |
| `en-j_000029-R_003594-match` | 76.00 | 64.00 / 64.00 / 42.67 | JD mất rồi có experience criterion; mẫu số trọng số thay đổi. |
| `vi-qa-r00278-match` | 69.22 | 9.65 / 9.65 / 9.65 | JD gộp kỹ năng, role không khớp, học vấn 82 thay vì 100; gold vẫn dưới 70. |

### A. Kinh nghiệm: policy gold khác phạm vi bằng chứng engine

Gold v2 chấp nhận lời khai role/years trong summary. `_experience_score` hiện đối chiếu work entries, projects và certificates, không dùng trực tiếp professional summary. Nhiều CV synthetic chỉ nêu role ở summary, work entries không nêu chức danh; việc cho 0 ở engine và 100 ở gold là **policy gap có thật**, không thể gọi toàn bộ là lỗi đọc CV.

Một số lần parser đưa role summary vào work entry, lần khác để null; cặp Full Stack format-a/format-b lệch 16,66 điểm chỉ vì experience 0/50. JD còn đưa domain `Cybersecurity` vào yêu cầu kinh nghiệm dù gold chỉ đòi role phù hợp: cần chốt domain là must-have hay chỉ bối cảnh, không tự ép gold theo output. Không sửa bằng cách bịa position cho từng employment.

### B. JD không atomic, làm matcher khó nhận bằng chứng đã có

JD QA xuất ra `Code FE cơ bản (HTML/CSS/JS)`, `Công cụ quản lý Bug (Jira, Trello...)`, `Làm việc với CSDL phổ biến` thay vì các skill atomic theo gold. Các CV có HTML/CSS/JavaScript, Jira/MySQL vẫn có thể bị 0 required skills. Chẳng hạn `vi-qa-r00278-match` có gold 69,22 nhưng thực tế 9,65 ở cả 3 lượt; nhãn negative vẫn đúng nên accuracy che mất sai lệch điểm.

Đồng thời, OR trong rubric v2 không được schema danh sách phẳng biểu diễn native. Phải phân biệt lỗi atomic extraction/alias với khác biệt AND/OR, không kết luận toàn bộ là embedding kém.

### C. Tập tiêu chí áp dụng thay đổi theo lần parse JD

Ở `en-j_000029-R_003594-match`, hai lượt JD không có experience requirement nên required/preferred được normalize thành 0,8/0,2 và tổng 64. Lượt còn lại có experience criterion 0 nên normalize thành 0,5333/0,3333/0,1333 và tổng 42,67. **Cùng skill score nhưng mẫu số thay đổi**.

Ở JD Data Việt, preferred OR được parse thành 4 rồi 6 mục; CV khớp một mục bị chia trên nhiều alternatives. Đây là biến động parser/policy trước khi tính tổng, không phải LLM narrative tự sửa Fit Score. `LLMMatchAnalyzer` chỉ cập nhật giải thích và ai_reason, giữ điểm đã tính.

### D. Góc cạnh recovery của CV cần regression riêng

Một số output có tên `jenkins)`, `kotlin)` hoặc giữ `CI/CD (Gitlab, Jenkins)` là một skill. Cần xem tokenizer/recovery danh sách lồng ngoặc cùng với output model. Run này chỉ có parsed CV cuối, không có từng snapshot trước/sau recovery, nên chưa quy hết sai lệch cho model hay cho một bước code.

## 7. Độ ổn định và tốc độ

| Phương pháp | Case đủ 3 output hợp lệ | Dao động điểm lớn nhất cùng case | Case đổi phía ngưỡng 70 | Cặp layout lệch phía ngưỡng |
| --- | --- | --- | --- | --- |
| Rule-based | 40/40 | 0.00 | 0 | 0/9 |
| LLM-only | 33/40 | 13.00 | 5 | 0/8 |
| Recruit Studio | 40/40 | 21.33 | 3 | 2/9 |

Recruit Studio có cặp cùng dữ kiện/khác layout lệch tối đa **16,66 điểm**, 2/9 cặp lệch phía ngưỡng 70. LLM-only lệch tối đa 6,75 điểm ở cặp layout, 0/8 cặp hợp lệ lệch phía ngưỡng. `recommendation_change_rate=100%` của LLM-only trong summary là khác **chuỗi văn bản tự do**, không đồng nghĩa 100% quyết định tuyển dụng thay đổi.

| Phương pháp | Trung bình (s) | Median (s) | P95 (s) | Retry được ghi |
| --- | --- | --- | --- | --- |
| Rule-based | 0.0016 | 0.0012 | 0.0032 | 0 |
| LLM-only | 24.49 | 23.20 | 26.73 | 2 |
| Recruit Studio | 72.29 | 73.58 | 119.64 | 8 |

Thời gian gồm pacing/quota/retry và không gồm khoảng nghỉ giữa các segment. Không dùng những con số này làm latency thuần của model hoặc throughput production. Event log ghi **555 lần thử provider**, trong đó 10 retry có backoff, tổng backoff 726,682 giây; cả 10 lỗi tạm thời là `GoogleAPIError` và đã được phục hồi. Log không giữ status code của nguyên nhân bên trong, nên không tự gán chúng là 429. Event count gộp LLM và embedding, không phải số request tính tiền đã được nhà cung cấp xác nhận.

Token toàn pipeline và chi phí vẫn **N/A**; không suy chi phí từ 360 lượt. Có usage của direct LLM nhưng không có đầy đủ parse/narrative/embedding.

## 8. Output lỗi và giới hạn review

Cả 8 lỗi cuối cùng đều thuộc LLM-only: **6 lỗi JSON không hợp lệ + 2 lỗi thiếu explanation**.

| Case | Lượt / phần | Lỗi kiểm tra lại |
| --- | --- | --- |
| `vi-java-r00040-match-format-a` | 1 / 1 | control character (\u0000-\u001F) found while parsing a string at line 139 column 0 |
| `vi-frontend-r00069-match` | 1 / 1 | invalid escape at line 1 column 2640 |
| `en-j_000033-R_001385-mismatch` | 1 / 1 | key must be a string at line 90 column 11 |
| `vi-frontend-r00379-mismatch` | 3 / 1 | Thiếu trường `explanation` |
| `vi-qa-r00834-hard-neighbor` | 1 / 2 | Thiếu trường `explanation` |
| `vi-frontend-r00718-match` | 2 / 2 | invalid escape at line 2 column 0 |
| `vi-qa-r00834-hard-neighbor` | 2 / 2 | invalid escape at line 1 column 2029 |
| `en-j_000025-R_000314-mismatch` | 3 / 2 | invalid escape at line 1 column 3564 |

LLM-only có 55/120 output đúng schema ngay từ raw; thêm 57 output hợp lệ sau khi bỏ đúng một khung Markdown JSON ngoài cùng, thành 112/120. Không sửa escape, điền explanation hay chọn lại lần thành công.

Dữ liệu review đầu ra còn **0/2635 ô evidence** và **0/3144 ô narrative** được điền. Có 1048 dòng narrative (explanation/câu hỏi), 2635 dòng evidence trên cả ba phương pháp. Reference được duyệt **không có nghĩa output AI mới cũng đã được duyệt**.

Bản review mới giữ `readiness` trung thực: 7 cặp case/LLM-only chưa đủ 3 lượt thành công, 14 nhóm review AI chưa hoàn tất. Thiếu criterion không tự đồng nghĩa tiêu chí đó không áp dụng. Benchmark này không kiểm thử upload PDF/DOCX/OCR, persistence, phân quyền, UI hay an toàn prompt injection.

### Không so trực tiếp với báo cáo 14/10 để tuyên bố cải thiện

Run 14/10 dùng nhãn v1 provisional, còn run này dùng reference v2 và có 10 nhãn thay đổi theo rubric được duyệt. Run này bật embedding, run trước tắt; pacing và source tree cũng khác. Vì nhiều yếu tố đổi cùng lúc, accuracy/recall cao hơn hoặc thấp hơn không cô lập được hiệu quả của embedding hay một bản sửa code. Muốn kiểm chứng nguyên nhân phải dùng thí nghiệm có kiểm soát ở một phiên mới, không sửa báo cáo lịch sử.

## 9. Việc tiếp theo

1. Duyệt output ở bản review mới, ưu tiên các case trong [REVIEW_NEXT.md](reports/mvp40-v2-20261015/REVIEW_NEXT.md). Không cần gọi AI lại cho việc này.
2. Chốt policy summary-role, domain, AND/OR và must-have/preferred. Nếu sửa gold sau run phải tạo **version mới**, giữ báo cáo v2 này như kết quả lịch sử.
3. Sau khi chốt, mở đợt sửa code riêng: JD atomic normalization/OR, evidence scope cho kinh nghiệm, ổn định tập tiêu chí và recovery skill có ngoặc. Không tăng điểm bằng đổi threshold hoặc bỏ các lỗi.
4. Với LLM-only, cân nhắc structured output native trong một protocol mới; không đổi giao thức rồi trộn với 120 output hiện có.
5. Bổ sung positive tiếng Việt, case biên ngưỡng và CV có bằng chứng work-history cụ thể; chia development/held-out theo nguồn CV trước khi hiệu chỉnh.
6. Chỉ chạy live lại khi bạn chủ động quyết định; dùng session, dataset/protocol version và báo cáo mới. **Lượt xử lý này không sửa code sản phẩm, không sửa gold, không commit/push.**

Kết luận phục vụ demo: pipeline thực sự chạy được end-to-end ở tầng dịch vụ AI, nhưng độ hiệu chuẩn điểm, recall và độ ổn định parser chưa đáp ứng việc ra quyết định tuyển dụng tự động.
