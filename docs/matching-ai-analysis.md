# Matching & AI Analysis

## Hợp đồng 5 nhóm — v19

Parser đang triển khai: `document-pipeline-v13-work-capabilities`. Đọc thêm text box
DOCX và bố cục PDF nhiều cột, giữ cảnh báo chất lượng riêng với verdict bảo mật.
Upload, extractor và tải Drive dùng chung kiểm tra header PDF có giới hạn,
chấp nhận khoảng trắng đầu file nhưng vẫn kiểm tra cấu trúc và injection.

Bộ lọc PII và khôi phục điện thoại dùng chung quy tắc nhận diện: khoảng ngày hợp
lệ không bị che thành số điện thoại; dữ liệu có nhãn điện thoại/ID/ngày sinh vẫn
được bảo vệ. Parser chỉ phục hồi ngày công việc từ section kinh nghiệm khi ghép
được duy nhất với đúng công ty/vai trò; không lấy ngày học vấn, ghi đè ngày mâu
thuẫn hoặc suy tổng số năm thành kinh nghiệm chuyên môn. Phiên bản parser mới
đánh dấu snapshot cũ cần xử lý lại khi sàng lọc; không sửa lịch sử đã lưu.

Tên chứng chỉ được chuẩn hóa ở khóa đối chiếu của cả CV và JD: bỏ các wrapper
như “chứng chỉ”, “certification”, “còn hiệu lực”, “current/valid”, không bỏ cấp độ,
phiên bản hoặc đổi chứng chỉ khác thành tương đương. Giữ nguyên tên/evidence gốc;
kiểm tra hạn dùng riêng và loại tên nêu rõ hết hạn/thu hồi. Không đổi trọng số,
schema, migration hoặc đáp án benchmark; không ghi lại kết quả cũ.

Tổng số năm CV khai rõ được trích như lời khai kể cả khi thiếu timeline (ví dụ
“Số năm kinh nghiệm: 12”); chỉ phục hồi khi field bị bỏ sót và nguồn không mâu
thuẫn. Giữ câu nguồn trong `source_declared_total_experience`, không tạo ngày
công việc hoặc gán thành số năm liên quan JD. Không lấy số năm kỹ năng/dự án,
khoảng “12–15”, “trên 12” hoặc các khai báo mâu thuẫn làm tổng năm chính xác.

Diễn giải kinh nghiệm dùng quy tắc backend: phân biệt tổng kinh nghiệm CV khai/
mốc thời gian đã đọc, vai trò/lĩnh vực JD yêu cầu và số năm liên quan có căn cứ.
Công việc không khớp chỉ được dẫn làm thông tin tham khảo; thiếu ngày tháng khác
với thời lượng đã xác định nhưng chưa đủ. LLM không ghi đè diễn giải criterion
kinh nghiệm. Không đổi điểm, trọng số, trạng thái, recommendation hoặc scoring
version; không sửa snapshot cũ. Khởi động lại backend và chạy một lượt sàng lọc
mới để nhận thông báo mới.

Từ v19, số năm liên quan chỉ được tính từ timeline của công việc khớp phạm vi.
Không lấy tổng năm CV khai làm năm liên quan, kể cả khi mọi mục công việc đều
khớp hoặc parser gộp nhiều mô tả thành một mục. Thiếu timeline vẫn giữ tín dụng
về phạm vi công việc theo công thức hiện hành, nhưng trạng thái thời lượng là
unknown; không cấp 100 điểm kinh nghiệm chỉ từ tổng năm. JD chỉ yêu cầu tổng
năm vẫn dùng lời khai tổng như trước. Scoring version mới làm điểm lưu cũ cần
sàng lọc lại; không tự sửa lịch sử.

JD source reconciliation phục hồi danh sách kỹ năng trong câu kinh nghiệm,
giữ A/B là OR cục bộ trong danh sách AND và ưu tiên trong ngoặc đúng phạm vi.
Tên kỹ thuật nguyên khối như `A/B Testing` và `CI/CD` là ngoại lệ: không tách thành
các lựa chọn, kể cả khi provider trả nhầm `alternatives`. Điều kiện kinh nghiệm chung
như “Relevant experience” không nhận thêm vai trò, ngành hoặc số năm từ metadata
công ty/chức danh; chưa đủ phạm vi thì giữ `unknown`.
Số năm của vai trò không tự trở thành số năm của mọi công nghệ; điều kiện năm/
trình độ ghi trực tiếp trên kỹ năng vẫn giữ nguyên. Các cách viết tác vụ được
chuẩn hóa từ câu nguồn; không suy kỹ năng từ chức danh CV. CSS không chứng minh
CSS3/SCSS, HTML không chứng minh HTML5, kể cả cosine cao. Không bỏ yêu cầu thực
trong JD chỉ để khớp golden; scope/qualifier khác reference cần người duyệt chốt.

