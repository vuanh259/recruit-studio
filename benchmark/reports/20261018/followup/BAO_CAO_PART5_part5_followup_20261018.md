# Benchmark phần 5 — workflow

- Chấm: scorecard phỏng vấn.
- Cách: hàm nghiệp vụ + dependency quyền thật + SQL view trên PostgreSQL test; rollback toàn bộ.
- Không chạy HTTP/login, worker, LLM, embedding; không phải E2E.
- Người chạy: Dat; reference: {'status': 'approved', 'reviewer': 'Dat', 'date': '18-10-2026'}; người duyệt output: Dat.
- Thời gian VN: 2026-10-18T08:43:38.569684+07:00 → 2026-10-18T08:43:48.885621+07:00.

| Chỉ số | Kết quả |
|---|---:|
| Hoàn thành / kế hoạch | 280/280 |
| Contract đạt / đã chạy | 280/280 |
| Lỗi hạ tầng/thực thi | 0 |
| AI / embedding | 0 / 0 |
| Đã duyệt chất lượng / cần duyệt | 160/160 |
| Chất lượng nghiệp vụ đã xác nhận | 69.4% |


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

Bảng trên theo dõi các chỉ số:
| Trường hợp | Mô tả |
| --- | --- |
| `strong` | Chấm đủ 3 câu: 5–5–5 |
| `mixed` | Điểm hỗn hợp: 5–3–1 |
| `weak` | Điểm thấp: 1–1–1 |
| `partial` | Chỉ chấm 1 câu, 2 câu chưa chấm |
| `empty` | Chưa chấm câu nào |
| `invalid_zero` | Nhập 0 điểm, hệ thống phải từ chối |
| `invalid_six` | Nhập 6 điểm, hệ thống phải từ chối |

Có 7 trường, 40 CV, tương ứng 280 trường hợp. Trong đó, chỉ có 4 trường đầu là tầng nghiệp vụ cần đánh giá. 3 trường còn lại thuộc tầng thuần kỹ thuật.

Chấm nghiệp vụ, các trường sau được theo dõi:

| Trường hợp | Diễn giải |
| --- | --- |
| `score_supported` | Điểm số có bằng chứng hỗ trợ. |
| `evidence_complete` | Bằng chứng đầy đủ. |
| `comment_useful` | Nhận xét hữu ích, rõ ràng. |

Request acceptance (positive = cho phép ghi, không phải ứng viên tốt):
```json
{"tp": 200, "fp": 0, "tn": 80, "fn": 0, "evaluated": 280, "precision": 1.0, "recall": 1.0, "f1": 1.0, "accuracy": 1.0}
```

Điểm phỏng vấn: trung bình không trọng số thang 1–5; không dùng trọng số matching. Đạt workflow không chứng minh quyết định tuyển dụng đúng.

| Chất lượng: Đã xác nhận | Pass | Fail |
|---|---:|---:|
| score_supported | 151 | 9 |
| evidence_complete | 111 | 49 |
| comment_useful | 151 | 9 |

Có: **111/160** dòng đạt cả 3 tiêu chí, tỉ lệ **69.4%**.
