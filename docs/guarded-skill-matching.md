# Chấm kỹ năng với embedding có kiểm soát

Luồng giao diện vẫn bật `embed=true`, `use_embeddings=true` và
`enhance_with_llm=true`. PostgreSQL/pgvector lưu vector tài liệu phục vụ truy xuất;
Google/OpenAI API tạo embedding. `EmbeddingSkillMatcher` dùng các vector kỹ năng
riêng để đối chiếu CV/JD. Docker không bắt buộc khi database được cung cấp từ xa.

## Quy tắc

`src/services/skill_matching_policy.py` là nơi chỉnh taxonomy, negative pairs,
quan hệ công cụ/năng lực, ngưỡng và margin. Cùng một policy áp dụng cho cả
embedding và fuzzy matching để không có đường cộng điểm bỏ qua kiểm tra.

1. Khớp tên và alias đã khai báo trước; giữ bằng chứng gốc của CV.
2. Loại trùng alias, ưu tiên yêu cầu bắt buộc khi trùng với kỹ năng ưu tiên.
3. Không dùng lại kỹ năng đã khớp exact/alias cho yêu cầu khác.
4. Từ chối khác loại và khác công nghệ cụ thể dù cosine similarity rất cao.
   Java không thay Python, Spring Boot không thay FastAPI, MySQL không thay
   PostgreSQL. Tên công nghệ được nhận diện trong mô tả có ranh giới từ;
   Java không bị nhận nhầm bên trong JavaScript.
5. Với năng lực tổng quát và công cụ, chỉ chấp nhận quan hệ đã khai báo,
   ví dụ data orchestration → Airflow/Prefect/Dagster. Chiều ngược lại không
   chứng minh ứng viên biết một sản phẩm cụ thể.
6. Chỉ nhận cặp là kết quả tốt nhất ở cả hai chiều và cách runner-up đủ xa
   ở cả hai chiều. Các cặp bằng điểm hoặc mơ hồ sẽ cần HR xác minh.
7. Một kỹ năng CV chỉ đáp ứng một yêu cầu trong lượt đối chiếu required/preferred.
   Không tự chuyển sang lựa chọn thứ hai khi cặp tốt nhất bị mơ hồ.
8. Keyword ưu tiên cũng qua policy; không cộng điểm lại cho keyword trùng
   yêu cầu bắt buộc. LLM chỉ viết phân tích, không sửa điểm.

| Nhóm | Ngưỡng tối thiểu | Margin tối thiểu mỗi chiều |
| --- | --- | --- |
| Ngôn ngữ, database | 0.95 | 0.06 |
| Framework, cloud | 0.94 | 0.06 |
| DevOps | 0.92 | 0.05 |
| Data engineering/orchestration | 0.86 | 0.04 |
| API | 0.88 | 0.04 |
| AI | 0.90 | 0.05 |
| MLOps | 0.92 | 0.05 |
| Soft skill | 0.92 | 0.06 |
| Chưa biết loại | 0.94 | 0.06 |

Ngưỡng hiệu lực là `max(semantic_threshold trong request, ngưỡng nhóm)`.
Không thể hạ ngưỡng nhóm bằng cách gửi một request có threshold thấp.
Margin chỉ tính giữa các cặp tương thích; alias trùng trong CV không tạo runner-up giả.
Cosine similarity không phải xác suất ứng viên đáp ứng yêu cầu.
Các mức trên là khởi điểm bảo thủ; cần hiệu chỉnh bằng tập CV/JD được HR gán nhãn,
đặc biệt khi thay provider/model. Registry chưa bao phủ mọi công nghệ hoặc cách diễn đạt.

`skill_assessments[].match_reason` giải thích kết quả lựa chọn. Cặp chưa đủ điều
kiện không được cộng điểm dù similarity cao. Vector NaN/Infinity, rỗng, norm bằng
0 hoặc sai số chiều trả lỗi thay vì tạo điểm giả. Cache vector phân biệt cả provider
và model; vector được chuẩn hóa một lần trước khi tính các cặp.

`cv_skill_recovery.py` bổ sung kỹ năng bị parser bỏ sót từ danh sách có nhãn trong
text CV đã lưu. Ví dụ `Full MLOps Stack: Kubeflow, MLflow, Wandb, DVC, Terraform, K8s`
cung cấp MLOps và từng công cụ riêng, giữ nguyên dòng nguồn làm bằng chứng.
Không suy ra MLOps từ Terraform/Kubernetes hay một công cụ MLOps đơn lẻ;
không tìm từ trong JD để thêm vào CV. Danh sách phủ định không được phục hồi.
Parser mới cũng được hướng dẫn giữ năng lực nhóm và từng công cụ riêng.