Năng lực Performance optimization / UX design được phục hồi từ hành động cụ thể
trong trích dẫn công việc (ví dụ tối ưu độ trễ, cải thiện khả năng tiếp cận), không
suy từ tên công cụ, chức danh, mong muốn hay câu phủ định. Khi có raw text, trích
dẫn phải có trong nguồn; matching snapshot dùng evidence của mục công việc.
Không tự thêm trình độ/số năm; yêu cầu UX “tốt” vẫn cần bằng chứng riêng.
Danh sách công cụ AI có dấu hiệu liệt kê ví dụ trong mô tả công việc được gộp
vào năng lực AI đã yêu cầu rõ ràng, không tính thêm đơn vị điểm. Yêu cầu công cụ
độc lập, trình độ, số năm và hard gate vẫn được giữ. Golden và lịch sử run không
thay đổi. Parser version mới làm cache cũ cần xử lý lại; restart backend và chạy
phiên benchmark mới để kiểm chứng bằng LLM thật.

Mặc định: kỹ năng bắt buộc 40%, kinh nghiệm 25%, học vấn 10%, ưu tiên/dự án 10%,
chứng chỉ/ngoại ngữ 15%. Chứng chỉ và ngoại ngữ không làm giảm điểm criterion học vấn.
Các điều kiện chưa xác minh vẫn giữ `unknown`, `score_maximum` và điểm tạm thời.
Sửa parser, guard injection, timeline/CEFR, phân bổ kỹ năng và bằng chứng được giữ nguyên.

## JD dính dòng và phạm vi điều kiện

Parser tách các đầu câu yêu cầu rõ ràng trong văn bản dính dòng, giữ trích dẫn
nguyên văn. Ưu tiên và trình độ chỉ áp dụng trong câu chứa chúng; tên sản phẩm
không chứa hậu tố “là điểm cộng”. Các lựa chọn OR được phục hồi đủ từ nguồn,
kể cả tên công cụ chưa nằm trong registry. Shared level không được suy thành
số năm hoặc truyền qua câu kế tiếp; OR mơ hồ về mức độ vẫn cần review.

“Xác suất” và “thống kê” có định danh song ngữ riêng; Statistics không tự chứng
minh Probability. Câu nguồn “xác suất – thống kê” giữ cả hai yêu cầu, không bỏ
một nửa để khớp reference. Kiến thức monetization, phát hành game và mobile/casual
được giữ đúng phạm vi nguồn; không suy chúng từ ngành công ty hay chức danh CV.
Các mô tả hành vi/kế hoạch không được biến thành công nghệ để nhận điểm kỹ năng;
phần chưa chấm vẫn còn nguyên trong source_requirements_review.

Kinh nghiệm thực tế không biến thành tùy chọn vì câu bên cạnh ghi ưu tiên.
Full-time/địa điểm đơn thuần không phải thời lượng kinh nghiệm. “Vị trí tương đương”
không phải tên vai trò; khi chưa có phạm vi cụ thể vẫn giữ điều kiện và unknown,
không tự gán job title làm bằng chứng hoặc nhân tổng năm CV thành năm liên quan.

Đợt sửa này không tăng scoring/parser version và không chỉnh golden hay run cũ.
JD đã cache/xác nhận cần được chủ động phân tích/xác nhận lại để áp dụng bản sửa;
benchmark dùng phiên mới theo code fingerprint. Reference thiếu qualifier hoặc
yêu cầu nguồn cần người duyệt bổ sung riêng, không bỏ điều kiện để nâng điểm.

## Chuẩn hóa yêu cầu và bằng chứng QA (17/10/2026)

- Descriptor hành vi dùng whole-phrase filtering, gồm biến thể có/khả năng/kỹ năng,
  làm việc độc lập/nhóm và tổ chức/quản lý công việc; không lọc theo substring để
  tránh xóa năng lực kỹ thuật như communication protocol design.
- Stack frontend trong câu code FE giữ từng công nghệ để chấm coverage, cùng mức
  “cơ bản” của câu nguồn. OR/hoặc được nói rõ vẫn là OR; không đổi quy tắc A/B chung.
  Ví dụ công cụ quản lý bug giữ một nhóm lựa chọn đầy đủ, không bỏ công cụ hoặc
  biến mỗi ví dụ thành một điều kiện loại riêng. Automation, CSDL và dùng AI có
  định danh ổn định, giữ mức “thế mạnh/cơ bản/thành thạo”; không mượn số năm của vai trò.
- Công việc khẳng định đã xây dựng/triển khai test automation có thể chứng minh
  Automation Testing, kèm quote nguyên văn. Manual testing, khóa học, dự định và
  phủ định không tự chứng minh automation; không suy trình độ hoặc số năm từ câu đó.
  Nhiệm vụ QA rõ ràng hỗ trợ phạm vi kinh nghiệm, còn thời lượng vẫn cần timeline.
- Một CSDL có tên được kiểm tra trong taxonomy có thể chứng minh nhóm Databases;
  đây là quan hệ loại đã khai báo, không phải cosine=1 hay MySQL tương đương PostgreSQL.
  Keywords chỉ phục vụ tìm kiếm: không tự kích hoạt criterion ưu tiên khi JD không
  có preferred_skills. Chỉ chuẩn hóa trọng số của những nhóm thực sự áp dụng.
