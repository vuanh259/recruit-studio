# MVP40 v2 — đáp án tham chiếu đề xuất

Ngày tạo: 15/10/2026. **REVIEWED — Dat chấp thuận toàn bộ ngày 15/10/2026; ghi chú/chỉnh sửa: KHÔNG.**

Dat đã đọc khoảng 50% phiếu, sau đó yêu cầu chấp thuận nguyên trạng toàn bộ đề xuất. Trạng thái `reviewed` ghi nhận xác nhận này, không chứng nhận từng mục còn lại đã được kiểm tra độc lập hoặc có HR/expert review đầy đủ. Không sửa đáp án, điểm, khoảng unknown hay rubric khi ghi nhận chấp thuận.

## Các file

- `mvp40_8jd_40cv_v2.json`: phiên bản mới gồm 8 JD dùng chung và 40 cặp CV–JD; giữ nguyên ID, CV text, JD text và ba cặp đổi layout của v1.
- `MVP40_V2_REVIEW.md`: phiếu duyệt có JD/CV gốc, các yêu cầu, pairing, evidence, điểm từng tiêu chí và tổng điểm của cả 40 case.
- `mvp40_8jd_40cv.json`: bản cũ, không thay đổi. Báo cáo ngày 14/10 và mọi kết quả cũ cũng được giữ nguyên.
- `../build_mvp40_v2.py`: nguồn annotation đề xuất và công cụ mở rộng cơ học; không đọc output benchmark, gọi model hay import production scorer.

Đây là **đáp án kỳ vọng**, không phải bằng chứng kết quả chạy thực tế. Các điểm trong v2 không được dùng để viết lại báo cáo ngày 14/10.

## Nội dung và kết quả biên soạn offline

| Thành phần | Số lượng / nội dung |
| --- | --- |
| JD có cấu trúc | 8 `StructuredJD`, atomic skills + nhóm OR + quyết định cần duyệt |
| CV có cấu trúc | 40 `StructuredCV` theo từng layout, tương ứng 37 nguồn CV |
| Matching reference | Tất cả atomic skills có positive/negative label, candidate, phương thức, tín dụng và quote khi positive |
| Điểm kỳ vọng | 27 case có điểm cụ thể; 13 case chỉ có khoảng điểm vì thiếu dữ kiện |
| Nhãn technical relevance tại threshold 70 | 10 positive, 30 negative; 10 nhãn đề xuất khác v1 |
| Chấp thuận | Dat chấp thuận toàn bộ 8 JD, 40 case; tất cả `review.status=approved`, ngày 15/10/2026; phạm vi đọc trực tiếp khoảng 50% phiếu |

**Hạn chế quan trọng:** cả 20 case tiếng Việt đang dưới ngưỡng 70 theo rubric đề xuất. Các CV được gắn `match` trước đây thường chỉ cùng nhóm nghề, chưa đủ các yêu cầu cụ thể của JD. Bộ này chưa cân bằng để kết luận chất lượng theo ngôn ngữ. Sau khi duyệt, nên bổ sung CV tiếng Việt thực sự đáp ứng từng JD và case biên ngưỡng; không đổi nhãn chỉ để cân bằng kết quả.

Ví dụ: hai CV Java cũ là Software Tester/QA, không chứng minh Spring/Struts, PostgreSQL hay các công cụ automation cụ thể. Việc đổi nhãn là đề xuất có căn cứ để người duyệt xét lại, không phải phê duyệt tự động.

## Cấu trúc dữ liệu

```text
reference_metadata
  source_dataset, source_sha256, rubric_version, policy, limitations
reference_jds.<jd_id>
  jd_sha256
  structured_jd                 # theo schema của ứng dụng
  skill_groups                  # các nhóm AND; alternatives trong nhóm là OR
  decisions_to_review
  review                        # pending / approved + reviewer + notes
cases[]
  id, jd_text, cv_text           # input gốc, giữ nguyên
  expected_*                    # nhãn cho runner hiện có
  reference
    jd_id, cv_sha256
    structured_cv               # theo schema của ứng dụng
    skill_expectations[]        # từng requirement, candidate, method, similarity, quote
    criterion_expectations[]    # score hoặc [minimum, maximum], lý do, CV/JD quotes
    expected_score              # tổng điểm hoặc khoảng, normalized_weights, tolerance
    legacy_expected_relevant    # nhãn cũ để đối chiếu
    notes, review
```