Scoring version mới: `hybrid-fit-v8-reviewed-capability-support`. Kết quả đã lưu ở
version cũ được đánh dấu stale bởi hệ thống hiện có; batch fingerprint cũng thay
đổi. Khởi động lại backend và chạy lại sàng lọc hồ sơ cũ để xem điểm mới.
Không cần migration database riêng cho thay đổi này.

### Điều chỉnh theo luồng HR (v8)

Các quy tắc one-to-one/mutual-best ở trên áp dụng cho cặp semantic không có
quan hệ công cụ/năng lực được khai báo. Với quan hệ `CAPABILITY_TOOLS`, một
công cụ có thể hỗ trợ cả tên công nghệ và năng lực tổng quát; nhiều công cụ
hợp lệ không tạo ra sự mơ hồ. Quan hệ này nhận điểm hỗ trợ cố định 0.86 khi
không có vector, không phải xác suất hoặc chứng nhận trình độ; vẫn phải đạt
ngưỡng hiệu lực. Các nhóm/ngưỡng khác không được nới lỏng. Tie được chọn theo
identity ổn định. Required được xét trước preferred, công cụ đã cấp cho required
không cộng tiếp cho preferred. Điểm trung bình tiêu chí vẫn giới hạn 0–100;
HR cần loại các yêu cầu trùng nghĩa khi xác nhận JD.

Suffix đã duyệt như Python programming/development được chuẩn hóa khi phần
còn lại là công nghệ đã biết; không bỏ qualifier trình độ như Advanced Python.
Assessment chưa khớp giữ evidence JD và có `assessment_status=needs_verification`;
đã khớp có `supported`. Không tự biến thiếu bằng chứng thành quyết định reject.
Giao diện hiển thị “Cần xác minh”, HR vẫn quyết định shortlist/reject.

`MODEL_NAME` được tôn trọng nguyên giá trị, không tự thay model Google cũ bằng
model khác. Khi dùng Google phải đặt MODEL_NAME tương thích provider và quota.
Benchmark ghi model hiệu lực; không so latency/chất lượng khi model khác nhau.

Triển khai: ghi nhận scoring version cũ, cập nhật backend/frontend, chạy lại
screening trên nhóm thử nghiệm bằng run key mới, kiểm tra evidence và đề xuất
trước khi mở rộng. Giữ các run/feedback/quyết định HR lịch sử; không tự sửa hoặc
xóa quyết định đã đưa ra. Rollback code về version trước nếu phát hiện hồi quy;
các run v8 vẫn giữ để audit và được đánh dấu stale theo version đang chạy.

## Kiểm tra

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_services/test_semantic_matching.py tests/test_services/test_matching_service.py tests/test_services/test_application_pipeline.py tests/test_services/test_batch_screening.py

# Gọi embedding và parser thật với dữ liệu mẫu, có sử dụng quota API.
$env:RUN_LIVE_TESTS = '1'
$env:RUN_LIVE_AI_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -q tests/live/test_live_ai_matching.py -k "embedding or mlops"
```

Tests có các đối chứng sai stack, đúng capability, margin, mutual best,
one-to-one, exact/alias reservation, keyword và vector lỗi. Live test positive
dùng ngưỡng thực tế, không còn ép threshold=0 để bắt buộc nhận một cặp.

## Chạy local bằng hai terminal

Terminal backend tại thư mục repo:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.main:app --reload --port 8000
```

Terminal frontend:

```powershell
cd frontend
npm run dev
```

Mở địa chỉ Vite hiển thị (thường `http://localhost:5173`). Vite proxy `/api`
sang backend cổng 8000. Database và storage vẫn cần kết nối hoạt động;
không cần Qdrant/Chroma hoặc một container embedding riêng.

Thay đổi này xử lý việc đối chiếu kỹ năng; không thêm OCR hay suy ra số năm
kinh nghiệm khi parser để trống. Các hạn chế đó cần đánh giá riêng trên CV thật.

## Scoring v9 follow-up

Version hiện tại được khai báo ở `SCORING_VERSION` trong `src/services/matching_service.py`; các mục
version trong tài liệu này là lịch sử thay đổi. Ghi nhận của v9: reviewed backend and
frontend developer/engineer/development wording is normalized within each
specialization; frontend and backend remain different. An explicitly stated
field in a recognized degree (Bachelor of Computer Science) can support the
education criterion even when field_of_study is empty. Generic degrees do not
supply missing fields. Total experience is still not a verified count of relevant
years; HR must verify dates and scope as indicated in the explanation.
Existing v8 screening history is retained; new screenings use v9 provenance and
old runs become stale under the existing freshness mechanism.