- Học vấn đối chiếu trên cùng một bằng. Alias ngành song ngữ và quan hệ ngành liên
  quan có hướng chỉ áp dụng khi JD cho phép ngành liên quan; không chấp nhận mọi
  Bachelor, không đảo quan hệ IT/CS và không ghép bậc học/ngành từ hai bằng khác nhau.
- JD structured output sai schema được thử sửa tối đa một lần trong cùng deadline
  app và qua cùng quota/pacing. Không nới schema hoặc bỏ guard; log/prompt sửa chỉ
  chứa đường dẫn field và mã lỗi, không có giá trị bị từ chối hay raw provider output.

Không đổi scoring/parser version, golden hoặc snapshot run cũ. Lô QA reference
chưa biểu diễn các điều kiện trình độ của nguồn vẫn cần Dat duyệt bổ sung riêng;
điểm nằm trong khoảng chưa chứng minh nhãn tiêu chí đúng. Replay offline không
thay thế một lần parse/chấm live mới trên provider thực.

Code tạo job ghi rõ trọng số mặc định 5 nhóm, không phụ thuộc default DB và không
UPDATE trọng số job đã lưu hoặc screening snapshot. Không cần migration bổ sung.
Restart backend và rebuild frontend trước khi sử dụng UI năm thanh trọng số.
Job cũ giữ cấu hình riêng; recruiter cần chủ động
lưu trọng số mong muốn rồi chấm lại. Bộ benchmark hiện hành là MVP40 v3,
hỗ trợ OpenAI/Gemini qua `.env`; kết quả v2 được đọc như snapshot tham khảo.

## Danh sách kỹ năng CV và reference AND (16/10/2026)

Parser hiện hành: `document-pipeline-v7-balanced-cv-skill-lists`. Bộ phục hồi kỹ năng
tách danh sách theo ngoặc cân bằng, giữ nguyên `CI/CD`, `C++`, `C#`, `.NET` và đọc
những công cụ đã có định danh trong registry và được nêu rõ trong nhóm.
Tên lỗi như `jenkins)` được sửa khi CV có lời
khai nguồn tương ứng; không sao chép số năm/trình độ của nhóm sang từng công cụ.
Không đoán công cụ từ ngoặc sai; nhóm phủ định và CV mang nhãn INJECTION vẫn bị chặn.
Bộ matching bỏ qua tên nhóm đã được tách đầy đủ khi lập chỉ mục, để không che
Jenkins bằng `CI/CD (Gitlab, Jenkins)` hoặc truyền qualifier của nhóm sang công cụ.

Người dùng chốt PostgreSQL **VÀ** MySQL ở JD vi-java là hai yêu cầu AND. Reference
v3 được cập nhật từ annotation độc lập, không lấy điểm thực tế làm đáp án. Mẫu
Tester–Java có 4/13 kỹ năng khớp, điểm tham chiếu **16,41**, thay cho 4/12 ở bộ trước.
Các review khác vẫn pending. Alias assessment dùng đúng tên năng lực tiếng Việt
trong JD, không đổi vote/evidence của model. Giữ nguyên snapshot/kết quả mọi run cũ.
Restart backend; JD đã xác nhận cần phân tích/xác nhận lại nếu thay tiêu chí.
Benchmark tiếp theo dùng phiên mới; không thêm migration hay sửa `.env`.

## Đối chiếu parser JD với nguồn (15/10/2026)

Parser hiện hành: `document-pipeline-v7-balanced-cv-skill-lists`. Sau một lần trích xuất
LLM, parser đối chiếu heading/bullet/danh sách rõ ràng trong nguồn, khôi phục mục
bị thiếu và toàn bộ lựa chọn OR. Không phụ thuộc tên công nghệ hay đáp án benchmark.
AND/dấu phẩy thông thường giữ các yêu cầu riêng; không tự biến thành OR. Công cụ
chỉ nêu làm ví dụ được giữ cùng năng lực và evidence, không thành nhiều điều kiện
bắt buộc. Câu mơ hồ, logic lồng nhau, hoặc thông tin chưa được trích đủ được giữ
nguyên văn trong `additional_sections` (section có `title=source_requirements_review`)
để duyệt; không tự tạo bằng cấp/số năm/chứng chỉ.

Không thêm lượt gọi AI, đổi trọng số/công thức điểm, sửa dữ liệu hay kết quả cũ.
Parse đầy đủ hơn có thể đổi điểm vì số lượng/nội dung yêu cầu đầu vào thay đổi.
Đây không phải bảo đảm mọi văn bản tự do đều trích đúng; cần người duyệt các mục
review và cách diễn giải AND/OR trước khi chốt golden dataset. Guard injection,
giới hạn schema và evidence nguyên văn vẫn áp dụng. Khởi động lại backend; run
benchmark tiếp theo dùng thư mục mới vì fingerprint parser đã đổi.


