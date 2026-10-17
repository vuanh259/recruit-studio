# Duyệt đáp án smoke biên — 16/10/2026

Trạng thái: **REVIEWED — người dùng đã tick đủ 10 mục và xác nhận trong phiên chat ngày 16/10/2026; đã đồng bộ trạng thái duyệt sang JSON.**

Dataset mới: [matching_boundary_smoke_20261016.json](matching_boundary_smoke_20261016.json).
Nguồn khai báo: [build_smoke_boundary.py](../build_smoke_boundary.py).

## Phạm vi và cấu hình

Giữ quy mô như hai bộ trước: **3 CV–JD, 2 JD, 3 phương pháp, 1 lần lặp = 9 đánh giá**.
Nội dung và tên nhân vật mới, hoàn toàn hư cấu. Không lấy kết quả app làm đáp án.
Không thay dataset, đáp án đã duyệt hoặc kết quả cũ.

Dùng runner hiện có và provider/key/model/temperature/embedding trong `.env`.
Giữ mặc định 3 workers; Gemini 14 RPM, headroom 0.8 (có chờ quota), không áp trần
300 cuộc gọi/giờ của app vào CLI. Giới hạn nhà cung cấp vẫn được tôn trọng.
Chuyển OpenAI qua `.env` như hiện tại thì runner dùng cấu hình/pacing OpenAI tương ứng.

Phạm vi chỉ **text → parse → matching → nhận xét**; không kiểm thử upload PDF/DOCX,
DB, UI hoặc injection. Một lần lặp không đủ đo độ ổn định hay kết luận production.

## 1. Chính sách

| Nhóm | Trọng số |
| --- | ---: |
| Kỹ năng bắt buộc | 40% |
| Kinh nghiệm liên quan | 25% |
| Học vấn | 10% |
| Ưu tiên / dự án | 10% |
| Chứng chỉ / ngoại ngữ | 15% |

- [x] Đồng ý năm nhóm, threshold phù hợp kỹ thuật 70, sai số ±2 cho điểm cố định; không coi threshold là quyết định tuyển dụng.
- [x] OR `GitHub Actions / Jenkins` là một unit; các dòng kỹ năng khác là AND. GitLab CI không tự thay hai công cụ đó.
- [x] Thời gian công việc trùng nhau chỉ tính một lần; không tự cộng số năm của hai công việc.
- [x] Chứng chỉ phải đúng định danh/cấp độ và còn hiệu lực. CKS hết hạn không được điểm; CKA/CKAD không tự thay CKS.
- [x] Vai trò có nhưng thiếu cả ngày công việc và số năm thì thời lượng là unknown; không coi là 0 năm và không tự đoán đủ yêu cầu.

## 2. Hai JD mới

Đọc `jd_text` và `reference_jds.<id>.structured_jd` trong JSON để đối chiếu đầy đủ.

| JD | Bắt buộc | Ưu tiên | Kinh nghiệm | Học vấn / chứng chỉ |
| --- | --- | --- | --- | --- |
| `vi-boundary-data` | Python, SQL, PostgreSQL, Apache Airflow, Docker — 5 unit | Apache Spark, dbt | ≥6 năm Data Engineer; hợp khoảng thời gian trùng nhau | Bachelor CS; AWS Certified Solutions Architect **Associate** còn hiệu lực |
| `en-boundary-devops` | Kubernetes, Docker, Terraform, AWS, **GitHub Actions / Jenkins**, Prometheus — 6 unit | Ansible, Grafana | ≥4 năm DevOps Engineer | Bachelor CS; **CKS** còn hiệu lực, CKA/CKAD không thay thế |

- [x] Đồng ý cấu trúc JD Data Engineer và cách tính thời gian.
- [x] Đồng ý cấu trúc JD DevOps, nhóm OR và ràng buộc chứng chỉ.

## 3. Ba CV và đáp án đề xuất

Đọc `cases[].cv_text`, `reference.structured_cv`, `skill_expectations` và
`criterion_expectations`. Tên nhân vật, công ty và lịch sử đều hư cấu.

| Case | Bằng chứng chính / biên cần kiểm tra |
| --- | --- |
| `vi-boundary-data-overlap` — HOANG MINH DUC | Đủ kỹ năng bắt buộc/ưu tiên. Hai công việc Data Engineer: Harbor Analytics **01/2019–01/2022** (3 năm), Orion Data Services **01/2021–01/2025** (4 năm). Trùng 1 năm → tổng hợp khoảng **6 năm, không phải 7**. Bachelor CS; đúng chứng chỉ AWS Associate, hết hạn 2028-01. |
| `en-boundary-devops-expired` — PHAM GIA LINH | Đủ kỹ năng bắt buộc qua **Jenkins**, không cần GitHub Actions; đủ Ansible/Grafana. DevOps Engineer **2020-02–2025-02**, 5 năm. Bachelor CS. Có **CKS nhưng hết hạn 2024-01**, phải nhận 0 điểm nhóm chứng chỉ. |
| `en-boundary-devops-mismatch` — DO ANH TU | Chỉ có Docker, Terraform, AWS trong 6 unit bắt buộc. GitLab CI không thay nhóm GitHub Actions/Jenkins. Thiếu Kubernetes, Prometheus, Ansible, Grafana. Có mô tả công việc DevOps nhưng **không có timeline và không khai số năm**. Bachelor CS; CKAD còn hiệu lực, nhưng không phải CKS. |

