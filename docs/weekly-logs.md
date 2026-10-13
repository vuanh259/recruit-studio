# Nhật ký tuần — Team P-104

Cập nhật 13/10/2026. Nhật ký tổng hợp từ Git, [WORKLOG.md](../WORKLOG.md) và thông tin nhóm cung cấp về giai đoạn brainstorm/demo. Tên người đóng góp theo Git author hoặc xác nhận của nhóm; không suy ra số giờ chưa được xác nhận. Tuần tính từ thứ Hai đến Chủ nhật.

## 14–20/09/2026 — Thiết lập môi trường

**Mục tiêu:** chuẩn bị repository, Python và logging.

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

## 12–18/10/2026 — Hoàn thiện sản phẩm và tài liệu (đến 13/10)

**Mục tiêu:** làm rõ kết quả chấm và đóng gói tài liệu.

**Hoàn thành từ Git:** hồ sơ mục tiêu/HM feedback (`2347181`), campaign selector (`3d6b337`), giữ precedent warnings qua nâng scoring (`5dfe93a`), quote gắn yêu cầu JD (`08e7c52`), interview tracing (`f630ab4`). Screening bỏ badge lịch sử HM và panel hồ sơ mục tiêu (`8b0aa44`); thay đổi UI không đồng nghĩa xóa API/data. Các commit này được tích hợp vào main hiện tại; ngày tác giả có thể khác ngày merge.

**Cập nhật tài liệu 13/10:** README/mục lục bàn giao, sơ đồ worker và thành phần, đặc tả/thiết kế, nhật ký tuần từ lịch sử. Kết quả kiểm tra lượt tài liệu ghi trong WORKLOG cùng commit.

**Khó khăn/giải pháp:** local branch khác main và nhật ký còn template → làm nhánh tài liệu riêng từ main, đối chiếu source/commit.

**Bài học:** phân biệt tính năng API với UI; số liệu test phải gắn lượt chạy và phạm vi.

**Kế hoạch đề xuất, chưa xác nhận hoàn thành:** nghiệm thu staging đầy đủ; thử quota/queue recovery với cấu hình thật; team review tài liệu; ghi nhật ký ngay mỗi tuần thay vì hồi cứu.

## Duy trì nhật ký

Mỗi tuần ghi mục tiêu, kết quả kèm commit/PR, khó khăn/giải pháp, phạm vi kiểm thử, bài học và kế hoạch. Chỉ ghi thời lượng/phân công khi có xác nhận. Nguồn có thể tra bằng `git log --all --date=short --format="%h %ad %an %s"`; phạm vi lịch sử phụ thuộc nhánh và thời điểm checkout.
