# Benchmark phần 6 — workflow

- Chấm: HR review/phân quyền/audit/thông báo.
- Cách: hàm nghiệp vụ + dependency quyền thật + SQL view trên PostgreSQL test; rollback toàn bộ.
- Không chạy HTTP/login, worker, LLM, embedding; không phải E2E.
- Người chạy: Dat; reference: {'status': 'approved', 'reviewer': 'Dat', 'date': '18-10-2026'}; người duyệt output: Dat.
- Thời gian VN: 2026-10-18T08:43:59.434244+07:00 → 2026-10-18T08:44:22.125396+07:00.

| Chỉ số | Kết quả |
|---|---:|
| Hoàn thành / kế hoạch | 400/400 |
| Contract đạt / đã chạy | 400/400 |
| Lỗi hạ tầng/thực thi | 0 |
| AI / embedding | 0 / 0 |
| Đã duyệt chất lượng / cần duyệt | 160/160 |
| Chất lượng nghiệp vụ đã xác nhận | 93.8% |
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

Phần này chấm các nội dung:

| Tình huống | Hành vi mong đợi |
| --- | --- |
| `accept` | Manager đúng người nhận chấp thuận. |
| `reject` | Manager từ chối, có lý do hợp lệ. |
| `pending` | Manager để trạng thái chờ. |
| `not_forwarded` | Chưa chuyển hồ sơ → không được review. |
| `wrong_manager` | Manager khác → không được review. |
| `recruiter_denied` | Recruiter không được quyết định thay manager. |
| `admin` | Admin thao tác theo quyền hiện có. |
| `reject_without_reason` | Từ chối nhưng thiếu lý do → bị chặn. |
| `unconfirmed_reason` | Lý do chưa xác nhận → bị chặn. |
| `legacy_reason` | Lý do dạng cũ không còn hợp lệ → bị chặn. |

Có 10 trường, 40 CV, tương ứng 400 trường hợp. Trong đó, 4 trường đầu là nghiệp vụ, 7 trường sau kiểm tra kỹ thuật.

Các trường nghiệp vụ theo dõi:

| Trường hợp | Diễn giải |
| --- | --- |
| `decision_supported` | Quyết định có căn cứ. |
| `reason_grounded` | Lý do dựa trên bằng chứng thực tế. |
| `followup_clear` | Hướng xử lý tiếp theo rõ ràng. |

Request acceptance (positive = cho phép ghi, không phải ứng viên tốt):
```json
{"tp": 160, "fp": 0, "tn": 240, "fn": 0, "evaluated": 400, "precision": 1.0, "recall": 1.0, "f1": 1.0, "accuracy": 1.0}
```

Điểm phỏng vấn: trung bình không trọng số thang 1–5; không dùng trọng số matching. Đạt workflow không chứng minh quyết định tuyển dụng đúng.

| Chất lượng: Đã xác nhận | Pass | Fail |
|---|---:|---:|
| decision_supported | 150 | 10 |
| reason_grounded | 150 | 10 |
| followup_clear | 160 | 0 |

Có: **150/160** dòng đạt yêu cầu, tương ứng: **93.8%**.
