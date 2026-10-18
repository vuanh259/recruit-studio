# Nghiệm thu kỹ thuật HireBrief ngày 18/10/2026

URL chính thức: **https://c4-app-104.onrender.com/**. URL backup: **https://recruit-studio-1.onrender.com/**.

Mốc code sau tích hợp p6 và evaluation evidence: `5ff42a0`; bản sửa tính tương thích hash trên Linux/Windows: `6a8bcf7`. Tài liệu, slide và biên bản này được hoàn thiện tiếp trên cùng nền code. Bằng chứng benchmark trong `eval/results/report.md` giữ nguyên mốc code và phạm vi đo riêng.

## Kiểm thử tự động

| Kiểm tra | Kết quả | Phạm vi |
|---|---|---|
| Backend và benchmark offline | **1.784 passed, 66 skipped, 15 deselected** | `tests/` và `benchmark/tests/`; không chạy lại benchmark AI trả phí hoặc test live |
| Ruff | **Passed** | `src`, `tests`, `benchmark` |
| Node frontend | **78 passed** | Tiện ích, bằng chứng quyết định, render các thành phần và quy trình |
| Session frontend | **6 passed** | Đăng nhập, phiên tài khoản, lỗi xác thực và isolation |
| React UI | **154 passed**, 15 file | Component và service với network giả lập |
| Production build | **Passed** | Vite build trên code đã tích hợp |
| Coverage frontend sau tích hợp | **90,39% dòng, 85,68% statement** | Nhánh **73,64%**, hàm **82,43%**; ngưỡng CI áp dụng cho dòng và statement |

Lệnh backend:

```powershell
python -m pytest tests benchmark/tests -q -m 'not live and not live_ai and not live_db and not live_evaluation' -p no:cacheprovider
python -m ruff check src tests benchmark
```

Lệnh frontend, chạy trong `frontend/`:

```powershell
npm test
npm run test:session
npx vitest run
npm run build
```

Một lượt React khi chạy song song với dựng slide bị timeout 1 giây ở lazy route `/dashboard`. Assertion được cho phép chờ tối đa 5 giây để nạp module; lượt kiểm tra lại đạt 154/154. Không thay logic sản phẩm để che lỗi test.

CI Linux tại `5ff42a0` phát hiện các hash byte của dataset được duyệt trên Windows/CRLF không trùng checkout Linux/LF. `.gitattributes` tại `6a8bcf7` cố định CRLF cho đúng năm dataset có hash đã khóa. Nội dung, nhãn gold, điểm chuẩn và trạng thái duyệt giữ nguyên. Checkout sạch với `core.autocrlf=false` đã có đúng byte hash và **148 test provenance/reference/API contract đạt**.

Các test yêu cầu PostgreSQL dùng database test riêng chưa chạy lại vì Docker daemon không hoạt động, không dùng database chứa hồ sơ hiện có làm database test phá hủy. Các kết quả database/AI trước đó vẫn có trong báo cáo đánh giá và được ghi đúng phạm vi.

