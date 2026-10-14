# Benchmark và đo mức độ sử dụng

## Benchmark cố định và so sánh hồi quy

Bộ `benchmark/datasets/mvp40_8jd_40cv.json` có 40 cặp, 8 JD, nhãn provisional.
Không coi nhãn tạm là đánh giá tuyển dụng chuyên gia. Giữ nguyên bộ test, ngưỡng,
model, prompt, trọng số và embedding khi so sánh thay đổi code.

Kiểm tra dữ liệu không gọi AI:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/mvp40_8jd_40cv.json
```

Chạy mới thực tế (gửi dữ liệu tới provider và có thể phát sinh phí):

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/mvp40_8jd_40cv.json --live --repetitions 3
```

Xuất báo cáo riêng tư offline từ run vừa tạo:

```powershell
.\.venv\Scripts\python.exe -m benchmark.dashboard benchmark/runs/<run_moi> --output output/benchmark/report.html
```

So sánh với baseline đã giữ nguyên (từ chối dataset hoặc cấu hình không tương thích):

```powershell
.\.venv\Scripts\python.exe -m benchmark.dashboard benchmark/runs/<run_moi> --before benchmark/runs/<baseline> --output output/benchmark/comparison.html
```

JSON/HTML có TP, FP, TN, FN, Precision, Recall, F1, coverage, success rate,
median/P95 latency và kết quả từng JD. Classification chỉ tính lượt hợp lệ có
nhãn. Lỗi không biến thành nhãn âm hoặc điểm 0. Mẫu số 0 báo N/A. Các lượt lặp
không độc lập về mặt thống kê. Skill metrics chỉ tính mục có phán đoán rõ;
đọc cùng skill coverage ở summary.json để không bỏ qua mục thiếu/mâu thuẫn.
P95 dùng nearest-rank, báo riêng toàn bộ lượt và lượt thành công.
Thay đổi điểm không tự chứng minh chất lượng tốt hơn.
Metric_version hiện giữ v4 cho phép so sánh các run cũ; các chỉ số bổ sung
không thay phép đo cũ. Run legacy suy ra nhãn từ correctness đã lưu, không dùng AI.

Đây là benchmark dịch vụ AI trên văn bản, không đo upload, PDF parser, DB hay UI.
Test luồng end-to-end cần môi trường test riêng. Không tự chạy lại live để tiết
kiệm quota. Báo cáo từ run đã lưu chỉ là kết quả lịch sử, không chứng minh commit mới.

## Analytics người dùng

Chạy migration chuẩn rồi restart backend và build frontend:

```powershell
.\.venv\Scripts\python.exe -m scripts.migrate
cd frontend
npm run build
```

Trang `/usage` (Mức độ sử dụng trong sidebar) cho phép đồng ý/tắt ghi nhận,
xem thống kê và xóa lịch sử analytics của riêng tài khoản. Mặc định tắt.
Admin xem tổng hợp toàn ứng dụng; HR/HM chỉ xem chính mình. Không public số liệu.
Không thu text, CV, email, nội dung clipboard, query URL hoặc ID hồ sơ trong event.
ID tài khoản nội bộ phục vụ phân quyền, không phải dữ liệu ẩn danh hoàn toàn.

Sự kiện tương tác ghi bằng frontend sau response thành công. Đây là telemetry
client, không phải audit quyết định tuyển dụng: có thể thiếu do tắt consent,
đóng tab, mất mạng hoặc bị giả mạo bởi chính tài khoản đó. Không dùng để trả
thưởng hay chứng minh quyết định. Upload/pipeline HTTP 202 không ghi hoàn thành.
Copy chỉ ghi sau khi clipboard.writeText thành công, không đọc clipboard.
Đọc evidence API đếm lượt tải đánh giá, chưa chứng minh người dùng đã đọc kỹ.
Active time lấy mẫu mỗi giây khi tab visible và hoạt động gần đây (<60s),
gửi theo 30s, tối đa 60s/event. Không phải thời gian tiết kiệm được.
Không dùng click nhiều hoặc thời gian lâu để tự kết luận hữu ích.

Backend có allowlist, extra=forbid, auth bắt buộc, event UUID chống trùng và
giới hạn 60 event/phút/tài khoản. Analytics failure không chặn nghiệp vụ.
Không có bên thứ ba hoặc session replay. DB migration chỉ thêm bảng, không
thay bảng nghiệp vụ. Dữ liệu không tự xóa sau 90 ngày (90 chỉ là cửa sổ xem);
cần chính sách retention trước khi mở rộng production.

Không gọi full funnel hoặc conversion vì chưa liên kết ứng viên/đợt tuyển
trong event. Biểu đồ là số lượt theo thao tác; một hồ sơ có thể có nhiều lượt.
Phản hồi hữu ích có ba lựa chọn, chưa xác minh theo mỗi hồ sơ. Tương lai có thể
ghép aggregate workflow trong DB để tính funnel chính xác theo job/application.
