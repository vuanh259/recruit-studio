# Nhật ký tuần — Team P-104

Cập nhật 17/10/2026. Nhật ký tổng hợp từ Git, [WORKLOG.md](../WORKLOG.md), bản xuất hoạt động nhóm `activity.txt` do nhóm cung cấp và các lần kiểm tra triển khai trong phiên làm việc. Tên người đóng góp theo Git author hoặc xác nhận của nhóm; không suy ra số giờ chưa được xác nhận. Tuần tính từ thứ Hai đến Chủ nhật.

## 14–20/09/2026 — Thiết lập môi trường

**Mục tiêu:** chuẩn bị repository, Python và logging.

**Hoạt động nhóm trước triển khai:** bản xuất hoạt động ghi đội Magician có đủ bốn thành viên ngày 12/09, Nguyễn Vũ Anh là đội trưởng. Các stand-up 14–15/09 ghi nghiên cứu/lọc đề tài và tìm dữ liệu; tối 16/09 nhóm chọn BO-01 — AI Agent sàng lọc và chấm điểm CV theo JD. Ngày 17–19/09 tiếp tục nghiên cứu hướng triển khai, sản phẩm tương tự và chuẩn bị Gate G1; có ghi nhận mentor duty 19/09. Stand-up 20/09 nêu kế hoạch trao đổi phân vai, nhận feedback và khảo sát người dùng, chưa đủ bằng chứng để ghi khảo sát đã hoàn thành.

**Hoàn thành:** vuanh259 thiết lập môi trường/worklog (`73433bc`, 19/09), sửa cách tìm antigravity CLI/venv (`7c073e3`) và UTF-8 BOM của pre-push hook Windows (`db41ad4`).

**Khó khăn/giải pháp:** đường dẫn CLI và encoding khác nhau gây lỗi hook; sửa script tìm executable và xuất UTF-8 phù hợp.

**Bài học:** kiểm tra tooling trên đúng hệ điều hành trước khi chia sẻ cho team.

**Hướng tiếp nối:** xây dựng upload CV và service tuyển dụng. Nguồn: worklog 19/09.

## 21–27/09/2026 — Brainstorm và bản draft dự án

**Mục tiêu:** thảo luận ý tưởng, xây dựng bản draft cho project và dùng demo để xin feedback trước khi triển khai sản phẩm.

**Đã thực hiện:** nhóm brainstorm hướng phát triển và các chức năng dự kiến; làm demo bằng HTML để minh họa ý tưởng, trình bày luồng sử dụng và xin feedback nhằm cải thiện dự án.

**Kết quả:** bản draft dự án và demo HTML làm cơ sở trao đổi, lấy ý kiến và định hướng triển khai MVP.

**Khó khăn/giải pháp:** ý tưởng ban đầu cần được cụ thể hóa để người góp ý dễ hình dung; nhóm chuyển ý tưởng thành demo HTML để thảo luận và xác định phần cần cải thiện.

**Bài học:** prototype giúp nhóm diễn đạt ý tưởng rõ hơn và lấy feedback sớm trước khi đầu tư vào backend và tích hợp AI.

**Hướng tiếp nối:** dùng feedback để hoàn thiện draft, ưu tiên các chức năng MVP và bắt đầu triển khai luồng JD–CV–screening.

Nguồn: thông tin do thành viên nhóm cung cấp khi cập nhật nhật ký; hoạt động giai đoạn này chưa có commit tương ứng trong lịch sử Git được kiểm tra.

## 28/09–04/10/2026 — Thông luồng MVP

**Mục tiêu từ commit:** nối JD, CV, screening, phỏng vấn, analytics và UI vào dữ liệu thật.

