# Benchmark phần 7 — E2E HTTP sàng lọc CV, cache và batch

- Người chạy/chốt reference: **Dat**; ngày chạy **18/10/2026**. Báo cáo nối tiếp Part 1–6.
- Cùng **10 cặp CV–JD, 7 nhóm JD**, reference đã duyệt trước chạy; backend chấm quy tắc,
  LLM **gpt-6-luna**, embedding **text-embedding-3-small**. HTTP local, xác thực tài khoản và dữ liệu lưu thật của app.
- Phạm vi E2E: tạo/phân tích/xác nhận JD → upload DOCX → parse/guard/chunk/embedding → matching,
  giải thích LLM → đọc screening đã lưu. Warm/cache dùng lại dữ liệu đầu luồng như mô tả bên dưới.
  **Không bao gồm giao diện trình duyệt, sinh câu hỏi, phỏng vấn/scorecard hay quyết định Hiring Manager.**

## 1. Tổng hợp kết quả

Đối chứng là lượt `api_smoke10_full_r2` trước khi bổ sung phép đo cache/batch; ba lượt mới không ghi đè đối chứng.
Mỗi chế độ chạy một lần trên cùng 10 ca; đây không phải 40 ứng viên độc lập.

| Chỉ số | Xử lý mới tuần tự — full_r2 | Snapshot cache — warm_r1 | CV mới theo batch — batch_r1 | Cache kết quả — batch_cache_r1 |
|---|---:|---:|---:|---:|
| Hoàn tất / kế hoạch | **10/10** | **10/10** | **10/10** | **10/10** |
| Đạt toàn bộ điều kiện gold | **9/10 (90%)** | **9/10 (90%)** | **9/10 (90%)** | **9/10 (90%)** |
| Lỗi thực thi / ca sai gold | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 |
| Kiểm chứng đúng chế độ mới | — | 10/10 dùng snapshot | 10/10 parse CV mới | 10/10 `skipped` |
| Median latency từng CV (s) | **27,76** | **9,20** | **27,38** | **1,81** |
| P95 latency từng CV (s), N=10 | **34,79** | **13,94** | **32,44** | **2,94** |
| Chuẩn bị CV ở backend, trung bình (s) | 16,33 | 0,13 | 16,23 | —, không xử lý lại |
| Tổng wall xử lý lô, chưa gồm setup/nghỉ (s) | 283,93 | 97,65 | 193,61 | 14,49 |
| Setup JD/upload cả lô (s) | 175,41 | Không tạo lại | 154,78 | Không tạo lại |
| Wall toàn phiên, gồm setup/nghỉ (s) | 504,69* | 142,68 | 378,41 | 44,51 |
| Throughput xử lý, CV/phút | 2,11 | 6,14 | 3,10 | 41,41 |
| Throughput toàn phiên, gồm setup/nghỉ, CV/phút | 1,19* | 4,21 | 1,59 | 13,48 |

*Wall toàn phiên đối chứng tính từ timestamp bắt đầu đến kết quả cuối; ba lượt mới dùng bộ đếm wall của runner.
Throughput xử lý = số CV hoàn tất / tổng wall xử lý; không lấy nghịch đảo latency trung bình khi có batch.
Các phiên có nghỉ 5 giây giữa ca/nhóm. Không cộng P95 từng bước để tính P95 toàn luồng.

### Phạm vi thời gian và cache

- **Xử lý mới tuần tự:** preflight → upload → pipeline `force=true` → GET; chuẩn bị JD đo riêng.
  P95 toàn ca gồm cả JD là **70,63s**. Force reparse không đồng nghĩa xóa sạch cache trích xuất/SDK/embedding.
- **Warm:** POST pipeline `force=false`, idempotency key mới → GET. Cả 10 ca có
  `cv_snapshot_reparsed=false`; vẫn chấm và tạo giải thích mới, không phải trả nguyên kết quả cũ.
- **Batch:** gom đúng JD và trọng số; xử lý 7 nhóm lần lượt, kích thước **1–2 CV/nhóm**.
  Cấu hình tối đa 3 worker nhưng bộ này chỉ có thể dùng tối đa 2 CV đồng thời.
  Latency từng CV tính từ gửi batch đến GET kết quả của CV đó, gồm queue/chờ stream và đọc kết quả;
  setup JD/upload tách riêng. Có 10 terminal item `completed`, 7 event kết thúc nhóm, không có `skipped`.
