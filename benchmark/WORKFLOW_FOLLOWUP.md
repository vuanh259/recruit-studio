# Chạy lại part 5–6 với đáp án theo câu hỏi part 3

## Bộ mới và phạm vi

- [Reference mới](datasets/workflow_v3_followup.json): **40 hồ sơ, 120 câu hỏi, 360 đáp án** mức 1/3/5; trạng thái `draft`.
- [Phiếu duyệt](datasets/workflow_v3_followup_REVIEW.md): câu hỏi, đáp án, nhận xét recruiter và lý do HR theo từng hồ sơ.
- Giữ nguyên câu hỏi nguồn của part 3: **119 câu LLM, 1 câu fallback**. Khôi phục nguyên văn 30 câu trước đây đã được chỉnh trong fixture; giữ các nhãn fail chất lượng câu hỏi, không biến chúng thành pass.
- Đáp án được biên soạn theo 88 intent gắn tường minh từng case/level, không chọn bằng substring kỹ năng. Ví dụ ORM/SQL, hai Vue API và Probability có đáp án riêng đúng nội dung hỏi.
- Đáp án và điểm là bài tập giả lập, không phải lời khai hoặc bằng chứng từ CV. Nhận xét recruiter tách khỏi lời đáp; điểm vẫn do fixture đưa vào, backend không tự chấm nội dung.
- Part 6 **không đọc results của part 5**: nó gọi lại bước lưu scorecard từ cùng reference, rồi kiểm tra HR review. Có thể chạy hai lệnh độc lập; đây không phải replay E2E.
- Không đổi logic chấm điểm của ứng dụng, schema/migrations, phiên bản scoring hay kết quả benchmark cũ. Việc tạo bộ này không gọi AI/embedding/DB.

## 1. Duyệt trước khi chạy

Mở phiếu duyệt theo từng JD/case, đối chiếu cả câu hỏi gốc, các ý cần kiểm chứng,
đáp án 1/3/5 và lý do HR. Các câu hỏi có nhãn fail vẫn cần chú ý; không coi lời đáp
giả lập là xác nhận tiền đề nghề nghiệp hoặc thành tích thật của ứng viên.

Nếu cần sửa, sửa nội dung trong `workflow_v3_followup.json`. Sau khi chốt đầy đủ,
đổi đúng ba trường cấp đầu JSON:

```json
"status": "approved",
"reviewer": "Dat",
"reviewed_on": "YYYY-MM-DD"
```

Điền ngày duyệt thật. **Tick Markdown không tự đồng bộ sang JSON.** Không chạy lại
script tạo bộ vào file đã sửa; nó chủ động từ chối ghi đè. Muốn tạo lại bản nháp ở
đường dẫn khác: `python -m benchmark.prepare_workflow_followup --output <file-moi.json>`.

## 2. DB test

Không đổi `.env`, không dùng DB ứng dụng. Nếu Docker test đã chạy thì bỏ qua bước khởi tạo:

```powershell
docker compose -p p104-benchmark -f compose.test.yml up -d --wait
docker compose -p p104-benchmark -f compose.test.yml exec -T postgres psql -U recruit_test -d recruit_test -v ON_ERROR_STOP=1 -c "CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;"
$env:BENCHMARK_DATABASE_URL='postgresql://recruit_test:local-test-only@127.0.0.1:55432/recruit_test'
```

Đây là thông tin DB test local có sẵn trong `compose.test.yml`, không dùng cho production.
Runner tạo schema riêng và rollback toàn bộ. Không cần chạy backend/frontend, không gọi AI/embedding.

## 3. Chạy smoke trước

Từ thư mục repo, sau khi đã duyệt reference:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 5 --reference benchmark/datasets/workflow_v3_followup.json --smoke --session-dir benchmark/runs/part5_followup_20261018_smoke --report-dir benchmark/reports/20261018/followup --execute
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 6 --reference benchmark/datasets/workflow_v3_followup.json --smoke --session-dir benchmark/runs/part6_followup_20261018_smoke --report-dir benchmark/reports/20261018/followup --execute
```

Kỳ vọng kế hoạch: part 5 có 7, part 6 có 10 tình huống; **không bảo đảm kết quả pass**.
Bỏ `--execute` để kiểm tra kế hoạch mà không kết nối DB, kể cả khi reference còn draft.

## 4. Chạy đầy đủ

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 5 --reference benchmark/datasets/workflow_v3_followup.json --session-dir benchmark/runs/part5_followup_20261018 --report-dir benchmark/reports/20261018/followup --execute
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 6 --reference benchmark/datasets/workflow_v3_followup.json --session-dir benchmark/runs/part6_followup_20261018 --report-dir benchmark/reports/20261018/followup --execute
```

Part 5: **280** tình huống; part 6: **400**. Giữ partial/empty/invalid/quyền sai để
không đổi mẫu số. Partial chỉ có một câu được chấm, không tự trở thành đầy đủ bằng chứng.
Đổi code hoặc dữ liệu đã chạy phải chọn `--session-dir` mới, không ghép với phiên cũ.

## 5. Duyệt kết quả

Đọc `results.json`, `summary.json` và `human_review.csv` trong thư mục mới.
Đánh giá nội dung sau chạy độc lập với kiểm tra kỹ thuật; không tự điền mọi mục pass
vì reference đã approved. **Không tái sử dụng assessment/CSV/nhãn duyệt của bộ cũ.**

Sau khi điền nhãn và reviewer, cập nhật báo cáo không gọi lại DB:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 5 --report-only benchmark/runs/part5_followup_20261018 --report-dir benchmark/reports/20261018/followup
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 6 --report-only benchmark/runs/part6_followup_20261018 --report-dir benchmark/reports/20261018/followup
```

Điểm/nhãn chưa đạt vẫn được giữ. Mọi cải thiện tỷ lệ phải đến từ dữ liệu có căn cứ
và phiên chạy mới, không sửa số liệu cũ để đạt mục tiêu.
