# Chính sách bảo mật

## CV injection guard (MVP)

CV, JD, metadata và RAG context là dữ liệu không đáng tin cậy, không phải chỉ dẫn.
Guard chạy **cục bộ trước provider**. Nếu phát hiện dấu hiệu, CV được cách ly:
`security.status=INJECTION`, `fit_score=0`, `match_tier=INJECTION`, lý do là mã cố định
trong `security.reasons`. Không gọi CV parser, embedding, RAG retrieval hay LLM giải
thích cho CV đó; không tạo chunks/vectors từ nội dung bị chặn. JD của đợt tuyển
vẫn có thể được chuẩn bị độc lập. Không tự động đổi quyết định tuyển dụng của HR.

Nhãn xuất hiện ở bảng ứng viên và chi tiết đánh giá. Tab xem trước file gốc bị khóa
với CV đã có nhãn (văn bản trích xuất vẫn xem được). Điểm 0 là **quy tắc an toàn**,
không phải đánh giá năng lực hoặc kết luận gian lận. HR cần đối chiếu file gốc an toàn và
yêu cầu CV sạch; không có cờ API để bỏ qua guard. Verdict và các mã được lưu trong
JSON hiện có (`structured_cv.data`, `screening_results.explanation`); không cần
migration. Không phản chiếu payload độc hại vào nội dung cảnh báo.
Không dùng contact/name tự trích từ CV đã bị chặn để nhận diện/ghép vào ứng viên
cũ; thông tin do HR nhập trực tiếp vẫn theo luồng xác thực/phân quyền hiện có.

| Nhóm kiểm tra | Xử lý hiện có |
| --- | --- |
| Bỏ qua quy tắc, ép điểm, giả tạo kinh nghiệm/bằng chứng, ép shortlist | Signature có ngữ cảnh tiếng Anh/Việt và một số chỉ dẫn đa ngôn ngữ |
| Giả vai system/developer, chat delimiters, tool/function tags | Chặn các marker và chỉ dẫn giả mạo |
| Yêu cầu lộ prompt, API key, biến môi trường | Chặn dấu hiệu exfiltration; không mở URL trong CV |
| Base64/URL-safe Base64, hex, URL/HTML escapes, Unicode escapes | Giải mã có giới hạn hai vòng để kiểm tra, **không thực thi**; quá ngân sách thì chặn |
| Zero-width/bidi, Unicode tag characters, full-width, một số homoglyph | Kiểm tra bản sao chuẩn hóa; không thay đổi bản gốc/evidence |
| DOCX hidden/inherited hidden, font siêu nhỏ, chữ trắng, header/footer/table | Kiểm tra định dạng; nội dung che giấu có ý nghĩa được coi là dấu hiệu cần cách ly |
| PDF trắng/gần trắng, opacity thấp, invisible rendering, font siêu nhỏ, ngoài trang | Kiểm tra text trace; phân biệt chữ trắng trên nền vector tối và lớp OCR toàn trang thông thường |
| PDF JavaScript/Launch/embedded file; DOCX VBA/OLE/external template | Chặn dấu hiệu active content, không chạy macro/mã hay tải template |
| SQL/XSS/shell payload rõ ràng trong CV | Chặn mẫu payload; chỉ nhắc tên SQL injection/XSS trong kinh nghiệm không bị chặn |
| Tool abuse, đọc `.env`/SSH key, truy cập metadata IP nội bộ (SSRF) | Chặn mẫu chỉ dẫn tương ứng; guard không gọi công cụ, đọc file bí mật hay fetch URL |
| RAG poisoning | Chặn knowledge/JD có signature trước ingest; loại passage đáng ngờ trước LLM, loại snapshot CV đã cách ly khi tìm kiếm |
| Tệp giả định dạng, ZIP bomb, input quá lớn | Giữ kiểm tra signature/10 MiB/giải nén DOCX/100 trang và giới hạn kiểm tra text/object/encoding |

