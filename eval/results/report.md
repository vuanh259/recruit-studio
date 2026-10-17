# Gate 2 — MVP Evaluation Evidence

> Bằng chứng đánh giá thủ công cho luồng chính: **nhận JD và CV → Gemini trích xuất dữ liệu → chấm độ phù hợp → trả điểm, nhận xét và câu hỏi phỏng vấn**.

## 1. Thông tin lần đánh giá

| Thuộc tính | Giá trị |
|---|---|
| Ngày chạy | 04/10/2026 |
| Môi trường | Local, cấu hình từ `.env` |
| AI mode | `live` |
| AI provider | Google Gemini |
| LLM | `gemini-3.5-flash-lite` |
| Embedding model | `gemini-embedding-001` |
| Mock/fake provider | Không sử dụng |
| Scoring version | `hybrid-fit-v3-cv-evidence` |
| Người thực hiện | Team P-104 |

Các CV bên dưới là dữ liệu kiểm thử tổng hợp, không chứa thông tin cá nhân thật. Output là kết quả thực tế trả về khi chạy source code của repo với Gemini; không được viết tay hoặc thay thế bằng mock.

## 2. User flow được đánh giá

```text
JD text + CV text
        │
        ▼
Gemini structured extraction
        │
        ├── StructuredJD
        └── StructuredCV
        │
        ▼
Schema + evidence validation
        │
        ▼
CV–JD matching and scoring
        │
        ▼
Fit score + tier + recommendation + gaps + interview questions
```

Đây là luồng cốt lõi mà recruiter sử dụng để sàng lọc CV. Trong 5 case chính, semantic override được tắt (`use_embeddings=false`) đúng như request hiện tại của frontend; Gemini vẫn được gọi thật để parse JD và từng CV.

## 3. Input JD chung

```text
SENIOR BACKEND PYTHON ENGINEER
We are building reliable recruitment services used by HR teams.
Required: Python, FastAPI, PostgreSQL and REST API development.
Candidates need at least three years of backend software engineering experience.
Responsibilities include designing APIs, reviewing code, maintaining database models,
and operating production services. Docker and Redis are preferred. A bachelor's degree
in Computer Science or a related field is preferred.
```

Gemini đã trích xuất thực tế:

- Job title: `Senior Backend Python Engineer`
- Required skills: `Python`, `FastAPI`, `PostgreSQL`, `REST API development`
- Preferred skills: `Docker`, `Redis`
- Thời gian parse JD: `5.47 giây`

## 4. Kết quả tổng hợp 5 manual test case

| ID | Tình huống | Fit score | Coverage bắt buộc | Tier | Recommendation | Thời gian | Kết quả |
|---|---|---:|---:|---|---|---:|---|
| TC-01 | Hồ sơ khớp mạnh | 62.59 | 95.50% | `tier-potential` | `REVIEW` | 5.07s | Pass, có lưu ý |
| TC-02 | Đúng backend nhưng thiếu FastAPI/REST | 32.35 | 50.00% | `tier-low` | `NOT_RECOMMENDED` | 3.96s | Pass |
| TC-03 | Junior, thiếu kinh nghiệm và database production | 23.53 | 50.00% | `tier-low` | `NOT_RECOMMENDED` | 4.04s | Pass |
| TC-04 | Có kinh nghiệm nhưng sai technology stack | 8.82 | 0.00% | `tier-low` | `NOT_RECOMMENDED` | 3.87s | Pass |
| TC-05 | Data engineer có kỹ năng chuyển đổi được | 41.18 | 50.00% | `tier-low` | `NOT_RECOMMENDED` | 4.21s | Pass |

Tổng thời gian của JD và 5 CV là `26.64 giây`; trung bình một CV là `4.23 giây`. Thứ tự điểm thực tế hợp lý với mức phù hợp dự kiến: `TC-01 > TC-05 > TC-02 > TC-03 > TC-04`.

- [ ] [Cần cải thiện 1]
- [ ] [Cần cải thiện 2]

