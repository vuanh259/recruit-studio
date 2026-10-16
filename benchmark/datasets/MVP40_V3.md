# MVP40 v3 — đáp án tham chiếu 5 nhóm

8 JD, 40 cặp CV–JD: structured facts, trích dẫn, pairing kỹ năng và điểm/khoảng
kỳ vọng độc lập với output hệ thống. **Reviewed — Dat đã duyệt 8 JD và 40 đáp án CV ngày 17/10/2026.**

| Nhóm | Key | Trọng số |
| --- | --- | ---: |
| Kỹ năng bắt buộc | required_skills | 40% |
| Kinh nghiệm liên quan | relevant_experience | 25% |
| Học vấn | education | 10% |
| Kỹ năng ưu tiên/dự án | preferred_projects | 10% |
| Chứng chỉ và ngoại ngữ | certifications | 15% |

Chỉ nhóm áp dụng cho JD tham gia điểm; chuẩn hóa các trọng số hoạt động.
Học vấn và credentials được đối chiếu riêng, không lấy trung bình hai nhóm này.
Chứng chỉ và ngoại ngữ nằm trong cùng một nhóm credentials.
Không suy năng lực hành vi từ CV.

## Tệp và protocol

- `mvp40_8jd_40cv_v3.json`: full 40 cặp; 6 tổng điểm cụ thể, 34 khoảng điểm.
- `mvp40_8jd_40cv_v3_smoke.json`: ba cặp của cùng bộ.
- `MVP40_V3_REVIEW.md`: phiếu duyệt JD, nguồn CV, pairing và điểm kỳ vọng.
- `../build_mvp40_v3.py`: annotation và generator offline từ corpus nguồn.
- Schema `3.0`, rubric `mvp40-five-group-v3`, scoring `hybrid-fit-v20-bilingual-development-scope`.

Ngày 16/10/2026, Dat đồng ý cập nhật metadata MVP40 v3 và smoke dẫn xuất sang
v20 của main. Không đổi code scoring, rubric, nguồn, pairing hoặc điểm kỳ vọng;
không hồi tố snapshot/kết quả đã chạy.

Ngày 17/10/2026, Dat xác nhận duyệt toàn bộ phiếu review, gồm bổ sung lô 3.
JSON đầy đủ và smoke dẫn xuất có `label_status=reviewed`, reviewer Dat và
review notes cho mọi JD/case. Lô 3 chốt 7 unit bắt buộc có mức vững/thành thạo,
4 unit ưu tiên; BI và mobile/casual là OR. Khớp tên chưa xác minh trình độ giữ
credit [0,1], không có bằng chứng không được cấp credit. Ba CV đầu có khoảng
[2.50,75.36], hai CV sau [2.50,63.93]; không lấy output backend làm đáp án.
Nguồn, năm trọng số, scoring version và đáp án bảy lô còn lại không đổi.
Phê duyệt reference không có nghĩa đã chạy hoặc vượt qua benchmark.

Generator không gọi parser/scorer sản phẩm hoặc AI, không đọc output benchmark.
Giữ nguyên corpus `mvp40_8jd_40cv.json` và SHA-256; 40 văn bản tương ứng 37 CV
nguồn, có ba cặp đổi layout. Xem nguồn và giấy phép trong [README](../README.md).
Đây là dữ liệu synthetic/mixed-language, không đại diện toàn bộ tuyển dụng thực.

## Nguyên tắc đáp án

- AND: mỗi yêu cầu một unit. OR: max tín dụng trong nhóm, không cộng từng phương án.
- Exact/alias được duyệt/documented concept có tín dụng 1; không coi công cụ cùng nhóm là tương đương.
- Thiếu bằng chứng kỹ năng không được cấp tín dụng, nhưng không kết luận ứng viên không có năng lực.
- Thiếu phạm vi/timeline liên quan: state `unknown`; không tự gán tổng năm hoặc chức danh header cho từng công việc.
- `state` độc lập khỏi `score`: 0 điểm ghi nhận có thể `unknown` nếu thiếu bằng chứng, hoặc `err` khi đã đối chiếu không đáp ứng. Không đổi tất cả 0 thành unknown.
- `score=null` dùng minimum/maximum có căn cứ, không mặc định [0,100]; `score=0,state=unknown` giữ điểm ghi nhận cố định, không khẳng định ứng viên có 0 năm/năng lực bằng 0.
- Ngoại ngữ chưa khai không mặc định thành trình độ 0 hoặc fluent; giữ khoảng điểm.
- Ngưỡng phù hợp kỹ thuật là 70; nếu khoảng cắt ngưỡng, nhãn là null.
- MAE chỉ tính tổng điểm cụ thể; không thay khoảng kỳ vọng bằng midpoint.
- Alias tên assessment chỉ đổi định danh nguyên nhóm, không sửa vote/evidence hay bỏ lỗi model.

## Bổ sung lô Frontend — đã được Dat duyệt