## Giữ mục kinh nghiệm CV khi model bỏ trống (15/10/2026)

Parser: `document-pipeline-v7-balanced-cv-skill-lists`. Không đổi công thức điểm
`hybrid-fit-v19-grounded-related-tenure`; guard và cơ chế giữ bằng chứng vẫn áp dụng.

- Prompt yêu cầu giữ mô tả công việc dù không có công ty, chức danh hoặc ngày tháng.
- Khi model trả `work_experience=[]`, fallback đọc nguyên văn mục
  `Experience`/`Work Experience`/`Kinh nghiệm`, dừng ở mục tiếp theo. Các mô tả
  được giữ thành một khối chưa phân định công việc, kèm evidence từ CV; không
  biến từng gạch đầu dòng thành một công việc hoặc suy ra số năm/chức danh.
- Không ghi đè danh sách kinh nghiệm đã có, không chuyển mục dự án/học vấn
  thành kinh nghiệm. Guard injection vẫn chạy trước provider và recovery.
- Tách parser thành các hàm có type hints, docstring, tối đa 30 dòng/3 tham số.
  Test offline tái hiện trường hợp Full Stack với ba mô tả bị bỏ sót.

Version parser mới vô hiệu hóa cache cũ khi pipeline xử lý lại; không sửa trực
tiếp snapshot DB hoặc kết quả benchmark lịch sử. Khởi động lại backend trước
khi xử lý lại. Benchmark phải dùng thư mục phiên mới vì runtime code hash đổi.
Runner benchmark có output budget riêng, cấu hình trong
`benchmark/SINGLE_SESSION.md`; test hồi quy parser chạy offline.

## Sửa điều kiện kinh nghiệm và benchmark identity (15/10/2026)

Scoring hiện hành: `hybrid-fit-v19-grounded-related-tenure`; parser:
`document-pipeline-v7-balanced-cv-skill-lists`.

- Parser đối chiếu cờ `required` của kinh nghiệm với heading/câu trích trong JD
  nguồn, không tin tên section do model tự trả. Required và preferred rõ ràng được
  giữ đúng; cùng câu xuất hiện ở ngữ cảnh mâu thuẫn không tự chọn lần xuất hiện đầu.
  Điều kiện kinh nghiệm bắt buộc bị bỏ sót hoàn toàn được giữ lại từ nguồn dưới dạng
  chưa rõ phạm vi; không tự suy số năm, vai trò từ chức danh hay ngành của công ty.
- Điều kiện kinh nghiệm không có số năm/vai trò/domain không tự được 100 điểm:
  điểm đã có căn cứ 0, maximum 100, state unknown, kết quả preliminary và cần xác minh.
  Tổng số năm không thay cho số năm liên quan khi JD chưa xác định phạm vi liên quan.
  Điều kiện tùy chọn vẫn không tham gia điểm; yêu cầu rõ 0 năm không phải unknown.
- Benchmark metric v5 dùng tên nhóm/alias được khai báo trong reference. Nhóm OR
  phải khớp nguyên tập phương án; không ghép subset/superset, không tách CI/CD,
  không sửa vote/evidence hay tự chọn vote đúng với đáp án khi output mâu thuẫn.
  Alias chỉ thuộc evaluator, không được gửi tới LLM hay dùng để nâng điểm app.
- Bộ MVP40 v3 có metadata ánh xạ tên nhóm xuất hiện trong JD. Các ánh xạ và
  đáp án/khoảng kỳ vọng cần người duyệt chốt trước khi kết luận chất lượng.

Version mới làm kết quả cũ stale. Không UPDATE snapshot/DB lịch sử, không có migration
mới. JD đã xác nhận chứa cờ sai cần quét/kiểm tra và xác nhận lại; không tự ghi đè
quyết định của recruiter. Parser version đổi có thể khiến pipeline xử lý lại tài liệu.
Benchmark đọc provider/model từ `.env`; xem cấu hình smoke và full trong
`benchmark/SINGLE_SESSION.md`.

## Sửa chuẩn hóa ngày tháng và CEFR (15/10/2026)

Scoring version: `hybrid-fit-v16-date-language-normalization`; giữ nguyên bốn nhóm
trọng số của v15. Không sửa `.env`, snapshot DB hay kết quả/đáp án benchmark cũ.

- Bộ đọc ngày hỗ trợ tên tháng tiếng Anh đầy đủ/viết tắt (`October 2022`,
  `Sept. 2026`), tháng tiếng Việt (`Tháng 10 năm 2022`) và định dạng số thông dụng.
  Ngày số đầy đủ theo ngày/tháng/năm hoặc ISO; không tự đoán kiểu tháng/ngày/năm.
  Giữ kiểm tra ngày không hợp lệ/tương lai, cận dưới khi chỉ biết năm, ngày kết
  thúc chưa xác định và hợp các khoảng làm việc để không cộng trùng thời lượng.
