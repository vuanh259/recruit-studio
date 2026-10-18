# Evaluation Report

> Báo cáo đánh giá chất lượng sản phẩm theo tiêu chí BTC.

---

## 1. Metrics

Kết quả HireBrief phần 1–4 và regression tự động ngày **17/10/2026**, mốc code `5f39899`.
Bổ sung follow-up phần 5–6, coverage backend/frontend và 10 phản hồi người dùng ngày **18/10/2026**;
người chạy và xác nhận benchmark: Dat. HTTP sàng lọc ngày 18/10 đã chạy **4 lượt × 10 ca = 40 lượt kiểm tra**
trên cùng **10 cặp CV–JD**, gồm xử lý mới tuần tự, warm, batch và batch-cache;
không đồng nghĩa đã đánh giá lại toàn bộ code main mới hơn hay toàn bộ quy trình tuyển dụng.

| Metric | Target | Actual | Status |
|--------|--------|--------|--------|
| Response accuracy | >80% | **9/10 (90%) ở cả 4 lượt**; tổng **36/40** lượt kiểm tra đạt gold trên cùng 10 cặp CV–JD | Đạt ở cả 4 chế độ |
| Response latency | P95: CV mới ≤40s; warm ≤15s; cache kết quả ≤5s | **34,79s / 13,94s / 2,94s**, theo thứ tự tương ứng | Đạt trên mẫu đo |
| User satisfaction | >3.5/5 | **4,0/5**, trung bình 10 phản hồi (theo thang 1–5 của báo cáo) | Đạt |
| Test coverage | >60%; FE ≥80% dòng/statement | Backend: **85,21%** dòng, **75,98%** nhánh; FE: **90,49%** dòng, **85,86%** statement | Đạt theo phạm vi đo |

Các chỉ số module không thay thế accuracy/latency E2E; số test pass không phải coverage.

### Chỉ số chất lượng và hiệu năng sàng lọc

Mốc theo dõi MVP/pilot cho các lượt tiếp theo, đối chiếu với số đo hiện có; không thay đổi gold
hay điều kiện pass/fail đã chốt trước các lượt chạy. HTTP thật trên backend local,
`gpt-6-luna` + `text-embedding-3-small`. **4 lượt chạy**, mỗi chế độ chạy một lần trên cùng 10 ca:
xử lý mới tuần tự → warm → batch → batch-cache. **40/40 lượt kiểm tra hoàn tất, không lỗi thực thi**;
**36/40 đạt gold**, cùng một ca chưa đạt ở cả 4 chế độ.

| Chỉ số | Mục tiêu | Kết quả hiện có | Đánh giá |
|---|---|---|---|
| Chất lượng matching và xử lý thiếu bằng chứng | ≥90% ca đạt toàn bộ gold; ≥90% ca thiếu bằng chứng được nhận diện đúng | Mỗi lượt: **9/10 (90%)** đạt gold, đúng **1/2 (50%)** ca thiếu bằng chứng; nhất quán qua **4 lượt** | Đạt một phần |
| P95 thời gian có kết quả | CV mới ≤40s; chấm lại dùng snapshot (warm) ≤15s; lấy lại kết quả còn mới (cache) ≤5s | Lần lượt **34,79s / 13,94s / 2,94s**; mỗi chế độ N=10 | Đạt trên mẫu đo |
| Hiệu quả xử lý batch | Hoàn tất lô **10 CV / 7 nhóm JD ≤7 phút**, không mất hồ sơ | **10/10** hoàn tất, không lỗi thực thi; **6 phút 18,41s** toàn phiên, **1,59 CV/phút**, gồm setup/nghỉ | Đạt trên lô hiện tại |

Warm vẫn tính matching và gọi LLM giải thích mới. Cache kết quả đo cả kiểm tra độ mới/chờ batch
và đọc kết quả, không chạy lại pipeline chấm. Latency CV mới không gồm chuẩn bị JD;
P95 toàn ca có JD là **70,63s**. `force=true` buộc parse lại nhưng không xóa mọi cache trong process.
Batch gồm 7 nhóm chạy lần lượt, mỗi nhóm 1–2 CV; chưa chứng minh hiệu năng lô lớn.

