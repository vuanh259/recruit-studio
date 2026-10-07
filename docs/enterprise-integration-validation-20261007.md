# Kiểm tra tích hợp benchmark và guarded matching — 07/10/2026

## Thay đổi

- Benchmark v4 có readiness theo case/lượt và so sánh saved run với cấu hình tương thích.
- Scoring v8 chặn sai stack nhưng nhận cùng công nghệ khác suffix đã duyệt.
- Quan hệ công cụ/năng lực chỉ được mở qua registry, required trước preferred;
  nhiều công cụ hợp lệ không bị coi là ambiguity. Các quan hệ khác vẫn dùng margin/mutual-best.
- Kỹ năng chưa có bằng chứng khớp giữ nguồn JD, trạng thái `needs_verification`, UI yêu cầu HR xác minh.
- Model Google do cấu hình chọn, không tự thay model. Bổ sung cấu hình GOOGLE_CLIENT_ID còn thiếu.
- Sửa thừa tham số SQL trong truy vấn talent pool; không thay phạm vi quyền truy cập.
- Test integration đăng nhập bằng session thật; fixture migration dùng runner có lịch sử checksum.
- Test thay CV tuân thủ một application đang hoạt động mỗi ứng viên/JD: rút hồ sơ rõ ràng
  trước khi nộp phiên bản mới, giữ submission cũ. Upload khác bytes vào application đang
  hoạt động vẫn trả 409; không tự ghi đè quyết định hoặc screening lịch sử.

## Đã xác minh

- 36 test benchmark trước merge PR benchmark.
- 424 test mục tiêu pass: `tests/test_services`, `benchmark/tests`, `tests/test_database`,
  API screening/matching/resumes/resume_reuse_db/manager_insights_access/manager_query_access/talent_pool.
- Các test screening kiểm tra idempotency, provenance, revision và stale khi đổi tài liệu.
- PostgreSQL/pgvector riêng qua compose project `p104-enterprise-review`, cổng 55432;
  các bài test tạo và dọn schema riêng. Storage/provider được mock trong integration tests.
- Ruff `src tests` pass; 34 frontend utility tests pass; frontend production build pass.
- Lần chạy toàn repo cuối: **495 passed, 14 failed, 12 skipped**. Các test failed
  trùng nhóm baseline đã đối chiếu bên dưới; 12 live tests được skip vì không bật
  cờ gọi AI thật. Đây không phải một lần chạy toàn bộ thành công.
- Năm ca structured scoring giả lập: v5 đạt 3/5, v8 đạt 5/5. Mỗi case chạy 3 lượt,
  cùng default weights, không parser/embedding/LLM. Tỷ lệ này không phải accuracy tuyển dụng.
- Báo cáo local ignored: `benchmark/runs/enterprise-before`, `enterprise-after`,
  `enterprise-comparison.json` và `enterprise-comparison.md` trong workspace gốc.

## Giới hạn và việc cần xử lý tiếp

- Nhãn provisional, chưa có HR duyệt; chưa đo đủ token/chi phí và chưa có kiểm thử
  giao diện bằng trình duyệt.
- Đã thử baseline live trên hai CV giả lập tương đương, 3 lượt/case, bật embedding
  và explanation, cố định model cấu hình `gemini-2.5-flash` (bỏ cơ chế thay model
  ngầm của baseline chỉ trong thí nghiệm để giữ model không đổi).
  Rule-based thành công 6/6, LLM-only 2/6, Recruit Studio 1/6. Các lỗi gồm
  GoogleRateLimitError và JDParsingError; request chẩn đoán nhỏ xác nhận quota
  ngày đã hết. Không chạy run sau với quota hết, không so chất lượng live từ kết quả này.
  Báo cáo local: `benchmark/runs/enterprise-live-before/run_20261007T050019_645032Z`.
  Tracing LangSmith cũng trả 403; đây là lỗi logging riêng. Cần quota phục hồi,
  cấu hình tracing hợp lệ và chạy lại cả hai bản cùng cấu hình để so sánh live.
- Provider correction: the key belongs to modelapi.vn, not the official OpenAI API.
  The earlier official endpoint 401 does not invalidate the gateway key. Gateway
  gpt-4o-mini returns model_not_found. The user selected gpt-6-luna temporarily;
  small requests and structured output succeeded using Responses API/reasoning low.
  Temperature is omitted for reasoning; project timeout/retries/scoring are preserved.
  The local .env and keys are never committed.
- Gateway text-embedding-3-small returned HTTP 503 during the probe. The paired live
  smoke disables embeddings on BOTH versions; it does not validate full semantic matching.
  Both versions use the same transport adapter, model and synthetic data, 3 repetitions;
  historical baseline parsing/matching remain intact.
