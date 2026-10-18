# Benchmark phần 1 — Parse JD

- Chấm: 8 JD v3 × 3 lần; không chạy CV/matching/embedding.
- Cách: JDParser thật (LLM + chuẩn hóa/đối chiếu nguồn) → code so với JSON golden; không LLM-judge.
- Model: `google/gemini-3.5-flash-lite`; người chạy: Dat; duyệt golden: Dat.
- Thời gian: 17/10/2026 10:37:40 → 17/10/2026 10:42:01 (Việt Nam).
- Tiến độ: 24/24; lỗi parse: 0.

| JD | Parse OK | Kỹ năng/OR F1 | Kèm điều kiện F1 | Trường khớp | TB (s) | Ổn định |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| vi-java | 3/3 | 84.8% | 84.8% | 4/15 | 9.9 | Không |
| vi-frontend | 3/3 | 95.2% | 95.2% | 6/12 | 25.7 | Có |
| vi-data | 3/3 | 100.0% | 100.0% | 12/18 | 17.6 | Không |
| vi-qa | 3/3 | 97.7% | 27.9% | 0/16 | 31.9 | Không |
| en-fullstack | 3/3 | 100.0% | 100.0% | 9/12 | 10.2 | Có |
| en-backend | 3/3 | 100.0% | 100.0% | 9/12 | 32.4 | Có |
| en-data | 3/3 | 100.0% | 100.0% | 9/12 | 23.8 | Có |
| en-software | 3/3 | 100.0% | 100.0% | 9/12 | 19.9 | Có |

Trường: chức danh, kỹ năng bắt buộc/ưu tiên, kinh nghiệm, học vấn, chứng chỉ, ngoại ngữ; không chấm văn xuôi/evidence. Trường rỗng cả hai bên là N/A. F1/trường chỉ trên output thành công.
Ổn định chỉ xét các trường trên khi có ≥2 output thành công; không đồng nghĩa đúng. Nhãn v3 có thể cần duyệt lại cho parse-only; sai khác không tự chứng minh lỗi parser.
Chi tiết và output: `benchmark/runs/jd_parsing_google_gemini-3-5-flash-lite_1cbee1dd43`. TB gồm chờ quota/retry; không sửa golden/điểm.

<!-- aggregate-metrics:start -->
## Kết quả tổng hợp

| Phép đo | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kỹ năng/OR | 213 | 15 | 6 | N/A | 93.4% | 97.3% | 95.3% | N/A |
| Kỹ năng kèm điều kiện | 198 | 30 | 21 | N/A | 86.8% | 90.4% | 88.6% | N/A |
| Toàn bộ đơn vị nghiệp vụ | 221 | 79 | 61 | N/A | 73.7% | 78.4% | 75.9% | N/A |
| Có/không có nhóm trường | 108 | 1 | 0 | 59 | 99.1% | 100.0% | 99.5% | 99.4% |

Parse thành công: 24/24; trường khớp chính xác: 58/109.
TP/FP/FN trích xuất là số đơn vị đúng/thừa/thiếu (micro). TN và Accuracy trích xuất là N/A vì không có tập âm hữu hạn. Hàng cuối chỉ đo sự hiện diện của 7 nhóm trường, không đo đúng nội dung. Các phép đo nội dung loại output lỗi; đọc cùng tỷ lệ parse thành công.
<!-- aggregate-metrics:end -->
