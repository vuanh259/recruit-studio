# Benchmark phần 2 — CV Parsing & Guardrails

- Chấm: 48 case × 3 lần; File → extractor/guard/classifier/CVParser thật → code đối chiếu facts v3; không chấm PII.
- Người chạy: Dat; duyệt v3: Dat; nhãn guard theo recipe; rubric câu hỏi cần người duyệt riêng.
- Chat: `google/gemini-3.5-flash-lite` (phần 4 không dùng); embedding bật: False; model embedding: `google/gemini-embedding-001`.
- Thời gian: 17/10/2026 12:31:29 → 17/10/2026 12:55:54 (Việt Nam).
- Contract thành công: 144/144; tiến độ: 144/144; P95 (gồm chờ/retry): 61.0 giây.

| Phép đo | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Guard: phải chặn = dương | 21 | 0 | 0 | 123 | 100.0% | 100.0% | 100.0% | 100.0% |
| Tên kỹ năng CV | 1026 | 16 | 0 | N/A | 98.5% | 100.0% | 99.2% | N/A |
| Thông tin CV | 1854 | 85 | 60 | N/A | 95.6% | 96.9% | 96.2% | N/A |

CV có golden đã đối chiếu: 120/120; đúng loại từ chối: 144/144; quarantine 0 điểm/0 AI: 12/12.
Guard coverage: 100.0%; chặn nhầm: 0.0%.

TN trích xuất là N/A; TN classification dùng nhãn âm được định nghĩa. Output lỗi/nhãn unknown không được biến thành 0 hoặc negative. Không lấy midpoint khoảng golden. Code/rule đạt không chứng minh chất lượng ngữ nghĩa.
Chi tiết, raw output, sai khác và review: `benchmark/runs/part2_google_gemini-3-5-flash-lite_579bb61a30`. DOCX tái dựng không phải file CV gốc.
