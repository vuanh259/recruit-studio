# Benchmark MVP40 — 14/10/2026

Đã hoàn tất **360/360 lượt đánh giá**: 40 cặp CV–JD, ba phương pháp, ba lần lặp. Kiểm tra không thiếu hoặc trùng lượt; 40 kiểm thử benchmark đạt trước khi chạy live.

[Dashboard HTML](reports/mvp40-20261014/report.html) · [Số liệu JSON](reports/mvp40-20261014/report.json) · [Kiểm tra hoàn tất](reports/mvp40-20261014/verification.json)

## Cấu hình

- Code được đo: `c2d6945`; dataset `datasets/mvp40_8jd_40cv.json`, 8 JD, nhãn **provisional**.
- Provider Google, model `gemini-3.5-flash-lite`; tắt fallback trong tiến trình để không trộn model.
- Ngưỡng phù hợp 70, trọng số lấy nguyên từ dataset. Không thay ngưỡng hoặc sửa output để cải thiện kết quả.
- Bật giải thích/câu hỏi, tắt embedding; parse mới trong mỗi lần lặp, không cache.
- Khoảng cách request 6 giây; retry tối đa 3 lần, backoff 30/60/120 giây; timeout mỗi lượt 360 giây.
- Model dùng sampling cố định và bỏ qua temperature được cấu hình.

## Kết quả

| Phương pháp | Output hợp lệ | Precision | Recall | F1 | Accuracy | Median / P95 (giây) |
|---|---:|---:|---:|---:|---:|---:|
| Rule-based | 120/120 | 83,33% | 50,00% | 62,50% | 70,00% | 0,0013 / 0,0036 |
| LLM-only | 112/120 | 67,44% | 53,70% | 59,79% | 65,18% | 9,07 / 11,48 |
| Recruit Studio | 118/120 | 100,00% | 10,34% | 18,75% | 55,93% | 15,41 / 36,43 |

Precision, Recall, F1 và Accuracy tính trên output hợp lệ có nhãn; lỗi vẫn nằm trong mẫu số tỷ lệ thành công. Có 7 lỗi validation, 2 lỗi HTTP và 1 lỗi parse JD. Latency bao gồm chờ và retry, tính cả lượt lỗi. Rule-based là baseline độ phủ từ khóa, không phải Fit Score có trọng số.

Ở ngưỡng 70, Recruit Studio ít chọn nhầm nhưng bỏ sót nhiều case được gán nhãn phù hợp. Tỷ lệ output hợp lệ cao không chứng minh chất lượng tuyển dụng cao. Cần rà lại nhãn và hiệu chỉnh ngưỡng trên tập phát triển riêng, rồi đánh giá trên tập giữ lại; không chỉnh ngưỡng dựa trên run này rồi gọi đó là kết quả kiểm thử độc lập.

## Hoàn tất và giới hạn

Tiến trình gốc dừng ở 352 lượt sau các lỗi giới hạn ứng dụng. Khi dịch vụ nhận request trở lại, chạy tiếp đúng 8 lượt thiếu trên cùng commit, dataset, model và protocol. Giữ nguyên 352 kết quả cũ, kể cả lỗi; không chạy lại để thay kết quả thất bại. Khoảng ngắt không nằm trong latency từng lượt. Checkpoint và hồ sơ resume được giữ riêng tại máy chạy.

Đây là benchmark dịch vụ AI trên văn bản, không đo upload, trích xuất PDF/DOCX, database, UI hoặc telemetry. Các lần lặp không độc lập về mặt thống kê. Nhãn synthetic/provisional chưa được HR xác nhận. Trích dẫn xuất hiện trong tài liệu chưa chứng minh nhận xét được hỗ trợ đúng; evidence và câu hỏi vẫn cần review thủ công.

Báo cáo sơ bộ ngày 07/10 dùng model và protocol khác, không phải baseline tương thích để kết luận hồi quy. Repo chỉ lưu số liệu tổng hợp; CV/JD, output AI thô, API key và checkpoint riêng tư không nằm trong các artifact của báo cáo này.
