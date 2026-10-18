# Benchmark phần 5–6

Để chạy lại với đáp án theo từng câu hỏi nguồn part 3, dùng [bộ follow-up và hướng dẫn mới](WORKFLOW_FOLLOWUP.md).
Bộ này ở reference riêng, không ghi đè `workflow_v3.json` hoặc các kết quả đã chạy.

Dùng `workflow_v3.json` liên kết **40 cặp CV/JD của v3**, nhưng rubric, câu trả lời
và tình huống HR là **giả lập mới, chưa được chuyên gia duyệt**. Việc Dat đã duyệt
matching v3 không tự duyệt bộ này. Không lấy điểm matching để suy ra điểm phỏng vấn.

## Nhóm HR giả lập

Bộ tham chiếu đã liên kết câu hỏi của part 3. Câu được chọn theo từng level từ các
lần sinh; không khẳng định đây là một buổi phỏng vấn E2E đã diễn ra. Câu cần chỉnh
được giữ `original_question`/hash/source trong `provenance`, kèm cờ `adapted_for_workflow`.
Câu trả lời mức 1/3/5 là bản nháp giả lập theo chủ đề, vẫn cần duyệt chuyên môn.

| Thành viên | Cách trao đổi trong tình huống |
|---|---|
| Dat | Ngắn gọn, điềm tĩnh, yêu cầu bằng chứng kiểm chứng |
| Duy | Sôi nổi, hỏi tiếp cách triển khai và quyết định kỹ thuật |
| Vuanh | Thân thiện, dẫn ví dụ và yêu cầu minh chứng cụ thể |
| VietAnh | Gợi mở, suy ngẫm về đánh đổi nhưng kết luận theo rubric |

Bốn người luân phiên recruiter, manager, recruiter khác và manager khác. Hồ sơ
đầu: Dat chấm, Duy review; Vuanh/VietAnh là tài khoản kiểm tra sai phạm vi. Admin
là tài khoản kỹ thuật riêng, không phải thành viên thứ năm. Các công cụ AI/tính cách
chỉ là mô tả phong cách, **không cộng/trừ điểm** hoặc nới quyền cho người nào.
Đây không phải chữ ký đánh giá thực tế của bốn thành viên; reference vẫn `draft`.

## 1. Duyệt tham chiếu trước

File đã tạo: `benchmark/datasets/workflow_v3.json`, trạng thái `draft`.

- Đọc `rubric`: mức 1/3/5 là mô tả đề xuất, chưa phải chuẩn năng lực chuyên môn.
- Đọc `contexts`: mỗi CV có 3 câu hỏi và các câu trả lời giả lập. Chỉnh câu trả lời
  cho cụ thể theo kỹ năng/vị trí nếu muốn đánh giá nghiệp vụ, không chỉ smoke kỹ thuật.
  Các câu trả lời **không phải phát biểu thật của ứng viên hay bằng chứng từ CV**.
- Duyệt `score_profiles`: mạnh, hỗn hợp, yếu, thiếu câu trả lời, chưa chấm và biên 0/6.
- Duyệt `manager_profiles`: duyệt/từ chối/chờ bổ sung, chưa chuyển tiếp, sai người nhận,
  recruiter không được quyết định thay HM, admin, thiếu lý do, lý do chưa xác nhận/legacy.
  `PENDING` là trạng thái chờ hiện có, không phải một workflow yêu cầu sửa riêng.
- Sau khi thực sự duyệt, sửa 3 trường đầu JSON: `status="approved"`, `reviewer="Dat"`,
  `reviewed_on="YYYY-MM-DD"` theo ngày duyệt thực tế. Chỉ sửa rubric/nội dung, không đổi
  liên kết `case_id`/`jd_id` hay tên các control. Không tự tick đồng ý theo kết quả chạy.

Muốn kiểm tra kỹ thuật ngay khi chưa chốt gold: thêm `--allow-provisional`; báo cáo
vẫn ghi `draft`, không được coi là bằng chứng chất lượng tuyển dụng đã xác minh.
Không chạy lại `--prepare` vào file đã duyệt: script từ chối ghi đè.

## 2. Chuẩn bị DB test

Phần này **không gọi LLM/embedding**, không cần key hay đổi `.env`. Cần PostgreSQL có
extension `vector` trong `public` và tài khoản được tạo schema. Dùng **database test
riêng**, không dùng database app/production. Có thể là PostgreSQL local hoặc test server;
Docker chỉ cần nếu bạn dùng Docker để chạy DB.

Trong terminal PowerShell hiện tại (thay thông tin kết nối của DB test):

```powershell
$env:BENCHMARK_DATABASE_URL='postgresql://USER:PASSWORD@HOST:5432/DB_TEST'
```

Runner không đọc `DATABASE_URL` để kết nối. Tạo schema UUID riêng, áp dụng migrations
hiện có trong cùng transaction, chạy service thật rồi **rollback cả schema và dữ liệu**.
Không sửa file migration, không tạo extension trong `public`, không commit vào DB app.
Mỗi control có savepoint riêng; không cần thao tác dọn/xóa schema sau lượt chạy thường.
Không ghi chuỗi kết nối/mật khẩu vào báo cáo. Không chia sẻ ảnh terminal có mật khẩu.