Không có tên ứng viên, company, ngày làm việc, ngày tốt nghiệp, skill-years hoặc ngoại ngữ thì để `null`/`[]`. Không gán “Vị trí ứng tuyển” vào mọi employment. `BA/BSc/MSc/MBA` chỉ được mở rộng tên bằng cấp theo bảng khai báo, không suy ra ngành học. `Diplom` được giữ nguyên. Trường định tính chưa tách hết được giữ ở nguồn/`additional_sections` và quyết định cần duyệt, không giả vờ đây là bộ annotation đầy đủ mọi chi tiết tuyển dụng.

## Rubric điểm đề xuất

Trọng số gốc được ghi rõ trong dataset, không phụ thuộc cấu hình `.env`:

| Nhóm | Weight |
| --- | --- |
| `required_skills` | 0.40 |
| `relevant_experience` | 0.25 |
| `education` | 0.10 |
| `preferred_projects` | 0.10 |
| `certifications` (gồm ngoại ngữ bắt buộc) | 0.15 |

Nhóm không có yêu cầu không tham gia mẫu số. Với các nhóm áp dụng A:

```text
normalized_weight[i] = weight[i] / sum(weight[j] for j in A)
fit_score = sum(criterion_score[i] * normalized_weight[i] for i in A)
```

- Skills: exact = 1; alias đề xuất `VueJS ↔ Vue.js`, `JS ↔ JavaScript` = 0.96; không có bằng chứng = 0. `MySQL → Databases` là bằng chứng cho yêu cầu chung, tín dụng 1, **không** phải alias giữa MySQL và một DB cụ thể khác. Không dùng similarity do hệ thống sinh để dựng đáp án.
- OR: lấy tín dụng cao nhất trong nhóm rồi lấy trung bình các nhóm. Không cộng nhiều phương án OR thành nhiều điểm. Ví dụ `Power BI OR Tableau OR Looker OR AppScript` là một đơn vị, không phải bốn điều kiện bắt buộc.
- Không tự suy Java từ JavaScript, Git từ Gitlab, HTML5 từ HTML, Tableau từ Power BI hoặc Unit Testing từ CI/CD. Người duyệt có thể đổi policy với lý do, trước khi chạy.
- Experience: bằng chứng role được đối chiếu thủ công. Có mốc năm: `0.4 × min(total_years/min_years, 1) × 100 + 0.6 × role_relevance`; không liên quan thì 0. Có role đúng nhưng không có mốc năm: đề xuất 100. Đây là policy dùng lời khai tổng số năm và role, **không xác minh số năm thực sự liên quan**. CV chỉ nói vai trò gần kề nhưng scope chưa rõ: unknown. Backend → Software Engineer đề xuất liên quan; chiều Software → Backend không tự kết luận.
- QA education: Bachelor CS/SE được đề xuất thuộc ngành liên quan IT; cần HR duyệt. Data Intern cho phép sinh viên năm cuối, nên không tự thêm điều kiện đã tốt nghiệp Bachelor. Thiếu ngành/recency hoặc `Diplom` chưa rõ bậc: unknown.
- CV không khai tiếng Anh/chứng chỉ được yêu cầu: 0 tín dụng tài liệu cho nhóm credentials; **không kết luận ứng viên thực sự không biết tiếng Anh**. Viết CV bằng tiếng Anh không chứng minh fluent.
- Criterion state: `>=80 match`, `>=50 warn`, còn lại `err`. Unknown không gán nhãn state để tính accuracy; giá trị vẫn lưu rõ trong reference.
- Unknown: tổng có khoảng weighted, `fit_score=null`, không có điểm giữa đoán thêm. Nhãn relevance chỉ có khi cả khoảng cùng phía ngưỡng 70; nếu cắt ngưỡng thì `null`.
- `tolerance=2` là mức đề xuất trước chạy, **không phải sai số được rút từ benchmark**. Cần chốt trước đo.

Ví dụ độc lập, chưa chạy model:

- Full Stack đủ 4 must-have + Docker + role phù hợp: `(40×100 + 25×100 + 10×100) / 75 = 100`.
- Backend thiếu Docker, có Git + Databases + Java + role phù hợp: `(0.40×66.67 + 0.25×100 + 0.10×100) / 0.75 = 82.22`.
- Software Engineer thiếu Git, đủ ba skill còn lại + Docker + role phù hợp: `(0.40×75 + 0.25×100 + 0.10×100) / 0.75 = 86.67`.

## Khác biệt với engine hiện tại cần chốt trước benchmark

V2 **không thay đổi logic production**, model, prompt, embedding hay scoring version. `production_scoring_version` chỉ ghi engine được tham khảo khi biên soạn; rubric v2 có version riêng.

