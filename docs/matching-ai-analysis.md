# Matching & AI Analysis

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

Điểm số được tính bằng code xác định và có version (`hybrid-fit-v1`). LLM chỉ
được phép viết lại giải thích/câu hỏi, không được sửa Fit Score hoặc criterion
score. Mặc định API không gọi embedding hay LLM nên chạy được offline và không
phát sinh chi phí ngoài ý muốn.

## API

### Phân tích một CV

`POST /api/v1/matching/analyze`

Body gồm `cv`, `jd`, `weights`, `semantic_threshold`, `use_embeddings` và
`enhance_with_llm`. Hai cờ AI mặc định là `false`. Khi bật cần cấu hình
`OPENAI_API_KEY`; model embedding đọc từ `EMBEDDING_MODEL`.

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

Trọng số mặc định:

| Criterion | Weight |
|---|---:|
| Required skills | 45% |
| Relevant experience | 25% |
| Education | 10% |
| Preferred skills/projects | 20% |

Nếu JD không có một criterion, trọng số còn lại được chuẩn hóa lại về 100%.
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
- Production cần authentication/RBAC trước khi cho phép đọc CV hoặc chạy score.