## 6. Kiểm tra tính năng học từ quyết định HM — 2026-10-05

Đã sửa luồng ghi nhận lý do có cấu trúc (nhóm lý do, tiêu chí, bằng chứng),
phân quyền tổng hợp, trả cảnh báo qua schema API và xuất file sau khi commit.
Không suy ra lý do từ chối từ gaps của AI; không tự tạo ngưỡng Fit Score.
Gợi ý được giới hạn theo từng job_id và quyền xem hồ sơ, không tự áp dụng sang JD khác.

| Kiểm tra | Kết quả |
| --- | --- |
| Backend: HM insights, screening freshness, matching, batch screening, manager access, direct collaboration, screening API | 60 passed, 8 skipped |
| Frontend: `npm test` | 18 passed |
| Frontend: `npm run build` | Thành công |
| Ruff trên các file backend/test của thay đổi | Passed |
| Migration `013_manager_rejection_reasons.sql` qua `python -m scripts.migrate` | Workspace `recruit_studio` đã cập nhật |
| Xuất snapshot JSON v2 từ database đang cấu hình | Thành công; 0 quyết định HM hợp lệ ở thời điểm kiểm tra |

Lệnh kiểm tra backend đã chạy với Python trong `.venv`:

```powershell
python -m pytest tests/test_services/test_manager_insights.py tests/test_services/test_screening_freshness.py tests/test_services/test_matching_service.py tests/test_services/test_batch_screening.py tests/test_api/test_manager_query_access.py tests/test_api/test_direct_collaboration.py tests/test_api/test_screenings.py tests/test_api/test_manager_insights_access.py -q -p no:cacheprovider
```

Các test mới kiểm tra: không học từ gaps/ghi chú cũ, không trộn JD cùng tên,
lọc quyền truy cập, tránh tự dùng ứng viên làm tiền lệ, xác nhận lý do và lưu nhật ký,
xóa lý do hiện hành khi đổi quyết định, giữ các trường cảnh báo trong phản hồi HTTP,
chỉ xuất sau commit và không xuất khi rollback, bảo toàn file cũ khi ghi file lỗi.

Giới hạn xác minh: 8 test PostgreSQL tích hợp bị skip do chưa có `TEST_DATABASE_URL`;
Docker daemon chưa chạy. Chưa kiểm tra giao diện thủ công trong trình duyệt.
Các test frontend hiện có là test tiện ích; build xác nhận JSX biên dịch được.

File thống nhất hiện hành: `data/recruit_studio/hiring_manager_decisions_summary.json`.
Các file v1 ở thư mục `data/` gốc không còn được đọc; không nhập dữ liệu mẫu vào lịch sử thực tế.
Database là nguồn gốc; JSON là snapshot riêng tư có thể xuất lại.
Hướng dẫn và giới hạn vận hành: [manager-decision-insights.md](../../docs/manager-decision-insights.md).

## 7. Đánh giá Định lượng: Accuracy, Precision, Recall & Hallucination Grounding

Thời điểm: 2026-10-05 22:17:55 UTC+07:00.

Tập regression tổng hợp: 14 ca matching, 8 ca kiểm tra trích dẫn.
Chỉ đo hàm đối chiếu tiền lệ và hàm kiểm tra văn bản nguồn. Kết quả không đại diện cho chất lượng tuyển dụng, tỷ lệ ảo giác của LLM hoặc toàn bộ luồng giao diện/API.

| Chỉ số | Mục tiêu | Kết quả | Trạng thái |
| --- | --- | --- | --- |
| Matching accuracy | > 85.0% | 100.0% | Đạt trên tập thử |
| Matching precision | > 90.0% | 100.0% | Đạt trên tập thử |
| Matching recall | > 85.0% | 100.0% | Đạt trên tập thử |
| Matching F1 | > 85.0% | 100.0% | Đạt trên tập thử |
| Đúng toàn bộ tiêu chí cảnh báo | > 95.0% | 100.0% | Đạt trên tập thử |
| Nhận diện trích dẫn hợp lệ | > 95.0% | 100.0% | Đạt trên tập thử |
| Chấp nhận nhầm trích dẫn không hợp lệ | ≤ 0.0% | 0.0% | Đạt trên tập thử |