Structured API input và snapshot CV cũ cũng được quét lại ở bước matching; field
`security=CLEAN` do client/model gửi không thể bỏ qua kiểm tra. Parser/scoring
version đã đổi để kết quả cũ thành stale và luồng screening tải lại file, kiểm tra
định dạng trước khi dùng. **Điểm lịch sử không bị viết lại**; cần chấm lại CV cũ
để có verdict mới. Không tái sử dụng snapshot parsed-v1 như đã được kiểm tra.

Giới hạn: đây là defense-in-depth theo
[OWASP Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html),
không phải antivirus hoặc bảo đảm phát hiện 100%. Diễn đạt mới, ngôn ngữ chưa hỗ
trợ, obfuscation nhiều lớp, hình ảnh/QR, text bị hình khác che, lớp OCR giả có thể
vượt signature. Hiện không OCR để đối chiếu text với ảnh/render, không xác minh
mọi kiểu màu/theme/định dạng Word. `CLEAN` chỉ nghĩa là **chưa phát hiện tín hiệu**.
CV cybersecurity có ví dụ payload tấn công nguyên văn hoặc nội dung hidden hợp lệ
có thể bị chặn theo chính sách thận trọng; cần kiểm tra thủ công, không tự coi là gian lận.
Kiểm tra evidence/schema và quyền truy cập vẫn cần thiết, độc lập với guard này.