1. `StructuredJD` hiện dùng danh sách skill phẳng, không biểu diễn OR native. V2 giữ atomic alternatives trong `structured_jd` để đối chiếu extraction, nhưng `skill_groups` mới là semantics tính điểm tham chiếu. Không đưa structured JD phẳng này vào scorer rồi giả sử điểm OR giống nhau.
2. Reference coi summary gắn role/years là lời khai kinh nghiệm. Engine có thể chỉ đối chiếu role ở work entries. Chênh lệch này cần phân biệt policy gap với lỗi trích xuất, không chữa nhãn theo output.
3. Engine có thể cho partial credit học vấn/semantic match khác rubric. Điểm cosine không có gold số chính xác trong bộ này. Phải xem pairing/evidence khi phân tích chênh lệch.
4. Team Lead >=2 năm của QA, các ưu tiên chưa lượng hóa, recency, full-time và điều kiện tuyển dụng khác chưa có điểm đầy đủ. Bộ này đo Fit Score kỹ thuật trong phạm vi đã khai báo, không phải đáp án quyết định tuyển dụng HR.

Nếu nhóm muốn benchmark bám **đúng hợp đồng thuật toán hiện hành**, hãy chốt lại các khác biệt trên thành policy tương thích trước khi duyệt. Nếu giữ OR/semantic-role như rubric v2, chúng là kỳ vọng chất lượng sản phẩm, và khoảng lệch phải được báo cáo là khoảng lệch policy/implementation. Không chạy rồi điều chỉnh gold để khiến engine đạt điểm cao.

## Cách duyệt và sử dụng

1. Mở `MVP40_V2_REVIEW.md`, duyệt tám JD trước: bắt buộc/ưu tiên, OR, years, education, languages và các giới hạn phạm vi.
2. Với từng case, đối chiếu `structured_cv` trong JSON với CV gốc; kiểm tra từng skill pairing và quote. Không tạo thêm dữ kiện thiếu.
3. Chốt criterion scores hoặc chấp nhận rõ `unknown` với lý do; cập nhật tổng/nhãn đồng bộ theo công thức. Nếu muốn giải quyết unknown cần dữ kiện mới có nguồn, không đoán.
4. Chỉnh sửa đáp án trong **JSON v2**. Phiếu Markdown là snapshot hỗ trợ đọc, không tự đồng bộ ngược vào JSON. Nếu sửa JSON, ghi lại nội dung duyệt ở `review.notes`; không chạy generator ghi đè dữ liệu đã duyệt.
5. Từng `reference_jds.<id>.review` và `cases[].reference.review` phải có `status=approved`, `reviewer` tên người thật, `notes` gồm ngày và quyết định. Sau đó đặt `label_status=reviewed`, `label_reviewers`, `label_review_notes`. Validator không cho chỉ đổi status tổng mà bỏ duyệt từng JD/case. Schema kiểm tra hồ sơ duyệt, không chứng nhận năng lực reviewer.
6. Kiểm tra offline:

   ```powershell
   .\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/mvp40_8jd_40cv_v2.json
   .\.venv\Scripts\python.exe -m pytest benchmark/tests/test_reference.py -q
   ```

   Lệnh đầu **không có `--live`**, chỉ validate; không gọi API. Generator `python -m benchmark.build_mvp40_v2` chỉ tái tính đề xuất từ annotation ban đầu, không xác nhận bản JSON đã được chỉnh tay. `--write-new` từ chối ghi đè các artifact hiện có.

7. Chỉ sau khi policy và đáp án được chốt mới chạy benchmark trong thư mục run mới. Runner vẫn chỉ gửi raw CV/JD + weights/schema cho model, không gửi reference/labels. Với mục tiêu thực tế bật embedding, cần cấu hình provider embedding hợp lệ và bật `--embeddings` khi chạy sau này; không suy kết quả embedding từ lần chạy cũ đã tắt embedding.

Runner bổ sung `score_absolute_error`, `score_within_tolerance`, `criterion_score_errors`, điểm/khoảng tham chiếu và trạng thái duyệt vào raw records/results. Summary có `score_mae`, tỷ lệ trong tolerance và interval compatibility. Unknown không góp vào MAE hoặc point accuracy. Interval compatibility không phải “chấm đúng”. Field extraction chi tiết vẫn cần đối chiếu `parsed_cv`/`parsed_jd` với structured gold; chưa có full field-level extraction metric mới ở lượt này.

Trạng thái sau khi ghi nhận chấp thuận: JSON đã đặt `label_status=reviewed`, `label_reviewers=["Dat"]`; toàn bộ JD/case có người duyệt và ngày. 27 điểm cụ thể và 13 khoảng điểm giữ nguyên. Chưa chạy live benchmark, chưa có kết quả mới, chưa commit/push.
