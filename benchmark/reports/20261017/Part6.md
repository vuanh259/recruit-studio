# Benchmark phần 6 — workflow

- Đánh giá nghiệp vụ: Codex hỗ trợ đối chiếu bằng chứng; Dat xác nhận các nhãn pass/fail ngày 17/10/2026 trong phiên chat. Giữ nguyên ghi chú nguồn AI hỗ trợ trong CSV.
- Tỷ lệ chất lượng dưới đây đo mức có căn cứ của quyết định/lý do trên tình huống giả lập, gồm cả ca cố ý thiếu bằng chứng; không phải accuracy của app hay năng lực HR. Xác nhận không đổi nhãn fail thành pass, không đổi điểm, raw output hoặc reference.

- Chấm: scorecard phỏng vấn (5) hoặc HR review/phân quyền/audit/thông báo (6).
- Cách: hàm nghiệp vụ + dependency quyền thật + SQL view trên PostgreSQL test; rollback toàn bộ.
- Môi trường: Python benchmark chạy trên máy, kết nối PostgreSQL 16 + pgvector trong Docker qua `compose.test.yml` (`pgvector/pgvector:pg16`). Chỉ dữ liệu phỏng vấn/quyết định HR được giả lập; service và DB chạy thật.
- Không chạy HTTP/login, worker, LLM, embedding; không phải E2E. Câu trả lời là tình huống giả lập.
- Người chạy: Dat; reference: {'status': 'approved', 'reviewer': 'Dat', 'date': '2026-10-17'}; người duyệt output: Dat.
- Thời gian VN: 2026-10-17T16:43:51.861383+07:00 → 2026-10-17T16:44:12.420507+07:00.

| Chỉ số | Kết quả |
|---|---:|
| Hoàn thành / kế hoạch | 400/400 |
| Contract đạt / đã chạy | 400/400 |
| Lỗi hạ tầng/thực thi | 0 |
| AI / embedding | 0 / 0 |
| Đã duyệt chất lượng / cần duyệt | 160/160 |
| Chất lượng nghiệp vụ đã xác nhận | 60.0% |
| AI hỗ trợ đánh giá — draft | 0/160 |
| Đạt cả 3 tiêu chí theo draft | N/A |

| Kiểm tra | Đạt / Đã đo |
|---|---:|
| audit_content | 160/160 |
| audit_count | 160/160 |
| decision | 160/160 |
| delivery | 400/400 |
| feedback_idempotent | 120/120 |
| feedback_recipient_scope | 120/120 |
| no_unauthorized_mutation | 240/240 |
| notes_saved | 160/160 |
| notification_recipients | 160/160 |
| recruiter_status | 160/160 |
| status | 400/400 |

Request acceptance (positive = cho phép ghi, không phải ứng viên tốt):
```json
{"tp": 160, "fp": 0, "tn": 240, "fn": 0, "evaluated": 400, "precision": 1.0, "recall": 1.0, "f1": 1.0, "accuracy": 1.0}
```

Điểm phỏng vấn: trung bình không trọng số thang 1–5; không dùng trọng số matching. Đạt workflow không chứng minh quyết định tuyển dụng đúng. Chưa có rubric HR chuyên môn đã duyệt thì không kết luận chất lượng nghiệp vụ.

| Chất lượng: Đã xác nhận | Pass | Fail |
|---|---:|---:|
| decision_supported | 96 | 64 |
| reason_grounded | 96 | 64 |
| followup_clear | 160 | 0 |