- **Batch-cache:** dùng đúng job/application của lượt batch; 10 terminal item `skipped`, không có
  item `running`/`completed`, không khởi chạy lại pipeline chấm. Không có bộ đếm riêng số request provider.

Do khác phạm vi và lượng công việc, không coi các cột là thử nghiệm A/B thuần túy hoặc suy ra hệ số tăng tốc tổng quát.
Đặc biệt, P95 **2,94s** chỉ chứng minh lấy lại kết quả còn mới nhanh, **không chứng minh chấm CV mới dưới 3s**.

## 2. Kết quả từng trường hợp

Định dạng mỗi ô: **điểm / PASS hoặc FAIL / latency giây**. PASS yêu cầu đồng thời đúng kết luận,
khoảng điểm, kỹ năng/tiêu chí đã chốt, giải thích hoàn tất và đúng chế độ đo ở ba lượt mới.
`fit`/`not_fit`/`insufficient_evidence` là mức bằng chứng theo reference, không phải quyết định tuyển dụng.

| Ca / ID | Kỳ vọng | Xử lý mới tuần tự | Warm | Batch mới | Batch-cache |
|---|---|---|---|---|---|
| 01 — `vi-java-r00040-match-format-a` | not_fit | 16,41 / PASS / 34,79 | 16,41 / PASS / 13,94 | 16,41 / PASS / 25,91 | 16,41 / PASS / 1,74 |
| 02 — `en-j_000003-R_008183-match-format-a` | insufficient_evidence | 66,67 / PASS / 24,79 | 66,67 / PASS / 7,33 | 66,67 / PASS / 22,67 | 66,67 / PASS / 2,16 |
| 03 — `en-j_000003-R_007455-mismatch` | not_fit | 26,67 / PASS / 19,31 | 26,67 / PASS / 7,96 | 26,67 / PASS / 23,54 | 26,67 / PASS / 2,94 |
| 04 — `vi-followup-backend-match` | fit | 100,00 / PASS / 32,09 | 100,00 / PASS / 9,55 | 100,00 / PASS / 25,87 | 100,00 / PASS / 1,54 |
| 05 — `en-followup-ai-match` | fit | 100,00 / PASS / 27,73 | 100,00 / PASS / 9,32 | 100,00 / PASS / 28,47 | 100,00 / PASS / 1,69 |
| 06 — `en-followup-ai-mismatch` | not_fit | 36,67 / PASS / 27,17 | 36,67 / PASS / 9,09 | 36,67 / PASS / 29,36 | 36,67 / PASS / 2,48 |
| 07 — `vi-boundary-data-overlap` | fit | 100,00 / PASS / 34,45 | 100,00 / PASS / 10,97 | 100,00 / PASS / 32,44 | 100,00 / PASS / 1,55 |
| 08 — `en-boundary-devops-expired` | fit | 85,00 / PASS / 29,98 | 85,00 / PASS / 8,66 | 85,00 / PASS / 29,27 | 85,00 / PASS / 1,60 |
| 09 — `en-boundary-devops-mismatch` | not_fit | 45,00 / PASS / 25,84 | 45,00 / PASS / 9,01 | 45,00 / PASS / 30,19 | 45,00 / PASS / 2,36 |
| 10 — `vi-data-R_004343-match-format-a` | insufficient_evidence | 0,00 / FAIL / 27,78 | 0,00 / FAIL / 11,81 | 0,00 / FAIL / 26,29 | 0,00 / FAIL / 1,88 |

**Ca 10 vẫn chưa đạt ở cả bốn chế độ:** thực tế `not_fit`, 0 điểm; reference yêu cầu
`insufficient_evidence`, khoảng **2,50–75,36 ±2 điểm**. Ba điều kiện sai được giữ nguyên:
`conclusion`, `score_range`, `criterion:preferred_projects`. Đây là sai lệch nội dung, không phải lỗi HTTP.
Không sửa gold, bỏ ca này hoặc đổi FAIL thành PASS khi tổng hợp. Điểm và kết luận từng ca nhất quán giữa bốn lượt;
cache giữ cả kết quả chưa đúng, không tự cải thiện chất lượng matching.

## 3. Chi tiết thời gian xử lý CV

Đo mới từ **10 CV ở lượt batch**, không hồi suy từ số gộp 16,33s của đối chứng.
Đây là wall time, có thể gồm chờ dịch vụ/retry; không phải CPU time. Giá trị nhỏ trình bày 6 chữ số để tránh hiểu thành 0.

