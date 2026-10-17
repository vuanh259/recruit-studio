# Benchmark phần 2–6

Phần **5–6** (recruiter chấm phỏng vấn và HR Manager review) dùng runner riêng:
xem [WORKFLOWS.md](WORKFLOWS.md). Không gọi AI; cần DB test riêng và duyệt reference
phỏng vấn/HR bổ sung, không kế thừa duyệt matching v3.

## Phần 2–4

Chạy tại thư mục repo, dùng provider/model/key trong `.env`. Mặc định chỉ in kế
hoạch; `--live` mới gọi AI. Không cần chạy backend/frontend, Drive hay DB.
Không sửa `.env`, scoring version, trọng số hoặc golden v3.
Bộ file tập trung DOCX tái dựng và PDF guard; không thay thế test OCR/PDF scan,
bố cục tài liệu gốc, HTTP upload, Drive, DB, UI hay toàn bộ checklist bảo mật.

## Chuẩn bị CV

```powershell
.\.venv\Scripts\python.exe -m benchmark.prepare_cv_files --fetch-sources
```

Kết quả tại `data/benchmark-v3/` (Git đã bỏ qua):

- `v3-docx/`: 40 CV × `base`, `phrasing`, `noise` = 120 DOCX. Chỉ đổi tiêu đề,
  khoảng trắng và bullet, không thêm số năm, kỹ năng, công ty hay thành tích.
- `upstream-json/`: 37 hồ sơ riêng biệt tải đúng ID từ hai nguồn README, kèm URL,
  license và thời gian tải; giữ `ground_truth`/văn bản nguồn nếu có.
- `upstream-docx/`: 40 DOCX liên kết với 40 case. Đây là **tái dựng**, không phải
  file gốc hay bố cục gốc. Bản nguồn đầy đủ có thể chứa thêm facts; **không dùng
  golden v3 để chấm bản này**. Cần golden riêng nếu muốn benchmark chúng.
- `manifest.json`: đường dẫn, SHA-256, biến thể, provenance và nhãn guard. Có 5
  mẫu từ `data/manual-injection-cvs/` (1 sạch, 4 injection) và 3 ca file lỗi/
  định dạng không hỗ trợ/không phải CV. Không đổi nhãn theo kết quả chạy.

Chạy lại tận dụng cache, không ghi đè CV đã chỉnh sửa; khi đổi bộ biến thể hoặc
nguồn, chọn `--output data/benchmark-v3-new` rồi truyền manifest mới vào runner.
Cần có đủ 5 file manual trên máy; chúng không nằm trong Git. Thiếu file thì script
dừng, không tự thay bằng dữ liệu mock hay giả định guard đã đạt.
Không thêm chữ “sample/test” vào CV: chúng có thể ảnh hưởng guard. Provenance nằm
ngoài nội dung CV. Biến thể không tạo thêm ứng viên độc lập.

## Chạy thử nhỏ trước

Ba lệnh dưới độc lập, mỗi phần dùng thư mục riêng:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_modules --part 2 --smoke --repetitions 1 --live
.\.venv\Scripts\python.exe -m benchmark.run_modules --part 3 --smoke --repetitions 1 --live
.\.venv\Scripts\python.exe -m benchmark.run_modules --part 4 --smoke --repetitions 1 --live
```

Bỏ `--live` để chỉ xem kế hoạch. Phần 2 smoke gồm 3 CV và 8 ca guard; phần 3/4
gồm 3 cặp. Phần 2/3 chỉ cần chat key; phần 4 chỉ cần embedding key đang chọn.

## Chạy đầy đủ

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_modules --part 2 --operator Dat --live
.\.venv\Scripts\python.exe -m benchmark.run_modules --part 3 --operator Dat --live
.\.venv\Scripts\python.exe -m benchmark.run_modules --part 4 --operator Dat --live
```

Mặc định 3 lần/case: phần 2 có 48 × 3 lượt (41 CV sạch có thể gọi parser,
7 ca phải từ chối không được gọi AI); phần 3/4 có 40 × 3 lượt. Schema repair/
retry có thể tăng số request. Google mặc định 14 RPM, OpenAI 60 RPM, headroom
80%; điều chỉnh `--rpm`, `--tpm`, `--workers` theo quota thật. Runtime chỉ miễn
giới hạn 300 lượt/giờ trong CLI benchmark, không thay cấu hình API đang chạy.
Riêng phần 4 có `--embedding-rpm` và `--embedding-tpm` cho lane embedding riêng.

- Phần 2: thêm `--variants base phrasing noise` để chạy cả 120 CV + 8 ca guard.
  So sánh fields/facts, không chấm PII. F1 trích xuất không chứng minh hai câu
  diễn đạt khác nhau là tương đương ngữ nghĩa. TN trích xuất là N/A.
- Phần 3: dùng facts v3 đã khóa để cô lập bộ sinh câu hỏi thật. Code kiểm tra
  đủ câu, mức và rule; báo rõ fallback cục bộ, không tính là hoàn toàn từ LLM.
  Điền `grounded`, `relevant`, `practical`, `no_hallucination` bằng `pass`/`fail`
  và `reviewer` trong `question_review.csv`. Trước khi duyệt, chất lượng ngữ
  nghĩa là N/A; đây là rubric đề xuất, chưa có bộ câu hỏi golden được HR duyệt.
  Nếu nhờ AI hỗ trợ điền CSV, ghi rõ trong `notes`; báo cáo tách số câu AI hỗ trợ
  khỏi số câu người thật đã xác nhận. Tên `reviewer` là người phụ trách, không tự
  chứng minh người đó đã trực tiếp đánh giá.
- Phần 4: dùng structured CV/JD v3 để cô lập backend chấm quy tắc, bật embedding,
  không gọi LLM chấm điểm/giải thích. Đo skill/relevance confusion, MAE với điểm
  cụ thể, tỷ lệ trong khoảng, số học và ranking khi đủ nhãn. Unknown không thành
  negative, không lấy midpoint khoảng, không có positive thì recall/nDCG là N/A.

Chỉ muốn kiểm tra công thức phần 4, không gọi AI:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_modules --part 4 --smoke --repetitions 1 --no-embeddings --offline
```

Lượt này không tương đương lượt có embedding; không trộn kết quả.

## Kết quả, báo cáo và tiếp tục

Kết quả: `benchmark/runs/part<2|3|4>_<provider>_<model>_<fingerprint>/`.
Báo cáo ngắn: `benchmark/BAO_CAO_PART<2|3|4>_*.md`. JSONL giữ mọi lần thử; JSON,
CSV và summary dùng lần thử mới nhất cho từng identity. Chi tiết parse/guard/
matching nằm trong `results.json`; câu hỏi và review người nằm trong CSV riêng.

Chạy lại cùng lệnh để tiếp tục; thêm `--retry-failed` để thử lại lỗi/fallback.
Không đổi code/model/nhãn/manifest trong cùng phiên. Báo cáo lại sau khi duyệt câu hỏi:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_modules --part 3 --report-only benchmark/runs/<thu_muc_phan_3>
```

Lệnh report-only không gọi AI, không sửa journal hay phiếu duyệt.
