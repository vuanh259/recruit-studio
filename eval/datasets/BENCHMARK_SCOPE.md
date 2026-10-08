# Benchmark cho luồng trích xuất rồi chấm điểm

Đợt chạy OpenAI thật trên mẫu MVP 10 JD, 27 CV và 30 cặp: [báo cáo 08/10/2026](../../benchmark/BAO_CAO_MVP_HF_LIVE_20261008.md). Dữ liệu chi tiết được giữ trong `benchmark/runs/hf_20261008_small_live_product/` và không commit vì chứa nội dung CV/JD.

Chức năng phù hợp ứng tuyển nhận CV/JD, trích xuất `StructuredCV` và `StructuredJD`, đối chiếu từng tiêu chí, rồi tính `fit_score`. **Benchmark chính kiểm tra chính chuỗi này**, không cần nhãn “HR sẽ tuyển/không tuyển”.

| Tầng | Dữ liệu chuẩn | Phép đo chính |
| --- | --- | --- |
| Trích xuất CV | `ground_truth` của 75 CV validation và 75 CV test, chỉ cho các trường ánh xạ được sang `StructuredCV` và có trong `resume_text` | Precision/recall/F1 kỹ năng, exact/normalized accuracy thông tin liên hệ, học vấn và kinh nghiệm; tỉ lệ evidence xuất hiện trong CV |
| Trích xuất JD | Trường nguồn có thể đối chiếu trong JD; với `required_skills`, `preferred_skills`, số năm và học vấn cần tạo đáp án theo từng đoạn JD vì nguồn không có nhãn cấu trúc tương đương | Precision/recall/F1 theo trường; tỉ lệ phân loại đúng bắt buộc/ưu tiên; tỉ lệ evidence xuất hiện trong JD |
| Đối chiếu và tính điểm | Cặp `StructuredCV`/`StructuredJD` có đáp án từng kỹ năng, tiêu chí và điểm tính trước, độc lập với mã chấm | Accuracy từng đối chiếu, sai số điểm theo tiêu chí và tổng, tính chất đơn điệu khi thêm kỹ năng phù hợp |
| Đầu cuối | Cùng cặp văn bản với đáp án cấu trúc đã kiểm tra | Lỗi trích xuất, lỗi đối chiếu và chênh lệch điểm so với chạy trên dữ liệu cấu trúc chuẩn; báo cáo riêng từng nguyên nhân |

Chạy bộ kiểm tra phép chấm độc lập hiện có:

```powershell
.\.venv\Scripts\python.exe -m scripts.eval.benchmark_scoring_oracles
```

Các tình huống và điểm kỳ vọng được ghi tay tại [`scoring_oracles.json`](scoring_oracles.json), không sinh từ kết quả của `analyze_match`. Chúng kiểm tra các trường hợp chắc chắn đúng: kỹ năng bắt buộc có/không, thiếu một trong hai kỹ năng, kỹ năng không liên quan, kỹ năng ưu tiên và học vấn, cùng phép chuẩn hóa trọng số khi JD không có đủ bốn tiêu chí. Đây là kiểm tra **tính đúng theo công thức của sản phẩm**, chưa đo chất lượng của parser trên văn bản thực. Khi đổi công thức, cập nhật đáp án theo đặc tả chấm điểm đã duyệt trước khi xem kết quả chạy.

Tập CV nguồn là CV tổng hợp tiếng Anh; JD là tiếng Việt. Kết quả đầu cuối vì thế chỉ áp dụng cho bài toán khác ngôn ngữ trên các mẫu đã chọn. `ground_truth` CV là nhãn trường do bên phát hành cung cấp, cần kiểm tra trường nào thực sự có trong `resume_text` trước khi tính lỗi parser. Nguồn JD không có nhãn đầy đủ cho `StructuredJD`, nên các trường này chưa thể có số liệu precision/recall đáng tin chỉ từ bảng Parquet.

MVP không có bước HR xác nhận mức phù hợp ứng tuyển. Ba nhóm cặp trong [danh sách lấy mẫu](CURATION.md) chỉ phục vụ chọn mẫu cân bằng; không dùng nhóm nghề làm đáp án cho điểm phù hợp hay quyết định tuyển dụng.