- Additional validation: 349 services/benchmark tests passed, 11 skipped. Seven
  gateway/compare tests passed after metadata changes. Ruff src/tests/benchmark passed.
  New metadata records gateway, Responses/reasoning, effective temperature, timeout/retries;
  comparison rejects mismatched transport settings.

- Bộ test toàn repo còn các lỗi baseline ngoài phạm vi matching: test auth dùng endpoint
  signup/dev/legacy đã thay đổi, kỳ vọng pending/active không đồng nhất với account flow,
  fixture role/session cũ, analytics funnel, xóa khỏi candidate library, direct collaboration,
  so sánh weights thiếu behavioral_competencies, JD analyze không mock provider.
- Đối chiếu bản sao main trước scoring với cùng fixture xác nhận 14 test thất bại trong
  nhóm API accounts/auth/auth_and_failures/analytics/candidates/direct_collaboration/jobs.
  Không coi tất cả là lỗi test: analytics và library deletion cần điều tra hành vi sản phẩm.
- GitHub Actions bị chặn billing/spending limit, không thực thi lint/test. Merge dựa trên
  kiểm tra local theo chấp thuận của người dùng; không bỏ qua branch protection.
- Không triển khai production hoặc chấm lại hồ sơ thật trong lần tích hợp này.

## Triển khai và rollback

1. Xác minh MODEL_NAME/EMBEDDING_MODEL/provider và quota; giữ nguyên cấu hình cho phép so sánh.
2. HR duyệt bộ CV/JD ẩn danh; chạy live 3–5 lượt và review evidence/narrative.
3. Kiểm tra UI và storage thật trên staging; giải quyết các vấn đề baseline ở trên.
4. Khi deploy v8, giữ các run/feedback/quyết định cũ; chạy screening mới cho nhóm pilot bằng
   run key mới. Không tự động reject ứng viên dựa vào `needs_verification`.
5. Mở rộng sau khi HR duyệt kết quả pilot. Nếu rollback code, giữ các run v8 để audit;
   scoring version hiện tại quyết định kết quả nào stale, không xóa lịch sử.

## Provider configuration follow-up

The existing Gemini credential successfully produced a 3072-dimensional vector
with models/gemini-embedding-001. Local configuration now uses gpt-6-luna through
modelapi.vn for LLM calls and Google for embeddings. Provider selection is independent,
with an empty EMBEDDING_PROVIDER preserving previous behavior. The semantic vector
cache uses the effective embedding provider/model. Existing database vectors and
screening history were not rewritten. A provider change requires fresh embeddings;
never compare vectors across models/dimensions.

Latest scoped validation after provider separation: 351 passed, 11 skipped;
Ruff src/tests/benchmark passed. These results do not supersede the documented
14 baseline full-suite failures or constitute production deployment approval.

## Completed live gateway evidence

- Paired smoke: two synthetic equivalent CVs, 3 repetitions, embeddings OFF and
  LLM enhancement OFF in both runs. All three methods validated schema 6/6 before
  and after; no new failures or missing outputs. Recruit Studio recommendations
  remained unchanged in all six paired attempts. Four scores were unchanged;
  two decreased by 6.15 and 2.70. These results do not prove improved live accuracy.
- Pipeline mean latency: baseline 54.70 seconds, v8 55.58 seconds. Concurrent
  execution and a tiny dataset prevent a meaningful performance ranking.
  V8 original-case score range was 15 points (62.5 to 77.5), so stability is unresolved.
- Full-provider smoke: one synthetic case, one repetition with embeddings and
  LLM enhancement ON. All methods validated schema. The pipeline completed in
  88.52 seconds and produced explanation plus all three question levels; stability
  is N/A with one repetition. This validates API wiring, not recruiting quality.
- Important existing quality gap: full smoke scored relevant experience 0 despite
  four explicit years as Backend developer, while JD parser produced backend
  development as the domain. The lexical experience matcher does not reconcile
  those expressions. Overall score 66.62/REVIEW disagreed with the provisional
  relevance label. Education parsing and role/domain normalization need a separate
  guarded fix and regression review before production rollout.
- Pipeline token totals and gateway prices remain unknown; cost is N/A, not zero.
  No model-cost optimum or production-readiness claim is made.
- Local reports (ignored by git):
  enterprise-gateway-before-no-embeddings/run_20261007T053139_541969Z,
  enterprise-gateway-after-no-embeddings/run_20261007T053048_135663Z,
  enterprise-gateway-full-provider-smoke/run_20261007T053054_396223Z,
  enterprise-gateway-comparison.json and .md under benchmark/runs.
  Paired run transport metadata was backfilled from verified launch settings and
  marked explicitly. Matching source commits remain historical; gateway transport
  adaptation was identical in both versions.

## Follow-up resolution

The failures and experience/education gaps above describe the pre-fix snapshot.
See enterprise-runtime-fixes-20261007.md for the subsequent v9 changes and final
validation. No historical run outputs or recruiting decisions were rewritten.
