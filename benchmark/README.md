# Benchmark Recruit Studio — MVP40 v3

Benchmark dùng 8 JD và 40 cặp CV–JD, chấm theo năm nhóm 40/25/10/10/15.
Runner đọc provider/model từ `.env`, hỗ trợ OpenAI và Gemini trong một phiên
có checkpoint, resume, giới hạn worker và điều tiết RPM/TPM.

Thử nghiệm mới: [Evidence contract ngày 17/10/2026](BAO_CAO_EVIDENCE_CONTRACT_20261017.md)
và [cách chạy/policy](../docs/evidence-contract-experiment.md). Đây là nhánh thử nghiệm opt-in,
chưa đạt các mốc pilot; không trộn điểm với protocol benchmark lịch sử.

Chạy Gemini bằng **hai key thuộc hai project**, chia 20 + 20 case, giãn chung 20 giây và ghi nối tiếp: [hướng dẫn hai lượt](TWO_PROJECTS.md). Runner mới có checkpoint/chạy tiếp, không sửa `.env` hay reset quota nội bộ.

- [Hướng dẫn cấu hình và chạy](SINGLE_SESSION.md).
- [Benchmark riêng phần 2–4, CV tái dựng và duyệt câu hỏi](MODULES.md).
- [Phần 5–6: phỏng vấn và HR review trên DB test, không gọi AI](WORKFLOWS.md).
- [Chạy lại phần 5–6 với đáp án bám từng câu hỏi part 3](WORKFLOW_FOLLOWUP.md).
- [Đo chung accuracy/latency qua API thật — 10 ca, duyệt trước chạy](API_EVALUATION.md).
- [Đo chi tiết xử lý CV, snapshot cache, batch và batch-cache](API_EVALUATION.md#6-so-sánh-snapshot-cache-và-batch-trên-cùng-10-ca).
- [Báo cáo sáu phần và bằng chứng ngày 17/10/2026](reports/20261017/README.md).
- [Phần 7 — E2E HTTP, snapshot cache, batch và cache kết quả ngày 18/10/2026](reports/20261017/Part7.md).
- [Smoke theo 8 lô JD — 5 CV/lô, duyệt và test lại từng nhóm](JD_BATCHES.md).
- [Dataset, rubric và cách duyệt đáp án](datasets/MVP40_V3.md).
- [Phiếu duyệt](datasets/MVP40_V3_REVIEW.md).
- Full: `datasets/mvp40_8jd_40cv_v3.json`; smoke: `datasets/mvp40_8jd_40cv_v3_smoke.json`.

Đáp án hiện là **reviewed**: Dat đã duyệt 8 JD và 40 đáp án CV ngày 17/10/2026,
gồm 6 tổng điểm cụ thể và 34 khoảng điểm. JSON và smoke đã đồng bộ, không cần
`--allow-provisional` cho bộ này; nhãn không được gửi tới model. Việc duyệt đáp án
không đồng nghĩa sản phẩm đã vượt qua benchmark hoặc được chuyên gia HR thẩm định độc lập.

## Kết quả tham khảo

Bộ v2 đã chạy được giữ nguyên tại [báo cáo ngày 15/10](BAO_CAO_BENCHMARK_MVP40_V2_20261015.md),
[dataset tương ứng](datasets/mvp40_8jd_40cv_v2.json) và [hướng dẫn đọc](datasets/MVP40_V2.md).
Đây là snapshot của phiên đó, không phải kết quả đánh giá code hiện tại.
Không dùng lại journal v2 cho v3 hoặc tự kế thừa phê duyệt cho đáp án mới.

## Phạm vi

Ba phương pháp nhận cùng văn bản CV/JD:

| Phương pháp | Luồng |
| --- | --- |
| Rule-based | Độ phủ từ khóa, không gọi AI; không phải Fit Score có trọng số |
| LLM-only | Model nhận CV/JD, schema và trọng số; trả điểm, nhận xét, bằng chứng, câu hỏi |
| Recruit Studio | Parser JD/CV thật → matching với embedding → giải thích và câu hỏi |

Runner mặc định bật embedding và enhancement. Mỗi lần lặp parse lại JD/CV;
cache vector kỹ năng trong tiến trình có thể được tái sử dụng.
LLM-only dùng JSON schema ở provider để ràng buộc định dạng, không ràng buộc đáp án.
Runner vẫn lưu và kiểm tra JSON gốc, không sửa điểm hay tự chữa output lỗi.
Sau khi sửa code, dùng thư mục phiên mới; không trộn kết quả với journal cũ.
Không kiểm thử PDF/DOCX extraction, upload, DB, phân quyền, UI hay quyết định tuyển dụng.

## Chạy nhanh

### Phần 1 trong overview — chỉ parse JD

Chạy từ thư mục repo, dùng provider/model/key hiện tại trong `.env`; không cần
backend, frontend, DB hay embedding. Chấm bằng code với 8 JD golden v3 đã duyệt;
không tự sửa nhãn khi khác parser. Mặc định 3 lần/JD (24 lượt parse; repair/retry
có thể gọi thêm AI).

```powershell
# Kiểm tra cấu hình, chưa gọi AI
.\.venv\Scripts\python.exe -m benchmark.run_jd_parsing
# Thử 1 JD, 1 lần trước
.\.venv\Scripts\python.exe -m benchmark.run_jd_parsing --jd-batch 1 --repetitions 1 --operator Dat --live
# Toàn bộ phần 1: 8 JD x 3 lần
.\.venv\Scripts\python.exe -m benchmark.run_jd_parsing --operator Dat --live
```

Kết quả: `benchmark/runs/jd_parsing_<provider>_<model>_<fingerprint>/` (JSONL gốc,
JSON/CSV, sai khác từng trường). Báo cáo ngắn: `benchmark/BAO_CAO_JD_PARSE_*.md`.
Chạy lại cùng lệnh để tiếp tục; thêm `--retry-failed` nếu muốn thử lại các lượt lỗi,
giữ nguyên journal. Đổi code/model/golden thì dùng phiên mới. Giới hạn mặc định
Google 14 RPM/OpenAI 60 RPM với headroom 80%, điều chỉnh `--rpm`, `--tpm`,
`--workers` theo quota thật; không đổi `.env`, không bật fallback provider.

Báo cáo tự thêm bảng micro TP/FP/FN, precision/recall/F1 và bảng hiện diện trường
có TN/accuracy. TN trích xuất là N/A, không tự tạo tập âm. Bổ sung bảng cho lượt cũ,
không chạy lại AI hay thay thời gian:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_jd_parsing --report-only benchmark/runs/<thu_muc_parse_jd>
```

### Matching đầy đủ

Từ thư mục gốc repo:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --smoke
.\.venv\Scripts\python.exe -m benchmark.run_session --smoke --live --allow-provisional
```

Lệnh đầu chỉ kiểm tra và in cấu hình, không gọi API hoặc tạo thư mục run.
Smoke mặc định 3 cặp × 3 phương pháp × 1 lần = 9 đánh giá.
Full mặc định 40 × 3 × 3 = 360 đánh giá:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --live --allow-provisional
```

Mỗi lệnh live có thể phát sinh chi phí. Chỉ dùng dữ liệu được phép gửi AI.
Fallback sang provider khác bị tắt trong tiến trình benchmark để không trộn model.
Không sửa `.env` hay cấu hình backend đang chạy.

## Đọc kết quả

Thư mục kết quả được in ở dòng `Output when live` hoặc `Finished`.
Tên mặc định chứa provider, model, smoke/full và fingerprint cấu hình/code.

- `raw_outputs.jsonl`: journal gốc, giữ cả lượt lỗi và retry.
- `results.csv`, `summary.md/json`: kết quả mới nhất cho từng case/method/repetition.
- `dataset_snapshot.json`, `session.json`, `metadata.json`: nguồn và cấu hình tái hiện, không có API key.
- `evidence_review.csv`, `narrative_review.csv`: cần người duyệt nội dung.
- `readiness.md/json`: độ phủ, lỗi, số lần lặp và phần cần duyệt.

Một lần chạy không đo được độ ổn định. Accuracy trên output thành công không
bao gồm output lỗi; đọc cùng success rate và coverage. Trích dẫn có trong nguồn
không chứng minh nhận xét đúng. MAE chỉ tính case có điểm tham chiếu cụ thể;
không thay khoảng điểm bằng midpoint.

```powershell
.\.venv\Scripts\python.exe -m benchmark.review benchmark/runs/<thu_muc_run>
.\.venv\Scripts\python.exe -m pytest benchmark/tests -q
```

`benchmark.compare` chỉ so sánh các phiên có cùng dataset và cấu hình.
Khác provider/model là thí nghiệm khác; không dùng công cụ này để khẳng định
tác dụng của một sửa code khi các yếu tố khác cũng thay đổi.

## Nguồn dữ liệu

Giữ nguyên corpus tại `datasets/mvp40_8jd_40cv.json`: 8 JD, 40 văn bản CV,
37 hồ sơ nguồn và 3 cặp thay đổi cách trình bày. Đây là dữ liệu tổng hợp/biên tập,
mixed-language, không đại diện đầy đủ cho tuyển dụng thực tế.

Nguồn CV: [Resume Parsing (Vision, Synthetic)](https://huggingface.co/datasets/sukhrobnurali/resume-parsing-vision)
(CC-BY-4.0) và [Candidate-Job Matching Synthetic](https://huggingface.co/datasets/michaelozon/candidate-matching-synthetic)
(MIT). JD tiếng Việt từ Tinix theo CC-BY-NC-4.0, dùng cho đánh giá phi thương mại.
Xem metadata của corpus và `datasets/MVP40_V3.md` trước khi sử dụng ngoài phạm vi này.
