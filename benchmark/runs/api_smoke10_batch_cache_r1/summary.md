# HTTP performance — batch-cache

- Nguồn: `benchmark\runs\api_smoke10_batch_r1`; người chốt: Dat; chạy UTC: 2026-10-18T06:37:22.098997+00:00. Nguồn median/P95: 27.381677500000002 / 32.441636s, N=10; phạm vi nguồn có thể khác, không tính speed-up trực tiếp.
- 10 ca, model/provider thật, không chỉnh đáp án; phiên chẩn đoán một phần chưa đại diện cả lô.
- Warm: không upload/JD setup; dùng snapshot cũ, matching/giải thích mới. Batch-cache: yêu cầu batch, kiểm chứng skipped.
- Batch: 7 nhóm, lớn nhất 2 CV; các nhóm lần lượt, worker/nhóm ≤3; không phải 10 CV cùng JD.
- Warm đo POST pipeline → GET; batch đo từ gửi batch đến GET từng CV, gồm queue/chờ cả stream. Không đo ACK.
- Setup JD/upload báo riêng. Throughput là số CV hoàn tất / tổng wall xử lý các nhóm, không phải 1 / latency trung bình.

| Chỉ số | Kết quả |
|---|---:|
| Hoàn tất / ghi nhận / kế hoạch | 10 / 10 / 10 |
| Đạt gold và đúng chế độ yêu cầu | 9/10 |
| Chế độ được kiểm chứng / cache hit | 10 / 10 |
| Median / P95 client (s), N=10 | 1.8117165000000002 / 2.942265 |
| Wall xử lý / toàn phiên (s) | 14.490121 / 44.51076 |
| Throughput xử lý / toàn phiên gồm setup, pause (CV/phút) | 41.40752171772755 / 13.479886661112953 |

Raw output/stages/events và bindings được giữ trong runs/. Chưa đạt gold không bị loại khỏi mẫu số.
Cache miss được ghi và không coi như đo cache thành công; không so tỷ lệ tăng tốc cold/warm như cùng khối lượng công việc.

## Chi tiết xử lý CV (giây)

| Bước | N đo được | Trung bình | Median | P95 |
|---|---:|---:|---:|---:|
| db_begin | 0 | — | — | — |
| extraction_and_local_guard | 0 | — | — | — |
| classification | 0 | — | — | — |
| llm_parse_and_validation | 0 | — | — | — |
| post_parse_security | 0 | — | — | — |
| chunking | 0 | — | — | — |
| embedding | 0 | — | — | — |
| db_persistence | 0 | — | — | — |
| other_seconds | 0 | — | — | — |
| document_total | 0 | — | — | — |
| readiness_storage_and_overhead | 0 | — | — | — |
| total | 0 | — | — | — |

`llm_parse_and_validation` gồm parser/repair/grounding, không chỉ HTTP provider;
`extraction_and_local_guard` có thể dùng cache trích xuất trong process. `other_seconds` gồm lock/kết nối và overhead.
`document_total` là subtotal; `total` gồm cả readiness/storage/overhead ngoài hàm process. Không cộng subtotal hai lần.
Các bước con thuộc thời gian xử lý CV; không cộng P95 của chúng. Thiếu đo là —, không phải 0.
