# MVP40 v3 — smoke theo 8 lô JD

Một dataset gốc: [mvp40_8jd_40cv_v3.json](datasets/mvp40_8jd_40cv_v3.json).
Phiếu duyệt: [MVP40_V3_REVIEW.md](datasets/MVP40_V3_REVIEW.md).
Không sao chép 40 đáp án thành tám dataset để tránh lệch phiên bản khi chỉnh sửa.

Ngày 17/10/2026, Dat đã duyệt cả 8 JD và 40 đáp án CV, gồm bổ sung lô 3;
JSON đầy đủ và smoke dẫn xuất đã đồng bộ, có trạng thái `reviewed`.

## Các lô

| `--jd-batch` | JD ID | Vị trí | Số cặp | Đánh giá / 1 lần lặp |
| --- | --- | --- | ---: | ---: |
| 1 | vi-java | Java Software Engineer | 5 | 15 |
| 2 | vi-frontend | Middle Frontend | 5 | 15 |
| 3 | vi-data | Data Analyst Intern | 5 | 15 |
| 4 | vi-qa | Senior QA / Automation Tester | 5 | 15 |
| 5 | en-fullstack | Full Stack Engineer | 5 | 15 |
| 6 | en-backend | Backend Engineer | 5 | 15 |
| 7 | en-data | Data Analyst | 5 | 15 |
| 8 | en-software | Software Engineer | 5 | 15 |

Tổng vòng đầu: **40 cặp × 3 phương pháp × 1 lần = 120 đánh giá**.
Mỗi lô khoảng 20 cuộc gọi chat trước retry, cộng embedding; không phải 15 request API.
Không tạo mẫu mới, đổi nguồn, trọng số, alias hay đáp án của v3. Ba bộ smoke đã
chạy vẫn giữ nguyên; hai bộ bổ sung không nằm trong 40 cặp này.

`--jd-batch N` chọn **tất cả năm cặp của một JD**, mặc định 1 lần lặp. Không thêm
`--smoke`: tùy chọn đó vẫn chỉ chọn ba ca đại diện và không dùng chung với batch.
Số lô theo thứ tự `reference_jds` trong JSON; bảng này ứng với v3 hiện tại.

## Quy trình từng lô

1. Mở đúng section JD trong phiếu duyệt; đọc JD gốc, các quyết định diễn giải,
   năm CV và structured facts/pairing/điểm tham chiếu. Tên case có chữ `match`
   không tự có nghĩa đáp án ≥70. Nhiều đáp án là khoảng điểm hoặc nhãn null;
   không tự ép thành một điểm cố định.
2. Tick các mục thực sự đồng ý, ghi tên/ngày/chỉnh sửa và báo số lô đã duyệt để
   đồng bộ review vào JSON. Chỉ tick Markdown chưa đủ cho runner.
3. JSON cần `reference_jds.<jd_id>.review` và **cả năm** `cases[].reference.review`
   của lô thành `approved`, có reviewer và notes. Runner chỉ kế thừa những xác
   nhận đã có này, không tự duyệt đáp án và không yêu cầu duyệt bảy JD còn lại.
   Dataset gốc vẫn provisional tới khi duyệt đủ toàn bộ; không tự đổi cờ toàn bộ
   thành reviewed khi mới duyệt một lô.
   Golden hiện hành tách `state` khỏi điểm: 0 điểm có thể `unknown` khi chưa có
   bằng chứng; `err` khi đã đối chiếu không đáp ứng. Evaluator mới chấm cả nhãn
   unknown. Không hồi tố nhãn hoặc báo cáo của run cũ; dùng thư mục mới sau đổi contract.
   Lô Frontend bổ sung có credit_minimum/maximum riêng cho CI/CD cơ bản và UX tốt;
   các ô duyệt cũ không tự phê duyệt những điều kiện/đáp án mới. Duyệt lại phần
   bổ sung và 5 CV trước khi chạy live chính thức.
4. Chạy preflight rồi live cho đúng lô. Đọc summary, parsed CV/JD, bằng chứng,
   nhận xét/câu hỏi; điểm trong khoảng không chứng minh parse đầy đủ.
5. Có lỗi: giữ kết quả gốc, sửa quy tắc chung + unit regression, test lại lô lỗi
   và các ca cũ liên quan vào thư mục/fingerprint mới. Không chỉnh golden để đạt điểm.
6. Khi code ổn định, duyệt đủ và chạy full ba lần lặp. Không cộng các phiên khác
   code/config thành phép đo độ ổn định hoặc thành một benchmark cuối duy nhất.

## Lệnh chạy — từ thư mục gốc repo

Kiểm tra lô 1, **không gọi AI, không ghi file run**:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --jd-batch 1 --repetitions 1
```

Sau khi đã duyệt JD + năm đáp án của lô 1:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --jd-batch 1 --repetitions 1 --live
```

Thay `1` bằng `2` … `8` để chạy lô kế tiếp, **mỗi lần một lô**, xem kết quả trước
khi chạy tiếp. Chưa duyệt mà chỉ muốn thăm dò kỹ thuật thì thêm
`--allow-provisional`; kết quả đó không phải bằng chứng trên golden đã chốt.

Provider, model, temperature, embedding và pacing lấy từ `.env` như runner hiện
có. Mặc định 3 workers, Google 14 RPM/OpenAI 60 RPM, headroom 0.8; giới hạn nhà
cung cấp và security từng call vẫn áp dụng. CLI không dùng trần 300 call/giờ của app.
Giữ hai terminal app nếu cần demo; benchmark này không cần app server hay DB.

Bộ đếm pacing cục bộ thuộc từng thư mục run, còn quota thật dùng chung theo
tài khoản/project. Không chạy nhiều lô đồng thời trên cùng project; khi chuyển
sang thư mục/lô mới, nên chờ ít nhất **60 giây** sau lượt trước để không dồn cửa
sổ RPM/TPM. Các lời gọi từ app/thiết bị khác dùng cùng project cũng tiêu quota.

Kết quả tự vào thư mục riêng dạng:

```text
benchmark/runs/mvp40_v3_<provider>_<model>_jd_batch_01_<fingerprint>/
```

Có `dataset_snapshot.json`, journal append-only, summary, results và phiếu review
output như trước. Key không nằm trong tên thư mục/fingerprint metadata.
Thay code, đáp án của lô, provider/model/config thì mặc định chọn thư mục mới.
Duyệt/sửa đáp án của **JD khác** không làm đổi fingerprint dữ liệu của lô cũ.

Muốn tự đặt thư mục, thêm `--session-dir benchmark/runs/mvp40_v3_batch01_r1`.
Sau khi sửa code, chọn `..._r2`; không ép resume khác fingerprint.
Bị dừng giữa chừng khi code/config/đáp án của lô không đổi: chạy lại **đúng lệnh**
để tiếp tục phần thiếu. Lượt lỗi đã lưu chỉ thử lại khi thêm `--retry-failed`.
Chạy lại lệnh đã hoàn tất sẽ không gọi lại các lượt thành công; muốn phép đo mới
thì chọn thư mục mới hoặc đặt `--repetitions 3` cho kế hoạch mới.

## Vòng cuối trên code đã chốt

Sau khi duyệt toàn bộ và đồng bộ `label_status=reviewed` của v3:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_session --repetitions 3 --live
```

Không có `--jd-batch` hoặc `--smoke`: **40 × 3 × 3 = 360 đánh giá**. Phạm vi vẫn
chỉ text → parse → matching → giải thích; không thay thế kiểm thử upload, DB, UI.
