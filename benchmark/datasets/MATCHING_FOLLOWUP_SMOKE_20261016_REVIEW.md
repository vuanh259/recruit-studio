# Duyệt đáp án smoke mới — 16/10/2026

Trạng thái: **REVIEWED — người dùng đã tick đủ 10 mục và xác nhận trong phiên chat ngày 16/10/2026; đã đồng bộ trạng thái duyệt sang JSON.**

Dataset: [matching_followup_smoke_20261016.json](matching_followup_smoke_20261016.json).
Nguồn tạo: [build_smoke_followup.py](../build_smoke_followup.py).

## Phạm vi

- Cùng quy mô smoke cũ: **3 cặp CV–JD, 2 JD, 3 phương pháp**, 1 lần lặp = **9 đánh giá**. Chọn 3 lần lặp sẽ thành 27 đánh giá.
- Nội dung và nhân vật hư cấu mới, không lấy output của hệ thống để làm đáp án.
- Hai ca dương để kiểm tra hồ sơ khớp cao; một ca âm để kiểm tra không suy kinh nghiệm Backend thành AI.
- Chỉ kiểm tra text → parse → matching → nhận xét; **không kiểm tra upload, đọc PDF/DOCX, DB, UI hay injection**. Một lần lặp không đủ đo độ ổn định.
- LLM và embedding dùng cấu hình hiện có trong `.env`, không gắn cứng nhà cung cấp vào dataset.

## 1. Chính sách cần duyệt

| Nhóm | Trọng số |
| --- | ---: |
| Kỹ năng bắt buộc | 40% |
| Kinh nghiệm liên quan | 25% |
| Học vấn | 10% |
| Kỹ năng ưu tiên / dự án | 10% |
| Chứng chỉ / ngoại ngữ | 15% |

Ngưỡng nhãn phù hợp kỹ thuật: **70 điểm**, không phải quyết định tuyển dụng. Sai số điểm tham chiếu: ±2.

- [x] Đồng ý năm nhóm và trọng số trên; không chấm hành vi từ CV.
- [x] Mỗi dòng kỹ năng bắt buộc độc lập là một đơn vị. PostgreSQL và MySQL là hai yêu cầu AND.
- [x] `FastAPI / Flask` là **một nhóm OR**: chỉ cần một trong hai, không bắt có cả hai và không cộng đôi.
- [x] Kỹ năng công cụ khác nhau không tự động thay thế nhau; AWS Developer không thay chứng chỉ CKA.
- [x] Kinh nghiệm phải có mốc thời gian và bằng chứng đúng phạm vi JD; tổng số năm Backend không tự chứng minh số năm AI/LLM/RAG.

## 2. Hai JD tham chiếu

Đọc toàn bộ `jd_text` và `reference_jds.<id>.structured_jd` trong JSON, kiểm tra không bỏ sót hoặc thêm yêu cầu.

| JD | Kỹ năng bắt buộc | Ưu tiên | Kinh nghiệm | Học vấn / chứng chỉ |
| --- | --- | --- | --- | --- |
| `vi-followup-backend` | Python; FastAPI; PostgreSQL; MySQL; CI/CD; Jenkins; Docker — 7 đơn vị | Terraform | ≥3 năm toàn thời gian Backend Engineer | Bachelor of Computer Science; CKA còn hiệu lực |
| `en-followup-ai` | Python; FastAPI / Flask; PostgreSQL; RAG; LLM; Docker — 6 đơn vị | MLflow | ≥3 năm toàn thời gian AI Engineer xây dựng LLM applications và RAG systems | Bachelor of Computer Science; CKA còn hiệu lực |

- [x] Đã đối chiếu và đồng ý JD Backend, cấu trúc chuẩn và cách tách nhóm.
- [x] Đã đối chiếu và đồng ý JD AI, cấu trúc chuẩn và cách tách nhóm.

## 3. Ba đáp án CV–JD

Đọc `cases[].cv_text`, `reference.structured_cv`, `skill_expectations` và `criterion_expectations` trước khi tick. Điểm bên dưới là **đề xuất tham chiếu**, chưa phải kết quả chạy app.

| Case | Bằng chứng và kết luận cần xác nhận |
| --- | --- |
| `vi-followup-backend-match` | NGUYEN QUANG HAI, Backend Engineer, 2020-01 → 2025-01: 5 năm. Có đủ 7 kỹ năng bắt buộc và Terraform. Dòng `CI/CD (GitLab, Jenkins)` phải giữ được CI/CD và Jenkins, không đánh rơi công cụ trong ngoặc. Bachelor CS; CKA 2025-01 → 2028-01. |
| `en-followup-ai-match` | TRAN MINH KHOA, AI Engineer, 2020-01 → 2025-01: 5 năm. Công việc ghi rõ xây LLM applications và RAG systems. Có Flask, không có FastAPI, nhưng đáp ứng nhóm OR. Đủ các kỹ năng còn lại và MLflow; Bachelor CS; CKA còn hiệu lực. |
| `en-followup-ai-mismatch` | LE QUOC NAM, Backend Engineer, 2021-01 → 2025-01: 4 năm. Có Python, FastAPI, PostgreSQL, Docker; không có RAG, LLM, MLflow. Công việc chỉ nêu API/SQL/monitoring. Bachelor CS; AWS Developer, không có CKA. Không có đủ bằng chứng xác nhận ≥3 năm AI/LLM/RAG. |