Giữ nguyên JD/CV gốc và 5 trọng số; bổ sung từ nguồn, không lấy kết quả chạy làm
đáp án. JD có 14 unit bắt buộc, 7 unit ưu tiên; các phiên bản Vue/Nuxt là một OR.
Thêm Browser fundamentals, các ưu tiên còn thiếu và bằng chứng công việc về
tối ưu hiệu năng/UX. Bằng chứng mobile có thể chứng minh năng lực chung này,
nhưng không tự chứng minh kinh nghiệm Frontend Web hoặc Vue.

Ba CV có mô tả công việc Frontend rõ: khoảng kinh nghiệm [60,100], unknown,
theo rubric 60% phạm vi và 40% thời lượng. Cận dưới không bằng 0 vì nguồn đã có
bằng chứng đúng phạm vi; cận trên không phải điểm đã xác minh khi thiếu timeline.

Khớp tên kỹ năng khác với đủ điều kiện: CI/CD cơ bản và UX tốt cần bằng chứng
trình độ/chất lượng riêng. Reference ghi qualification_status, credit_minimum,
credit_maximum; thiếu xác minh giữ [0,1]. Criterion và tổng điểm là khoảng
tổng hợp độc lập, không ép về midpoint hay sao chép điểm backend. Không có tên
kỹ năng/bằng chứng thì không được nhận credit chỉ vì có khoảng unknown.

Dat đã duyệt các mục bổ sung Frontend và 5 đáp án ngày 16/10/2026, xác nhận
toàn bộ phiếu review ngày 17/10/2026; JSON đã đồng bộ. Phê duyệt Java vẫn giữ
nguyên; snapshot và kết quả các run cũ không thay đổi. Scoring v19 chặn suy diễn
tổng năm thành năm liên quan chỉ vì mọi mục công việc khớp hoặc bị gộp.

Ngày 16/10/2026, theo yêu cầu bổ sung của Dat, golden hiện hành ghi explicit
`state` và evaluator kiểm tra cả nhãn `unknown`. Năm ca Java thiếu bằng chứng
kinh nghiệm đổi nhãn từ suy diễn `err` sang explicit `unknown`, giữ nguyên nguồn,
pairing và các tổng điểm 16.41/16.41/12.31/12.31/8.20. Các lô chưa duyệt vẫn là
đề xuất, không tự kế thừa phê duyệt từ Java. Hai bộ smoke bổ sung cũng có nhãn
unknown riêng cho ca thiếu thời lượng; CKS hết hạn vẫn là `err`.

Contract hiện hành dùng metric `benchmark-metrics-v8-skill-identity-aliases`.
Metric v8 bổ sung định danh Vue/Vue.js/VueJS và Unit test/Unit Testing;
không suy từ Vue Router thành Vue hoặc CSS thành CSS3, không bổ sung vote thiếu.
Snapshot/JSON/CSV/báo cáo các run cũ không được ghi lại: chúng vẫn đọc theo
nhãn tại thời điểm chạy. Snapshot thiếu trường state giữ cách suy nhãn cũ;
không tự hồi tố thành nhãn mới hoặc so accuracy v6/v7 như cùng một tập nhãn.

Ngày 16/10/2026, người dùng chốt PostgreSQL **VÀ** MySQL ở JD vi-java là hai yêu cầu
AND độc lập. Annotation, structured JD, nhãn và điểm kỳ vọng của năm cặp Java được
cập nhật đồng bộ; nguồn CV/JD không đổi. Mẫu `vi-java-r00040-match-format-a` có
4/13 kỹ năng khớp và điểm kỳ vọng **16,41**. Quyết định này được tick riêng trong
phiếu review; không tự phê duyệt các JD/case còn lại. Nhãn năng lực AI tiếng Việt
trong nguồn được khai báo làm alias assessment, không gửi alias/đáp án vào LLM.
Dataset snapshot và kết quả các phiên cũ vẫn giữ nguyên để đọc đúng lịch sử.

## Duyệt và chạy

Mở `MVP40_V3_REVIEW.md`, duyệt tám JD và từng cặp CV. Ghi `reviewer`, `notes`
và `status=approved` trong review từng JD/case. Chỉ đặt `label_status=reviewed`
sau khi tất cả mục được người duyệt xác nhận. Không tự kế thừa phê duyệt từ bộ khác.
Hiện toàn bộ MVP40 v3 đã được Dat duyệt. Nếu thay nội dung yêu cầu, pairing hoặc
rubric về sau, cần duyệt lại những mục bị ảnh hưởng trước khi cập nhật golden.

Kiểm tra offline:

```powershell
.\.venv\Scripts\python.exe -m benchmark.build_mvp40_v3
.\.venv\Scripts\python.exe -m benchmark.run_session --smoke
```

Generator không ghi đè artifact có thể đã được chỉnh tay. `--write-new` chỉ tạo
file khi chưa tồn tại. Thử nghiệm khi chưa duyệt cần `--allow-provisional`;
đáp án không bao giờ được gửi vào prompt. Các bước chạy OpenAI/Gemini,
resume, retry và quota nằm trong [SINGLE_SESSION.md](../SINGLE_SESSION.md).
Không dùng journal v2 cho v3; không sửa kết quả thực tế để khớp đáp án.