Đây là 4 chế độ trên **10 cặp dữ liệu duy nhất**, không phải 40 mẫu độc lập hay 4 lần chấm LLM mới:
lượt batch-cache chỉ kiểm tra và lấy lại kết quả đã lưu. Không phải holdout độc lập hay phép đo
toàn bộ quy trình tuyển dụng. Chi tiết từng ca,
breakdown xử lý CV và phạm vi đo: [Part 7 — E2E HTTP, cache và batch](../../benchmark/reports/20261017/Part7.md).

## 2. Test Results

### Unit Tests

Giữ kết quả backend/Ruff ngày 17/10; bổ sung test frontend, build và coverage ngày 18/10 bên dưới.
Không chạy lại benchmark AI để cập nhật báo cáo.

```
# Backend regression offline (gồm tests/ và benchmark/tests/)
python -m pytest -q -m 'not live and not live_ai and not live_db and not live_evaluation'
1631 passed, 64 skipped, 15 deselected, 1 warning in 47.82s

python -m ruff check src tests benchmark
All checks passed!

# Frontend chạy lại ngày 18/10, trong frontend/
npm test
# tests 73
# pass 73
# fail 0

npm run test:session
# tests 5
# pass 5
# fail 0

npm run test:coverage
# Test Files 15 passed (15)
# Tests 154 passed (154)
# Duration 11.37s

npm run build
built in 11.00s
```

Backend offline không gọi AI/DB thật, có cảnh báo deprecation Starlette/AnyIO.
Frontend local dùng Node 20.20.2/npm 10.8.2; CI/Docker dùng Node 22.
Đây là regression tự động và build, không phải nghiệm thu giao diện hay production.

Đo lại coverage ngày **18/10/2026**, có tính cả file chưa được thực thi, không gồm file test:

| Phạm vi | Line coverage | Branch coverage |
|---|---:|---:|
| Backend `src/`, 98 file Python | **85,21%** (7.320/8.591) | **75,98%** (1.854/2.440) |
| Frontend `src/`, 65 file JS/JSX | **90,49%** (2.047/2.262) | **74,00%** (2.463/3.328) |

Backend chạy pytest-cov/Coverage.py 7.16.2 với `--cov=src --cov-branch`:
**1.699 passed, 64 skipped, 15 deselected**, 1 cảnh báo deprecation, 44,60s.
Coverage gộp dòng và nhánh là **83,17%**, không nhầm với riêng branch coverage.
Nguồn: [coverage backend](backend-coverage.json), [kết quả test backend](backend-tests.xml).
Lượt đo chỉ dòng trước đó được giữ tại [coverage.json](coverage.json).

Frontend chạy Vitest 4.1.12, Testing Library và jsdom; V8 coverage ánh xạ trực tiếp về source JS/JSX.
Đủ **65/65 file** trong `src/`, kể cả file chưa nạp, chỉ loại file test; không thu hẹp phạm vi để đạt ngưỡng.
**154 test React/service mới**, cộng **73 test Node và 5 test session cũ**, đều pass.
Statement coverage **85,86%** (2.825/3.290), function coverage **82,58%** (920/1.114).
Mục tiêu FE ≥80% áp dụng cho dòng và statement; branch **74,00%**, chưa đạt 80% nếu xét riêng nhánh.
Cấu hình và CI sẽ thất bại nếu line hoặc statement coverage thấp hơn 80%.

Các ca gồm chọn JD/cuộn menu, thêm CV tại bước 3, sàng lọc mới/cũ, retry quota, chống chấm trùng,
injection warning, bằng chứng, phỏng vấn, chuyển hồ sơ, HM review, phiên đăng nhập và analytics có đồng ý.
API/network được giả lập, không gọi AI; đây là kiểm thử component/logic, chưa phải E2E trình duyệt hay CSS.
Nguồn: [coverage React](frontend-react-coverage/coverage-summary.json),
[chi tiết từng file](frontend-react-coverage/coverage-final.json), [kết quả 154 test](frontend-react-tests.json).

Lượt đo c8 trước đó được giữ tại [coverage cũ](frontend-coverage/coverage-summary.json)
và [kết quả Node test](frontend-tests.tap). Cách quy đổi dòng/nhánh khác bộ đo JSX hiện tại,
không so sánh trực tiếp hai tỷ lệ như cùng một phép đo. Không lấy trung bình coverage backend và frontend.

