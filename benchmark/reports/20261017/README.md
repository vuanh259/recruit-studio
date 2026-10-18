# Benchmark 17/10/2026

Báo cáo và bằng chứng của sáu module; người chạy và xác nhận: Dat.
Các file trong `evidence/` là bản sao nguyên trạng từ phiên chạy, không chạy lại AI/DB.
`evidence/manifest.json` ghi đường dẫn nguồn và SHA-256 của từng file để đối chiếu.

| Phần | Báo cáo | Output và metadata |
|---|---|---|
| 1 — Parse JD | [Part1.md](Part1.md) | [evidence/part1/](evidence/part1/) |
| 2 — Parse CV và guardrails | [Part2.md](Part2.md) | [evidence/part2/](evidence/part2/) |
| 3 — Sinh câu hỏi | [Part3.md](Part3.md) | [evidence/part3/](evidence/part3/) |
| 4 — Matching và scoring | [Part4.md](Part4.md) | [evidence/part4/](evidence/part4/) |
| 5 — Chấm phỏng vấn | [Part5.md](Part5.md) | [evidence/part5/](evidence/part5/) |
| 6 — HR review | [Part6.md](Part6.md) | [evidence/part6/](evidence/part6/) |

Bổ sung ngày **18/10/2026** (không thay các kết quả lịch sử trên):

- [Part 5 follow-up](../20261018/followup/BAO_CAO_PART5_part5_followup_20261018.md),
  [Part 6 follow-up](../20261018/followup/BAO_CAO_PART6_part6_followup_20261018.md):
  câu trả lời giả lập bám câu hỏi part 3, Dat đã xác nhận review.
- [Part 7 — E2E HTTP, cache và batch](Part7.md): 4 chế độ trên cùng 10 cặp CV–JD;
  raw output, reference và số đo được lưu kèm tại các đường dẫn `runs/` dẫn trong báo cáo.

Dataset: [MVP40 v3](../../datasets/mvp40_8jd_40cv_v3.json) và
[workflow v3](../../datasets/workflow_v3.json). Hướng dẫn chạy:
[MODULES.md](../../MODULES.md), [WORKFLOWS.md](../../WORKFLOWS.md).
`session.json`/`metadata.json` lưu cấu hình, thời gian và fingerprint code của phiên gốc;
code dùng để trình bày báo cáo có thể được bổ sung sau thời điểm chạy.

CSV review giữ nguyên nhãn pass/fail, nguồn AI hỗ trợ và xác nhận của Dat.
Part 3 giữ cả journal trước/sau retry và 17 câu lịch sử; chỉ 360 câu hiện hành
được tính vào báo cáo. Part 5–6 dùng câu trả lời/quyết định giả lập;
Python chạy trên máy, PostgreSQL + pgvector chạy trong Docker theo `compose.test.yml`.
Kết quả contract không phải độ chính xác tuyển dụng hay chất lượng phỏng vấn thực tế.

Nguồn câu hỏi workflow có 90 câu giữ nguyên và 30 câu chỉnh từ part 3, lưu nguyên bản
trong `provenance`. Cả 120 nguyên bản còn đối chiếu được trong output part 3 hiện hành,
nhưng `question_source.results_sha256` là hash ghi lúc chuẩn bị, không khớp file hiện tại.
Giữ metadata gốc để truy vết; dùng manifest của gói này để kiểm tra các file đính kèm.

Đây là gói đối chiếu kết quả, không phải bản sao toàn bộ thư mục chạy để resume.
Không kèm `.env`, thông tin kết nối DB, file CV gốc, cache hoặc snapshot lặp lại.
CV tái dựng và nguồn tải về vẫn ở `data/` trên máy; cách chuẩn bị được ghi trong MODULES.
Các thư mục `benchmark/runs/` gốc được giữ nguyên trên máy, không thay đổi `.gitignore`.