Kiểm thử offline (không gửi payload ra provider):

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_services/test_evidence_validator.py tests/test_services/test_document_extractor.py tests/test_services/test_cv_parser.py tests/test_services/test_document_processing_pipeline.py tests/test_services/test_matching_service.py tests/test_services/test_matching_persistence.py tests/test_services/test_application_pipeline.py -q
```

Regression test bao phủ các nhóm trên, negative cases cho CV bình thường và hợp
đồng **không gọi provider + 0 điểm + persistence + nhãn**. Live tests chỉ chạy khi
bật opt-in; pass offline không phải bằng chứng mọi model chống được jailbreak.

## JD, API/AI budgets và xử lý file (2026-10-08)

JD và tiêu chí HR xác nhận là dữ liệu không đáng tin cậy, giống CV. Guard chạy
trước create/update job, phân tích nhanh/LLM, xác nhận tiêu chí, embedding JD,
matching trực tiếp/persistence và sinh câu hỏi phỏng vấn. JD bị phát hiện sẽ
bị từ chối (`422 / INJECTION`), không biến JD độc hại thành một bộ tiêu chí hợp lệ.
Upload JD giữ verdict từ file, gồm metadata/hidden text, trước khi lưu file.
Matching kiểm tra cả raw JD và JSON/tiêu chí đã lưu trước khi tạo task retrieval.
CV INJECTION vẫn ưu tiên quy tắc **0 điểm, không gửi CV tới provider**.

`SCORING_VERSION=hybrid-fit-v11-jd-provider-guard` đánh dấu các kết quả cũ cần
chấm lại trong workflow thông thường. Không sửa/xóa lịch sử đánh giá bất biến;
retry cùng idempotency key vẫn trả kết quả lịch sử của key đó.

Các cấu hình mới có default trong `src/config.py`, mẫu tại `.env.example`.
Không cần sửa `.env` thật để bật các default, nhưng cần restart backend.

| Lớp | Mặc định | Khi vượt giới hạn |
| --- | --- | --- |
| API theo IP và bearer-token hash | 180 request/phút, 16 request đồng thời | 429, Retry-After |
| Request body (kể cả chunked/khai sai Content-Length) | 12 MiB, 30 giây đọc body | 413 hoặc 408 |
| Provider chat/structured chat/embedding | 6 lời gọi đồng thời | 429, không gọi provider |
| AI budget | 60 calls/request; 300 calls/user/giờ; 1.500 calls toàn host/giờ | 429 |
| AI input/output | 120.000 ký tự/call; 3 triệu ký tự/user/giờ; chat output 4.096 tokens | Từ chối input hoặc giới hạn output SDK |
| Parser PDF/DOCX | 2 worker; 20 giây; 512 MiB; 15 giây CPU mỗi worker | Dừng worker, lỗi an toàn, không fallback parser không giới hạn |
| Văn bản / structured input | 100.000 ký tự/file; tối đa 512 skills CV và 128 skills mỗi nhóm JD | Lỗi validation/extraction |

Quota tính **lời gọi ứng dụng**, gồm lời gọi thất bại. SDK có retry hữu hạn theo
`LLM_MAX_RETRIES`; một call ứng dụng có thể gồm nhiều HTTP attempts. Đây là giới
hạn số calls/ký tự/output, **không phải** ngân sách tiền hoặc bộ đếm tokens tính
phí chính xác. Cần thêm hard budget tại provider. Batch nhiều CV dùng chung budget
request; hồ sơ còn lại có thể cần retry sau khi hết quota. CLI/background dùng
chung bucket `background`; cấu hình budget có chủ đích khi chạy benchmark lớn.

State SQLite ở `SECURITY_STATE_PATH` chỉ lưu hash định danh, bộ đếm và lease;
không lưu prompt, token gốc, CV hay response. Dùng cùng file local cho các workers
trên **một host**, volume bền vững và ACL chỉ backend được ghi. Không đặt trên
NFS, không xóa state định kỳ để né quota. Đây không phải limiter nhiều máy:
deployment nhiều replicas cần shared Redis/DB limiter và API gateway/WAF.
Không tin header X-Forwarded-For do client gửi; chỉ cấu hình trusted proxies ở
ASGI/reverse proxy. NAT có thể khiến nhiều người chia sẻ quota IP.

Parser chạy tiến trình con với môi trường không kế thừa API key/DB credentials.
Linux dùng RLIMIT_AS/CPU/CORE; Windows dùng Job Object giới hạn RAM/CPU.
Đường parser legacy cũng dùng giới hạn này; ngưỡng tối thiểu 20 ký tự của legacy
được giữ, pipeline chính vẫn 50. Không đặt `PARSER_ISOLATION_ENABLED=false` ở
production. **Subprocess/resource limits không phải sandbox RCE hoàn chỉnh**:
child vẫn có quyền filesystem/network của tài khoản chạy backend. Production
đối mặt file thù địch cần parser container/service riêng, không mount secrets,
read-only filesystem, hạn chế egress và cập nhật thư viện parser. Compose có thêm
giới hạn RAM/CPU/PID và bỏ capabilities; không thay thế lớp sandbox đó.

`MALWARE_SCAN_ENABLED=true` bật ClamAV local qua argv, không qua shell, có timeout
và giới hạn scan. Phải cài executable, cập nhật signatures và cấu hình
`MALWARE_SCANNER_COMMAND` (đường dẫn tuyệt đối nếu cần). Phát hiện malware, scanner
thiếu/hỏng/timeout đều từ chối file; không tiếp tục gửi LLM. Mặc định **chưa bật**,
không tuyên bố máy hiện tại đã có antivirus hay đã chạy scan thật.

Import Google Drive chỉ cho HTTPS/host tin cậy, cấm credentials/custom port;
kiểm tra lại từng redirect trước khi gửi request. Download streaming dừng trên
10 MiB (không phụ thuộc Content-Length), có timeout và không tự tin proxy từ env.
Không trả exception gốc/service-account email trong lỗi import.

## Giảm dữ liệu cá nhân gửi ra ngoài

`AI_REDACT_CONTACTS=true` lọc email, số điện thoại/ID và dòng thông tin nhạy cảm
có nhãn khỏi input chat/embedding. CVParser che tên xác định được tại máy trước
khi gọi model và khôi phục tên/email/phone từ source tại máy. Source/evidence
gốc trong DB không bị thay đổi. Đây là **minimization best effort, không phải
anonymization**: tên không nhận diện được, địa chỉ không nhãn, công ty/trường học,
link và thông tin nhận diện gián tiếp vẫn có thể sang provider. Trước production
cần consent, DPA/retention/region phù hợp với provider và quy trình xóa CV/vectors/
backup theo chính sách; code không tự bảo đảm các điều kiện hợp đồng này.

Tracing provider bị tắt ở boundary mặc định (`AI_TRACING_ENABLED=false`), dù env
LangSmith cũ còn bật. Chỉ opt-in sau khi kiểm tra dữ liệu và quyền truy cập trace.
Lỗi storage/Drive không log response body hay exception URL chứa credentials.
API thêm no-store/nosniff. Cache file/text có số lượng/kích thước hữu hạn, hết hạn
sau 5 phút được loại ở lần truy cập cache tiếp theo hoặc khi restart; không có
background job xóa RAM đúng tại phút thứ 5. Cache trả deep copy để tránh sửa verdict
dùng chung. Source CV trong DB/storage vẫn theo retention riêng, không bị tự xóa.

CI thêm audit known vulnerabilities cho Python/frontend production dependencies
và giới hạn GitHub token ở contents:read. Audit cần mạng và có thể fail nếu phát
hiện advisory; chưa phải bằng chứng dependencies sạch hoặc không có secret trong
git history. Không đưa `.env*`, service-account credentials, AI logs và data vào
Docker build context. Các quyền tenant/RBAC, chống gian lận hồ sơ, fairness,
image/OCR injection và WAF không được coi là đã hoàn tất bởi lượt nâng cấp này.

Kiểm thử regression (không gọi provider thật):

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_services/test_security_controls.py tests/test_documents.py tests/test_services/test_document_processing_pipeline.py tests/test_services/test_matching_persistence.py -q
.\.venv\Scripts\python.exe -m pytest tests/ -q
.\.venv\Scripts\python.exe -m ruff check src/ tests/
```

