# HTTP smoke — Accuracy và latency

- Chấm: 10 cặp JD/CV (DOCX tái dựng), từ API tạo JD đến đọc screening đã lưu; không phải UI E2E.
- Cách: LLM/embedding thật của backend; backend chấm quy tắc; đáp án khóa trước chạy.
- Người chốt: Dat; ngày duyệt: 2026-10-18; phạm vi phiên: 1/10 ca (chưa đủ 10 chỉ là chẩn đoán).
- Bắt đầu (UTC): 2026-10-18T04:56:56.760373+00:00; API: http://127.0.0.1:8000; reference SHA-256: `2bc32840efceb077765ba36185e3cbdb120cb053aa407ca47e159e034db9bcaa`.
- Kết luận/điểm/kỹ năng/tiêu chí phải đồng thời đúng; lỗi không loại khỏi mẫu số 10.

| Chỉ số | Kết quả |
|---|---:|
| Đã ghi nhận / kế hoạch | 1/10 |
| Hoàn tất luồng | 1/10 |
| Ca đạt toàn bộ điều kiện | 0/10 (0.0%) |
| Median xử lý CV (giây) | 34.407 |
| P95 xử lý CV (giây) | 34.407 |
| P95 toàn ca, gồm chuẩn bị JD (giây) | 65.718 |
| Số ca hoàn tất dùng đo latency | 1 |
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
| vi-java-r00040-match-format-a | not_fit | not_fit | False | 16.41 | 34.407 | criterion:required_skills; criterion:preferred_projects; criterion:relevant_experience |
