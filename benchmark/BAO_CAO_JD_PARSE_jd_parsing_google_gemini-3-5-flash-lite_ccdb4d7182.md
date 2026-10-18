# Benchmark phần 1 — Parse JD

- Chấm: 1 JD v3 × 1 lần; không chạy CV/matching/embedding.
- Cách: JDParser thật (LLM + chuẩn hóa/đối chiếu nguồn) → code so với JSON golden; không LLM-judge.
- Model: `google/gemini-3.5-flash-lite`; người chạy: Dat; duyệt golden: Dat.
- Thời gian: 17/10/2026 10:34:41 → 17/10/2026 10:34:49 (Việt Nam).
- Tiến độ: 1/1; lỗi parse: 0.

| JD | Parse OK | Kỹ năng/OR F1 | Kèm điều kiện F1 | Trường khớp | TB (s) | Ổn định |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| vi-java | 1/1 | 92.9% | 92.9% | 1/5 | 7.9 | N/A |

Trường: chức danh, kỹ năng bắt buộc/ưu tiên, kinh nghiệm, học vấn, chứng chỉ, ngoại ngữ; không chấm văn xuôi/evidence. Trường rỗng cả hai bên là N/A. F1/trường chỉ trên output thành công.
Ổn định chỉ xét các trường trên khi có ≥2 output thành công; không đồng nghĩa đúng. Nhãn v3 có thể cần duyệt lại cho parse-only; sai khác không tự chứng minh lỗi parser.
Chi tiết và output: `benchmark/runs/jd_parsing_google_gemini-3-5-flash-lite_ccdb4d7182`. TB gồm chờ quota/retry; không sửa golden/điểm.