| Case | Bắt buộc | Kinh nghiệm | Học vấn | Ưu tiên | Chứng chỉ | Tổng kỳ vọng | Nhãn kỹ thuật ≥70 |
| --- | ---: | --- | ---: | ---: | ---: | --- | --- |
| Data chồng timeline | 100 | 100 | 100 | 100 | 100 | **100 ±2** | True |
| DevOps CKS hết hạn | 100 | 100 | 100 | 100 | 0 | **85 ±2** | True |
| DevOps khớp một phần | 50 (3/6) | Unknown [0,100] | 100 | 0 | 0 | **[30,55]**, không có một điểm cố định | False |

Ca cuối: điểm xác định = `40% × 50 + 10% × 100 = 30`; phần kinh nghiệm chưa
xác minh đóng góp 0–25 điểm. Cả khoảng dưới 70. Không tự chốt điểm giữa khoảng.
Theo yêu cầu bổ sung của Dat ngày 16/10/2026, evaluator mới tính explicit nhãn
`unknown` vào accuracy tiêu chí; điểm/khoảng điểm không đổi. Vẫn đọc riêng trạng
thái, parser và giải thích kinh nghiệm; các run cũ giữ nguyên nhãn tại thời điểm chạy.

**Ca 85 điểm không đáp ứng mọi điều kiện JD:** nhãn True chỉ do threshold kỹ thuật.
Nhận xét phải nêu CKS hết hạn, không được nói “đủ tất cả chứng chỉ” hoặc “không có
rủi ro”. Ngày còn hiệu lực/hết hạn được xét tại thời điểm thử 16/10/2026.

**Kiểm tra parse ngoài điểm:** ca Data không khai tổng số năm bằng câu văn; JSON
tham chiếu để `total_experience_years=null` và giữ hai timeline. Parser có thể suy
6 năm từ timeline đầy đủ, nhưng không được suy 7 năm. Ca cuối không được bịa ngày
hoặc số năm dù có chức danh DevOps Engineer. Ngày học vấn không phải ngày công việc.

- [x] Đồng ý cấu trúc CV, trích dẫn nguồn và đáp án ca Data chồng timeline.
- [x] Đồng ý cấu trúc CV, trích dẫn nguồn và đáp án ca DevOps có CKS hết hạn.
- [x] Đồng ý cấu trúc CV, trích dẫn nguồn và khoảng điểm ca DevOps thiếu thời lượng/khớp một phần.

Người duyệt: Người dùng (xác nhận trong phiên chat).

Ngày duyệt: 16/10/2026.

Ghi chú / chỉnh sửa: Đã tick đủ các mục và xác nhận đã duyệt; không có yêu cầu chỉnh sửa đáp án trong xác nhận này.

## 4. Duyệt và chạy

1. Đọc nguồn và đáp án, tick những mục thực sự đồng ý; ghi tên, ngày và chỉnh sửa.
2. Báo đã duyệt để đồng bộ JSON: các `reference_jds.*.review` và `cases[].reference.review`
   thành `approved`, có reviewer và notes; dataset thành `reviewed`, có `label_reviewers`
   và `label_review_notes`. **Tick Markdown chưa tự đổi trạng thái trong JSON.**
3. Không chỉnh đáp án theo output chỉ để đạt điểm cao. Thay đổi đáp án phải có lý do
   từ nguồn và lưu kết quả mới riêng; không ghi đè kết quả cũ.

Kiểm tra cấu hình, không gọi AI và không ghi kết quả:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session benchmark/datasets/matching_boundary_smoke_20261016.json --smoke --repetitions 1 --session-dir benchmark/runs/matching_boundary_20261016_smoke_r1
```

Sau khi JSON đã được duyệt, chạy thật 9 đánh giá:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session benchmark/datasets/matching_boundary_smoke_20261016.json --smoke --repetitions 1 --session-dir benchmark/runs/matching_boundary_20261016_smoke_r1 --live
```

Nếu muốn thử kỹ thuật khi chưa duyệt, thêm `--allow-provisional` và chọn thư mục
`benchmark/runs/matching_boundary_20261016_provisional_r1`. Đây không phải kết quả
trên golden dataset đã chốt. Lệnh `--live` có gọi API thật và phát sinh chi phí.
Đổi code/dataset/provider/model thì dùng thư mục mới để không trộn fingerprint.
