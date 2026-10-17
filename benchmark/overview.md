**I. Danh sách các bộ Golden Dataset**

**1\. Golden JD Dataset**

_Module: LLM parse JD_

- JD gốc.
- JD cấu trúc chuẩn đã được xác minh.
- Kỹ năng bắt buộc/ưu tiên, kinh nghiệm, học vấn và tiêu chí tuyển dụng.

> **Mục tiêu:** Benchmark độ chính xác khi parse JD.

**2\. Golden CV Parsing & Guardrails Dataset**

_Module: Guardrails + LLM parse CV_

- CV đầu vào.
- CV cấu trúc chuẩn.
- Các trường cần trích xuất: kỹ năng (bắt buộc và khuyến nghị), kinh nghiệm, dự án, học vấn, chứng chỉ và ngoại ngữ.
- Các trường hợp CV hợp lệ, file lỗi, định dạng không hỗ trợ và trường hợp cần từ chối.

> **Mục tiêu:** Đo độ chính xác trích xuất và tỷ lệ chặn nhầm/chặn đúng.

**3\. Golden Interview Questions Dataset**

_Module: LLM sinh câu hỏi từ CV_

- CV và thông tin liên quan.
- Câu hỏi mẫu hoặc tiêu chí đánh giá câu hỏi.
- Kỹ năng/năng lực cần kiểm tra, căn cứ từ CV và rubric chất lượng.

> **Mục tiêu:** Đánh giá tính liên quan, tính thực tế, độ bao phủ và việc không bịa thông tin.

**4\. Golden Matching & Scoring Dataset**

_Module: Backend matching JD–CV_

- Cặp JD–CV.
- Điểm chuẩn theo từng tiêu chí và điểm tổng hợp.
- Mức độ phù hợp hoặc thứ tự ưu tiên ứng viên theo rubric thống nhất.

> **Mục tiêu:** Đánh giá độ chính xác của điểm matching và chất lượng xếp hạng.

**5\. Golden Interview Evaluation Dataset**

_Module: Recruiter chấm điểm sau phỏng vấn_

- Bộ tiêu chí/rubric phỏng vấn.
- Câu trả lời hoặc bằng chứng quan sát được.
- Điểm chuẩn theo từng năng lực và nhận xét đã được người đánh giá có chuyên môn xác minh.

> **Mục tiêu:** Đánh giá tính nhất quán, độ đầy đủ và độ tin cậy của quy trình chấm điểm.

**6\. Golden HR Manager Review Dataset**

_Module: HR Manager phản hồi và duyệt_

- Kết quả đánh giá của recruiter.
- Hồ sơ/bằng chứng liên quan.
- Kết quả review chuẩn, lý do yêu cầu bổ sung/chỉnh sửa, duyệt hoặc không duyệt theo quy trình.

> **Mục tiêu:** Benchmark tính nhất quán của review và kiểm thử luồng phê duyệt.

**II. Có cần bộ Golden Dataset thứ 7 không?**

**7\. Golden End-to-End Dataset**

_Module: Benchmark toàn bộ pipeline tuyển dụng_

- Dữ liệu liên kết từ 6 bộ Golden Dataset trên theo cùng hồ sơ tuyển dụng.
- Luồng xử lý xuyên suốt: JD → parse JD → parse CV → sinh câu hỏi → matching → recruiter đánh giá → HR Manager review.
- Kết quả chuẩn đầu ra và tiêu chí đánh giá chất lượng tổng thể của pipeline.

> **Mục tiêu:** Phát hiện lỗi tích lũy giữa các module mà benchmark riêng lẻ từng module có thể bỏ sót.

**Lưu ý:** Đây là bộ benchmark tổng thể, không nhất thiết phải tạo dữ liệu chuẩn hoàn toàn độc lập. Có thể tận dụng và liên kết dữ liệu từ 6 bộ Golden Dataset hiện có để đánh giá tính nhất quán và chất lượng đầu-cuối của toàn bộ hệ thống.

Writing

**III. Phân loại 6 bộ Golden Dataset theo phương pháp benchmark**

Trong 6 bộ Golden Dataset, có 3 bộ phù hợp để benchmark chủ yếu bằng code, 2 bộ nên kết hợp code với LLM/người đánh giá, và 1 bộ chủ yếu cần đánh giá nghiệp vụ từ con người.

**1\. Bảng phân loại 6 bộ Golden Dataset**

| # | Bộ Golden Dataset | Benchmark thuần code? | Cách tiếp cận |
| --- | --- | --- | --- |
| 1 | Golden JD Dataset | Có, phần lớn | So sánh JSON, field-level accuracy, schema validation |
| 2 | Golden CV Parsing & Guardrails Dataset | Có, phần lớn | So sánh trường dữ liệu, kiểm tra rule, tỷ lệ chặn đúng/sai |
| 3 | Golden Interview Questions Dataset | Không hoàn toàn | Code kiểm tra format/rule; LLM hoặc người đánh giá chất lượng câu hỏi |
| 4 | Golden Matching & Scoring Dataset | Có | Tính lại điểm chuẩn, so sánh điểm, kiểm tra ranking |
| 5 | Golden Interview Evaluation Dataset | Một phần | Code kiểm tra công thức; con người xác minh chất lượng đánh giá |
| 6 | Golden HR Manager Review Dataset | Một phần | Code kiểm thử workflow và quyền; con người xác minh quyết định nghiệp vụ |