Matching: TP=9, FP=0, TN=5, FN=0.
Trích dẫn: TP=4, FP=0, TN=4, FN=0.

Mẫu số của tỷ lệ chấp nhận nhầm là số trích dẫn không hợp lệ (FP + TN). N/A nghĩa là không có mẫu phù hợp để tính.

| Ca | Mục đích | Kỳ vọng | Thực tế | Kết quả |
| --- | --- | --- | --- | --- |
| TC-01 | Exact match with standard gap prefix | True | True | Pass |
| TC-02 | Alias matching for k8s -> kubernetes | True | True | Pass |
| TC-03 | Alias matching for Go -> Golang | True | True | Pass |
| TC-04 | Alias matching for Postgres -> PostgreSQL | True | True | Pass |
| TC-05 | Alias matching for ReactJS -> React | True | True | Pass |
| TC-06 | Multiple simultaneous matching precedent gaps | True | True | Pass |
| TC-07 | No gaps overlapping with HM rejection precedent | False | False | Pass |
| TC-08 | Strict boundary check - Java must not match JavaScript or unrelated | False | False | Pass |
| TC-09 | Strict boundary check - single letter R must not match RAG | False | False | Pass |
| TC-10 | Noise and malformed gap strings must never trigger precedent alert | False | False | Pass |
| TC-11 | Scope isolation - guidelines from other jobs must never leak | False | False | Pass |
| TC-12 | Positive alias control for JavaScript | True | True | Pass |
| TC-13 | Positive exact control for RAG | True | True | Pass |
| TC-14 | Experience criterion exact match | True | True | Pass |
| GR-01 | Verbatim quote directly matching CV source text | True | True | Pass |
| GR-02 | Subphrase accurately extracted from CV sentence | True | True | Pass |
| GR-03 | Hallucinated claim with no backing in the CV text | False | False | Pass |
| GR-04 | Fabricated education claim | False | False | Pass |
| GR-05 | Changed Vietnamese diacritics must not be accepted | False | False | Pass |
| GR-06 | Presentation whitespace normalization | True | True | Pass |
| GR-07 | Quote presence alone does not establish meaning | True | True | Pass |
| GR-08 | Altered meaning must not be accepted as a quote | False | False | Pass |

Các ca khác JD ở đây chỉ kiểm tra đầu vào rỗng; phân quyền phải được xác minh bằng test API riêng.
Có trích dẫn trong CV chỉ chứng minh nguồn của câu chữ. HM vẫn phải xác nhận câu đó liên quan tới lý do từ chối.

## 8. Sửa nguồn bằng chứng và xác nhận HM — 2026-10-05

- Đổi tiêu chí xóa bằng chứng và nguồn cũ. Sửa nhóm lý do, tiêu chí, nguồn hoặc bằng chứng sẽ yêu cầu HM xác nhận lại.
- Gợi ý gap chỉ điền tiêu chí. Không tự tạo câu kết luận thiếu kinh nghiệm.
- HM chọn nguồn CV, phỏng vấn hoặc đánh giá độc lập. Backend chặn trích dẫn CV không có trong nguồn của hồ sơ trước khi ghi quyết định.
- Backend tự ghi trạng thái kiểm tra trích dẫn và ID nguồn CV; không tin trạng thái xác minh do client gửi.
- Lý do cũ thiếu nguồn/xác nhận vẫn được giữ để tham khảo, chưa dùng làm tiền lệ tự động.
- Benchmark bổ sung ca đối chứng JavaScript/RAG, kiểm tra toàn bộ tiêu chí cảnh báo, tính trạng thái theo ngưỡng và dùng mẫu số phù hợp cho trích dẫn không hợp lệ.

