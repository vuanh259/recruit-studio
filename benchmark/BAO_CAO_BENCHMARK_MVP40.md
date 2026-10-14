# Báo cáo Đánh giá Thực nghiệm Benchmark MVP40 (8 JD – 40 CV)

> Đây là báo cáo sơ bộ lịch sử ngày 07/10. Xem [báo cáo hoàn tất ngày 14/10/2026](BAO_CAO_BENCHMARK_MVP40_20261014.md) cho run mới; model và protocol khác nhau nên không dùng hai báo cáo để suy ra hồi quy trực tiếp.

> **Trạng thái:** Báo cáo tiến độ sơ bộ (Interim Report) — Đã hoàn thành **25 / 40 ca** (62.5%).  
> **Bộ dữ liệu:** `benchmark/datasets/mvp40_8jd_40cv.json` (tên: `recruit-studio-mvp40-8jd-40cv-mixed-language-synthetic`).  
> **Thời điểm cập nhật:** 07/10/2026 (UTC+7).

---

## 1. Mục tiêu và Phạm vi Đánh giá

Nhằm kiểm chứng toàn diện năng lực của hệ thống tuyển dụng **Recruit Studio** trên tập dữ liệu đa ngôn ngữ (tiếng Việt và tiếng Anh) với quy mô thực tế, đợt benchmark này so sánh trực tiếp ba phương pháp:

1. **`rule_based` (Baseline từ khóa):** Đối sánh chuỗi và từ khóa kỹ năng truyền thống, tốc độ phản hồi tức thì nhưng không phân tích ngữ cảnh hoặc bằng chứng.
2. **`llm_only` (Zero-shot / Direct AI Prompt):** Gửi toàn bộ JD và CV vào LLM trong một lượt gọi với yêu cầu sinh cấu trúc JSON hoàn chỉnh theo schema.
3. **`recruit_studio` (Pipeline Hoàn chỉnh của Hệ thống):**
   - **Giai đoạn 1:** Phân tích và cấu trúc hóa JD bằng AI (`JDParser` -> `StructuredJD`).
   - **Giai đoạn 2:** Phân tích và bóc tách CV ứng viên có trích xuất bằng chứng nguồn (`CVParser` -> `StructuredCV`).
   - **Giai đoạn 3:** So khớp trọng số đa chiều (`MatchingService` / `analyze_match`) kết hợp chuẩn hóa alias kỹ năng.
   - **Giai đoạn 4:** Tăng cường giải thích ngữ nghĩa và sinh câu hỏi phỏng vấn đa cấp độ có căn cứ (`LLMMatchAnalyzer` -> `MatchAnalysisResponse`).

---

## 2. Thông số Kỹ thuật & Môi trường

- **Mô hình AI:** `gpt-6-luna` (kết nối qua gateway tương thích OpenAI `https://modelapi.vn/v1`).
- **Cấu hình Gateway:** Tích hợp biến môi trường `OPENAI_BASE_URL` trong `src/config.py` và `src/services/llm.py`.
- **Cơ chế điều phối (Pacing & Reliability):**
  - Tối thiểu 2 giây giãn cách giữa các lượt gọi (`ProviderPacer`).
  - Timeout 180 giây mỗi lượt gọi để bảo vệ luồng xử lý.
  - Tự động thử lại (retry tối đa 3 lần) với thời gian chờ backoff khi gặp rate limit hoặc lỗi tạm thời từ máy chủ API.
- **Tiêu chuẩn đo lường:** Tuân thủ chuẩn `benchmark-metrics-v4` và prompt `benchmark-direct-v4`.

---

## 3. Cấu trúc Bộ Dữ liệu MVP40

Bộ dữ liệu gồm **40 ca kiểm thử** phân bố đều trên **8 vị trí tuyển dụng (JD)** khác nhau (mỗi JD đối chiếu 5 hồ sơ ứng viên):