**CI Linux đã đạt trên `6a8bcf7`:** [lượt chạy 51](https://github.com/vuanh259/recruit-studio/actions/runs/39112937546) thành công ở cả ba job `frontend-test-and-build`, `dependency-audit` và `lint-and-test`. Job backend dùng PostgreSQL/pgvector riêng do workflow tạo. Vì vậy giới hạn Docker ở máy local đã được bù bằng kiểm tra tích hợp database trên CI, không phải bằng database chứa hồ sơ hiện có.

## Phiên bản triển khai và database

- Repo deploy `vuanh259/recruit-studio/main` đã nhận `5ff42a0`.
- Áp dụng migration cộng thêm `020_decision_evidence.sql`: `evaluation_evidence`, `manager_rationale` và `decision_context`. Các cột JSONB mặc định rỗng, không tự bịa hoặc backfill bằng chứng vào hồ sơ cũ.
- Hai URL đã trả frontend `index-VEuM3Thw.js`, cùng tên và kích thước với build local. OpenAPI hai URL có trường `evaluation_evidence` của p6.
- Không thay gói Render, không thay mật khẩu, không công khai thông tin đăng nhập.

## HTTP thực tế

Lượt đo lúc **15:41 UTC+7**, khi service đã thức. Đây là một lượt smoke test, không phải số liệu uptime hoặc load test.

| Đường dẫn | URL chính | URL backup | Kỳ vọng |
|---|---|---|---|
| `/` | 200, 0,202s | 200, 0,246s | Trang chính trả frontend |
| `/login` | 200, 0,094s | 200, 0,088s | Trang đăng nhập tải được |
| `/health/db` | 200, `ok`, 0,179s | 200, `ok`, 0,094s | Database truy cập được |
| `/openapi.json` | 200, schema p6 | 200, schema p6 | API mới đã lên deploy |
| `/api/v1/auth/me`, không token | 401 | 401 | Chặn request chưa xác thực |
| JavaScript entry | 200, 339.014 byte | 200, 339.014 byte | Tài nguyên build tải được |

[Bằng chứng HTTP đã loại dữ liệu nhạy cảm](evidence/verification-http-20261018.json).

## Giao diện và dữ liệu giả lập

- Phiên Admin đang đăng nhập tải được dashboard, danh sách JD, lọc theo từ khóa và bảng kết quả theo JD.
- Mở hồ sơ demo đã có: xem trích dẫn cạnh JD/CV, cảnh báo điểm cũ, phản hồi HM và dữ liệu phỏng vấn được lưu.
- Sau reload trên bản deploy mới, scorecard hiển thị các trường câu trả lời, quan sát, lý do hỗ trợ điểm và nội dung cần hỏi tiếp. Điểm cũ thiếu bằng chứng có cảnh báo, không tự thêm căn cứ.
- Đợt `[QA 18-10] Python Backend Demo` được tạo riêng để kiểm tra ghi dữ liệu; JD và CV đều ghi rõ giả lập, không phải vị trí tuyển dụng hay hồ sơ người thật.
- Trên đợt QA: tạo JD, phân tích AI, xác nhận tiêu chí, upload PDF và sàng lọc hoàn tất. CV khớp 6/6 kỹ năng bắt buộc và Redis ưu tiên, điểm CV 100. Đây là một ca chức năng, không thêm vào mẫu accuracy benchmark.
- Lưu shortlist thành công. Sinh được ba câu hỏi phỏng vấn; lưu một điểm **3/5** cùng bốn trường căn cứ có tiền tố `[QA gia lap]`. Bảng hiển thị trung bình **3,0/5** và tiến độ **1/3**, tách khỏi điểm CV 100.
- Chuyển hồ sơ tới tài khoản HM demo đã có; giao diện xác nhận “Đã gửi HM”. Đây là bàn giao nội bộ dữ liệu giả lập, không phải đề xuất tuyển dụng thực tế.
- Reload trang vẫn hiển thị email QA, điểm CV 100, trạng thái đã duyệt, “Đã gửi HM” và điểm phỏng vấn 3,0/5. Đã kiểm tra lưu dữ liệu qua phiên tải mới, không chỉ trạng thái trong bộ nhớ giao diện.
- Tên thử nghiệm `QA Candidate 20261018` được parser để ở trạng thái “Chưa xác định tên”; email và hồ sơ vẫn hiển thị đúng. Không dùng tên giả có số để suy ra parser đã nhận tên người thật chính xác.
- Lần kiểm tra trình duyệt dùng phiên Admin hiện có. Chưa đăng nhập lại bằng tài khoản HM riêng hoặc tài khoản BTC; không ghi nhận đây là E2E nghiệm thu riêng cho từng tài khoản BTC. Các kiểm tra quyền/luồng HM có trong test tự động và CI database.

## Slide và tài liệu

- Có PowerPoint 10 slide với text, bảng kết quả và sơ đồ kiến trúc chỉnh sửa được. PDF dùng cùng bản render để trình chiếu nhất quán.
- Kiểm tra cấu trúc PPTX, font Segoe UI, hình học và số slide: đạt. Đã xem các slide render để kiểm tra bố cục; chưa kiểm tra bằng PowerPoint desktop.
- Metadata tác giả ghi Team Magician P-104; phần đóng góp chỉ ghi bốn thành viên trong hồ sơ nhóm.
- README, checklist, báo cáo bàn giao và báo cáo đánh giá thống nhất URL chính/backup; bỏ các trạng thái tạm hoãn lỗi thời. Phần Demo Results phân biệt kiểm tra kỹ thuật với một buổi Demo Day có người tham dự.
- AI logs nằm ngoài phạm vi lần kiểm tra này, theo yêu cầu của nhóm.
- Link video Drive trả HTTP 206 và `video/mp4` cho request không đăng nhập, tổng kích thước 74.770.607 byte, không chuyển sang Google login. Chưa xem lại toàn bộ audio/video trong lượt này.

## Giới hạn còn lại

Render Free vẫn có cold start. Workflow cron 5 phút không chạy đều trong lịch quan sát; các lượt 07:59 và 12:45 cách nhau 4 giờ 46 phút. Dấu xanh xác nhận health tại thời điểm chạy, không giữ service luôn thức. Xem [runbook](../deployment.md#render-free-và-lịch-keep-alive).

Một lần smoke test đạt không đủ kết luận toàn bộ hệ thống luôn chạy mượt dưới tải lớn. Tài khoản BTC và thông tin truy cập phải do nhóm bàn giao qua kênh riêng; không suy ra từ phiên Admin hiện có. Không công bố số người dự Demo Day hoặc điểm BTC khi chưa có biên bản thực tế.

Đợt QA và hồ sơ có nhãn giả lập được giữ riêng để nhóm có thể xem lại kết quả. Điểm 100 và 3/5 chỉ là đầu ra của bài kiểm tra chức năng, không dùng làm bằng chứng năng lực của người thật hoặc bổ sung vào thống kê benchmark.