- CEFR là mức ngoại ngữ, không phải một ngoại ngữ khác. Các mảnh bị tách như
  `English: Advanced level` + `CEFR B2` được gộp khi chỉ có một ngôn ngữ làm ngữ
  cảnh và không mâu thuẫn required/optional hoặc bằng chứng. Nhiều ngôn ngữ,
  thiếu ngữ cảnh hoặc bằng chứng mâu thuẫn vẫn cần xác minh; không tự gán English.
  Giữ toàn bộ mức trình độ và evidence; không hạ yêu cầu CEFR cao hơn.
- Áp dụng cho JD mới, JD đã xác nhận (cả labels cũ và snapshot typed), matching
  và view tiêu chí trả về UI. Chuẩn hóa trên bản sao khi đọc, không UPDATE dữ
  liệu lịch sử. Form đã giữ dấu phẩy trong từng dòng từ v14.
- Scoring version mới khiến kết quả cũ được đánh dấu cần chấm lại. Không bắt buộc
  gọi parser/LLM lại chỉ để chuyển hai định dạng này; các bước AI tùy chọn của
  luồng sàng lọc vẫn theo cấu hình thông thường.

Các hàm thêm/sửa cho đợt này có docstring, type hints, tối đa 30 dòng và 3 tham
số; regression test kiểm tra quy tắc này qua AST. Khởi động lại backend rồi
chấm lại hồ sơ; không có migration mới riêng cho đợt sửa ngày/CEFR.

## Nhóm trọng số hiện hành

Mặc định: kỹ năng bắt buộc
**40%**, kinh nghiệm liên quan **25%**, học vấn **10%**, kỹ năng bổ trợ/dự án
**10%**, chứng chỉ/ngoại ngữ **15%**. UI và API xuất năm trọng số này.
`education` và `certifications` là hai criterion riêng; chứng chỉ và ngoại ngữ
cùng nằm trong `certifications`. Không chấm hành vi từ CV. Nhóm không áp dụng
cho JD không tham gia tổng; các nhóm còn lại được chuẩn hóa. Bằng chứng, hiệu lực chứng chỉ, mức ngoại ngữ và guard
injection được kiểm tra trước khi hoàn thành đánh giá.

Không tự ghi đè trọng số tùy chỉnh hoặc kết quả đã lưu. Cập nhật database bằng
`python -m scripts.migrate` theo hướng dẫn triển khai của dự án.
Dataset tham chiếu: `benchmark/datasets/mvp40_8jd_40cv_v3.json`;
review và hướng dẫn chạy nằm trong `benchmark/datasets/MVP40_V3.md`.

## Cập nhật v14 — hợp đồng JD và bằng chứng (15/10/2026)

Scoring version: `hybrid-fit-v14-grounded-contract`. Parser version:
`document-pipeline-v3-grounded-contract`. Không sửa dataset, đáp án hoặc kết quả
benchmark đã lưu; chưa chạy lại benchmark/live AI cho phiên bản này.

### Thay đổi

- UI xác nhận JD gửi kèm `structured_jd`, giữ số năm, proficiency, chuyên ngành,
  vai trò/domain, điều kiện bắt buộc/ưu tiên. Label không sửa giữ dữ liệu typed;
  label đã sửa được parse lại, không giữ điều kiện cũ một cách âm thầm.
- AND/và/danh sách kỹ năng đơn giản tách thành điều kiện riêng; OR/hoặc thành một
  nhóm lựa chọn. Giữ nguyên CI/CD. Biểu thức lồng nhau/phức tạp chưa có expression
  evaluator: cần recruiter viết lại thành điều kiện rõ ràng, không suy đoán.
- Số năm và proficiency của kỹ năng tham gia điểm; thiếu dữ liệu không được coi
  là đủ điều kiện. OR ưu tiên lựa chọn đáp ứng qualification. Điều kiện lặp cùng
  kỹ năng giữ ràng buộc chặt nhất. Không nới taxonomy, negative pairs hay ngưỡng
  embedding để làm đẹp điểm.
- Khi có text nguồn, skill và technologies trong work/project phải truy lại
  được tên/alias trong câu khẳng định; quote bịa, không liên quan hoặc phủ định
  không chứng minh kỹ năng. API nhận structured JSON không kèm text nguồn chỉ
  đối chiếu các khai báo được cung cấp, không xác thực độc lập toàn bộ sự thật.
- Timeline dùng hợp các khoảng làm việc, không cộng trùng việc đồng thời. Tổng
  kinh nghiệm không thay cho kinh nghiệm liên quan. Vai trò và domain phải phù
  hợp trên cùng work entry để tính thời lượng liên quan; role không khớp substring
  như Java/JavaScript. Ngày thiếu/không đọc được không mặc nhiên là 0 năm.
- Bậc học và chuyên ngành đối chiếu trên cùng bằng cấp. Ngoại ngữ dùng mức cao
  nhất ghi nhận; chứng chỉ hết hạn không chứng minh yêu cầu hiện hành.