### Integration Tests

```
MVP40 v3: 8 JD, 40 cặp CV-JD; các lượt lặp không phải ứng viên độc lập.
1. Parse JD: 24/24; F1 kỹ năng 95,3%; kèm điều kiện 88,6%; toàn bộ đơn vị nghiệp vụ 75,9%.
2. Parse CV/guardrails: contract 144/144; F1 thông tin CV 96,2%;
   chặn đúng 21/21, chặn nhầm 0/123; quarantine 0 điểm/0 AI: 12/12.
3. Sinh câu hỏi: rule 120/120; 116/120 bộ hoàn toàn LLM, còn 4 câu fallback;
   258/360 câu (71,7%) đạt đủ 4 tiêu chí nội dung.
4. Matching: contract 120/120; accuracy/F1 kỹ năng 100%;
   MAE 0,00 trên 18 điểm chuẩn; 102 kết quả còn lại nằm trong khoảng tham chiếu.
5. Recruiter scorecard (follow-up 18/10): 280/280 kiểm tra kỹ thuật;
   điểm/nhận xét giả lập đủ cả 3 tiêu chí review: 111/160 (69,4%).
6. HR Manager review (follow-up 18/10): 400/400 kiểm tra kỹ thuật;
   quyết định/lý do giả lập đủ cả 3 tiêu chí review: 150/160 (93,8%).

Lịch sử MVP40 V2 ngày 15/10 (không gộp với v3):
360/360 lượt hoàn thành = 40 cặp x 3 phương pháp x 3 lần;
352 output hợp lệ, 8 lỗi; riêng pipeline sản phẩm 120/120 output hợp lệ.
```

Part 1–3 gọi LLM thật; part 4 dùng dữ liệu cấu trúc cố định và embedding, không
parse lại. Part 4 có 81 nhãn âm, 39 unknown ở ngưỡng Fit Score ≥70, chưa có nhãn
dương để kết luận recall tìm ứng viên phù hợp.

Part 5–6 chạy service/SQL thật trên PostgreSQL + pgvector trong Docker, Python trên
máy và rollback dữ liệu. Câu trả lời/điểm/quyết định là giả lập, không gọi AI;
tỷ lệ review đo mức có căn cứ của dữ liệu giả lập, không phải accuracy của app.
Follow-up dùng câu hỏi output phần 3; Dat đã xác nhận đủ 160/160 dòng review mỗi phần.
Review nội dung có AI hỗ trợ và Dat xác nhận, không phải chuyên gia độc lập.
Riêng Part 5–6 chưa kiểm thử E2E HTTP/login, giao diện, worker hay quyết định tuyển dụng thực tế.

Nguồn: [sáu báo cáo và JSON/CSV ngày 17/10](../../benchmark/reports/20261017/README.md),
[manifest SHA-256](../../benchmark/reports/20261017/evidence/manifest.json),
[part 5 follow-up 18/10](../../benchmark/reports/20261018/followup/BAO_CAO_PART5_part5_followup_20261018.md),
[part 6 follow-up 18/10](../../benchmark/reports/20261018/followup/BAO_CAO_PART6_part6_followup_20261018.md),
[báo cáo V2 360 lượt](../../benchmark/BAO_CAO_BENCHMARK_MVP40_V2_20261015.md).

## 3. User Feedback

