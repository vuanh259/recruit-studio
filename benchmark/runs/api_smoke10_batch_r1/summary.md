# HTTP performance — batch

- Nguồn: `benchmark\runs\api_smoke10_full_r2`; người chốt: Dat; chạy UTC: 2026-10-18T06:30:28.249712+00:00. Nguồn median/P95: 27.755499999999998 / 34.7934s, N=10; phạm vi nguồn có thể khác, không tính speed-up trực tiếp.
- 10 ca, model/provider thật, không chỉnh đáp án; phiên chẩn đoán một phần chưa đại diện cả lô.
- Warm: không upload/JD setup; dùng snapshot cũ, matching/giải thích mới. Batch-cache: yêu cầu batch, kiểm chứng skipped.
- Batch: 7 nhóm, lớn nhất 2 CV; các nhóm lần lượt, worker/nhóm ≤3; không phải 10 CV cùng JD.
- Warm đo POST pipeline → GET; batch đo từ gửi batch đến GET từng CV, gồm queue/chờ cả stream. Không đo ACK.
- Setup JD/upload báo riêng. Throughput là số CV hoàn tất / tổng wall xử lý các nhóm, không phải 1 / latency trung bình.

| Chỉ số | Kết quả |
|---|---:|
| Hoàn tất / ghi nhận / kế hoạch | 10 / 10 / 10 |
| Đạt gold và đúng chế độ yêu cầu | 9/10 |
| Chế độ được kiểm chứng / cache hit | 10 / 0 |
| Median / P95 client (s), N=10 | 27.381677500000002 / 32.441636 |
| Wall xử lý / toàn phiên (s) | 193.60989099999998 / 378.413253 |
| Throughput xử lý / toàn phiên gồm setup, pause (CV/phút) | 3.0990152254153176 / 1.5855681460501068 |

Raw output/stages/events và bindings được giữ trong runs/. Chưa đạt gold không bị loại khỏi mẫu số.
Cache miss được ghi và không coi như đo cache thành công; không so tỷ lệ tăng tốc cold/warm như cùng khối lượng công việc.

## Chi tiết xử lý CV (giây)

| Bước | N đo được | Trung bình | Median | P95 |
|---|---:|---:|---:|---:|
| db_begin | 10 | 0.1807 | 0.1853 | 0.1917 |
| extraction_and_local_guard | 10 | 0.0002 | 0.0002 | 0.0004 |
| classification | 10 | 0.0002 | 0.0002 | 0.0004 |
| llm_parse_and_validation | 10 | 13.9366 | 13.6257 | 18.0012 |
| post_parse_security | 10 | 0.0018 | 0.0019 | 0.0031 |
| chunking | 10 | 0.0000 | 0.0000 | 0.0000 |
| embedding | 10 | 0.5585 | 0.3275 | 1.3835 |
| db_persistence | 10 | 0.5587 | 0.5681 | 0.6239 |
| other_seconds | 10 | 0.4211 | 0.4346 | 0.4634 |
| document_total | 10 | 15.6579 | 15.4464 | 19.4484 |
| readiness_storage_and_overhead | 10 | 0.5760 | 0.5875 | 0.6626 |
| total | 10 | 16.2338 | 16.0750 | 20.0590 |

`llm_parse_and_validation` gồm parser/repair/grounding, không chỉ HTTP provider;
`extraction_and_local_guard` có thể dùng cache trích xuất trong process. `other_seconds` gồm lock/kết nối và overhead.
`document_total` là subtotal; `total` gồm cả readiness/storage/overhead ngoài hàm process. Không cộng subtotal hai lần.
Các bước con thuộc thời gian xử lý CV; không cộng P95 của chúng. Thiếu đo là —, không phải 0.