| Git author | Kết quả và bằng chứng |
|---|---|
| vuanh259 | Upload CV/Drive (`33f16ac`); backend workflow/PostgreSQL (`dfa2021`, `e125a91`, `1c29544`); API docs (`7840615`); Supabase/demo (`684b0bc`); chuyển hồ sơ HM (`6c2358b`) |
| Duy | Extraction/classification (`0773e5b`); CV/JD parsers (`ec806ce`); harden parsing (`b8710d1`); workflow/account UI (`a307c5a`); DOCX preview (`3095c60`) |
| datpq-alpha | Explainable matching (`b938132`); document/RAG (`2263e77`); live tests opt-in (`95c4923`); scoring (`3c04cf1`) |
| Truong Viet Anh | Frontend và Gemini integration (`e47a2f7`); hợp nhất nhánh frontend/document/matching |

**Khó khăn/giải pháp:** scaffold còn mock và persistence chưa đầy đủ → chuyển PostgreSQL, thêm snapshot/review/scorecard. Sau merge, khôi phục hàm nghiệp vụ và sửa phạm vi quyền (`dfb8221`, `f6067b7`).

**Kiểm thử có nguồn:** WORKLOG 29/09 ghi 85 tests passed trên PostgreSQL/pgvector riêng; Drive giả lập. Đây là kết quả lịch sử, không xác nhận production hiện tại.

**Bài học:** nghiệm thu upload → parse → chấm → lưu → đọc lại, bên cạnh unit tests.

**Hướng tiếp nối:** cải thiện bằng chứng, skill normalization, HM workspace và benchmark.

## 05–11/10/2026 — Chất lượng và ổn định

**Mục tiêu từ commit:** tăng độ tin cậy scoring/bằng chứng và khả năng phục hồi lỗi.

| Git author | Kết quả và bằng chứng |
|---|---|
| vuanh259 | Skill alias/quote grounding (`4d7fdb0`); sửa benchmark claims (`da73e21`); HM grouping (`868b54f`); enterprise fixes (`2b31990`); Admin (`6d7c4da`); pool/offloading (`35d4793`); HM queue (`63e9c1d`); quota/batch pause (`1ee4881`) |
| Truong Viet Anh | LLM-only/pipeline benchmark (`6e62624`); baseline/human review (`de073ba`); 8 JD/40 CV (`43757f7`); privacy-safe tracing (`cc1d5a7`) |
| Duy | Screening freshness/deleted jobs (`b1bc871`); reproducible live benchmark (`0235c1b`) |
| datpq-alpha | Guard matching (`0637527`); injection quarantine (`59be064`); JD/file/AI/API security (`86ffe8d`) |

**Khó khăn/giải pháp:** semantic matching có thể suy diễn quá mức → guard và xác minh quote; C2PA metadata gây flag sai → sửa nhận diện (`d962ff2`); quota làm batch lỗi → giữ lỗi provider và tạm dừng; HM normalization có thể chặn request → chuyển outbox có lease/retry.

**Kiểm thử có nguồn:** WORKLOG 08/10 ghi 563 Python tests passed, 75 skipped, 37 frontend tests passed cho lượt security verification đó và nêu rõ phạm vi giả lập. Benchmark có cấu hình/bộ dữ liệu và giới hạn riêng trong [benchmark](../benchmark/README.md).

**Bài học:** phân biệt regression với live verification; cảnh báo HM phục vụ review, không tự động loại; tracing phải hạn chế dữ liệu nhạy cảm.

**Hướng tiếp nối:** hồ sơ mục tiêu, liên kết quote với JD và tài liệu bàn giao.

## 12–18/10/2026 — Hoàn thiện sản phẩm và tài liệu (đến 17/10)

**Mục tiêu:** làm rõ kết quả chấm và đóng gói tài liệu.

**Hoàn thành từ Git:** hồ sơ mục tiêu/HM feedback (`2347181`), campaign selector (`3d6b337`), giữ precedent warnings qua nâng scoring (`5dfe93a`), quote gắn yêu cầu JD (`08e7c52`), interview tracing (`f630ab4`). Screening bỏ badge lịch sử HM và panel hồ sơ mục tiêu (`8b0aa44`); thay đổi UI không đồng nghĩa xóa API/data. Các commit này được tích hợp vào main hiện tại; ngày tác giả có thể khác ngày merge.