Nguồn: [bảng phản hồi người dùng](https://docs.google.com/spreadsheets/d/1ikAPsb_TzRZrD2iEwgdeKTWejHPGKZzOGk6__8_Agns/edit?gid=0), đồng bộ bản cập nhật ngày **18/10/2026**.
Nội dung dưới đây được tóm tắt; mã User theo thứ tự dòng, không công khai họ tên.

| User | Feedback | Rating |
|------|----------|--------|
| User 1 | Tách yêu cầu JD khá tốt, tiết kiệm thời gian; còn bỏ sót yêu cầu nhỏ. | 4 |
| User 2 | Lọc nhiều CV tiện; CV dạng bảng đôi khi bị đọc sai kinh nghiệm. | 3 |
| User 3 | Câu hỏi bám sát kinh nghiệm CV, giúp giảm thời gian tự chuẩn bị câu hỏi. | 5 |
| User 4 | Matching hỗ trợ lọc nhanh; kỹ năng tương đương có lúc bị chấm thấp. | 3 |
| User 5 | Kiểm tra file đầu vào hữu ích; cần giải thích rõ nguyên nhân lỗi. | 4 |
| User 6 | Chuyển hồ sơ thuận tiện; muốn bổ sung ghi chú lý do đề xuất/loại. | 4 |
| User 7 | Phân nhóm kỹ năng hữu ích; chưa nhận đúng một số viết tắt/tên tương đương. | 4 |
| User 8 | Sàng lọc tiết kiệm thời gian; điểm, kỹ năng và giao diện dễ theo dõi, đáp ứng nhu cầu. | 5 |
| User 9 | Tổng hợp điểm phỏng vấn hữu ích; cần rubric cụ thể để chấm nhất quán. | 4 |
| User 10 | Luồng thao tác dễ dùng; kết quả đôi lúc chưa sát thực tế, vẫn cần rà soát thủ công. | 4 |

Tổng điểm **40 từ 10 phản hồi**, trung bình **4,0/5**; 2 lượt chấm 5, 6 lượt chấm 4, 2 lượt chấm 3.
Đây là phản hồi ban đầu, chưa xác minh vai trò HR hoặc tính đại diện của mẫu;
không dùng ý kiến này thay cho phép đo accuracy/latency hay kết luận tính năng chưa tồn tại.

## 4. Demo Results

- Ngày kiểm tra kỹ thuật gần nhất: **18/10/2026**.
- URL chính thức: **https://c4-app-104.onrender.com/**.
- URL backup: **https://recruit-studio-1.onrender.com/**.
- Video demo: [Demo_Project.mp4, 3 phút](https://drive.google.com/file/d/1Vzb-zsfsRHuBOFR3gpQENfUVDdMD0tqb/view).
- Phạm vi và kết quả kiểm tra lại: [biên bản nghiệm thu kỹ thuật](../../docs/submission/VERIFICATION_20261018.md).
- 10 phản hồi người dùng được thống kê riêng ở mục 3; không suy ra đây là số người tham dự một buổi demo.
- Chưa có biên bản Demo Day để công bố ngày tổ chức, số người tham gia hoặc kết quả chấm của BTC. Kiểm tra kỹ thuật không được ghi thành buổi demo có người tham dự.
- Vấn đề vận hành đã xác định: Render Free có cold start; các lượt keep-alive GitHub thực tế cách nhau nhiều giờ, không bảo đảm web luôn thức. Hướng xử lý tại [runbook](../../docs/deployment.md#render-free-và-lịch-keep-alive).

## 5. Action Items

- [x] Chuẩn bị lại câu trả lời theo output phần 3, chạy follow-up phần 5–6 và Dat xác nhận review ngày 18/10/2026.
- [x] Hoàn tất 4 lượt HTTP sàng lọc (40 lượt kiểm tra): tuần tự, warm, batch, batch-cache; tổng hợp latency, throughput và breakdown xử lý CV tại Part 7.
- [x] Tổng hợp 10 phản hồi người dùng và điểm đánh giá ngày 18/10/2026.
- [x] Đo coverage backend/frontend, bổ sung test React/jsdom; FE dòng/statement đạt ≥80%, có kiểm tra ngưỡng trong CI.
- [ ] Hoàn thiện parser JD, xử lý 4 trường hợp fallback sinh câu hỏi và ca thiếu bằng chứng chưa đạt ở Part 7.
- [ ] Bổ sung tập kiểm chứng độc lập và kiểm thử E2E HTTP/giao diện cho phỏng vấn, quyết định Hiring Manager.
- [ ] Ưu tiên CV dạng bảng, alias/viết tắt kỹ năng, giải thích điểm/lỗi và rubric phỏng vấn theo feedback.
- [x] Bổ sung kết quả kiểm tra kỹ thuật, video và giới hạn của hồ sơ demo; biên bản Demo Day cập nhật khi có sự kiện thực tế.

