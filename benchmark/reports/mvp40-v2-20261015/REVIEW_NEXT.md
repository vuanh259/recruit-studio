# Duyệt output MVP40 v2 — bước sau audit ngày 15/10/2026

Báo cáo chính: [BAO_CAO_BENCHMARK_MVP40_V2_20261015.md](../../BAO_CAO_BENCHMARK_MVP40_V2_20261015.md).

## Đã làm xong

- Kiểm tra đủ 360 tuple, không thiếu/trùng; đối chiếu hash dataset/source, snapshot/JSON/JSONL/CSV.
- Kiểm tra lại schema, tính lại metric từng lượt và summary; tất cả khớp.
- Tách MAE điểm cụ thể, tính tương thích khoảng điểm, coverage kỹ năng và lỗi.
- So sánh skill-name/years của parsed CV/JD với structured gold; khoanh vùng policy/parse/scoring.
- Tạo bản review mới, không đụng vào kết quả gốc và không gọi API.

## Chưa thể tự xác nhận thay người duyệt

2635 dòng evidence và 1048 dòng narrative đều chưa có nhãn đánh giá ngữ nghĩa. Các mục này cần người duyệt thật; không tick thay, không ghi chúng là đã pass. Việc Dat đã duyệt reference trước khi chạy không phê duyệt output AI sau khi chạy.

Mở bản review tại:
`benchmark/runs/mvp40_v2_gemini_two_projects_review_20261015/`

- `review_context.md`: CV/JD nguồn.
- `raw_outputs.json`: output, parsed_cv và parsed_jd.
- `evidence_review.csv`: điền `supports_claim` bằng `true`/`false`; dùng `reviewer_notes` ghi người duyệt, ngày và lý do. Để trống nếu chưa đủ cơ sở.
- `narrative_review.csv`: điền `grounded`, `relevant`, `useful` bằng `true`/`false`; ghi chú nguồn/lý do. Grounded khác việc quote chỉ xuất hiện trong nguồn.

## Thứ tự ưu tiên

1. `en-j_000003-R_007527-match`: gold 100, actual 66,67; kiểm tra role/years chỉ ở summary và domain có phải must-have.
2. Cặp `en-j_000003-R_008183-match-format-a/b`: dữ kiện giống nhau, role bị đưa vào work entry khác nhau; không bịa employment để làm bằng nhau.
3. `en-j_000029-R_003594-match`: criterion kinh nghiệm có/mất làm tổng 64 → 42,67 dù skill score không đổi.
4. `vi-qa-r00278-match`, `vi-qa-r00962-match`, `vi-qa-r00118-mismatch`: rà atomic skills, alias Automation test/Automation Testing, domain/ngôn ngữ và education. Negative đúng không có nghĩa điểm đúng.
5. `vi-data-R_004984-hard-neighbor`: rà OR alternatives, preferred inventory, education unknown; không thay unknown bằng điểm tự đoán.
6. `en-j_000025-R_005403-match`, `en-j_000033-R_001893-match`: false negative lặp đủ ba lượt; xác nhận khác biệt gold/engine.
7. 8 output LLM-only lỗi: xem error details trong `report.json`; giữ nguyên. Có 7 case ảnh hưởng, không tự retry để chọn output đẹp.
8. Rà các case còn lại. Review ưu tiên là một mẫu, không tự coi toàn bộ output đã duyệt khi mới đọc vài case.

## Tổng hợp sau khi người duyệt điền CSV

Chạy tại `D:\AI\P104`:

```powershell
.\.venv\Scripts\python.exe -m benchmark.review benchmark/runs/mvp40_v2_gemini_two_projects_review_20261015
```

Lệnh chỉ tổng hợp offline, tạo `human_review_summary.json` và cập nhật readiness **trong bản review mới**, không gọi LLM. CSV gốc không bị chạm. Dù review đầy đủ output hợp lệ, readiness vẫn có thể ghi thiếu mục ở 8 output lỗi; không giả lập nội dung để làm report xanh.

Báo cáo chính và report.json hiện là snapshot **trước human output review**. Sau review, đọc human_review_summary.json/readiness.json mới; không coi snapshot cũ tự cập nhật.

Nếu quyết định đổi policy hoặc gold sau khi đã xem output: tạo version mới và ghi rõ đây là thay đổi hậu kiểm, không sửa dataset đã dùng để chấm rồi gọi đó là gold độc lập.

## Cách đọc file CSV tổng hợp

`case_scores.csv` có 120 dòng = 40 case × 3 phương pháp. Các cột `successful_score_1/2/3` là danh sách **output hợp lệ theo thứ tự đã ghi**, không phải số repetition gốc; để trống phần không có output. Xem raw_outputs.jsonl để xác định repetition lỗi. Điểm gold dạng khoảng có expected_point_score rỗng, không có MAE điểm tự đoán.

`parsing_diagnostics.csv` có 120 dòng = 40 case × 3 lượt Recruit Studio. Tên thiếu/khác dùng full-name và alias sẵn có; không gán chúng là lỗi ngữ nghĩa chắc chắn, không tự coi extra là hallucination.

Không commit/push raw CV/JD, output AI, CSV review có trích dẫn hoặc khóa API. Hai file CSV tổng hợp trong report chỉ chứa ID, điểm và tên kỹ năng; toàn bộ bundle chứa tài liệu vẫn nằm trong benchmark/runs (ignored).