**Cập nhật tài liệu 13/10:** README/mục lục bàn giao, sơ đồ worker và thành phần, đặc tả/thiết kế, nhật ký tuần từ lịch sử. Kết quả kiểm tra lượt tài liệu ghi trong WORKLOG cùng commit.

| Ngày | Kết quả và bằng chứng |
|---|---|
| 14/10 | Báo cáo benchmark MVP40 và giới hạn chất lượng (`2aaf9f1`, `c2d6945`); sửa lỗi màn chi tiết ứng viên (`320b023`), điều chỉnh điều hướng (`f4056bb`) |
| 15/10 | Benchmark MVP40 v2 (`c1def1f`); sửa grounded scoring, ví dụ injection, cách tính bốn nhóm, ngày và CEFR (`3e1d62d`, `28a297a`) |
| 16/10 | Harden parsing/scoring, phục hồi bằng chứng frontend và loại yêu cầu AI trùng (`521fb57`, `579782f`); bổ sung bộ JD/CV QA (`be6c5b5`, `295fe53`); sửa đối chiếu phạm vi phát triển tiếng Việt với chức danh tiếng Anh (`1d65f72`) |
| 17/10 | Thử nghiệm evidence contract opt-in (`3b6d966`); thêm `/health/db`, hai regression tests đạt và workflow ping (`19f4320`, `8f278d8`, repo triển khai `vuanh259/recruit-studio`); deploy URL `c4-app-104.onrender.com`, chuyển từ proxy sang app độc lập bằng cấu hình Render, giữ service cũ hoạt động |

**Video và bàn giao 17/10:** xác nhận tệp `Demo_Project.mp4` có trong [thư mục demo](https://drive.google.com/drive/folders/1JhcX5xND3m75_W5fjc0xeRTE0oqjQcq3). Bổ sung README với Problem, Target user, bảng Tech Stack, Team và link chạy thật. Đối chiếu 17 biến cấu hình giữa hai service; cả hai endpoint database trả `status=ok`. Không ghi nhận kiểm thử AI/storage end-to-end từ kết quả health này.

**Giới hạn đánh giá:** các benchmark 14–15/10 có báo cáo và protocol riêng; không so trực tiếp v1/v2 để khẳng định cải thiện. Evidence contract 17/10 vẫn là thử nghiệm opt-in, chưa đạt các mốc pilot theo báo cáo. Các số lượng test ở những tuần trước là kết quả lịch sử của từng lượt chạy.

**Khó khăn/giải pháp:** local branch khác main và nhật ký còn template → làm nhánh tài liệu riêng từ main, đối chiếu source/commit.

**Bài học:** phân biệt tính năng API với UI; số liệu test phải gắn lượt chạy và phạm vi.

**Kế hoạch tiếp, chưa xác nhận hoàn thành:** nghiệm thu đầy đủ upload → parse → screening → HM review trên URL mới; thử quota/queue recovery với cấu hình thật; team review video/tài liệu và quyền xem Drive; theo dõi giờ Free của hai service; ghi nhật ký ngay mỗi tuần thay vì hồi cứu. Chưa có nội dung cho ngày 18/10.

## Duy trì nhật ký

Mỗi tuần ghi mục tiêu, kết quả kèm commit/PR, khó khăn/giải pháp, phạm vi kiểm thử, bài học và kế hoạch. Chỉ ghi thời lượng/phân công khi có xác nhận. Nguồn có thể tra bằng `git log --all --date=short --format="%h %ad %an %s"`; phạm vi lịch sử phụ thuộc nhánh và thời điểm checkout.


## Bổ sung ngày 18/10/2026 - hợp nhất main

Vũ Anh hợp nhất các nhánh còn thiếu, xử lý xung đột và kiểm thử. Nguồn commit, quyết định và kết quả tại [bản ghi tích hợp](integration-main-20261018.md). Bộ kiểm thử dùng PostgreSQL tạm; thử nghiệm evidence contract giữ ở chế độ opt-in. Đây là kết quả của đợt tích hợp, trước đợt hoàn thiện báo cáo đánh giá và pitch deck.