**IV. Ba bộ phù hợp nhất để benchmark thuần code**

**1\. Golden JD Dataset**

_Phương pháp: Code-first_

Code có thể kiểm tra:

- Các trường bắt buộc có tồn tại và đúng kiểu dữ liệu.
- Giá trị enum, số năm kinh nghiệm và danh sách kỹ năng.
- Exact match hoặc precision/recall/F1 cho các trường đã chuẩn hóa.
- Regression khi thay đổi model hoặc prompt.

> **Lưu ý:** Code có thể so sánh kết quả với đáp án chuẩn, nhưng không tự hiểu đầy đủ ý nghĩa JD nếu chưa có logic chuẩn hóa phù hợp.

**2\. Golden CV Parsing & Guardrails Dataset**

_Phương pháp: Code-first_

Code có thể kiểm tra:

- Schema và kiểu dữ liệu của CV sau parse.
- Các trường trích xuất so với nhãn chuẩn.
- CV hợp lệ có bị chặn nhầm không.
- File không hỗ trợ hoặc đầu vào không hợp lệ có bị xử lý sai không.

> **Lưu ý:** Đánh giá Guardrails thuần code được nếu quy tắc đầu vào và hành vi mong đợi đã được định nghĩa rõ. Đánh giá độ chính xác ngữ nghĩa của dữ liệu do LLM trích xuất cần metric phù hợp.

**3\. Golden Matching & Scoring Dataset**

_Phương pháp: Code-first_

Đây là bộ dễ benchmark thuần code nhất nếu backend matching có công thức rõ ràng.

Code có thể kiểm tra:

- Tính lại điểm từ các tiêu chí và trọng số.
- So sánh điểm thực tế với điểm kỳ vọng.
- Kiểm tra ngưỡng điểm, điều kiện loại và quy tắc nghiệp vụ.
- Đo MAE, Spearman correlation, Precision@K hoặc nDCG@K khi đã có nhãn xếp hạng chuẩn.

> **Lưu ý:** Code xác minh được thuật toán tính đúng theo đặc tả. Để xác định thuật toán có đánh giá ứng viên đúng về mặt nghiệp vụ hay không, vẫn cần dữ liệu chuẩn được HR xác minh.

**V. Ba bộ còn lại cần kết hợp các phương pháp đánh giá**

**1\. Golden Interview Questions Dataset**

_Phương pháp: Code + LLM/người đánh giá_

- **Code:** Kiểm tra số lượng câu hỏi, schema, trường bắt buộc, câu trùng lặp hoặc từ khóa.
- **LLM/người đánh giá:** Xác minh câu hỏi có khai thác đúng kinh nghiệm trong CV, phù hợp với JD và đánh giá đúng năng lực cần thiết hay không.

> **Mục tiêu:** Đánh giá cả tính hợp lệ về cấu trúc lẫn chất lượng nội dung câu hỏi.

**2\. Golden Interview Evaluation Dataset**

_Phương pháp: Code + người đánh giá_

- **Code:** Kiểm tra tổng điểm, trọng số, ngưỡng đánh giá và tính nhất quán số học khi recruiter nhập điểm theo rubric cố định.
- **Người đánh giá:** Xác minh chất lượng nhận xét, mức độ đầy đủ của bằng chứng và sự phù hợp giữa điểm số với năng lực thực tế được thể hiện trong câu trả lời.

> **Mục tiêu:** Đảm bảo kết quả chấm điểm vừa chính xác về mặt tính toán, vừa đáng tin cậy về mặt nghiệp vụ.

**3\. Golden HR Manager Review Dataset**

_Phương pháp: Code kiểm thử workflow + người đánh giá nghiệp vụ_

- **Code:** Kiểm thử luồng trạng thái, quyền truy cập, điều kiện approve/reject, yêu cầu comment và audit log.
- **Người đánh giá:** Xác minh quyết định duyệt, từ chối hoặc yêu cầu bổ sung có hợp lý dựa trên hồ sơ, bằng chứng và quy trình nghiệp vụ hay không.

> **Mục tiêu:** Đảm bảo quy trình review vận hành đúng và các quyết định nghiệp vụ có căn cứ.

**Lưu ý:** Có thể kiểm thử hoàn toàn bằng code đối với các yêu cầu workflow và quyền truy cập đã được đặc tả. Tuy nhiên, không nên kết luận một quyết định tuyển dụng là đúng chỉ vì quyết định đó tuân thủ workflow.