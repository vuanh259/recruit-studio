# HTTP smoke — Accuracy và latency

- Chấm: 10 cặp JD/CV (DOCX tái dựng), từ API tạo JD đến đọc screening đã lưu; không phải UI E2E.
- Cách: LLM/embedding thật của backend; backend chấm quy tắc; đáp án khóa trước chạy.
- Người chốt: Dat; ngày duyệt: 2026-10-18; phạm vi phiên: 10/10 ca (chưa đủ 10 chỉ là chẩn đoán).
- Bắt đầu (UTC): 2026-10-18T05:09:07.027648+00:00; API: http://127.0.0.1:8000; reference SHA-256: `2bc32840efceb077765ba36185e3cbdb120cb053aa407ca47e159e034db9bcaa`.
- Kết luận/điểm/kỹ năng/tiêu chí phải đồng thời đúng; lỗi không loại khỏi mẫu số 10.

| Chỉ số | Kết quả |
|---|---:|
| Đã ghi nhận / kế hoạch | 10/10 |
| Hoàn tất luồng | 7/10 |
| Ca đạt toàn bộ điều kiện | 7/10 (70.0%) |
| Median xử lý CV (giây) | 28.7873 |
| P95 xử lý CV (giây) | 34.1458 |
| P95 toàn ca, gồm chuẩn bị JD (giây) | 63.6346 |
| Số ca hoàn tất dùng đo latency | 7 |
| Target gốc accuracy >80% | False |
| Target gốc P95 <3s, đủ 10 ca hoàn tất | False |
| Mức khá MVP: accuracy ≥70%, hoàn tất ≥90%, P95 ≤40s | False |

Latency CV gồm preflight → upload → pipeline → GET kết quả cuối; chuẩn bị JD được đo riêng.
`full_case_elapsed_seconds` gồm cả tạo/phân tích/xác nhận JD. Lỗi giữ thời gian tới lỗi trong CSV;
median/P95 chỉ tính ca hoàn tất, không dùng thời gian báo lỗi nhanh để làm đẹp latency.
P95 dùng nearest-rank; với 10 ca là ca chậm nhất. Không lấy latency nhận ACK hay cộng P95 từng bước.
Đây là bộ nhỏ phát triển từ các smoke đã dùng, không độc lập; không đại diện toàn thị trường.
Nhãn fit/not_fit/insufficient_evidence là mức bằng chứng theo tiêu chí, không phải quyết định tuyển dụng.

## Kết quả từng ca

| Ca | Kỳ vọng | Thực tế | Pass | Điểm | CV (s) | Lỗi / điều kiện sai |
|---|---|---|---|---|---|---|
| vi-java-r00040-match-format-a | not_fit | not_fit | True | 16.41 | 34.1458 |  |
| en-j_000003-R_008183-match-format-a | insufficient_evidence | error | False | — | — | confirm_criteria:HTTP_422 |
| en-j_000003-R_007455-mismatch | not_fit | error | False | — | — | confirm_criteria:HTTP_422 |
| vi-followup-backend-match | fit | fit | True | 100.0 | 29.2021 |  |
| en-followup-ai-match | fit | fit | True | 100.0 | 26.9905 |  |
| en-followup-ai-mismatch | not_fit | not_fit | True | 36.67 | 26.6386 |  |
| vi-boundary-data-overlap | fit | fit | True | 100.0 | 30.3511 |  |
| en-boundary-devops-expired | fit | fit | True | 85.0 | 28.7873 |  |
| en-boundary-devops-mismatch | not_fit | not_fit | True | 45.0 | 22.287 |  |
| vi-data-R_004343-match-format-a | insufficient_evidence | error | False | — | — | confirm_criteria:HTTP_422 |
