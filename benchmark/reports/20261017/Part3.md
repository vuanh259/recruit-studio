# Benchmark phần 3 — Interview Questions

- Chấm: 40 case × 3 lần; Facts v3 cố định → bộ sinh câu hỏi thật; code chấm rule, con người chấm ngữ nghĩa trong question_review.csv.
- Người chạy: Dat; duyệt v3: Dat; nhãn guard theo recipe; rubric câu hỏi cần người duyệt riêng.
- Chat: `google/gemini-3.5-flash-lite` (phần 4 không dùng); embedding bật: False; model embedding: `google/gemini-embedding-001`.
- Thời gian: 17/10/2026 15:09:01 → 17/10/2026 16:00:54 (Việt Nam).
- Contract thành công: 116/120; tiến độ: 120/120; P95 (gồm chờ/retry): 76.8 giây.

| Chỉ số | Kết quả |
| --- | ---: |
| Bộ đạt rule | 120/120 |
| Bộ hoàn toàn từ LLM | 116/120 |
| Câu fallback cục bộ | 4 |
| Câu đã được người duyệt | 360/360 |
| Người duyệt câu hỏi | Dat |
| Chất lượng đạt trên câu đã duyệt | 71.7% |
| Phương thức duyệt | AI hỗ trợ đánh giá, Dat đã xác nhận nhãn pass/fail |

| Tiêu chí đã xác nhận | Pass | Fail |
|---|---:|---:|
| grounded | 269 | 91 |
| relevant | 360 | 0 |
| practical | 317 | 43 |
| no_hallucination | 271 | 89 |

Dat chốt kết quả ngày 17/10/2026: **258/360 câu đạt cả 4 tiêu chí (71,7%)**.
17 câu lịch sử trước retry được giữ trong CSV, không tính vào tỷ lệ trên.
Đã retry 7 bộ, tăng từ 113 lên 116/120 bộ hoàn toàn từ LLM; 4 bộ còn fallback
vẫn được ghi nhận là chưa đạt contract này. Không chạy lại AI khi chốt review.

TN trích xuất là N/A; TN classification dùng nhãn âm được định nghĩa. Output lỗi/nhãn unknown không được biến thành 0 hoặc negative. Không lấy midpoint khoảng golden. Code/rule đạt không chứng minh chất lượng ngữ nghĩa.
Chi tiết, raw output, sai khác và review: `benchmark/runs/part3_google_gemini-3-5-flash-lite_c8a33a62ca`. DOCX tái dựng không phải file CV gốc.
