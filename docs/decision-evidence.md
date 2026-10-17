# Cải thiện căn cứ HR–Hiring Manager và báo cáo phần 6

## Bốn thay đổi

1. Scorecard có hướng dẫn mức 1–5 và trường riêng: câu trả lời, quan sát, lý do chấm, việc cần hỏi tiếp.
   Ghi chú mẫu không được tự biến thành bằng chứng. Có thể lưu điểm chưa đủ căn cứ sau cảnh báo;
   điểm không tự đổi, câu chưa chấm không thành 0. Hướng dẫn này không phải rubric HR chuyên môn đã được thẩm định.
2. HM có bản đối chiếu tiêu chí JD đã xác nhận, trích dẫn CV, trạng thái HR kiểm chứng và lời đáp phỏng vấn.
   Không bịa quan hệ giữa câu hỏi và yêu cầu; câu hỏi giữ nguyên nhãn tiêu chí đã lưu. Điểm cũ và căn cứ thiếu được cảnh báo.
3. Cả chấp thuận và từ chối từ UI mới cần tiêu chí, nguồn, trích đoạn/quan sát, nhận định và bước tiếp theo;
   có trường nội dung còn chưa rõ. Không tự thêm lý do mặc định hoặc ra quyết định từ Fit Score.
   Trước khi lưu, HM xác nhận nếu còn cảnh báo. Nhận định riêng của HM không được gắn là trích dẫn CV.
   Backend đối chiếu quote với CV thuộc resume hiện tại hoặc câu phỏng vấn đã chấm thuộc đúng application.
   `evidence_verified` chỉ có nghĩa trích dẫn tồn tại trong nguồn, không chứng minh đánh giá đúng.
   Bối cảnh HM và cảnh báo được lưu vào audit, gửi lại trong phản hồi; đổi người nhận không kế thừa bối cảnh cũ.
4. Báo cáo workflow tách contract kỹ thuật, chất lượng căn cứ giả lập và khả năng cảnh báo thiếu căn cứ.
   Giữ phân nhóm tình huống, mẫu số và trạng thái duyệt; precision/recall cảnh báo là N/A nếu thiếu nhãn kỳ vọng hoặc output thực tế.

## Triển khai

Cần chạy migration `020_decision_evidence.sql` bằng quy trình migrate hiện có **trước khi dùng backend mới**.
Migration chỉ bổ sung JSONB mặc định rỗng vào scorecard, application và lịch sử quyết định;
không gán bằng chứng tự động cho dữ liệu cũ. API cũ vẫn nhận score/notes hoặc quyết định/notes,
nhưng hồ sơ cũ không được coi là đã có căn cứ có cấu trúc. Không sao chép bằng chứng cũ sang quyết định mới.
Những lượt cập nhật câu phỏng vấn vẫn theo cơ chế sửa điểm hiện có; migration không khôi phục lịch sử đã bị ghi đè từ trước.

Không thay đổi công thức trung bình phỏng vấn hay threshold thống kê offer-ready đang có;
các số đó không phải quyết định tuyển dụng và phải xem cùng cảnh báo căn cứ.
Lý do HM có cấu trúc mới không tự được suy diễn thành lý do từ chối SKILL_GAP hay cảnh báo tiền lệ:
phần tiêu chí từ chối và xác nhận nguồn hiện có vẫn được giữ riêng.

## Benchmark tiếp theo, không sửa kết quả cũ

Không sửa `benchmark/reports/20261017`, các CSV duyệt hoặc `workflow_v3.json` đã đóng băng để nâng tỷ lệ 60%.
Tạo reference phiên bản mới và duyệt độc lập trước khi chạy. Tùy chọn mới:

- Mỗi profile HM có thể ghi `expected_evidence_warning: true/false` sau khi người duyệt xác định kỳ vọng trước.
- Profile có `rationale` trỏ nguồn `INTERVIEW` dùng `interview_level: 1/2/3` thay vì hardcode UUID;
  runner liên kết ID của câu hỏi đã chấm trong chính application của lượt test.
- Mỗi câu hỏi tham chiếu có thể ghi `score_evidence` theo khóa điểm (`"1"` đến `"5"`) với bốn trường bằng chứng.
  Chỉ dùng nội dung đã được soạn/duyệt riêng; runner không sinh bằng chứng từ mức điểm hoặc tên profile.
- Không có nhãn kỳ vọng hoặc không quan sát output cảnh báo thì không đưa vào confusion matrix cảnh báo.
  Nhãn chưa approved phải ghi là thăm dò; warning classification không đo chất lượng ngữ nghĩa của câu trả lời.
- Lượt mới dùng protocol `overview-workflow-2-evidence-context`; hash code và migration tạo session mới,
  không kế thừa duyệt output cũ. Không thể lấy test contract 100% để kết luận chất lượng quyết định 100%.

Lệnh xem kế hoạch, chưa chạy DB/AI:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_workflows --part 6 --smoke
```

Muốn chạy DB thực phải bật Docker Engine/DB test riêng và đặt `TEST_DATABASE_URL`/`BENCHMARK_DATABASE_URL`
trỏ đúng DB thử nghiệm. Không dùng `DATABASE_URL` production làm đường lui.

## Giới hạn

Cảnh báo hiện kiểm tra cấu trúc, nguồn và liên kết hồ sơ, không chấm tính đúng/sai nội dung câu trả lời.
Để đo chất lượng nghiệp vụ, vẫn cần người duyệt đối chiếu câu hỏi, câu trả lời và căn cứ; chưa có số đo mới thì không tuyên bố tăng từ 60%.
Không gửi thông báo ngoài hệ thống, không gọi AI mới, không tự duyệt/loại ứng viên.