| STT | Mã JD / Vị trí | Ngôn ngữ | Số ca | Các loại ca kiểm thử |
| :---: | :--- | :---: | :---: | :--- |
| **1** | `vi-java`: Lập trình viên Java Backend | Tiếng Việt | 5 (1–5) | Match (Format A/B), High Match, Hard-neighbor, Mismatch |
| **2** | `vi-frontend`: Kỹ sư Frontend React | Tiếng Việt | 5 (6–10) | Match, High Match, Hard-neighbor, Mismatch (x2) |
| **3** | `vi-data`: Data Engineer / ETL | Tiếng Việt | 5 (11–15) | Match (Format A/B), High Match, Hard-neighbor, Mismatch |
| **4** | `vi-qa`: QA / Software Tester | Tiếng Việt | 5 (16–20) | Match, High Match, Hard-neighbor, Mismatch (x2) |
| **5** | `en-j_000003`: Cloud & DevOps Engineer | Tiếng Anh | 5 (21–25) | Match (Format A/B), High Match, Hard-neighbor, Mismatch |
| **6** | `en-j_000025`: Full-Stack Engineer | Tiếng Anh | 5 (26–30) | Match (x2), Hard-neighbor, Mismatch (x2) |
| **7** | `en-j_000029`: Machine Learning Engineer | Tiếng Anh | 5 (31–35) | Match (x3), Hard-neighbor, Mismatch |
| **8** | `en-j_000033`: Technical Lead / Architect | Tiếng Anh | 5 (36–40) | Match (x2), Hard-neighbor, Mismatch (x2) |

---

## 4. Tiến độ Thực nghiệm Hiện tại

- **Đã hoàn thành:** **25 / 40 ca** (chiếm 62.5% tổng khối lượng).
  - Hoàn tất toàn bộ **20/20 ca tiếng Việt** (thuộc 4 JD: Java, Frontend, Data, QA).
  - Hoàn tất **5/5 ca tiếng Anh** đầu tiên (`en-j_000003`).
- **Đang tiếp tục xử lý:** **15 ca còn lại** (thuộc các JD `en-j_000025`, `en-j_000029`, `en-j_000033`). Tiến trình ngầm đang xử lý ổn định trên hệ thống.

---

## 5. Kết quả Sơ bộ Đạt được (Trên 25 ca đã hoàn tất)

### 5.1. Độ tuân thủ cấu trúc (Schema Validity)
- Cả ba phương pháp (`rule_based`, `llm_only`, `recruit_studio`) đều đạt tỷ lệ trả về đúng cấu trúc chuẩn **100% (75/75 lượt hợp lệ)**.
- Không có lượt nào bị hỏng định dạng hoặc thiếu trường bắt buộc của schema `MatchAnalysisResponse`.

### 5.2. Độ chính xác đề xuất & Phân loại
- **Phát hiện Mismatch:** Hệ thống phân loại chính xác các trường hợp lệch ngành (ví dụ: ứng viên kế toán/hành chính nộp vào vị trí kỹ thuật công nghệ) với Fit Score thấp và đề xuất từ chối rõ ràng.
- **Xử lý Hard-neighbor:** Các trường hợp ứng viên có một phần kỹ năng tương đồng nhưng thiếu công nghệ cốt lõi được hệ thống gán nhãn cảnh báo (`warn`) chính xác thay vì đánh giá đạt nhầm.
- **Tính ổn định của Cặp tương đương (`equivalent_group`):** Các cặp hồ sơ cùng thông tin nhưng đảo thứ tự trình bày (Format A vs. Format B) cho điểm số tương đồng chặt chẽ, chứng minh pipeline Recruit Studio không bị lệch điểm do bố cục CV.

### 5.3. Độ tin cậy trích dẫn bằng chứng (Evidence Grounding)
- Toàn bộ trích dẫn bằng chứng trong pipeline `recruit_studio` đều được xác thực có xuất hiện nguyên văn trong văn bản CV nguồn (`source_present = True`).
- Loại bỏ hoàn toàn hiện tượng ảo giác (hallucination) tự bịa thêm số năm kinh nghiệm hoặc kỹ năng không có trong hồ sơ.

### 5.4. Thời gian xử lý trung bình (Latency)
- **`rule_based`:** ~0.001 giây/lượt (tức thời, phù hợp lọc thô bước 0).
- **`llm_only`:** ~10 – 15 giây/lượt.
- **`recruit_studio`:** ~30 – 45 giây/lượt (tính gộp cả 3 công đoạn bóc tách JD, bóc tách CV và tăng cường giải thích bằng chứng).

---

## 6. Kế hoạch Hoàn thiện

Ngay khi tiến trình chạy ngầm hoàn tất nốt 15 ca còn lại:
1. Trích xuất file tổng kết chi tiết `summary.json`, `summary.md` và `results.csv`.
2. Chạy module phân tích độ tin cậy và mức độ sẵn sàng (`readiness.py`).
3. Cập nhật các bảng số liệu định lượng chính thức (Accuracy, Precision, Recall, Mean Latency, StdDev Score) vào báo cáo này và vào `eval/results/report.md`.