- Giữ toàn bộ semantic score matrix đến bước phân bổ: required trước preferred,
  exact/alias trước fuzzy, một identity CV không bị preferred chiếm trước required.
  Quan hệ công cụ hỗ trợ capability đã được whitelist vẫn giữ chính sách riêng.
- `score_status=preliminary`, `score_maximum` và state `unknown` biểu thị điều kiện
  chưa xác minh. `fit_score` là phần điểm đã có căn cứ theo các rule; khoảng tới
  `score_maximum` là cận giả định, **không phải xác suất/khoảng tin cậy thống kê**.
  Unknown có khả năng thay đổi quyết định đưa về REVIEW; `hard_required` chưa đạt
  cũng đưa về REVIEW. Không tự coi tất cả required skills là điều kiện loại trực tiếp.
- Lỗi/JSON rỗng ở bước viết nhận xét AI giữ điểm và giải thích deterministic,
  kèm `narrative_status=degraded`/warnings; thiếu reason chỉ fallback tiêu chí đó.
  Lỗi quota HTTP và chặn security vẫn được trả ra, không bị che bởi fallback.
  Lỗi embedding chấm kỹ năng vẫn báo lỗi, không lặng lẽ đổi mode.
- Persistence giữ đúng category/state, tái sử dụng immutable criterion identities
  bằng INSERT/DO NOTHING + SELECT (không UPDATE snapshot). Mỗi run giữ weight riêng.
  API detail trả cả `ai_reason`, provenance và các thông tin uncertainty.
- Cache/fingerprint lưu provider/model, embedding provider/model, threshold,
  temperature cấu hình và các cờ pipeline. Thay cấu hình không được skip như kết
  quả còn mới. Vector cache hiện có tiếp tục tái sử dụng embedding của JD.
- Worker cùng máy và cùng `SECURITY_STATE_PATH` dùng lease SQLite trước AI:
  cùng `run_key` nhận conflict và retry, lease 30 phút, invocation tối đa 25 phút,
  cleanup khi hoàn tất/lỗi/cancel; không giữ transaction PostgreSQL qua lease.
  Khóa không điều phối nhiều máy/container có file riêng. Unique `run_key` trong
  PostgreSQL ngăn lưu trùng, nhưng không ngăn gọi AI trùng giữa các máy đó.
  Criterion dùng UUID ổn định theo JD snapshot và key, không cần column bổ sung.
- Recruiter bác bỏ tiêu chí của v14: loại đúng `score × weight` của tiêu chí;
  không tự cộng điểm khi accepted. Run lịch sử giữ chính sách -6 cũ. Tier không
  giữ INTERVIEW/STRONG_MATCH khi điểm sau review xuống dưới ngưỡng tương ứng.
- Pipeline, ranking deterministic và hai persistence adapters dùng chung scoring
  core. API legacy `POST /applications/{id}/screening` vẫn giữ plugin contract,
  được đánh dấu deprecated và trả `scoring_mode=legacy-adapter`; không dùng kết
  quả legacy để khẳng định tương đương pipeline có embeddings.

### Áp dụng trên máy

1. Dừng backend đang chạy và sao lưu DB theo quy trình của nhóm.
2. Dùng đúng `.env`/`DATABASE_SCHEMA`; các worker cùng máy phải chia sẻ cùng
   `SECURITY_STATE_PATH`. Đợt cập nhật này không cần migration bổ sung. Giữ nguyên
   DB đã có và lịch sử migration; không DROP bảng/cột hay sửa snapshot cũ.
3. Khởi động lại backend, rebuild/restart frontend như README của dự án.
4. JD đã xác nhận bằng schema cũ có thể đã mất metadata: quét JD lại, kiểm tra và
   xác nhận tiêu chí trước khi chấm. Parser/scoring version đổi nên lần chấm đầu
   có thể parse lại CV/JD và dùng thêm quota. Đừng tự sửa version của snapshot cũ.
5. Chấm lại một số hồ sơ đã biết; giữ embeddings theo cấu hình pipeline hiện tại.
   Run cũ không bị ghi đè. Chưa có bằng chứng mới rằng precision/recall tăng cho
   đến khi chạy đánh giá riêng trên dataset đã chốt.

### Kiểm thử và giới hạn

Regression cases độc lập ở `tests/test_services/test_matching_contract_regressions.py`
không dùng benchmark labels hay gọi provider. Live DB contracts về tái sử dụng
criteria ở `tests/live/test_live_matching_persistence.py` chỉ chạy khi chủ động bật
live tests với `TEST_DATABASE_URL` disposable. Test lease nhiều process chạy offline
trong `tests/test_services/test_matching_persistence.py` với SQLite tạm.

Validation bằng rule không chứng minh mọi metadata LLM trích là đúng. Chưa thêm
global matching optimizer cho biểu thức logic lồng nhau, bộ calibration threshold,
durable queue hay retry độc lập chỉ cho narrative. Không đổi trọng số mặc định
hoặc các ngưỡng recommendation để nâng recall một cách cơ học. Security guard
INJECTION vẫn đứng trước provider và giữ quy tắc 0 điểm/không gọi AI cho CV bị chặn.

