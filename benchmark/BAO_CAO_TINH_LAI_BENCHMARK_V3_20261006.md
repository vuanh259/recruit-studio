# Báo cáo tính lại benchmark với phép đo v3

Tính lại offline trên output đã lưu ngày 06/10/2026; không gọi AI, không chạy lại sản phẩm.
Fit Score, kết luận phù hợp, thời gian và lỗi giữ nguyên. Báo cáo gốc là số đo lịch sử.
Nhãn thiếu hồ sơ người duyệt được đánh giá như provisional; chưa phải đáp án chuyên gia.

Alias chỉ áp dụng cho tên kỹ năng nguyên mục. Không tách mục gộp hoặc suy đoán phán đoán thiếu.
Accuracy kỹ năng gồm cả mục thiếu trong mẫu số; coverage báo tỷ lệ mục có phán đoán rõ ràng.
CV/JD evidence được phân loại theo hợp đồng adapter: skill không khớp của Recruit Studio dùng JD; các evidence khác dùng CV.
Đây là nguồn suy ra, có lưu source_attribution trong CSV review; chưa phải xác minh nhận định được bằng chứng hỗ trợ.

## recruit-studio-real-smoke-test

Nguồn: `run_20261006T132254_663837Z`; 2 case; nhãn: provisional.

| Phương pháp | Thành công | Đúng phù hợp | Kỹ năng cũ | Kỹ năng v3 | Coverage kỹ năng | Đúng trên mục đã đánh giá | Mục thiếu / xung đột | Trích dẫn CV cũ (trộn nguồn) | Trích dẫn CV v3 | Trích dẫn JD v3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rule_based | 2/2 | 50.00% | 60.00% | 60.00% | 60.00% | 100.00% | 4 / 0 | 100.00% | 100.00% | N/A |
| llm_only | 2/2 | 100.00% | 90.00% | 100.00% | 100.00% | 100.00% | 0 / 0 | 92.31% | 92.31% | N/A |
| recruit_studio | 2/2 | 0.00% | 90.00% | 100.00% | 100.00% | 100.00% | 0 / 0 | 75.36% | 100.00% | 100.00% |

Tỷ lệ CV cũ và v3 khác mẫu số nên không được hiểu là sản phẩm đã cải thiện.

## real-option2-vietnamese-tinixai

Nguồn: `run_20261006T133648_516638Z`; 2 case; nhãn: provisional.

| Phương pháp | Thành công | Đúng phù hợp | Kỹ năng cũ | Kỹ năng v3 | Coverage kỹ năng | Đúng trên mục đã đánh giá | Mục thiếu / xung đột | Trích dẫn CV cũ (trộn nguồn) | Trích dẫn CV v3 | Trích dẫn JD v3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rule_based | 2/2 | 100.00% | 60.00% | 60.00% | 60.00% | 100.00% | 4 / 0 | 100.00% | 100.00% | N/A |
| llm_only | 2/2 | 100.00% | 50.00% | 50.00% | 50.00% | 100.00% | 5 / 0 | 97.62% | 97.62% | N/A |
| recruit_studio | 2/2 | 50.00% | 80.00% | 100.00% | 100.00% | 100.00% | 0 / 0 | 50.00% | 100.00% | 100.00% |

Tỷ lệ CV cũ và v3 khác mẫu số nên không được hiểu là sản phẩm đã cải thiện.

## real-option1-english-livecareer

Nguồn: `run_20261006T134508_602148Z`; 2 case; nhãn: provisional.

| Phương pháp | Thành công | Đúng phù hợp | Kỹ năng cũ | Kỹ năng v3 | Coverage kỹ năng | Đúng trên mục đã đánh giá | Mục thiếu / xung đột | Trích dẫn CV cũ (trộn nguồn) | Trích dẫn CV v3 | Trích dẫn JD v3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| rule_based | 2/2 | 50.00% | 0.00% | 0.00% | 0.00% | N/A | 10 / 0 | N/A | N/A | N/A |
| llm_only | 2/2 | 100.00% | 20.00% | 20.00% | 20.00% | 100.00% | 8 / 0 | 84.78% | 84.78% | N/A |
| recruit_studio | 1/2 | 0.00% | 80.00% | 80.00% | 80.00% | 100.00% | 1 / 0 | 77.27% | 100.00% | 100.00% |

Tỷ lệ CV cũ và v3 khác mẫu số nên không được hiểu là sản phẩm đã cải thiện.

## Kết luận

Các thay đổi phản ánh phép đo mới trên cùng output, không phải chất lượng model mới.
Các lượt gộp tên kỹ năng vẫn có coverage thấp; không thể khôi phục phán đoán nguyên tử bằng cách đoán.
Độ ổn định vẫn N/A vì mỗi case chỉ chạy một lần. Review ngữ nghĩa vẫn chưa hoàn tất.
Cần duyệt nhãn, bổ sung ca khó và chạy lặp trước khi dùng kết quả để kết luận chất lượng tuyển dụng.

Chi tiết tính lại được lưu local trong `benchmark/runs/rescore_20261006T143950_565594Z` (ignored by Git).
