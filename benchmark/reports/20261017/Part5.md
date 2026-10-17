# Benchmark phần 5 — workflow

- Đánh giá nghiệp vụ: Codex hỗ trợ đối chiếu bằng chứng; Dat xác nhận các nhãn pass/fail ngày 17/10/2026 trong phiên chat. Giữ nguyên ghi chú nguồn AI hỗ trợ trong CSV.
- Tỷ lệ chất lượng dưới đây đo mức có căn cứ của điểm/nhận xét trên tình huống giả lập, gồm cả ca cố ý thiếu bằng chứng; không phải accuracy của app hay năng lực HR. Xác nhận không đổi nhãn fail thành pass, không đổi điểm, raw output hoặc reference.

- Chấm: scorecard phỏng vấn (5) hoặc HR review/phân quyền/audit/thông báo (6).
- Cách: hàm nghiệp vụ + dependency quyền thật + SQL view trên PostgreSQL test; rollback toàn bộ.
- Môi trường: Python benchmark chạy trên máy, kết nối PostgreSQL 16 + pgvector trong Docker qua `compose.test.yml` (`pgvector/pgvector:pg16`). Chỉ dữ liệu phỏng vấn được giả lập; service và DB chạy thật.
- Không chạy HTTP/login, worker, LLM, embedding; không phải E2E. Câu trả lời là tình huống giả lập, dùng nguồn đầu vào từ câu hỏi thu được sau part 3.
- Người chạy: Dat; reference: {'status': 'approved', 'reviewer': 'Dat', 'date': '2026-10-17'}; người duyệt output: Dat.
- Thời gian VN: 2026-10-17T16:43:28.959337+07:00 → 2026-10-17T16:43:38.038715+07:00.

| Chỉ số | Kết quả |
|---|---:|
| Hoàn thành / kế hoạch | 280/280 |
| Contract đạt / đã chạy | 280/280 |
| Lỗi hạ tầng/thực thi | 0 |
| AI / embedding | 0 / 0 |
| Đã duyệt chất lượng / cần duyệt | 160/160 |
| Chất lượng nghiệp vụ đã xác nhận | 38.8% |
| AI hỗ trợ đánh giá — draft | 0/160 |
| Đạt cả 3 tiêu chí theo draft | N/A |

| Kiểm tra | Đạt / Đã đo |
|---|---:|
| answered_questions | 280/280 |
| attribution | 280/280 |
| average_score | 280/280 |
| level1_average | 280/280 |
| level2_average | 280/280 |
| level3_average | 280/280 |
| manager_denied | 280/280 |
| manager_no_mutation | 280/280 |
| notes_saved | 280/280 |
| offer_ready_threshold | 280/280 |
| other_recruiter_denied | 280/280 |
| other_recruiter_no_mutation | 280/280 |
| preserved_questions | 280/280 |
| scores_saved | 280/280 |
| status | 280/280 |
| total_questions | 280/280 |
| total_score | 280/280 |

Request acceptance (positive = cho phép ghi, không phải ứng viên tốt):
```json
{"tp": 200, "fp": 0, "tn": 80, "fn": 0, "evaluated": 280, "precision": 1.0, "recall": 1.0, "f1": 1.0, "accuracy": 1.0}
```

Điểm phỏng vấn: trung bình không trọng số thang 1–5; không dùng trọng số matching. Đạt workflow không chứng minh quyết định tuyển dụng đúng. Chưa có rubric HR chuyên môn đã duyệt thì không kết luận chất lượng nghiệp vụ.

| Chất lượng: Đã xác nhận | Pass | Fail |
|---|---:|---:|
| score_supported | 95 | 65 |
| evidence_complete | 62 | 98 |
| comment_useful | 117 | 43 |