Kết quả kiểm tra local: 847 tests Python pass khi tách 2 test frontend-router cũ
khỏi lượt xác nhận; 78 tests có điều kiện DB/live được skip. Chạy nguyên suite
cho thấy 2 lỗi không thuộc matching: test còn đòi title `Recruit Studio` trong khi
source đã dùng `HireBrief`, và test đòi `/analytics` trong khi backend không có
route đó. Không sửa các file router/test này trong lượt nâng cấp matching.
Frontend: 67 tests utility/workflow và 4 tests API-session pass; production build
thành công. Ruff phần code thay đổi pass; toàn repo còn lỗi import-order có sẵn
ở `tests/test_services/test_quota_fallback.py` (đã đối chiếu với HEAD).
Migration mới và live DB contracts **chưa được chạy trên DB thật**.

Module này nối dữ liệu `StructuredCV`/`StructuredJD` từ document-processing với
backend tuyển dụng và tạo Fit Score có thể giải thích.

## Luồng xử lý

```text
Structured CV + Structured JD
  -> exact/alias matching
  -> optional embedding similarity
  -> experience + education rules
  -> weighted Fit Score
  -> ranking + evidence + gaps
  -> interview questions
  -> optional LLM explanation
  -> immutable screening_results record
```

Điểm số được tính bằng code xác định và có version trong `SCORING_VERSION`
(`src/services/matching_service.py`). LLM chỉ được phép viết lại giải thích,
không được sửa Fit Score hoặc criterion score.

Hai nhóm endpoint có mặc định khác nhau. `POST /api/v1/matching/analyze` mặc định
không gọi embedding hay LLM. Pipeline của UI (`POST /api/v1/applications/{id}/pipeline`)
mặc định bật `embed`, `use_embeddings` và `enhance_with_llm`, nên cần provider AI hoạt động.

## API

### Phân tích một CV

`POST /api/v1/matching/analyze`

Body gồm `cv`, `jd`, `weights`, `semantic_threshold`, `use_embeddings` và
`enhance_with_llm`. Hai cờ AI mặc định là `false`. Khi bật cần khóa của provider đang
dùng (`AI_PROVIDER`: `OPENAI_API_KEY` hoặc `GOOGLE_API_KEY`); model embedding đọc từ `EMBEDDING_MODEL`.

Response chứa:

- Fit Score, match tier và recommendation.
- Điểm từng criterion cùng trọng số thực tế.
- Exact/alias/semantic match cho từng skill.
- Evidence lấy từ Structured CV.
- Strengths, gaps, explanation và câu hỏi phỏng vấn 3 cấp độ.

### Xếp hạng nhiều CV

`POST /api/v1/matching/rank` nhận tối đa 100 CV đã parse, dùng cùng một JD và
trả thứ hạng ổn định theo Fit Score, required-skill coverage, rồi candidate ID.

### Chấm application đã lưu

`POST /api/v1/applications/{application_id}/screening/run` lấy revision CV/JD
mới nhất, chấm điểm và ghi một run `COMPLETED` mới vào `screening_results`.
Không ghi đè kết quả cũ. Endpoint trả `409` nếu CV hoặc JD chưa được parse.

## Công thức

Trọng số mặc định (`MatchWeights` trong `src/models/matching.py`; tổng bằng 1):

| Criterion | Weight |
|---|---:|
| Required skills | 40% |
| Relevant experience | 25% |
| Education | 10% |
| Preferred skills/projects | 10% |
| Certifications và ngoại ngữ | 15% |

Năng lực hành vi được hỏi trong phỏng vấn, không tính vào Fit Score từ CV. Nếu JD không có một
criterion, trọng số còn lại được chuẩn hóa lại về 100%.
Kỹ năng dưới semantic threshold không được cộng điểm. Alias phổ biến như
Postgres/PostgreSQL, K8s/Kubernetes và JS/JavaScript được xử lý mà không gọi API.

## Evaluation

Chuẩn bị JSON theo model `MatchingEvaluationDataset`, trong đó HR gắn nhãn
`relevant` cho từng ứng viên, sau đó chạy:

```powershell
.venv\Scripts\python.exe -m scripts.evaluate_matching eval/datasets/matching.json `
  --output eval/results/matching.json
