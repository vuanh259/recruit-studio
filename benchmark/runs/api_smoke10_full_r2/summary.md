# HTTP smoke — Accuracy và latency

- Chấm: 10 cặp JD/CV (DOCX tái dựng), từ API tạo JD đến đọc screening đã lưu; không phải UI E2E.
- Cách: LLM/embedding thật của backend; backend chấm quy tắc; đáp án khóa trước chạy.
- Người chốt: Dat; ngày duyệt: 2026-10-18; phạm vi phiên: 10/10 ca (chưa đủ 10 chỉ là chẩn đoán).
- Bắt đầu (UTC): 2026-10-18T05:38:52.568459+00:00; API: http://127.0.0.1:8000; reference SHA-256: `2bc32840efceb077765ba36185e3cbdb120cb053aa407ca47e159e034db9bcaa`.
- Kết luận/điểm/kỹ năng/tiêu chí phải đồng thời đúng; lỗi không loại khỏi mẫu số 10.

| Chỉ số | Kết quả |
|---|---:|
| Đã ghi nhận / kế hoạch | 10/10 |
| Hoàn tất luồng | 10/10 |
| Ca đạt toàn bộ điều kiện | 9/10 (90.0%) |
| Median xử lý CV (giây) | 27.755499999999998 |
| P95 xử lý CV (giây) | 34.7934 |
| P95 toàn ca, gồm chuẩn bị JD (giây) | 70.6301 |
| Số ca hoàn tất dùng đo latency | 10 |
| Target gốc accuracy >80% | True |
| Target gốc P95 <3s, đủ 10 ca hoàn tất | False |
| Mức khá MVP: accuracy ≥70%, hoàn tất ≥90%, P95 ≤40s | True |

Latency CV gồm preflight → upload → pipeline → GET kết quả cuối; chuẩn bị JD được đo riêng.
`full_case_elapsed_seconds` gồm cả tạo/phân tích/xác nhận JD. Lỗi giữ thời gian tới lỗi trong CSV;
median/P95 chỉ tính ca hoàn tất, không dùng thời gian báo lỗi nhanh để làm đẹp latency.
P95 dùng nearest-rank; với 10 ca là ca chậm nhất. Không lấy latency nhận ACK hay cộng P95 từng bước.
Đây là bộ nhỏ phát triển từ các smoke đã dùng, không độc lập; không đại diện toàn thị trường.
Nhãn fit/not_fit/insufficient_evidence là mức bằng chứng theo tiêu chí, không phải quyết định tuyển dụng.

## Kết quả từng ca

| Ca | Kỳ vọng | Thực tế | Pass | Điểm | CV (s) | Lỗi / điều kiện sai |
|---|---|---|---|---|---|---|
| vi-java-r00040-match-format-a | not_fit | not_fit | True | 16.41 | 34.7934 |  |
| en-j_000003-R_008183-match-format-a | insufficient_evidence | insufficient_evidence | True | 66.67 | 24.7913 |  |
| en-j_000003-R_007455-mismatch | not_fit | not_fit | True | 26.67 | 19.3135 |  |
| vi-followup-backend-match | fit | fit | True | 100.0 | 32.0923 |  |
| en-followup-ai-match | fit | fit | True | 100.0 | 27.7349 |  |
| en-followup-ai-mismatch | not_fit | not_fit | True | 36.67 | 27.166 |  |
| vi-boundary-data-overlap | fit | fit | True | 100.0 | 34.4466 |  |
| en-boundary-devops-expired | fit | fit | True | 85.0 | 29.9793 |  |
| en-boundary-devops-mismatch | not_fit | not_fit | True | 45.0 | 25.839 |  |
| vi-data-R_004343-match-format-a | insufficient_evidence | not_fit | False | 0.0 | 27.7761 | conclusion; score_range; criterion:preferred_projects |
