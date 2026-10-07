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