Điểm từng nhóm là thang 0–100, sau đó nhân trọng số:

| Case | Bắt buộc | Kinh nghiệm | Học vấn | Ưu tiên | Chứng chỉ | Tổng kỳ vọng | Nhãn ≥70 |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Backend khớp | 100 | 100 | 100 | 100 | 100 | **100 ±2** | Phù hợp |
| AI khớp | 100 | 100 | 100 | 100 | 100 | **100 ±2** | Phù hợp |
| Backend đối chiếu JD AI | 66.67 (4/6) | Chưa xác minh: [0,100] | 100 | 0 | 0 | **[36.67,61.67]**, không áp một điểm cố định | Chưa phù hợp theo bằng chứng hiện có |

Ca cuối: phần xác định = `40% × 4/6 × 100 + 10% × 100 = 36.67`; phần kinh nghiệm chưa xác minh có thể đóng góp 0–25 điểm. Cả khoảng đều dưới 70. Đây **không phải** kết luận ứng viên có 0 năm kinh nghiệm AI.

Theo yêu cầu bổ sung của Dat ngày 16/10/2026, golden ghi explicit state: evaluator mới tính nhãn kinh nghiệm `unknown` vào accuracy tiêu chí của ca cuối. Điểm/khoảng điểm không đổi; vẫn cần đọc parser, giải thích và bằng chứng. Kết quả các run cũ giữ nguyên nhãn cũ, không tự hồi tố.

- [x] Đồng ý cấu trúc CV, các trích dẫn nguồn và đáp án Backend khớp.
- [x] Đồng ý cấu trúc CV, các trích dẫn nguồn và đáp án AI khớp.
- [x] Đồng ý cấu trúc CV, các trích dẫn nguồn và khoảng điểm Backend đối chiếu JD AI.

Người duyệt: Người dùng (xác nhận trong phiên chat).

Ngày duyệt: 16/10/2026.

Ghi chú / chỉnh sửa: Đã tick đủ các mục và xác nhận đã duyệt; không có yêu cầu chỉnh sửa đáp án trong xác nhận này.

## 4. Chốt đáp án trước khi đánh giá

1. Đọc hai JD và ba CV trong JSON; đối chiếu bảng này, đặc biệt AND/OR, bằng chứng kinh nghiệm và chứng chỉ.
2. Tick những mục thực sự đồng ý; ghi người duyệt, ngày và những điểm cần sửa. Không cần đồng ý mọi đề xuất.
3. Gửi xác nhận, ví dụ: “Đã duyệt bộ smoke 16/10, tên Dat, ngày …, chỉnh sửa …”. Sau đó đồng bộ metadata JSON: `reference_jds.*.review` và `cases[].reference.review` thành `approved`, ghi `reviewer` và `notes` có ngày; đặt `label_status=reviewed`, `label_reviewers` và `label_review_notes`.
4. **Chỉ tick Markdown chưa đủ** để runner nhận dataset đã duyệt. Không đổi đáp án theo output app chỉ để đạt điểm cao; nếu phát hiện đề bài/nhãn sai, sửa có lý do và chạy lại vào thư mục mới.

Có thể smoke kỹ thuật trước khi duyệt với `--allow-provisional`, nhưng không gọi kết quả đó là đánh giá trên golden dataset đã chốt.

## 5. Lệnh chạy từ thư mục gốc repo

Kiểm tra cấu hình, **không gọi AI**, không cần duyệt trước:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session benchmark/datasets/matching_followup_smoke_20261016.json --smoke --repetitions 1
```

Sau khi đã đồng bộ duyệt vào JSON, chạy thật 9 đánh giá:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session benchmark/datasets/matching_followup_smoke_20261016.json --smoke --repetitions 1 --session-dir benchmark/runs/matching_followup_20261016_smoke_r1 --live
```

Nếu chỉ muốn kiểm tra kỹ thuật khi chưa chốt đáp án, dùng cùng lệnh nhưng chọn thư mục riêng `benchmark/runs/matching_followup_20261016_provisional_r1` và thêm `--allow-provisional`. Lệnh `--live` có gọi API thật và phát sinh chi phí; người dùng tự chạy.

Dùng thư mục mới nếu đổi code, dataset hoặc cấu hình model/provider; không ghi nối vào lượt cũ khác fingerprint. Không cần sửa runner khi chuyển Gemini/OpenAI: cấu hình chat, key và embedding tương ứng trong `.env` như luồng đang dùng.