| Công việc | N | Trung bình (s) | P95 (s) |
|---|---:|---:|---:|
| Bắt đầu xử lý / DB | 10 | 0,180700 | 0,191678 |
| Trích xuất + local guard/cache | 10 | 0,000223 | 0,000443 |
| Phân loại CV | 10 | 0,000236 | 0,000441 |
| Parser LLM + repair/validation/grounding | 10 | **13,936594** | **18,001217** |
| Kiểm tra bảo mật sau parse | 10 | 0,001782 | 0,003122 |
| Chia chunk | 10 | 0,000015 | 0,000026 |
| Embedding chunk | 10 | 0,558544 | 1,383510 |
| Lưu snapshot/chunk/vector vào DB | 10 | 0,558655 | 0,623865 |
| Lock/kết nối/overhead trong hàm xử lý | 10 | 0,421114 | 0,463358 |
| Kiểm tra readiness/storage/overhead ngoài hàm | 10 | 0,575982 | 0,662605 |
| **Tổng chuẩn bị CV** | **10** | **16,233845** | **20,059008** |

Parser/validation chiếm khoảng **85,85% trung bình thời gian chuẩn bị CV** ở lượt batch này.
Đây không phải tỷ lệ trên toàn bộ E2E. Trích xuất nhanh vì có cache dùng lại giữa preflight/upload/pipeline;
không diễn giải thành tốc độ đọc một file PDF/DOCX bất kỳ lần đầu.
Warm không parse lại; batch-cache không chạy chuẩn bị CV, nên không điền 0 cho các bước không được đo.
P95 các bước không cộng được thành P95 tổng; subtotal `document_total` không được cộng lần nữa.

## 4. Thời gian chạy và nguồn đối chiếu

| Lượt | Thời gian Việt Nam, 18/10/2026 | Raw output / cấu hình / kết quả |
|---|---|---|
| Đối chứng `api_smoke10_full_r2` | 12:38:52 → 12:47:17 | [Raw](../../runs/api_smoke10_full_r2/raw_outputs.jsonl), [metadata](../../runs/api_smoke10_full_r2/metadata.json), [summary](../../runs/api_smoke10_full_r2/summary.json) |
| `api_smoke10_warm_r1` | 13:27:19 → 13:29:42 | [Raw](../../runs/api_smoke10_warm_r1/raw_outputs.jsonl), [metadata](../../runs/api_smoke10_warm_r1/metadata.json), [summary](../../runs/api_smoke10_warm_r1/summary.json) |
| `api_smoke10_batch_r1` | 13:30:28 → 13:36:46 | [Raw](../../runs/api_smoke10_batch_r1/raw_outputs.jsonl), [metadata](../../runs/api_smoke10_batch_r1/metadata.json), [summary](../../runs/api_smoke10_batch_r1/summary.json), [events](../../runs/api_smoke10_batch_r1/batch_events.jsonl) |
| `api_smoke10_batch_cache_r1` | 13:37:22 → 13:38:06 | [Raw](../../runs/api_smoke10_batch_cache_r1/raw_outputs.jsonl), [metadata](../../runs/api_smoke10_batch_cache_r1/metadata.json), [summary](../../runs/api_smoke10_batch_cache_r1/summary.json), [events](../../runs/api_smoke10_batch_cache_r1/batch_events.jsonl) |

- Reference: [api_smoke10.json](../../datasets/api_smoke10.json), người duyệt Dat ngày 18/10/2026;
  SHA-256 gốc: `2bc32840efceb077765ba36185e3cbdb120cb053aa407ca47e159e034db9bcaa`.
  Bốn snapshot reference có cùng nội dung; hash file nguồn trong metadata ba lượt mới đều đối chiếu khớp.
- Protocol/phạm vi đo: [API_EVALUATION.md](../../API_EVALUATION.md). Các raw log được giữ nguyên tại `runs/`;
  báo cáo này không sao chép evidence vào gói Part 1–6 và không đổi manifest của gói cũ.
- **Kết luận:** luồng sàng lọc HTTP hoàn tất 100%, đạt gold 90% trên mẫu phát triển này;
  P95 xử lý CV mới tuần tự **34,79s**, warm **13,94s**, batch mới **32,44s**, cache kết quả **2,94s**.
  Đối chứng đạt mức nội bộ đã chốt (≥70% ca pass, ≥90% hoàn tất, P95 CV ≤40s), chưa đạt target gốc CV mới <3s.
  Mẫu nhỏ đã dùng trong phát triển, không phải holdout độc lập; chưa chứng minh tải lớn, OCR/PDF thật,
  UX trình duyệt hoặc toàn bộ quy trình tuyển dụng.