```

Report gồm accuracy, precision, recall, F1, MRR và NDCG. Không dùng dữ liệu
synthetic làm bằng chứng cuối; dataset đánh giá chính thức cần được HR gắn nhãn.

## Giới hạn hiện tại

- Embedding và LLM là opt-in và cần provider hoạt động.
- Matching không thay thế quyết định của recruiter.
- Evidence tốt hay không phụ thuộc parser giữ đúng trích dẫn nguồn.
- API nghiệp vụ yêu cầu đăng nhập và phân quyền theo vai trò; xem [accounts.md](accounts.md).

## Luồng tích hợp từ file đến Fit Score

Luồng production không còn yêu cầu chèn thủ công `structured_cv`/`structured_jd`:

1. Tạo Job/JD bằng `POST /api/v1/jobs`.
2. Gọi `POST /api/v1/documents/jobs/{job_id}/jd/process` với body
   `{"embed": false}` để parse và lưu JD revision.
3. Upload CV bằng `POST /api/v1/resumes/upload`, nhận `resume_id` và `application_id`.
4. Gọi `POST /api/v1/documents/resumes/{resume_id}/process` với body
   `{"embed": false}` để extract PDF/DOCX, phân loại, parse, chunk và lưu CV revision.
5. Gọi `POST /api/v1/applications/{application_id}/screening/run` để chấm và lưu kết quả.

Đặt `embed=true` ở bước 2/4 nếu cần semantic retrieval. Tài liệu nghiệp vụ HR được đưa vào
RAG qua `POST /api/v1/documents/knowledge`; truy vấn bằng `POST /api/v1/documents/search`.
Endpoint `POST /api/v1/documents/answer` thực hiện retrieve + generate và trả kèm chunks nguồn.
Parser dùng provider AI đã cấu hình. Embedding chỉ được gọi khi `embed=true` (với
endpoint `documents`, mặc định là `false`). Đặt
`RAG_AGENT_ENABLED=true` nếu muốn endpoint chat dùng knowledge RAG; mặc định cờ này tắt.

## Live tests

Bộ test trong `tests/live/` là opt-in. Test thường (`pytest tests/`) chỉ thu thập
rồi bỏ qua chúng nếu chưa đặt `RUN_LIVE_TESTS=1`; vì vậy không tự gọi staging,
PostgreSQL hay OpenAI. Chạy toàn bộ live suite bằng PowerShell:

```powershell
$env:RUN_LIVE_TESTS = "1"
.venv\Scripts\python.exe -m pytest tests/live -m live -v
```

### API staging

Nhóm này gọi HTTP thật, kiểm tra health, analyze, rank và validation. Nếu staging
có Bearer authentication thì đặt thêm token:

```powershell
$env:RUN_LIVE_TESTS = "1"
$env:STAGING_API_URL = "https://staging.example.com"
$env:STAGING_API_TOKEN = "<token>"  # bỏ qua nếu staging không yêu cầu
.venv\Scripts\python.exe -m pytest tests/live/test_live_matching_api.py -v
```

Có thể tăng timeout bằng `LIVE_HTTP_TIMEOUT` (giây), mặc định là `30`.

### Persistence PostgreSQL

`TEST_DATABASE_URL` phải trỏ tới database test có extension `pgvector`. Mỗi test
tạo schema ngẫu nhiên, chạy toàn bộ migration, kiểm tra hai screening run bất biến
và rollback khi thiếu parsed CV, rồi xóa đúng schema vừa tạo.

```powershell
$env:RUN_LIVE_TESTS = "1"
$env:TEST_DATABASE_URL = "postgresql://user:password@localhost:5432/recruitment_test"
.venv\Scripts\python.exe -m pytest tests/live/test_live_matching_persistence.py -v
```

Không trỏ biến này vào database production.

### OpenAI thật

Hai cờ là bắt buộc để tránh vô tình phát sinh chi phí. Nhóm này gọi CV/JD parser,
embedding và LLM structured output thật, đồng thời xác nhận LLM không sửa Fit Score:

```powershell
$env:RUN_LIVE_TESTS = "1"
$env:RUN_LIVE_AI_TESTS = "1"
$env:OPENAI_API_KEY = "<real-key>"  # hoặc GOOGLE_API_KEY nếu AI_PROVIDER=google
.venv\Scripts\python.exe -m pytest tests/live/test_live_ai_matching.py -v
```

### Evaluation có nhãn HR

Copy `eval/datasets/matching.example.json`, thay toàn bộ CV và nhãn `relevant`
bằng dữ liệu đã được HR duyệt. File mẫu chỉ dùng kiểm tra định dạng, không phải bằng
chứng chất lượng cuối cùng. Quality gate mặc định là precision/recall/F1 >= 0.70,
MRR >= 0.80 và NDCG >= 0.75:

```powershell
$env:RUN_LIVE_TESTS = "1"
$env:LIVE_EVALUATION_DATASET = "eval/datasets/matching.hr-labelled.json"
$env:EVAL_MIN_PRECISION = "0.70"
$env:EVAL_MIN_RECALL = "0.70"
$env:EVAL_MIN_F1 = "0.70"
$env:EVAL_MIN_MRR = "0.80"
$env:EVAL_MIN_NDCG = "0.75"
.venv\Scripts\python.exe -m pytest tests/live/test_live_matching_evaluation.py -v
```

Nếu thiếu resource tương ứng, pytest báo `SKIPPED` kèm đúng tên biến môi trường;
nếu đã bật live nhưng cấu hình hoặc quality gate sai, test báo `FAILED`.