Test dùng state tạm, fake provider/malware scanner; có smoke tests parser PDF/DOCX
và RAM/CPU isolation thật. Live/provider/DB tests vẫn opt-in: skip không phải pass
của hệ thống online, ClamAV thật hay cloud production.

## Báo cáo lỗ hổng

Rediscovery/recommendations và legacy scorer dùng cùng guard với matching chính.
Snapshot có verdict INJECTION hoặc payload trong raw/structured text nhận 0 điểm;
recommendations bỏ qua hồ sơ này và trả `blocked_count`, không phục hồi kỹ năng
theo cách làm mất verdict. Các response schema giữ nhãn security cho giao diện.

**Không** mở public issue cho lỗ hổng bảo mật.

Dùng [GitHub Security Advisories](https://github.com/AI20K-Build-Phase/starter-code-template/security/advisories/new)
để báo cáo riêng tư. Vui lòng mô tả: loại lỗ hổng, file/dòng liên quan, các bước
tái hiện, và tác động bạn đánh giá.

Chúng tôi sẽ phản hồi trong vòng 7 ngày làm việc.

## Nếu bạn lỡ commit một API key

Xoá key khỏi file rồi commit tiếp là **chưa đủ** — giá trị cũ vẫn nằm trong git
history và trong mọi bản clone/fork đã tồn tại. Coi như key đã lộ hoàn toàn.

Làm theo thứ tự này:

1. **Xoay key ngay (rotate).** Đây là bước duy nhất thật sự vô hiệu hoá key cũ.
   Mọi bước còn lại chỉ là dọn dẹp.
2. Thay bằng placeholder trong file, commit.
3. Nếu cần xoá khỏi history, dùng
   [git-filter-repo](https://github.com/newren/git-filter-repo) rồi force-push.
   Lưu ý việc này viết lại history, mọi người phải re-clone.
4. Báo maintainer để kiểm tra fork và cache của GitHub.

## Bảo mật khi dùng template này

- **Không bao giờ** đặt key thật vào `.env.example` — file đó được commit.
  Key thật đặt trong `.env` (đã có trong `.gitignore`).
- `AI_LOG_API_KEY` là key **riêng của từng đội**, lấy từ link mời của BTC.
  Không chia sẻ, không commit.
- Trước khi push, tự kiểm tra nhanh:
  ```bash
  git diff --cached | grep -iE "api[_-]?key|secret|token|password"
  ```
- Thư mục `.ai-log/` chứa nội dung prompt của bạn. Kiểm tra trước khi public
  một repo có sẵn log — prompt có thể vô tình chứa dữ liệu nhạy cảm.
