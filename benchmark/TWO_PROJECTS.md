# MVP40 v2 — chạy Gemini bằng hai project, hai lượt nối tiếp

Luồng này không dùng GPT-6 Luna. Hai key thuộc hai project Gemini khác nhau, được bạn thay thủ công giữa hai lượt. Không đưa key vào lệnh, Git, log, hoặc gửi trong chat.

## Kế hoạch đã cấu hình

| Phần | Case | Số lần lặp | Lượt đánh giá | LLM cơ bản |
| --- | --- | --- | --- | --- |
| 1 — key của project 1 | 20 (10 Việt + 10 Anh, đủ 8 JD) | 3 | 180 | 240 |
| 2 — key của project 2 | 20 còn lại (10 Việt + 10 Anh, đủ 8 JD) | 3 | 180 | 240 |
| Tổng | 40 | 3 | 360 | 480 |

Số LLM là khi hoàn thành không lỗi/retry: chấm trực tiếp, parse JD, parse CV và giải thích. Embedding phát sinh thêm cho các kỹ năng cần đối chiếu. Cặp CV cùng nguồn đổi layout luôn nằm cùng phần. Không đổi gold, prompt, công thức chấm hoặc model giữa hai lượt.

## Giãn cách và hạn mức

- Ít nhất **20 giây giữa các request** của benchmark, dùng chung cho LLM, batch embedding và retry; khoảng 3 request/phút, 180 request/giờ khi không phải chờ thêm.
- Có trần rolling 14 request/60 giây và 300 request/3.600 giây; SQLite pacing được giữ lại qua hai phần và các lần chạy tiếp.
- Tắt retry nội bộ SDK **chỉ cho runner hai-project**; retry nằm ở một lớp đã qua gate, tối đa 3 retry/lượt, backoff tối thiểu 60 giây, tôn trọng `Retry-After` nếu lớn hơn.
- Embedding tách batch tối đa 100 chuỗi và 4.000 ký tự/batch, tránh SDK gửi nhiều HTTP request trong một slot. Cache kỹ năng vẫn hoạt động trong mỗi tiến trình; khởi động phần 2 tạo cache RAM mới.
- Kiểm tra các counter background/global/ký tự của ứng dụng trước mỗi slot; hết quota nội bộ thì chờ sang bucket giờ tiếp theo. **Không xóa/reset SQLite bảo mật, không nâng trần 300, không reset hạn mức khi đổi key.**
- Nếu quota project vẫn trả 429 sau retry, phần đang chạy dừng lại. Chạy tiếp cùng phần sau khi quota hồi phục. Bản ghi lỗi vừa gặp vẫn được giữ, không âm thầm biến thành một lần thành công.
- SDK có timeout theo `LLM_TIMEOUT_SECONDS` hiện hành. Thời gian chờ quota không bị tính thành lỗi timeout toàn case. Dùng Ctrl+C nếu muốn dừng lúc đang chờ.

Giãn cách này chỉ điều phối request của runner. Request từ máy khác/app khác dùng cùng Google project vẫn tiêu thụ quota của project đó. Hạn mức token/phút và ngày còn phụ thuộc project/model; hai key khác project không làm mất giới hạn nội bộ chung trên máy. Không chạy hai phần song song.

## Chuẩn bị `.env`

Giữ nguyên model Gemini hiện có và cấu hình embedding giữa hai phần. Đặt key của project 1 ở biến `GOOGLE_API_KEY` trong `.env` (không cần khai báo hai key cùng lúc).

Runner đặt **chỉ trong tiến trình benchmark**:

```dotenv
AI_PROVIDER=google
AI_QUOTA_FALLBACK_ENABLED=false
AI_TRACING_ENABLED=false
```

Vì vậy alias cũ `AI_PROVIDER=gemini` trong `.env` không làm runner này lỗi, nhưng alias đó vẫn chưa hợp lệ nếu chạy ứng dụng thông thường. Runner không sửa `.env`, không đổi key, không hard-code tên model và không tự chuyển provider khi Gemini hết quota. `MODEL_NAME` phải là model `gemini-...` mà cả hai project được phép dùng.

Nếu `GOOGLE_API_KEY` đã được đặt trong biến môi trường của terminal, nó ưu tiên hơn `.env`; phải cập nhật đúng nguồn đó khi đổi key. Không dùng lệnh in key để kiểm tra.

## Lượt 0 — xem kế hoạch, không gọi API