## 3. Chạy smoke rồi toàn bộ

Mặc định chỉ in kế hoạch, không mở kết nối DB:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 5 --smoke
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 6 --smoke
```

Sau khi duyệt reference và cấu hình DB test, chạy hai lệnh **độc lập**:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 5 --smoke --execute
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 6 --smoke --execute
```

Smoke dùng 1 CV, đủ 7 control phần 5 hoặc 10 control phần 6. Chạy toàn bộ:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 5 --operator Dat --execute
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 6 --operator Dat --execute
```

Toàn bộ: phần 5 = 40 × 7 = **280** tình huống; phần 6 = 40 × 10 = **400** tình huống.
Mặc định 1 lượt vì đây là workflow xác định; thêm `--repetitions 3` nếu cần đo lặp.
`--jd-batch 1` chọn toàn bộ 5 CV của JD thứ nhất. Nhiều control/lặp không tạo thêm
ứng viên độc lập. Cùng lệnh tiếp tục bỏ qua identity đã có; `--retry-failed` chỉ thử lại
control lỗi. Đổi code/reference/migrations phải dùng thư mục phiên mới.

## 4. Đọc và duyệt output

Kết quả: `benchmark/runs/part5_workflow_<hash>/` hoặc `part6_workflow_<hash>/`.
Báo cáo ngắn: `benchmark/BAO_CAO_PART5_*.md` hoặc `BAO_CAO_PART6_*.md`.

- `results.json`: output service/DB, trạng thái mong đợi/thực tế, từng check đạt/trượt.
- `results.csv`, `summary.json`: tổng hợp contract, coverage, TP/FP/FN/TN của việc
  **cho phép request**, không phải confusion về chọn ứng viên phù hợp.
- `raw_outputs.jsonl`: journal giữ cả các lần thử; không ghi đè lịch sử.
- `dataset_snapshot.json`, `v3_snapshot.json`, `session.json`: đầu vào/phiên bản đóng băng.
- `human_review.csv`: mỗi tình huống thành công có dữ liệu để duyệt; không đưa các
  control bị từ chối vào mẫu đánh giá quyết định nghiệp vụ.

Trong `human_review.csv`, nhập `pass`/`fail` và `reviewer`:

| Phần | Cột cần chấm |
|---|---|
| 5 | `score_supported`, `evidence_complete`, `comment_useful` |
| 6 | `decision_supported`, `reason_grounded`, `followup_clear` |

Đọc nội dung `content`, đối chiếu CV/JD trong `v3_snapshot.json`; trường hợp chưa đủ
căn cứ thì để trống và ghi `notes`. Không tự duyệt tất cả vì contract kỹ thuật pass.
Hash nội dung giúp câu trả lời/điểm/quyết định thay đổi không kế thừa lần duyệt cũ.

Nếu nhờ Codex hỗ trợ đánh giá, CSV có thêm `review_status=draft`, các nhãn pass/fail
là đề xuất và `notes` giải thích lý do. `reviewer=Dat` là người phụ trách xác nhận;
báo cáo không tính draft thành người thật đã duyệt. Sau khi đọc và sửa nhận định
nếu cần, đổi `draft` thành **`accept`**. Accept xác nhận cả nhãn fail, không biến nó
thành pass. Câu trả lời chung chung hoặc không trả lời đúng câu hỏi có thể khiến
đánh giá nghiệp vụ fail dù phép tính/DB đúng; đây là hạn chế của dữ liệu tình huống,
không tự chứng minh lỗi code chấm điểm. Không sửa raw output hoặc golden để khớp nhãn.

Đóng CSV rồi cập nhật báo cáo, **không gọi DB/AI lại**:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 5 --report-only benchmark/runs/<thu_muc_phan_5>
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 6 --report-only benchmark/runs/<thu_muc_phan_6>
```

## Phạm vi đo và giới hạn

Phần 5 gọi `submit_interview_score`, `get_scorecard_summary` và SQL view thật:
điểm 1–5, lưu ghi chú/người chấm, trung bình toàn bộ/từng level, bỏ qua câu chưa trả lời,
ngưỡng `offer_ready` hiện có (trung bình ≥4), quyền recruiter/ownership.
**Điểm phỏng vấn hiện không có trọng số**; không áp trọng số 5 nhóm matching vào đây.

Phần 6 gọi `forward_application_to_manager`, dependency `authorize_resource`,
`submit_manager_decision`, `mark_manager_feedback_read`: kiểm tra người nhận,
chuyển trạng thái, lý do từ chối, audit history, thông báo đúng người và đọc idempotent.
Mỗi hồ sơ có scorecard recruiter giả lập trước khi HR review. Quy tắc hiện có cho phép
ACCEPTED/PENDING không bắt buộc lý do; benchmark không tự thêm quy tắc sản phẩm mới.

Đây là **service + DB + dependency quyền thật**, không mock DB hay LLM để tạo kết quả.
Không đo HTTP/router middleware, đăng nhập/token, frontend, gửi email, worker/outbox,
phân tích lý do bằng AI hoặc E2E. Không tự đánh giá năng lực thật của recruiter/HM.
Chất lượng nhận xét/quyết định phải do người có chuyên môn duyệt; chưa duyệt là **N/A**.