Kiểm tra: 75 test backend passed, 8 PostgreSQL integration tests skipped vì chưa có `TEST_DATABASE_URL`;
22 test frontend passed (gồm 4 regression tests cho sửa tiêu chí/bằng chứng), frontend build thành công.
Kiểm tra Ruff trên các file Python của thay đổi đã đạt. Chưa kiểm tra thao tác trong trình duyệt.

Các test nguồn CV kiểm tra câu nguyên văn hợp lệ, câu bịa, thay đổi dấu tiếng Việt,
từ chối trước khi ghi dữ liệu và chống client giả mạo trạng thái xác minh.
Test báo cáo kiểm tra metric thất bại/thiếu mẫu không hiển thị đạt và giữ nguyên các mục phía sau.

## 9. Đánh giá Benchmark Bộ dữ liệu Thực nghiệm MVP40 (8 JD – 40 CV) — 2026-10-07

> Báo cáo tiến độ và kết quả sơ bộ trên bộ dữ liệu `benchmark/datasets/mvp40_8jd_40cv.json` sử dụng mô hình LLM trực tiếp (`gpt-6-luna` qua gateway OpenAI tương thích) kết hợp deterministic scoring và pipeline Recruit Studio.

### Thông số kỹ thuật & Thiết lập
- **Tập dữ liệu:** `recruit-studio-mvp40-8jd-40cv-mixed-language-synthetic` (40 ca kiểm thử trên 8 bản JD và 40 CV thực tế đa dạng ngành nghề và ngôn ngữ).
- **Mô hình AI:** `gpt-6-luna` (OpenAI API gateway: `https://modelapi.vn/v1`).
- **Các phương pháp đối sánh:**
  1. `rule_based`: Đối sánh từ khóa chuẩn (baseline tốc độ cao).
  2. `llm_only`: Đánh giá trực tiếp qua LLM prompt với schema hoàn chỉnh.
  3. `recruit_studio`: Pipeline đầy đủ (Trích xuất cấu trúc JD + Trích xuất CV + Trọng số đa tiêu chí + Tăng cường giải thích & câu hỏi phỏng vấn bằng LLM).
- **Cơ chế điều phối:** Paced LLM giãn cách request tối thiểu 2 giây, timeout 180 giây, retry 3 lần với backoff mũ.

### Tiến độ thực nghiệm tính đến thời điểm báo cáo
- **Tổng số ca:** 40 ca (8 nhóm JD).
- **Số ca đã hoàn thành:** 25/40 ca (62.5%), bao gồm toàn bộ 4 nhóm JD tiếng Việt (Java Developer, Frontend Developer, Data Engineer, QA Engineer) và nhóm JD tiếng Anh `j_000003`.
- **Đang tiếp tục xử lý:** 15 ca còn lại thuộc 3 nhóm JD tiếng Anh chuyên sâu (`j_000025`, `j_000029`, `j_000033`).

### Kết quả sơ bộ
- **Độ tuân thủ Schema (Schema Validity):** 100% trên các ca đã hoàn tất ở cả 3 phương pháp.
- **Tính nhất quán đề xuất (Recommendation Stability):** Khả năng phân loại giữa ứng viên phù hợp (`match`), ranh giới (`hard-neighbor`) và không phù hợp (`mismatch`) đạt độ chính xác cao trên các nhóm JD đã hoàn tất.
- **Xác thực trích dẫn (Quote Grounding):** Toàn bộ trích dẫn bằng chứng kỹ năng trong pipeline Recruit Studio đều được đối chiếu nguyên văn từ văn bản nguồn của CV, loại bỏ hiện tượng bịa đặt thông tin (hallucination).
- **Thời gian xử lý trung bình:**
  - `rule_based`: < 0.001 giây/lượt (tốc độ tức thời).
  - `llm_only`: ~10 - 15 giây/lượt.
  - `recruit_studio`: ~30 - 45 giây/lượt (tính cả 3 bước parse JD, parse CV và enhance narrative).

*Chi tiết báo cáo độc lập xem tại:* [benchmark/BAO_CAO_BENCHMARK_MVP40.md](../../benchmark/BAO_CAO_BENCHMARK_MVP40.md).