Chạy ở `D:\AI\P104`:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_two_projects benchmark/datasets/mvp40_8jd_40cv_v2.json --part 1 --session-dir benchmark/runs/mvp40_v2_gemini_two_projects
```

Không có `--live`: chỉ validate và in kế hoạch, không tạo file kết quả, không gọi LLM/embedding.

## Lượt 1 — project 1

Sau khi key project 1 đã có trong `.env`:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_two_projects benchmark/datasets/mvp40_8jd_40cv_v2.json --part 1 --session-dir benchmark/runs/mvp40_v2_gemini_two_projects --live
```

Phiên mới được tạo trong thư mục trên, không dùng các thư mục run/báo cáo cũ. Lượt 1 kết thúc sẽ nhắc đổi key. Nếu bị ngắt, chạy lại **cùng lệnh** để làm tiếp phần chưa ghi. Các bản ghi đã có — thành công hoặc lỗi — không bị gửi lại tự động.

## Lượt 2 — project 2

Đợi tiến trình lượt 1 thoát. Thay **chỉ `GOOGLE_API_KEY`** bằng key project 2, giữ nguyên model, dataset, code và tùy chọn. Sau đó:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_two_projects benchmark/datasets/mvp40_8jd_40cv_v2.json --part 2 --session-dir benchmark/runs/mvp40_v2_gemini_two_projects --live
```

Phải dùng **cùng `--session-dir`**. Phần 2 chỉ được chạy khi phần 1 đã có đủ các lượt đánh giá. Nếu phần 1 có output lỗi nhưng đủ bản ghi, phần 2 vẫn có thể chạy; lỗi đó vẫn ở báo cáo. Hai slot project là khai báo của bạn; runner không gọi API quản trị để xác minh key thuộc project nào.

Muốn một phiên mới hoàn toàn, dùng tên thư mục mới. Không sửa model/code/dataset giữa hai phần: runner kiểm tra hash và từ chối trộn các phiên khác cấu hình. Không sửa các file `.py` trong lúc đang chạy.

## Kết quả

Trong `benchmark/runs/mvp40_v2_gemini_two_projects/`:

- `raw_outputs.jsonl`: checkpoint gốc **ghi nối tiếp**, một dòng/một lượt đánh giá; phần 2 giữ nguyên các dòng của phần 1.
- `raw_outputs.json`: view tổng hợp mọi bản ghi của cả hai phần.
- `results.csv`, `summary.json`, `summary.md`: báo cáo tổng hợp được tạo lại từ toàn bộ checkpoint; có `part`, `project_slot`, `segment_id`, tiến độ và trạng thái hoàn tất.
- `session.json`: dataset/code hash, model, tùy chọn và các lần khởi động. **Không lưu key hay fingerprint của key.**
- `metadata.json`: nguồn gốc và tiến độ của báo cáo; `complete=true` khi đủ hai phần, không có nghĩa tất cả output đều hợp lệ.
- `pacing.sqlite3`: mốc gửi request, dùng lại khi đổi key/chạy tiếp, không chứa prompts hay API keys.
- `evidence_review.csv`, `narrative_review.csv`: duyệt grounding sau khi hoàn thành hai phần. Các view này được tạo lại khi chạy tiếp, nên chưa điền đánh giá thủ công giữa chừng.

Latency bao gồm chờ pacing/quota và retry; không dùng nó như thời gian phản hồi riêng của model. Một request đã đến provider nhưng máy bị ngắt trước khi ghi checkpoint có thể phải gọi lại; checkpoint không thể bảo đảm exactly-once ở API bên ngoài.

Nếu checkpoint JSONL bị hỏng/dòng cuối bị cắt hoặc trùng ID, runner dừng an toàn thay vì ghi đè/chữa output. Giữ nguyên file để kiểm tra. Nếu máy bị kill để lại `.running.lock`, chỉ xóa **riêng file lock này** sau khi xác nhận không còn tiến trình đang chạy; không xóa checkpoint hoặc SQLite quota.

Exit code 1 báo còn output lỗi hoặc phần đang dang dở, không có nghĩa dữ liệu đã ghi bị mất. Không chạy đi chạy lại hồ sơ lỗi rồi chỉ chọn lần thành công để công bố benchmark.

## Kiểm tra offline

```powershell
.\.venv\Scripts\python.exe -m pytest benchmark/tests/test_two_projects.py benchmark/tests/test_reliability.py -q
```

Chưa chạy live benchmark trong lượt triển khai này. Hai lệnh có `--live` ở trên là thao tác bạn chủ động chạy và có thể phát sinh phí.
