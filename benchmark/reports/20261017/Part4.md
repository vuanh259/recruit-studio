# Benchmark phần 4 — Matching & Scoring

- Chấm: 40 case × 3 lần; Facts v3 cố định → backend chấm quy tắc + embedding nếu bật; không LLM chấm điểm, không parse lại.
- Người chạy: Dat; duyệt v3: Dat; nhãn guard theo recipe; rubric câu hỏi cần người duyệt riêng.
- Chat: `google/gemini-3.5-flash-lite` (phần 4 không dùng); embedding bật: True; model embedding: `google/gemini-embedding-001`.
- Thời gian: 17/10/2026 16:09:20 → 17/10/2026 16:12:56 (Việt Nam).
- Contract thành công: 120/120; tiến độ: 120/120; P95 (gồm chờ/retry): 16.2 giây.

| Phép đo | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fit score ≥ 70 | 0 | 0 | 0 | 81 | N/A | N/A | N/A | 100.0% |
| Matching kỹ năng | 390 | 0 | 0 | 705 | 100.0% | 100.0% | 100.0% | 100.0% |

MAE: 0.00 (18 điểm chuẩn); trong khoảng golden: 100.0%; nhãn phù hợp unknown: 39; skill thiếu đánh giá: 0.
Kiểm tra số học: 120/120; thứ tự khoảng tách biệt: 100.0%; Spearman điểm chuẩn: 1.000; nDCG@3: N/A.

TN trích xuất là N/A; TN classification dùng nhãn âm được định nghĩa. Output lỗi/nhãn unknown không được biến thành 0 hoặc negative. Không lấy midpoint khoảng golden. Code/rule đạt không chứng minh chất lượng ngữ nghĩa.
Chi tiết, raw output, sai khác và review: `benchmark/runs/part4_google_gemini-3-5-flash-lite_62b0acbba6`. DOCX tái dựng không phải file CV gốc.
