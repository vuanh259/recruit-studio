# Part 5–6 follow-up — phiếu duyệt

Trạng thái: DRAFT; chưa chạy DB/AI, chưa phải kết quả benchmark.
Câu hỏi giữ nguyên output part 3; câu trả lời và điểm là giả lập cần duyệt, không phải thông tin ứng viên thật.
Các fail chất lượng câu hỏi vẫn giữ nguyên. Không dùng bộ mới để sửa kết quả cũ hoặc bảo đảm một tỷ lệ pass.

- [x] Đồng ý rubric 1/3/5 và giới hạn chỉ chấm bài tập giả lập, không chứng nhận kinh nghiệm thật.
- [x] Đồng ý giữ nguyên các control thiếu câu trả lời/điểm sai/quyền sai; không coi partial là đủ bằng chứng.
- [x] Đồng ý cách part 6 dựng scorecard từ cùng fixture, không đọc kết quả part 5 và không phải E2E.

## vi-java / vi-java-r00040-match-format-a

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — js_tests

Bạn đã sử dụng JavaScript trong các kịch bản kiểm thử tự động cho ứng dụng web khách hàng như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `0819af630ad15897bc91e3882af9420c7310500b2e21753da55867f747a9e6c8`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng JavaScript viết bước đăng nhập, thao tác form và assert thông báo; chạy lại bộ test sau khi sửa giao diện.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách fixture kiểm thử đăng nhập: tách page object và dữ liệu khỏi test, dùng locator ổn định, chờ điều kiện thay vì sleep. Tôi kiểm tra cả sai mật khẩu và request lỗi, reset tài khoản giữa test, lưu trace khi fail. Chạy lặp cùng dữ liệu để phân biệt flaky với lỗi chức năng; không tăng retry để che lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky.

#### Câu 2 — postgres_jquery

Bạn thường tiếp cận việc tối ưu hóa truy vấn PostgreSQL và thao tác DOM bằng jQuery trong một hệ thống web lớn ra sao?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=fail, no_hallucination=fail.
Question SHA-256: `bb7fce4cc668b68eebccd1bb1b4fe17b0054d1562c75fbbca97933befeac3826`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với jQuery, Spring / Struts / Seasar2 / Hibernate, PostgreSQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xem truy vấn chậm, thêm index cho điều kiện lọc và giảm số lần cập nhật DOM bằng jQuery.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Tách bottleneck database/DOM; EXPLAIN và index; jQuery batching/delegation; kiểm tra đúng dữ liệu.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách hai tầng: dùng EXPLAIN ANALYZE và log truy vấn PostgreSQL để phát hiện scan/N+1; thử index trên bản sao dữ liệu. Với jQuery, gom cập nhật DOM, dùng event delegation và debounce request tìm kiếm. Tôi đối chiếu kết quả truy vấn, p95 API và thời gian render riêng; không quy mọi lỗi giao diện cho database.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Tách bottleneck database/DOM; EXPLAIN và index; jQuery batching/delegation; kiểm tra đúng dữ liệu.

#### Câu 3 — java_capacity

Khi xây dựng các dịch vụ backend bằng Java chịu tải cao, bạn áp dụng chiến lược thiết kế và giám sát hiệu năng nào để đảm bảo hệ thống không bị nghẽn cổ chai?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `d50206abcf57d0c65ecf9d1b3367853cb67263fbefeafb443a9563611c556c1e`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Java hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi theo dõi thời gian API và log lỗi, cấu hình connection pool rồi chạy thử với nhiều request.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Giới hạn tài nguyên/backpressure; quan sát Java và DB; kiểm tra tải và đánh đổi latency/lỗi.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách endpoint đọc nhiều: đặt timeout và giới hạn thread/connection pool, kiểm tra cache có TTL và backpressure. Load test theo tải tăng dần; theo dõi p95/p99, error rate, queue, GC và query latency để định vị bottleneck. Tôi giữ correctness test và rollback cấu hình nếu throughput tăng nhưng lỗi hoặc latency đuôi xấu đi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Giới hạn tài nguyên/backpressure; quan sát Java và DB; kiểm tra tải và đánh đổi latency/lỗi.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (js_tests): Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky. Câu 2 (postgres_jquery): Tách bottleneck database/DOM; EXPLAIN và index; jQuery batching/delegation; kiểm tra đúng dữ liệu. Câu 3 (java_capacity): Giới hạn tài nguyên/backpressure; quan sát Java và DB; kiểm tra tải và đánh đổi latency/lỗi. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho js_tests, postgres_jquery, java_capacity. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (js_tests) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-java / vi-java-r00040-match-format-b

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — js_tests

Bạn đã sử dụng JavaScript trong những dự án kiểm thử tự động hoặc công cụ nội bộ nào trước đây?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `51a387692bac5196516e2b088a1cc98933bbdf4b85bdb116b180a6b18eac5e62`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng JavaScript viết bước đăng nhập, thao tác form và assert thông báo; chạy lại bộ test sau khi sửa giao diện.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách fixture kiểm thử đăng nhập: tách page object và dữ liệu khỏi test, dùng locator ổn định, chờ điều kiện thay vì sleep. Tôi kiểm tra cả sai mật khẩu và request lỗi, reset tài khoản giữa test, lưu trace khi fail. Chạy lặp cùng dữ liệu để phân biệt flaky với lỗi chức năng; không tăng retry để che lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky.

#### Câu 2 — hibernate_queries

Khi làm việc với các hệ thống backend sử dụng Spring, Hibernate và cơ sở dữ liệu PostgreSQL, bạn thường tiếp cận việc tối ưu hiệu năng truy vấn như thế nào?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `5f0a53fd9d4942abd01eab4fe4a2f0700322f4147ef0b720c9423a16cd2fae4e`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với jQuery, Spring / Struts / Seasar2 / Hibernate, PostgreSQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi bật log SQL của Hibernate, tìm query lặp rồi thử fetch join và index trên PostgreSQL.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: SQL do ORM sinh; N+1; pagination và fetch strategy; đo hiệu năng lẫn correctness.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi kiểm tra SQL thực do Hibernate sinh và số query mỗi request, dùng EXPLAIN ANALYZE để tách N+1 khỏi thiếu index. Tôi thử projection/batch fetching hoặc fetch join đúng quan hệ; không join-fetch collection cùng phân trang tùy tiện. So sánh query count, p95 và bộ nhớ, kiểm tra số bản ghi/phân trang trước khi đưa vào staging.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: SQL do ORM sinh; N+1; pagination và fetch strategy; đo hiệu năng lẫn correctness.

#### Câu 3 — orm_sql

Đối với một ứng dụng web Java lớn chịu tải cao, bạn sẽ đưa ra những đánh đổi kiến trúc nào giữa việc dùng ORM như Hibernate và viết câu lệnh SQL thuần để đảm bảo hiệu năng?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `2b9694f5e876ac5e65b59d0ec6189971ff7ca87d75176e1040e523dcc716815c`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Java hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng Hibernate cho CRUD, còn báo cáo phức tạp sẽ thử SQL viết tay.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: ORM so với SQL tay; chi phí bảo trì/schema; transaction và benchmark cùng workload.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ ORM cho nghiệp vụ CRUD cần mapping/transaction nhất quán, dùng projection hoặc native SQL cho truy vấn đã chứng minh là bottleneck. SQL tay cho quyền kiểm soát plan nhưng tăng coupling schema và chi phí bảo trì. Tôi đóng gói sau repository, kiểm tra injection/transaction và so sánh plan, p95, kết quả trên cùng workload trước khi chọn.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: ORM so với SQL tay; chi phí bảo trì/schema; transaction và benchmark cùng workload.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (js_tests): Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky. Câu 2 (hibernate_queries): SQL do ORM sinh; N+1; pagination và fetch strategy; đo hiệu năng lẫn correctness. Câu 3 (orm_sql): ORM so với SQL tay; chi phí bảo trì/schema; transaction và benchmark cùng workload. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho js_tests, hibernate_queries, orm_sql. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (js_tests) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-java / vi-java-r00904-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — js_tests

Bạn đã áp dụng JavaScript như thế nào trong việc xây dựng các framework tự động hóa kiểm thử cho các dịch vụ web doanh nghiệp?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `65327a9a522d678faff1e7f937b62b1d6688b4335127c50b27b95114a1b75007`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng JavaScript viết bước đăng nhập, thao tác form và assert thông báo; chạy lại bộ test sau khi sửa giao diện.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách fixture kiểm thử đăng nhập: tách page object và dữ liệu khỏi test, dùng locator ổn định, chờ điều kiện thay vì sleep. Tôi kiểm tra cả sai mật khẩu và request lỗi, reset tài khoản giữa test, lưu trace khi fail. Chạy lặp cùng dữ liệu để phân biệt flaky với lỗi chức năng; không tăng retry để che lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky.

#### Câu 2 — java_web_stack

Với hệ thống quản lý chi phí doanh nghiệp, bạn sẽ tiếp cận việc tối ưu truy vấn trên PostgreSQL và tích hợp jQuery cùng các framework như Spring hoặc Struts như thế nào?

Nguồn: rep 2, llm; grounded=pass, relevant=pass, practical=fail, no_hallucination=pass.
Question SHA-256: `deb7938cb2b74c36bdec98bc7efc5fe6a29177a95ab8163421d0f15a86281caa`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với jQuery, Spring / Struts / Seasar2 / Hibernate, PostgreSQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi kiểm tra query PostgreSQL, API Java và request AJAX của jQuery theo từng màn hình.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Liên kết Java framework/DB/jQuery; kiểm tra quyền và số tiền; đo từng tầng.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Với bài toán chi phí, tôi trace màn hình → AJAX → controller Spring/Struts → PostgreSQL. Tôi kiểm tra pagination/index và quyền truy cập ở server, cache theo phạm vi người dùng; jQuery gom DOM update, hủy request cũ. Tôi dùng contract test cho response và đối soát tổng tiền, đo thời gian DB/API/render riêng trước khi tối ưu.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Liên kết Java framework/DB/jQuery; kiểm tra quyền và số tiền; đo từng tầng.

#### Câu 3 — java_gc_architecture

Với các ứng dụng Java quy mô lớn, việc đánh đổi giữa việc tối ưu hóa Garbage Collection và thiết kế kiến trúc phân tán để đảm bảo độ ổn định hệ thống production được bạn giải quyết như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `5a2a9a722727547e8b6d7a03a958a0f263f579c1d053f3be26fd786c7d2543e0`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Java hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi theo dõi heap và thời gian GC trước, rồi mới cân nhắc tách dịch vụ khi tải tăng.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Phân biệt GC với I/O; tối ưu tại chỗ; chi phí phân tán và failure testing.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng GC log, allocation profile và load test để xác định pause do allocation/retention hay do I/O. Tối ưu object lifetime và heap trước khi tách dịch vụ. Phân tán có thể cô lập tải nhưng thêm network, retry và consistency; tôi chỉ chọn khi có ranh giới rõ, kiểm tra p99, lỗi khi dependency chậm và khả năng rollback.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Phân biệt GC với I/O; tối ưu tại chỗ; chi phí phân tán và failure testing.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (js_tests): Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky. Câu 2 (java_web_stack): Liên kết Java framework/DB/jQuery; kiểm tra quyền và số tiền; đo từng tầng. Câu 3 (java_gc_architecture): Phân biệt GC với I/O; tối ưu tại chỗ; chi phí phân tán và failure testing. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho js_tests, java_web_stack, java_gc_architecture. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (js_tests) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-java / vi-java-r00050-hard-neighbor

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — java_project

Bạn đã sử dụng Java trong các dự án thực tế nào và vai trò cụ thể của bạn với ngôn ngữ này là gì?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `b0b810db9571c30fcd295f072d94b45a602f9572eedb1203cd4e6bfe36926dbf`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Java hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập, tôi dùng Java viết một API CRUD và gọi database; phần tôi làm là controller và service.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vai trò trực tiếp; cấu trúc Java; ví dụ kiểm chứng transaction và đầu ra.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập quản lý đơn hàng, tôi phụ trách Java service tính tổng và lưu đơn; controller chỉ validate/request mapping, service giữ transaction, repository truy cập dữ liệu. Tôi viết test cho giá âm, tạo trùng và rollback khi lưu dòng hàng lỗi, rồi dùng integration test đối soát tổng tiền. Ví dụ này là mô phỏng, không xác nhận dự án thật trong CV.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vai trò trực tiếp; cấu trúc Java; ví dụ kiểm chứng transaction và đầu ra.

#### Câu 2 — legacy_web

Với các dự án sử dụng JavaScript, jQuery hoặc các framework như Spring, bạn thường tiếp cận và xử lý các lỗi hiệu năng hoặc xung đột thư viện cũ như thế nào?

Nguồn: rep 3, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `b9706236d87d789e9c5386293f2979fb46200f49a234724e7f6b0905ddfe45f8`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript, jQuery, Spring / Struts / Seasar2 / Hibernate hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tái hiện lỗi, xem console/network và thử giữ lại phiên bản thư viện đang hoạt động.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Reproduction và phiên bản; tách frontend/backend; nâng có kiểm soát và regression.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo minimal reproduction, ghi phiên bản jQuery/JavaScript và dependency Spring, phân biệt lỗi browser với API. Tôi tìm plugin xung đột, bọc adapter hoặc nâng từng dependency thay vì nâng đồng loạt. Dùng regression test màn hình và API, đo render/query time, canary và rollback package nếu hành vi hoặc hiệu năng đổi ngoài dự kiến.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Reproduction và phiên bản; tách frontend/backend; nâng có kiểm soát và regression.

#### Câu 3 — jenkins_speed

Khi thiết kế một pipeline CI/CD phức tạp với Jenkins cho hệ thống lớn, bạn giải quyết bài toán tối ưu thời gian build và xử lý điểm nghẽn như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `97f49a9b6e38dfccf2ea33065cedc2ff2ba572d3ce4ce57bd3cde4fe7613acbb`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Jenkins hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chia Jenkins thành build, test và deploy, cache dependency rồi chạy các test độc lập song song.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Bottleneck stage/queue; cache và parallelism hữu hạn; artifact bất biến và quality gates.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xem thời gian từng stage và queue của Jenkins, cache dependency bằng khóa lockfile, chia test theo thời gian chạy và giới hạn executor. Build một artifact bất biến rồi promote qua staging; test lỗi, scan và approval vẫn là gate bắt buộc. So sánh thời gian hoàn tất, flaky rate và tài nguyên, không đổi lấy tốc độ bằng bỏ test quan trọng.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Bottleneck stage/queue; cache và parallelism hữu hạn; artifact bất biến và quality gates.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (java_project): Vai trò trực tiếp; cấu trúc Java; ví dụ kiểm chứng transaction và đầu ra. Câu 2 (legacy_web): Reproduction và phiên bản; tách frontend/backend; nâng có kiểm soát và regression. Câu 3 (jenkins_speed): Bottleneck stage/queue; cache và parallelism hữu hạn; artifact bất biến và quality gates. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho java_project, legacy_web, jenkins_speed. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (java_project) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-java / vi-java-r00703-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — mysql_deadlock

Bạn đã từng tối ưu hóa câu lệnh truy vấn hoặc xử lý deadlock trên MySQL ở hệ thống lớn như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `f3f94fdc42c86ded44d3645a89a141a9c65716e26c07ef65433fe8f00cc29a41`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với MySQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng EXPLAIN tìm query chậm, thêm index và thử lại transaction khi gặp deadlock.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Deadlock report/thứ tự khóa; transaction ngắn; retry an toàn và kiểm thử đồng thời.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập cập nhật tồn kho, tôi đọc deadlock report và thứ tự lock, giữ transaction ngắn và khóa các hàng theo cùng thứ tự. Tôi kiểm tra index bằng EXPLAIN, retry toàn transaction có giới hạn với idempotency. Hai worker chạy đồng thời phải giữ tổng tồn kho đúng; tôi theo dõi lock wait và p95 để tránh chỉ chữa triệu chứng bằng tăng timeout.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Deadlock report/thứ tự khóa; transaction ngắn; retry an toàn và kiểm thử đồng thời.

#### Câu 2 — java_web_onboarding

Với nền tảng hiện tại, anh/chị sẽ tiếp cận và tích hợp các ứng dụng web sử dụng JavaScript, jQuery cùng Java như thế nào?

Nguồn: rep 3, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `0ac54e55955a576011eeca6d234b92f745a593e91ef28c7a3b22a437582251e2`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript, jQuery, Java hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi bắt đầu bằng một màn hình gọi API Java qua JavaScript/jQuery, kiểm tra input và render kết quả.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vertical slice Java/JS/jQuery; contract và quyền; lỗi bất đồng bộ và render an toàn.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi làm vertical slice form → jQuery AJAX → Java API → database, chốt request/response và mã lỗi trước. Server kiểm tra quyền và input; client xử lý loading/error, escape dữ liệu khi render và không nhúng secret. Tôi test cả request cũ trả chậm, lỗi validation và mất mạng, rồi tách component/service khi slice đã chạy đúng.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vertical slice Java/JS/jQuery; contract và quyền; lỗi bất đồng bộ và render an toàn.

#### Câu 3 — ml_docker

Khi đóng gói các mô hình Machine Learning phức tạp bằng Docker để chạy production, bạn đã giải quyết bài toán tối ưu kích thước image và quản lý tài nguyên như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `e81669ca4b1da32183b40d1732c53081cff23c88ddfe92f63d20a6f47d302aff`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Docker hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi pin thư viện ML, copy model vào image và thử chạy inference với CPU/memory limit.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Dependency/model version; kích thước image; cold start, bộ nhớ và tương thích CPU/GPU.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách build dependency khỏi runtime bằng multi-stage, chỉ cài thư viện inference cần thiết và version hóa model ngoài image nếu phù hợp. Profile thời gian load và peak RAM với batch size khác nhau; CPU/GPU runtime phải tương thích. Tôi đặt memory/CPU limits, readiness sau khi model load, so sánh output với baseline và rollback cả model/runtime khi sai.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Dependency/model version; kích thước image; cold start, bộ nhớ và tương thích CPU/GPU.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (mysql_deadlock): Deadlock report/thứ tự khóa; transaction ngắn; retry an toàn và kiểm thử đồng thời. Câu 2 (java_web_onboarding): Vertical slice Java/JS/jQuery; contract và quyền; lỗi bất đồng bộ và render an toàn. Câu 3 (ml_docker): Dependency/model version; kích thước image; cold start, bộ nhớ và tương thích CPU/GPU. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho mysql_deadlock, java_web_onboarding, ml_docker. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (mysql_deadlock) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-frontend / vi-frontend-r00718-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — frontend_delivery

Bạn đã trực tiếp thiết lập pipeline CI/CD bằng Gitlab hoặc Jenkins cho các dự án trước như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `c90aeb781384ac10fa84b526e720ab3ce84782a9bc637823d5c76af303a01f91`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với CI/CD hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo pipeline frontend install, lint/test, build rồi deploy staging từ nhánh được review.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Pipeline frontend cụ thể; dependency/artifact; secret và smoke/rollback.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách pipeline GitLab/Jenkins frontend: khóa dependency bằng lockfile, cache đúng phiên bản, chạy unit và smoke trước build. Artifact mang commit hash và được promote, không build lại lúc deploy; secret chỉ ở CI. Tôi kiểm tra router/assets ở staging, phân biệt cache miss với flaky test và giữ artifact trước để rollback.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Pipeline frontend cụ thể; dependency/artifact; secret và smoke/rollback.

#### Câu 2 — frontend_render

Khi xây dựng giao diện phức tạp bằng JavaScript, HTML5 và CSS3/SCSS, bạn thường giải quyết các bài toán về tối ưu layout hoặc performance ra sao?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `2b7b4bcb7f7975155d4bb585b54ad4689eceff3fce4de24687d0220d0f45bbcb`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript, HTML5, CSS3 / SCSS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng profiler, giảm DOM không cần thiết và kiểm tra layout ở kích thước màn hình khác nhau.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Profiler theo tầng; layout thrashing/list dài; HTML/CSS và kiểm tra tương tác.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tái hiện màn hình chậm bằng performance trace, tách network, JavaScript và layout. Dùng virtual list cho bảng dài, debounce filter và tránh đọc/ghi layout xen kẽ; HTML có cấu trúc, SCSS giới hạn scope. Tôi đo render time và interaction latency, kiểm tra keyboard/responsive và regression trước khi memoize thêm.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Profiler theo tầng; layout thrashing/list dài; HTML/CSS và kiểm tra tương tác.

#### Câu 3 — vue_apis

Khi phát triển ứng dụng lớn bằng VueJS, bạn sẽ đánh đổi những gì giữa việc sử dụng Composition API và Options API về mặt kiến trúc và bảo trì?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `c4ffab4b99dfef2c60721f04581b30478cd6870dd959e5257135bca6afab71ff`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với VueJS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Options API dễ theo dõi ở component nhỏ; Composition API giúp gom logic dùng lại trong composable.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: So sánh hai API Vue; composable/reactivity; bảo trì và tradeoff thực tế.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chọn Options API cho component đơn giản/team quen cấu trúc data-methods; Composition API khi nhiều tính năng chia sẻ reactive logic. Composable phải có contract, cleanup listener và dependency rõ; không đưa mọi state thành global. Tôi thử tách một feature, kiểm tra reactivity và test isolation, đánh giá khả năng đọc/bảo trì chứ không mặc định API nào nhanh hơn.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: So sánh hai API Vue; composable/reactivity; bảo trì và tradeoff thực tế.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (frontend_delivery): Pipeline frontend cụ thể; dependency/artifact; secret và smoke/rollback. Câu 2 (frontend_render): Profiler theo tầng; layout thrashing/list dài; HTML/CSS và kiểm tra tương tác. Câu 3 (vue_apis): So sánh hai API Vue; composable/reactivity; bảo trì và tradeoff thực tế. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho frontend_delivery, frontend_render, vue_apis. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (frontend_delivery) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-frontend / vi-frontend-r00069-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — js_large_ui

Trong dự án xây dựng nền tảng phân tích doanh nghiệp, bạn đã giải quyết các bài toán tối ưu hiệu năng JavaScript phức tạp nào để xử lý dữ liệu lớn?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `192ecffd75a0d7a48b5cc422086534599b2502a7827214feb307aee27e71b976`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phân trang dữ liệu lớn và tránh chạy toàn bộ tính toán đồng bộ trên main thread.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vai trò/vấn đề cụ thể; CPU so với DOM; worker/pagination và kiểm chứng kết quả.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập dashboard, tôi phụ trách filter bảng lớn; trace chỉ ra parse/filter chặn main thread. Tôi thử server pagination, Web Worker cho tính toán nặng và virtual list cho render, hủy kết quả filter cũ. Tôi đối soát kết quả với tập nhỏ, đo long tasks, RAM và thời gian tương tác; không chuyển toàn bộ dữ liệu nhạy cảm xuống browser.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vai trò/vấn đề cụ thể; CPU so với DOM; worker/pagination và kiểm chứng kết quả.

#### Câu 2 — css_system

Bạn thường tiếp cận việc kết hợp sử dụng HTML5, CSS3/SCSS và Tailwind CSS như thế nào trong các hệ thống lớn để vừa duy trì tính linh hoạt vừa tránh xung đột style?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `189d9d19758242e38d96bc8f48bf7a026494141ebf659d57ab37619cf1ca78e1`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với HTML5, CSS3 / SCSS, Tailwind hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng Tailwind cho utility, SCSS cho component đặc thù và thống nhất màu/spacing dùng chung.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: HTML/SCSS/Tailwind; tokens/layers/specificity; regression và bundle.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chốt design tokens rồi dùng Tailwind cho layout/utility, SCSS scoped cho component cần selector riêng. Kiểm soát reset, specificity và thứ tự layer; không lạm dụng important để chữa xung đột. Tôi kiểm tra responsive, semantic HTML, snapshot và CSS bundle; thử đổi token để chắc hệ thống không có hai nguồn định nghĩa giao diện trái nhau.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: HTML/SCSS/Tailwind; tokens/layers/specificity; regression và bundle.

#### Câu 3 — vue_state

Khi thiết kế kiến trúc frontend bằng VueJS cho các ứng dụng phức tạp, bạn đánh đổi những yếu tố nào giữa việc sử dụng global state management và component local state?

Nguồn: rep 2, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `7a2994cbcb2dde6e98e5ff8f521cfe13919529ff9305d0f0e03a4f5d927a3dd0`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với VueJS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ state chỉ dùng ở một component tại chỗ, state nhiều màn hình dùng chung thì đưa vào store.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Ranh giới local/shared/URL; lifecycle/invalidation; tradeoff coupling và render.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phân loại local UI state, URL state và server/shared state. Local state tránh coupling; store cho dữ liệu thật sự chia sẻ nhưng phải có owner, reset theo session và tránh bản sao lệch nhau. Tôi kiểm tra invalidation sau mutation, navigation và logout, đo số render; không chọn global store chỉ vì ứng dụng lớn.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Ranh giới local/shared/URL; lifecycle/invalidation; tradeoff coupling và render.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (js_large_ui): Vai trò/vấn đề cụ thể; CPU so với DOM; worker/pagination và kiểm chứng kết quả. Câu 2 (css_system): HTML/SCSS/Tailwind; tokens/layers/specificity; regression và bundle. Câu 3 (vue_state): Ranh giới local/shared/URL; lifecycle/invalidation; tradeoff coupling và render. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho js_large_ui, css_system, vue_state. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (js_large_ui) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-frontend / vi-frontend-r00727-hard-neighbor

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — frontend_delivery

Bạn đã trực tiếp thiết lập pipeline CI/CD với GitLab và Jenkins cho các dự án frontend như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `9e79a9c0e5252a6f9ce0e44df3b9f4f1dd94fc5b6065f7cd02b5cb987408097e`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với CI/CD hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo pipeline frontend install, lint/test, build rồi deploy staging từ nhánh được review.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Pipeline frontend cụ thể; dependency/artifact; secret và smoke/rollback.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách pipeline GitLab/Jenkins frontend: khóa dependency bằng lockfile, cache đúng phiên bản, chạy unit và smoke trước build. Artifact mang commit hash và được promote, không build lại lúc deploy; secret chỉ ở CI. Tôi kiểm tra router/assets ở staging, phân biệt cache miss với flaky test và giữ artifact trước để rollback.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Pipeline frontend cụ thể; dependency/artifact; secret và smoke/rollback.

#### Câu 2 — frontend_render

Với kinh nghiệm JavaScript, HTML5 và CSS3/SCSS sẵn có, bạn thường xử lý các vấn đề tối ưu hiệu năng giao diện phức tạp ra sao?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `fd24746d0cc8dcb5a7bf5793512388a52cd6b909c44308e63eeb6119e7f0235b`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript, HTML5, CSS3 / SCSS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng profiler, giảm DOM không cần thiết và kiểm tra layout ở kích thước màn hình khác nhau.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Profiler theo tầng; layout thrashing/list dài; HTML/CSS và kiểm tra tương tác.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tái hiện màn hình chậm bằng performance trace, tách network, JavaScript và layout. Dùng virtual list cho bảng dài, debounce filter và tránh đọc/ghi layout xen kẽ; HTML có cấu trúc, SCSS giới hạn scope. Tôi đo render time và interaction latency, kiểm tra keyboard/responsive và regression trước khi memoize thêm.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Profiler theo tầng; layout thrashing/list dài; HTML/CSS và kiểm tra tương tác.

#### Câu 3 — vue_state

Khi xây dựng các ứng dụng lớn bằng VueJS, bạn đưa ra những đánh đổi kiến trúc nào giữa việc quản lý state tập trung và component-level state?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `012a707c10450c047fca42aa791f652a41f0af9e7552b8da70e335d47c750f10`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với VueJS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ state chỉ dùng ở một component tại chỗ, state nhiều màn hình dùng chung thì đưa vào store.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Ranh giới local/shared/URL; lifecycle/invalidation; tradeoff coupling và render.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phân loại local UI state, URL state và server/shared state. Local state tránh coupling; store cho dữ liệu thật sự chia sẻ nhưng phải có owner, reset theo session và tránh bản sao lệch nhau. Tôi kiểm tra invalidation sau mutation, navigation và logout, đo số render; không chọn global store chỉ vì ứng dụng lớn.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Ranh giới local/shared/URL; lifecycle/invalidation; tradeoff coupling và render.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (frontend_delivery): Pipeline frontend cụ thể; dependency/artifact; secret và smoke/rollback. Câu 2 (frontend_render): Profiler theo tầng; layout thrashing/list dài; HTML/CSS và kiểm tra tương tác. Câu 3 (vue_state): Ranh giới local/shared/URL; lifecycle/invalidation; tradeoff coupling và render. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho frontend_delivery, frontend_render, vue_state. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (frontend_delivery) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-frontend / vi-frontend-r00379-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — js_tests

Bạn đã áp dụng JavaScript vào hệ thống tự động hóa test như thế nào để tối ưu hóa chu trình kiểm thử?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `171757a041c28975b5ff8a05f606f421774a49b34ebae072ef8db5453ca45d74`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng JavaScript viết bước đăng nhập, thao tác form và assert thông báo; chạy lại bộ test sau khi sửa giao diện.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách fixture kiểm thử đăng nhập: tách page object và dữ liệu khỏi test, dùng locator ổn định, chờ điều kiện thay vì sleep. Tôi kiểm tra cả sai mật khẩu và request lỗi, reset tài khoản giữa test, lưu trace khi fail. Chạy lặp cùng dữ liệu để phân biệt flaky với lỗi chức năng; không tăng retry để che lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky.

#### Câu 2 — css_compat

Anh/chị thường xử lý các vấn đề tương thích bố cục với HTML5 và CSS3/SCSS ra sao khi xây dựng giao diện phức tạp?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `d689064cf16fb8a0f4e9cd77cd2307b08b5d99ce0dbe7e0976346664e6c88f87`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với VueJS, HTML5, CSS3 / SCSS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi kiểm tra breakpoint và thử layout trên nhiều browser, dùng Grid/Flex thay vì tọa độ cố định.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Browser/viewport; Grid/Flex và fallback; accessibility và regression.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chọn browser/viewport mục tiêu, dựng Grid/Flex với semantic HTML rồi test nội dung dài, zoom và keyboard. Dùng feature query/fallback cho CSS chưa hỗ trợ; kiểm tra overflow, focus và SCSS cascade thay vì sửa bằng pixel cố định. Tôi lưu screenshot regression trên các viewport và kiểm tra thủ công trường hợp lỗi để tách khác biệt font khỏi bố cục.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Browser/viewport; Grid/Flex và fallback; accessibility và regression.

#### Câu 3 — release_tradeoff

Khi thiết kế pipeline CI/CD với GitLab và Jenkins cho các hệ thống lớn, anh/chị cân nhắc những yếu tố đánh đổi nào để cân bằng giữa tốc độ build và độ tin cậy của bản release?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `a24c939be21268c29c5e2da233cdc755e8e50b757958aca3b1c8008603cf66d8`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với CI/CD hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chạy test nhanh ở pull request, test dài trên staging và chỉ phát hành khi gate bắt buộc đạt.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Phân tầng theo rủi ro; tốc độ so với độ tin cậy; canary/rollback và escaped defects.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phân tầng test theo rủi ro: unit/contract ở PR, critical-path smoke trước deploy, suite dài có lịch riêng. Cache/chia shard giúp giảm thời gian nhưng không bỏ gate cho auth hoặc giao dịch. Artifact bất biến được canary và rollback theo error rate; theo dõi cả lead time lẫn escaped defects để không tối ưu tốc độ build đơn lẻ.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Phân tầng theo rủi ro; tốc độ so với độ tin cậy; canary/rollback và escaped defects.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (js_tests): Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky. Câu 2 (css_compat): Browser/viewport; Grid/Flex và fallback; accessibility và regression. Câu 3 (release_tradeoff): Phân tầng theo rủi ro; tốc độ so với độ tin cậy; canary/rollback và escaped defects. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho js_tests, css_compat, release_tradeoff. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (js_tests) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-frontend / vi-frontend-r00782-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — mobile_logic

Bạn đã sử dụng JavaScript trong các dự án di động của mình như thế nào để xử lý các logic phức tạp?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `9962059349a61e935fbe242397e79d47f6fe0d043d961ae6a5c3139b4464e443`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JavaScript hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng JavaScript xử lý form và gọi API, quản lý trạng thái loading và lỗi mạng.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Logic mobile cụ thể; bất đồng bộ/offline; test và không suy sang Web/Vue.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập mobile, tôi phụ trách đồng bộ form khi mạng chập chờn: tách business logic, queue thao tác có idempotency key và xử lý response đến sai thứ tự. Kiểm thử offline/reconnect, duplicate submit và app resume bằng fake network; profile JS thread khi danh sách lớn. Không suy việc dùng JavaScript thành kinh nghiệm Vue hay Web.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Logic mobile cụ thể; bất đồng bộ/offline; test và không suy sang Web/Vue.

#### Câu 2 — vue_start

Với nền tảng hiện tại, bạn sẽ tiếp cận việc xây dựng giao diện bằng VueJS, HTML5 và CSS3 / SCSS như thế nào cho một dự án giáo dục?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `2eaaccb49d37840ed3acfd2e9cf59c6d88ce5a55fbde03d6a44fa5e871c574cc`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với VueJS, HTML5, CSS3 / SCSS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dựng một trang Vue hiển thị khóa học, dùng component và form HTML/CSS responsive rồi nối API.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vue component và form; HTML/SCSS; API/auth/error; giới hạn suy luận kinh nghiệm.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi làm bài tập trang khóa học bằng Vue: tách course list, filter và enrollment form, dùng props/events trước khi cần store. HTML label/validation rõ, SCSS có scope; xử lý loading, lỗi và route không tồn tại. Tôi test keyboard, mobile, request lỗi và quyền đăng ký ở server; đây là cách tiếp cận giả lập, không chứng minh kinh nghiệm Web từ CV mobile.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vue component và form; HTML/SCSS; API/auth/error; giới hạn suy luận kinh nghiệm.

#### Câu 3 — release_tradeoff

Khi thiết kế pipeline CI/CD cho các ứng dụng lớn, bạn đánh đổi những tiêu chí gì giữa tốc độ build và độ tin cậy của khâu kiểm thử tự động?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `00799f7abff07f61bb75b9bf0f33497e1f3f9ed5c5b3f81b5f6b67993d3505a8`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với CI/CD hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chạy test nhanh ở pull request, test dài trên staging và chỉ phát hành khi gate bắt buộc đạt.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Phân tầng theo rủi ro; tốc độ so với độ tin cậy; canary/rollback và escaped defects.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phân tầng test theo rủi ro: unit/contract ở PR, critical-path smoke trước deploy, suite dài có lịch riêng. Cache/chia shard giúp giảm thời gian nhưng không bỏ gate cho auth hoặc giao dịch. Artifact bất biến được canary và rollback theo error rate; theo dõi cả lead time lẫn escaped defects để không tối ưu tốc độ build đơn lẻ.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Phân tầng theo rủi ro; tốc độ so với độ tin cậy; canary/rollback và escaped defects.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (mobile_logic): Logic mobile cụ thể; bất đồng bộ/offline; test và không suy sang Web/Vue. Câu 2 (vue_start): Vue component và form; HTML/SCSS; API/auth/error; giới hạn suy luận kinh nghiệm. Câu 3 (release_tradeoff): Phân tầng theo rủi ro; tốc độ so với độ tin cậy; canary/rollback và escaped defects. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho mobile_logic, vue_start, release_tradeoff. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (mobile_logic) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-data / vi-data-R_004343-match-format-a

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — stats_stakeholders

Bạn đã áp dụng các phương pháp Statistics cụ thể nào để hỗ trợ các bên liên quan định hình nhu cầu và thực thi nhiệm vụ trong các dự án trước đây?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `8a6a790d83d132b169bfae6ec1638be7a9b7091e0a53a89a9ca454aa9fb2827c`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Statistics hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi hỏi mục tiêu kinh doanh, thống kê trung vị và phân nhóm dữ liệu rồi trình bày biểu đồ cho người liên quan.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập vận hành giao hàng, tôi phụ trách phân tích thời gian trễ: chốt định nghĩa trễ với stakeholder, kiểm tra thiếu/trùng và so sánh median/p90 theo tuyến. Tôi dùng khoảng tin cậy, tách mùa vụ và cỡ mẫu trước khi đề xuất thử thay đổi tuyến. Báo cáo nêu giới hạn và kiểm chứng trên thời kỳ giữ lại, không coi tương quan là nguyên nhân.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất.

#### Câu 2 — sheets_canva

Khi cần xử lý dữ liệu phức tạp hoặc làm báo cáo trực quan nhanh chóng với Google Sheets và Canva, bạn thường tiếp cận ra sao?

Nguồn: rep 2, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `3c906d0efd76cedcf28ccbc244b22d7a5d50468f0d01dea4a08f2856bc414365`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Probability, Google Sheets, Canva hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi làm sạch cột trong Google Sheets, tạo pivot/chart rồi đưa hình và kết luận chính sang Canva.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Sheets xử lý/Canva trình bày; đối soát và nguồn; quyền truy cập/giới hạn dữ liệu.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ bảng nguồn chỉ đọc, chuẩn hóa ngày/đơn vị và đối soát tổng trước khi dùng QUERY/pivot trong Sheets. Canva chỉ trình bày chart đã chốt, ghi kỳ dữ liệu và nguồn, không sửa số bằng tay. Tôi kiểm tra quyền chia sẻ, biểu đồ có denominator đúng và refresh không làm lệch tổng; chuyển xử lý ra SQL/Python nếu sheet quá lớn.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Sheets xử lý/Canva trình bày; đối soát và nguồn; quyền truy cập/giới hạn dữ liệu.

#### Câu 3 — sql_large

Với các hệ thống dữ liệu lớn, bạn tối ưu hóa câu lệnh SQL phức tạp ra sao để đảm bảo hiệu năng và xử lý các bài toán mở rộng như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `747a8485e7b457a250735e7709e334b82611403b1579033bbe94decfca680f3d`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với SQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi đọc EXPLAIN, lọc sớm và thử index theo điều kiện JOIN/WHERE thay vì SELECT tất cả cột.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi lấy query plan trên dữ liệu đại diện, kiểm tra cardinality, scan, sort spill và index theo predicate thực. Thử projection, keyset pagination hoặc pre-aggregation, cân đối index với chi phí ghi và freshness. Tôi đối soát kết quả/NULL/duplicate, đo p95 và I/O trước-sau; partition hay replica chỉ thêm khi workload chứng minh cần.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (stats_stakeholders): Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất. Câu 2 (sheets_canva): Sheets xử lý/Canva trình bày; đối soát và nguồn; quyền truy cập/giới hạn dữ liệu. Câu 3 (sql_large): Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho stats_stakeholders, sheets_canva, sql_large. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (stats_stakeholders) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-data / vi-data-R_004343-match-format-b

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — stats_stakeholders

Trong các dự án logistics đã làm, bạn đã áp dụng Statistics và các mô hình dữ liệu như thế nào để cải thiện hiệu suất vận hành?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `d5a8fba08121ff386521d1ba312d7ae5e1efdecf30b44dd20d20963e846340f2`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Statistics hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi hỏi mục tiêu kinh doanh, thống kê trung vị và phân nhóm dữ liệu rồi trình bày biểu đồ cho người liên quan.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập vận hành giao hàng, tôi phụ trách phân tích thời gian trễ: chốt định nghĩa trễ với stakeholder, kiểm tra thiếu/trùng và so sánh median/p90 theo tuyến. Tôi dùng khoảng tin cậy, tách mùa vụ và cỡ mẫu trước khi đề xuất thử thay đổi tuyến. Báo cáo nêu giới hạn và kiểm chứng trên thời kỳ giữ lại, không coi tương quan là nguyên nhân.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất.

#### Câu 2 — probability_visual

Bạn thường kết hợp Google Sheets, Canva và kiến thức về Probability ra sao để trực quan hóa dữ liệu và thuyết trình trước các bên liên quan?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=fail, no_hallucination=fail.
Question SHA-256: `9b92bd4d1b1a3aeea4a26ab9c11f65c9b55b3598ff721082bd46e9884cc90f82`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Probability, Google Sheets, Canva hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tính tỷ lệ và số mẫu trong Sheets, vẽ biểu đồ rồi dùng Canva trình bày kết quả và nguồn dữ liệu.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Xác suất/mẫu số; Sheets và Canva; biểu diễn bất định, không suy nhân quả.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng bài tập tỷ lệ giao trễ: trong Sheets tính số trễ trên tổng chuyến và khoảng tin cậy theo tuyến, không chỉ đưa phần trăm. Canva trình bày cùng mẫu số, kỳ đo và cảnh báo mẫu nhỏ; tôi đối soát một nhóm thủ công. Xác suất có điều kiện theo tuyến không chứng minh tuyến gây trễ; stakeholder cần thử nghiệm trước đổi quy trình.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Xác suất/mẫu số; Sheets và Canva; biểu diễn bất định, không suy nhân quả.

#### Câu 3 — sql_large

Khi xử lý các tập dữ liệu lớn bằng SQL trong môi trường production, bạn tối ưu hóa câu lệnh và giải quyết bài toán hiệu năng như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `6ca13db76503a87dfd280de3a95333b34e7afabad79b99e15c9888d062902e0e`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với SQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi đọc EXPLAIN, lọc sớm và thử index theo điều kiện JOIN/WHERE thay vì SELECT tất cả cột.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi lấy query plan trên dữ liệu đại diện, kiểm tra cardinality, scan, sort spill và index theo predicate thực. Thử projection, keyset pagination hoặc pre-aggregation, cân đối index với chi phí ghi và freshness. Tôi đối soát kết quả/NULL/duplicate, đo p95 và I/O trước-sau; partition hay replica chỉ thêm khi workload chứng minh cần.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (stats_stakeholders): Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất. Câu 2 (probability_visual): Xác suất/mẫu số; Sheets và Canva; biểu diễn bất định, không suy nhân quả. Câu 3 (sql_large): Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho stats_stakeholders, probability_visual, sql_large. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (stats_stakeholders) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-data / vi-data-R_004223-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — stats_stakeholders

Bạn đã áp dụng các phương pháp Statistics cụ thể nào để phân tích dữ liệu và hỗ trợ các bên liên quan trong các dự án trước?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `492f71e78fb4d2307b5aca0eca4002bd5422b1a6b09c4e4c98ee2bd0412a0c8c`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Statistics hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi hỏi mục tiêu kinh doanh, thống kê trung vị và phân nhóm dữ liệu rồi trình bày biểu đồ cho người liên quan.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập vận hành giao hàng, tôi phụ trách phân tích thời gian trễ: chốt định nghĩa trễ với stakeholder, kiểm tra thiếu/trùng và so sánh median/p90 theo tuyến. Tôi dùng khoảng tin cậy, tách mùa vụ và cỡ mẫu trước khi đề xuất thử thay đổi tuyến. Báo cáo nêu giới hạn và kiểm chứng trên thời kỳ giữ lại, không coi tương quan là nguyên nhân.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất.

#### Câu 2 — unfamiliar_data_tools

Khi cần xử lý dữ liệu phức tạp hoặc trực quan hóa mà không dùng công cụ quen thuộc, bạn sẽ tiếp cận Probability hay Google Sheets và Canva ra sao?

Nguồn: rep 3, llm; grounded=pass, relevant=pass, practical=fail, no_hallucination=pass.
Question SHA-256: `c3ddb605861af2af715534341385355ee8403196ad4d91d5c3359399b019ffae`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Probability, Google Sheets, Canva hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi bắt đầu từ tập dữ liệu nhỏ, kiểm tra định nghĩa tỷ lệ rồi học QUERY/pivot trong Sheets và biểu đồ Canva.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Cách học công cụ mới; định nghĩa xác suất; đối soát và khai báo giới hạn.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chọn bài tập chuyển đổi, viết định nghĩa sự kiện/mẫu số và tính tay một mẫu trước khi triển khai Sheets QUERY/pivot. Tôi kiểm tra xác suất có điều kiện theo cohort, đối soát SQL/Python nếu có; Canva chỉ dùng để truyền đạt. Tôi ghi phần chưa quen và yêu cầu peer review phép tính/biểu đồ, không tự nhận đã dùng thành thạo công cụ mới.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Cách học công cụ mới; định nghĩa xác suất; đối soát và khai báo giới hạn.

#### Câu 3 — sql_large

Với các truy vấn SQL trên tập dữ liệu lớn của hệ thống game, bạn tối ưu hóa hiệu suất và xử lý đánh đổi khi truy vấn phức tạp ra sao?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `985602c2fa6e87374e6a5ee024dfee31e1bc0dbfc158354799050188ae0e628d`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với SQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi đọc EXPLAIN, lọc sớm và thử index theo điều kiện JOIN/WHERE thay vì SELECT tất cả cột.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi lấy query plan trên dữ liệu đại diện, kiểm tra cardinality, scan, sort spill và index theo predicate thực. Thử projection, keyset pagination hoặc pre-aggregation, cân đối index với chi phí ghi và freshness. Tôi đối soát kết quả/NULL/duplicate, đo p95 và I/O trước-sau; partition hay replica chỉ thêm khi workload chứng minh cần.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (stats_stakeholders): Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất. Câu 2 (unfamiliar_data_tools): Cách học công cụ mới; định nghĩa xác suất; đối soát và khai báo giới hạn. Câu 3 (sql_large): Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho stats_stakeholders, unfamiliar_data_tools, sql_large. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (stats_stakeholders) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-data / vi-data-R_004984-hard-neighbor

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — game_sql

Trong dự án gaming trước, bạn đã sử dụng câu lệnh SQL nào để truy vấn và xử lý các tập dữ liệu lớn?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `3b51cc0bf30e5469fb7157fb8939b06484b8f633423eb7d42f7d6f9921e5c95c`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với SQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi lọc sự kiện theo ngày, GROUP BY người chơi/cohort và kiểm tra các phép JOIN trước khi tổng hợp.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: SQL game/cohort cụ thể; trùng dữ liệu/timezone; plan và freshness.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập game events, tôi dùng CTE xác định ngày cài đầu tiên, JOIN sự kiện theo player_id và GROUP BY cohort để tính active users; COUNT DISTINCT tránh đếm trùng do JOIN. Tôi kiểm tra timezone, late events và mẫu số trên fixture biết trước, xem plan/partition pruning trước khi mở rộng. Với truy vấn nặng, đánh đổi pre-aggregation lấy freshness có công bố.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: SQL game/cohort cụ thể; trùng dữ liệu/timezone; plan và freshness.

#### Câu 2 — probability_daily

Bạn thường áp dụng các mô hình xác suất thống kê hoặc Google Sheets như thế nào để xử lý các bài toán phân tích dữ liệu hàng ngày?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `bef2b3dbad59df932dd0917bbd33829a34f631944fce402e9d302575a37ee01d`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Probability, Statistics, Google Sheets hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tính tỷ lệ theo nhóm bằng pivot, kiểm tra số lượng mẫu và so sánh với kỳ trước.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Xác suất/cohort; công cụ hằng ngày; mẫu, nhiễu và đối soát.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi đặt câu hỏi xác suất người chơi quay lại theo cohort, xác định denominator và kiểm tra dữ liệu thiếu trước khi tính trong Sheets. Tôi báo số mẫu cùng khoảng tin cậy, phân tầng theo nguồn acquisition để tránh trộn nhóm lệch. Đối soát một cohort bằng SQL, kiểm tra mùa vụ; không kết luận cải thiện từ hai tỷ lệ có mẫu quá nhỏ.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Xác suất/cohort; công cụ hằng ngày; mẫu, nhiễu và đối soát.

#### Câu 3 — python_game

Khi xử lý các tập dữ liệu game lớn bằng Python, bạn đánh đổi như thế nào giữa hiệu năng xử lý và độ phức tạp của mã nguồn trong môi trường production?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `0561b9c8443243a101a49cfb8f244ebb29ab543c2380f74da6e42bcc02ddd7cf`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Python hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng pandas tổng hợp sự kiện theo chunk, chỉ lấy cột cần thiết rồi so sánh kết quả với một mẫu nhỏ.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Profile và tối ưu Python; game event correctness; runtime/RAM so với độ phức tạp.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi profile pipeline game events để biết CPU hay I/O-bound, dùng columnar types/chunking rồi thử vectorization. Cách tối ưu phải giữ code đủ đọc được và kiểm tra cohort/late events như baseline; không thêm multiprocessing khi RAM hoặc serialization là bottleneck. Tôi đo runtime, peak memory và correctness trên cùng workload, giữ phương án đơn giản nếu lợi ích nhỏ.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Profile và tối ưu Python; game event correctness; runtime/RAM so với độ phức tạp.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (game_sql): SQL game/cohort cụ thể; trùng dữ liệu/timezone; plan và freshness. Câu 2 (probability_daily): Xác suất/cohort; công cụ hằng ngày; mẫu, nhiễu và đối soát. Câu 3 (python_game): Profile và tối ưu Python; game event correctness; runtime/RAM so với độ phức tạp. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho game_sql, probability_daily, python_game. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (game_sql) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-data / vi-data-R_002347-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — game_stats

Trong 1 năm kinh nghiệm tại ngành gaming, bạn đã áp dụng phương pháp Statistics nào để phân tích hành vi người chơi và hỗ trợ đội ngũ vận hành?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `2ab0b054ef3224a551a1755a5f59de278e9bb9909b41960ee47e042084f3c25b`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Statistics hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi so sánh retention theo cohort và tỷ lệ rời bỏ giữa nhóm người chơi, kèm số người trong mỗi nhóm.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Statistics hành vi game; retention/phân tầng; bất định và không nhận tiền đề kinh nghiệm chưa chứng minh.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập game, tôi phụ trách phân tích churn: thống nhất D1/D7 retention, mô tả phân phối session và phân tầng theo kênh/cohort. Tôi báo effect size và khoảng tin cậy, kiểm tra mùa vụ/selection bias rồi đề xuất thử nghiệm thay đổi onboarding. Không có bằng chứng trong câu hỏi để xác nhận một năm làm việc thật; kết quả này chỉ là kịch bản phân tích giả lập.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Statistics hành vi game; retention/phân tầng; bất định và không nhận tiền đề kinh nghiệm chưa chứng minh.

#### Câu 2 — retention

Khi cần xử lý bộ dữ liệu người chơi lớn mà Google Sheets gặp giới hạn, bạn sẽ kết hợp Python và kiến thức về Probability ra sao để tính toán chỉ số retention?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `ae5bbeef66b3d350a31faadd45f2a953ff79376f067f12f56ea9c0d1332d0dc4`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Probability, Python, Google Sheets hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chuyển dữ liệu khỏi Sheets sang Python, gộp theo người chơi và ngày cài để tính retention cho từng cohort.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Giới hạn Sheets; Python/cohort và censoring; xác suất/mẫu số và kiểm chứng.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi stream dữ liệu bằng Python/SQL, chốt timezone và ngày cài đầu tiên rồi đếm người quay lại đúng D1/D7 trên tổng cohort đủ tuổi quan sát. Loại duplicate events, không coi chưa đủ ngày là churn. Tôi kiểm tra một cohort tính tay, dùng khoảng tin cậy cho tỷ lệ retention và chỉ xuất aggregate về Sheets; không lấy mẫu tùy tiện làm sai mẫu số.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Giới hạn Sheets; Python/cohort và censoring; xác suất/mẫu số và kiểm chứng.

#### Câu 3 — funnel_ltv

Với các câu truy vấn SQL phức tạp để đo lường funnel và LTV trên lượng dữ liệu game lớn, bạn tối ưu hiệu suất thực thi và xử lý vấn đề nghẽn cổ chai như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `7ccce8af3d9dbdbb5b3785c4e4943266c8d23cadebe6069af61bb8d3ea8671b2`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với SQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chia truy vấn thành cohort và các bước funnel, tổng hợp doanh thu theo người chơi rồi kiểm tra dữ liệu trùng.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Ngữ nghĩa funnel/LTV; SQL tránh fan-out; plan và đối soát doanh thu/freshness.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chốt thứ tự sự kiện và cửa sổ funnel, currency/refund và cohort window cho LTV; tách bảng player/cohort khỏi event để tránh fan-out. Dùng window/CTE rồi pre-aggregate có kiểm tra late events; xem plan, sort spill và partition pruning. Tôi đối soát funnel giảm dần và tổng doanh thu với fixture, đo p95/I-O, công bố tradeoff freshness khi materialize.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Ngữ nghĩa funnel/LTV; SQL tránh fan-out; plan và đối soát doanh thu/freshness.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (game_stats): Statistics hành vi game; retention/phân tầng; bất định và không nhận tiền đề kinh nghiệm chưa chứng minh. Câu 2 (retention): Giới hạn Sheets; Python/cohort và censoring; xác suất/mẫu số và kiểm chứng. Câu 3 (funnel_ltv): Ngữ nghĩa funnel/LTV; SQL tránh fan-out; plan và đối soát doanh thu/freshness. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho game_stats, retention, funnel_ltv. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (game_stats) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-qa / vi-qa-r00278-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — automation_framework

Bạn đã triển khai chiến lược Automation Testing cho ứng dụng web có lượng truy cập cao như thế nào và kiến trúc của bộ script đó ra sao?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `26556f276a0edd182c4cf38b5bb6ffee88b572b1cf0265b49f07d3197819a163`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Automation Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách test API/UI, dùng fixture chung và page object, chạy các luồng quan trọng trong CI.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Kiến trúc framework dùng chung; data isolation/concurrency; tách functional và load test.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập web tải cao, tôi phụ trách framework có config theo môi trường, data factory, API client và page object riêng. Ưu tiên unit/API cho logic, UI cho critical paths; chạy song song có giới hạn với data tách biệt. Tôi lưu trace, đo flaky/runtime và không dùng UI functional tests thay cho load test; product teams dùng chung contract nhưng không chia sẻ state.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Kiến trúc framework dùng chung; data isolation/concurrency; tách functional và load test.

#### Câu 2 — qa_partner

Khi cần kiểm tra dữ liệu hoặc hỗ trợ setup các mẫu HTML, CSS cho đối tác, bạn thường dùng những câu lệnh truy vấn cơ bản nào trên cơ sở dữ liệu?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=fail, no_hallucination=fail.
Question SHA-256: `bbbe7274d7ee4241f06f27739ddaff873413f7197098cdfc4a708531fda3a345`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Databases, HTML, CSS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng SELECT/WHERE/JOIN đọc dữ liệu mẫu, dựng HTML/CSS đơn giản và nhờ đối tác kiểm tra hiển thị.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: SQL cơ bản/read-only; tenant/duplicate; HTML/CSS an toàn và nghiệm thu đối tác.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xác nhận yêu cầu và quyền dữ liệu, dùng tài khoản read-only với SELECT cột cần thiết, WHERE theo tenant/id và LIMIT; kiểm tra JOIN không nhân bản hàng. Tôi dựng template HTML có label/escape output và CSS scope, không nhúng dữ liệu thật. Đối soát fixture và browser preview với đối tác, không sửa production để tạo dữ liệu test.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: SQL cơ bản/read-only; tenant/duplicate; HTML/CSS an toàn và nghiệm thu đối tác.

#### Câu 3 — jira_lifecycle

Với hệ thống quản lý lỗi qua Jira, bạn thiết lập các quy trình và trường thông tin tùy chỉnh nào để kiểm soát chặt chẽ vòng đời của bug khi mở rộng quy mô release?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `9ea13a3d3cddff37455550f2be20d2df15d5893da1dfd47a9a2cdfc64174fa6a`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Jira / Trello hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo bug có bước tái hiện, expected/actual và chuyển New → In Progress → Retest → Done.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Jira states/fields/guards; severity so với priority; retest và dashboard chất lượng.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi cấu hình Jira New/Triaged/In Progress/Ready for QA/Done, owner và điều kiện chuyển trạng thái rõ. Ticket bắt buộc môi trường, version, steps, expected/actual, severity/priority và evidence; không đồng nhất severity với lịch release. Tôi dùng dashboard aging/reopen, chỉ đóng sau retest/regression và kiểm tra workflow không cho bỏ qua QA khi mở rộng team.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Jira states/fields/guards; severity so với priority; retest và dashboard chất lượng.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (automation_framework): Kiến trúc framework dùng chung; data isolation/concurrency; tách functional và load test. Câu 2 (qa_partner): SQL cơ bản/read-only; tenant/duplicate; HTML/CSS an toàn và nghiệm thu đối tác. Câu 3 (jira_lifecycle): Jira states/fields/guards; severity so với priority; retest và dashboard chất lượng. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho automation_framework, qa_partner, jira_lifecycle. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (automation_framework) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-qa / vi-qa-r00962-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — flaky_tests

Bạn đã áp dụng chiến lược gì để xây dựng và duy trì các Automation Testing suites nhằm giảm thiểu tình trạng flaky tests trong các đợt phát hành sản phẩm?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `a4336a2f7f76d19539f39be9fd82e719301abe6e6be74aa23782c4da3f51c31b`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Automation Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi thay sleep bằng chờ điều kiện, reset dữ liệu và xem log những test lúc pass lúc fail.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Root cause flaky; cô lập thời gian/dữ liệu; retry không che lỗi, owner và số liệu.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phân loại flaky do timing, dữ liệu chung hay môi trường bằng trace và lịch sử chạy; dùng explicit waits, clock có kiểm soát và fixture độc lập. Chạy test lặp có seed để tái hiện, gắn owner cho quarantine và thời hạn sửa. Retry chỉ dùng giới hạn để thu bằng chứng; tôi theo dõi failure trước retry, không báo suite ổn định vì retry che hết lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Root cause flaky; cô lập thời gian/dữ liệu; retry không che lỗi, owner và số liệu.

#### Câu 2 — qa_partner

Khi cần hỗ trợ đối tác truy vấn dữ liệu từ cơ sở dữ liệu hoặc cấu hình các mẫu HTML, CSS cơ bản, bạn thường tiếp cận và xử lý quy trình này như thế nào?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=fail, no_hallucination=fail.
Question SHA-256: `4a513f70f992e819ce15b3a0ff194b3ccad884f369598c9fb4e12246824d67e0`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Databases, HTML, CSS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng SELECT/WHERE/JOIN đọc dữ liệu mẫu, dựng HTML/CSS đơn giản và nhờ đối tác kiểm tra hiển thị.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: SQL cơ bản/read-only; tenant/duplicate; HTML/CSS an toàn và nghiệm thu đối tác.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xác nhận yêu cầu và quyền dữ liệu, dùng tài khoản read-only với SELECT cột cần thiết, WHERE theo tenant/id và LIMIT; kiểm tra JOIN không nhân bản hàng. Tôi dựng template HTML có label/escape output và CSS scope, không nhúng dữ liệu thật. Đối soát fixture và browser preview với đối tác, không sửa production để tạo dữ liệu test.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: SQL cơ bản/read-only; tenant/duplicate; HTML/CSS an toàn và nghiệm thu đối tác.

#### Câu 3 — jira_lifecycle

Với hệ thống quản lý lỗi trên Jira, bạn thiết lập các tiêu chí đánh giá và luồng trạng thái như thế nào để tối ưu hóa việc theo dõi vòng đời bug giữa các team?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `3aa5695427537d02c4ba0d87a3c6f47455a8d332e315bd6b6758645a4f61b4ab`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Jira / Trello hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo bug có bước tái hiện, expected/actual và chuyển New → In Progress → Retest → Done.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Jira states/fields/guards; severity so với priority; retest và dashboard chất lượng.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi cấu hình Jira New/Triaged/In Progress/Ready for QA/Done, owner và điều kiện chuyển trạng thái rõ. Ticket bắt buộc môi trường, version, steps, expected/actual, severity/priority và evidence; không đồng nhất severity với lịch release. Tôi dùng dashboard aging/reopen, chỉ đóng sau retest/regression và kiểm tra workflow không cho bỏ qua QA khi mở rộng team.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Jira states/fields/guards; severity so với priority; retest và dashboard chất lượng.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (flaky_tests): Root cause flaky; cô lập thời gian/dữ liệu; retry không che lỗi, owner và số liệu. Câu 2 (qa_partner): SQL cơ bản/read-only; tenant/duplicate; HTML/CSS an toàn và nghiệm thu đối tác. Câu 3 (jira_lifecycle): Jira states/fields/guards; severity so với priority; retest và dashboard chất lượng. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho flaky_tests, qa_partner, jira_lifecycle. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (flaky_tests) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-qa / vi-qa-r00834-hard-neighbor

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — automation_framework

Bạn đã triển khai chiến lược Automation Testing và bộ framework chung cho các product teams như thế nào trong dự án gần nhất?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `390321c6909db9363565d6831afcaf9a0b9d30ac8301e35ed94051436cffc83b`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Automation Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách test API/UI, dùng fixture chung và page object, chạy các luồng quan trọng trong CI.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Kiến trúc framework dùng chung; data isolation/concurrency; tách functional và load test.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập web tải cao, tôi phụ trách framework có config theo môi trường, data factory, API client và page object riêng. Ưu tiên unit/API cho logic, UI cho critical paths; chạy song song có giới hạn với data tách biệt. Tôi lưu trace, đo flaky/runtime và không dùng UI functional tests thay cho load test; product teams dùng chung contract nhưng không chia sẻ state.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Kiến trúc framework dùng chung; data isolation/concurrency; tách functional và load test.

#### Câu 2 — partner_web

Bạn tiếp cận việc setup các mẫu HTML, CSS và JS cơ bản hỗ trợ đối tác ra sao?

Nguồn: rep 3, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `e868c91d2ec343bb1b704c175530b97d9f7e4651f88a31722d8c598fd7a80854`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với HTML, CSS, JS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dựng form HTML có label, CSS responsive và JavaScript kiểm tra input trước khi gọi API mẫu.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: HTML/CSS/JS theo contract; client/server validation; accessibility và XSS/secret.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chốt contract với đối tác rồi tạo template HTML semantic, CSS scoped và JS tách event/validation khỏi gọi API. Client validation chỉ hỗ trợ UX; server vẫn xác thực, phân quyền và kiểm tra input. Tôi test keyboard, nội dung dài, request lỗi và output escaping bằng dữ liệu giả; bàn giao ví dụ cấu hình nhưng không nhúng secret vào trang.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: HTML/CSS/JS theo contract; client/server validation; accessibility và XSS/secret.

#### Câu 3 — qa_database

Với các hệ thống xử lý dữ liệu lớn, việc tối ưu hóa truy vấn Databases và kiểm thử dữ liệu test tác động thế nào đến hiệu năng của chuỗi kiểm thử tự động?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `2a4a288f98eed197eba2589862e1b5217c1e99664b0e965aeaa43c58ae1406f6`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Databases hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo dữ liệu test nhỏ và có index theo truy vấn thường dùng, dọn dữ liệu sau mỗi lượt.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Dữ liệu đại diện; DB plan/lock; isolation và không làm đẹp suite bằng bỏ ca khó.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách test correctness với performance, dùng dataset có phân bố/volume đại diện và query plan để tránh fixture nhỏ che full scan. Mỗi worker có schema/transaction riêng, seed/reset có kiểm soát để tránh khóa chéo. Tôi đo query latency, lock wait và runtime suite, kiểm tra index không làm dữ liệu kỳ vọng đổi; không tối ưu bằng cách xóa các ca dữ liệu xấu.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Dữ liệu đại diện; DB plan/lock; isolation và không làm đẹp suite bằng bỏ ca khó.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (automation_framework): Kiến trúc framework dùng chung; data isolation/concurrency; tách functional và load test. Câu 2 (partner_web): HTML/CSS/JS theo contract; client/server validation; accessibility và XSS/secret. Câu 3 (qa_database): Dữ liệu đại diện; DB plan/lock; isolation và không làm đẹp suite bằng bỏ ca khó. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho automation_framework, partner_web, qa_database. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (automation_framework) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-qa / vi-qa-r00150-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — frontend_bugs

Bạn đã sử dụng Jira như thế nào để theo dõi và quản lý các lỗi phát sinh trong quá trình phát triển giao diện?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `2168ed4226e1b35c331af50890215bd457e265d9d40b6dafa429c5a0eaef8613`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Jira / Trello hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo Jira ticket với ảnh lỗi, browser, bước tái hiện và expected/actual rồi theo dõi đến retest.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Jira cho lỗi giao diện; bằng chứng tái hiện; retest và lịch sử.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập lỗi form, tôi ghi viewport/browser, commit, steps, expected/actual và console/network đã che dữ liệu riêng. Tôi phân biệt severity với priority, gán owner và liên kết pull request; trạng thái Ready for QA yêu cầu retest ở browser bị lỗi và regression luồng lân cận trước Done. Reopen phải giữ bằng chứng cũ, không tạo ticket trùng để mất lịch sử.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Jira cho lỗi giao diện; bằng chứng tái hiện; retest và lịch sử.

#### Câu 2 — qa_transition

Với nền tảng frontend, bạn sẽ tiếp cận việc viết Automation Testing, làm việc với Databases và kiểm tra mã HTML như thế nào trong một hệ thống mới?

Nguồn: rep 3, llm; grounded=pass, relevant=pass, practical=fail, no_hallucination=pass.
Question SHA-256: `6f4a2e6076f9fcc08a7a7fc50a61f2aef8e7adc199c14603d6147ff3dff35b96`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Automation Testing, Databases, HTML hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chọn một luồng manual ổn định, viết API/UI test nhỏ và dùng SQL read-only đối chiếu dữ liệu.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Lộ trình manual/frontend sang automation; HTML/DB cụ thể; kiểm chứng và giới hạn kinh nghiệm.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Từ test manual, tôi ưu tiên luồng rủi ro cao nhưng ổn định, viết API contract test trước rồi UI assertions trên HTML semantic. Tách fixture, dùng DB read-only/transaction test để đối chiếu và reset, không phụ thuộc thứ tự chạy. Tôi review code với người có kinh nghiệm, đo flaky và maintenance trước mở rộng; không khẳng định đã có framework production chỉ từ nền tảng frontend/manual.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Lộ trình manual/frontend sang automation; HTML/DB cụ thể; kiểm chứng và giới hạn kinh nghiệm.

#### Câu 3 — release_quality

Khi phải kiểm soát chất lượng toàn diện và đảm bảo trải nghiệm người dùng liền mạch cho hệ thống lớn, bạn sẽ thiết lập chiến lược kiểm thử ra sao để cân bằng giữa tốc độ phát hành và độ ổn định?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `4516d5382d52fe36a9629fa6e06c1e7ebc761a8cb35aeee3dd7d95f85cd3387c`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Kỹ năng bắt buộc hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ smoke các luồng quan trọng trước release, chạy test dài trên staging và theo dõi lỗi sau phát hành.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Chiến lược chất lượng/UX; rủi ro/gates; release speed, escaped defects và rollback.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xếp rủi ro theo ảnh hưởng người dùng và tần suất thay đổi, giữ critical-path/API/permission tests làm release gate. Suite dài có lịch riêng và owner cho flaky; không dùng coverage phần trăm thay cho chất lượng assertion. Canary theo error rate và user flow, rollback khi vi phạm guardrail; đánh giá cả lead time lẫn escaped defects và UX/accessibility.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Chiến lược chất lượng/UX; rủi ro/gates; release speed, escaped defects và rollback.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (frontend_bugs): Jira cho lỗi giao diện; bằng chứng tái hiện; retest và lịch sử. Câu 2 (qa_transition): Lộ trình manual/frontend sang automation; HTML/DB cụ thể; kiểm chứng và giới hạn kinh nghiệm. Câu 3 (release_quality): Chiến lược chất lượng/UX; rủi ro/gates; release speed, escaped defects và rollback. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho frontend_bugs, qa_transition, release_quality. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (frontend_bugs) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## vi-qa / vi-qa-r00118-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — js_observation

Ở phần CV nêu “JavaScript”, vai trò trực tiếp của anh/chị là gì, quyết định kỹ thuật nào khó nhất và kết quả được đo bằng chỉ số nào để đáp ứng JS?

Nguồn: rep 1, local_fallback; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `3339886edd991ec8f8cc68e3b2ca15a06256ef5cc4fc6a7a5add8065e3757a43`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với JS hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập JavaScript, tôi phụ trách xử lý form và callback; kiểm tra input hợp lệ và lỗi API bằng test.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vai trò trực tiếp; quyết định JS; phép đo/fixture; không nhận tiền đề CV thành sự thật.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập giả lập, phần tôi phụ trách là JS submit form: quyết định dùng AbortController để hủy request cũ và idempotency key để tránh gửi trùng. Tôi tạo fixture response đảo thứ tự, assert UI giữ đúng kết quả cuối và chỉ có một thao tác ghi; theo dõi số lỗi duplicate/stale. Đây không phải xác nhận vai trò hay số liệu công việc thật trong CV.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vai trò trực tiếp; quyết định JS; phép đo/fixture; không nhận tiền đề CV thành sự thật.

#### Câu 2 — qa_transition

Với thế mạnh kiểm thử thủ công, bạn sẽ tiếp cận việc xây dựng khung Automation Testing và kết hợp truy vấn Databases hay chỉnh sửa HTML như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=fail, no_hallucination=pass.
Question SHA-256: `22ef4e2e5af5fb2cc7e1869b0f566cfcd5932a03811e6da25c9927405eed70c0`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Automation Testing, Databases, HTML hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chọn một luồng manual ổn định, viết API/UI test nhỏ và dùng SQL read-only đối chiếu dữ liệu.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Lộ trình manual/frontend sang automation; HTML/DB cụ thể; kiểm chứng và giới hạn kinh nghiệm.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Từ test manual, tôi ưu tiên luồng rủi ro cao nhưng ổn định, viết API contract test trước rồi UI assertions trên HTML semantic. Tách fixture, dùng DB read-only/transaction test để đối chiếu và reset, không phụ thuộc thứ tự chạy. Tôi review code với người có kinh nghiệm, đo flaky và maintenance trước mở rộng; không khẳng định đã có framework production chỉ từ nền tảng frontend/manual.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Lộ trình manual/frontend sang automation; HTML/DB cụ thể; kiểm chứng và giới hạn kinh nghiệm.

#### Câu 3 — automation_roi

Khi hệ thống mở rộng quy mô lớn, việc đánh đổi giữa độ phủ kiểm thử tự động và chi phí bảo trì kịch bản được giải quyết ra sao ở cấp độ chiến lược?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `962fffc7d9a7a73071984ee7ebb9732e92b8fb735937d92f15203ec1f3c6dd17`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Kỹ năng bắt buộc hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi ưu tiên tự động hóa luồng chạy thường xuyên và ổn định, giữ một phần exploratory testing thủ công.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: ROI theo rủi ro; cost/coverage tradeoff; maintenance và phần cần thủ công.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi ước lượng giá trị từ rủi ro lỗi và số lần chạy so với chi phí viết/bảo trì, ưu tiên API/contract rồi mới UI nhiều biến động. Theo dõi flaky, escaped defects và thời gian sửa test; loại trùng ở đúng tầng nhưng không bỏ ca bảo mật/critical. Tôi review danh mục định kỳ và giữ exploratory/accessibility testing thay vì đặt mục tiêu tự động hóa mọi thứ.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: ROI theo rủi ro; cost/coverage tradeoff; maintenance và phần cần thủ công.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (js_observation): Vai trò trực tiếp; quyết định JS; phép đo/fixture; không nhận tiền đề CV thành sự thật. Câu 2 (qa_transition): Lộ trình manual/frontend sang automation; HTML/DB cụ thể; kiểm chứng và giới hạn kinh nghiệm. Câu 3 (automation_roi): ROI theo rủi ro; cost/coverage tradeoff; maintenance và phần cần thủ công. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho js_observation, qa_transition, automation_roi. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (js_observation) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-fullstack / en-j_000003-R_008183-match-format-a

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — git_workflow

Trong dự án game vừa qua, bạn thường dùng các lệnh Git nào để phối hợp tính năng và xử lý khi xung đột mã nguồn xảy ra với đồng đội?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `537e1f5f4212c4d913de883c255b30a840b053dac769e5a1d04f3d0c55883f23`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo feature branch ngắn, commit nhỏ, mở pull request và resolve conflict sau khi fetch nhánh đích.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách một feature branch ngắn, fetch/rebase trước review nếu nhánh chỉ mình dùng; nhánh dùng chung không rewrite lịch sử. Khi conflict, đọc ý nghĩa hai thay đổi với tác giả rồi chạy test cả hai luồng, không chọn ours/theirs toàn bộ. Main được bảo vệ bằng review/CI, release theo commit/tag; revert có kiểm thử là đường lui khi merge lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

#### Câu 2 — fullstack_feature

Khi tham gia phát triển sản phẩm, bạn thường xử lý các bài toán tích hợp giữa Frontend và Backend như thế nào để đảm bảo tiến độ và chất lượng bàn giao?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `f7d5468c31120dd82109dd6ce2d2775a6f1e079c3ad18a7331bc559f51b19c86`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Kinh nghiệm liên quan hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chia tính năng thành form, API và bảng dữ liệu; thống nhất payload rồi kiểm tra tạo/xem kết quả.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập tính năng đặt hàng, tôi phụ trách form → API → transaction lưu đơn, thống nhất schema/mã lỗi với người review. Server kiểm tra quyền, validation và idempotency; frontend xử lý pending/error và chỉ cập nhật sau response hợp lệ. Tôi kiểm tra happy path, gửi trùng, thiếu quyền và rollback, bàn giao migration/contract cùng hướng dẫn staging, không coi màn hình chạy được là hoàn tất.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test.

#### Câu 3 — oop_modularity

Khi thiết kế hệ thống bằng Java theo hướng OOP, bạn áp dụng các nguyên tắc thiết kế nào để giảm sự phụ thuộc giữa các module khi cần mở rộng tính năng?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `6596b0a94b3a340089429623671f92492adcecf212242724f7e6a7d82b682f33`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách controller, service và repository; dùng interface để phần nghiệp vụ không phụ thuộc trực tiếp database.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: SRP/DIP và interface; composition; kiểm thử thay dependency và chi phí abstraction.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập Java, tôi tách PricingPolicy khỏi OrderService bằng interface nhỏ, repository chỉ lo persistence, constructor nhận dependency. Tôi dùng composition để thay chiến lược giá, không tạo superclass chứa mọi nghiệp vụ. Unit test bằng dependency stub và contract test repository xác nhận thay implementation không đổi hành vi; chỉ thêm abstraction khi có biến thể thật để tránh over-engineering.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: SRP/DIP và interface; composition; kiểm thử thay dependency và chi phí abstraction.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (git_workflow): Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert. Câu 2 (fullstack_feature): Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test. Câu 3 (oop_modularity): SRP/DIP và interface; composition; kiểm thử thay dependency và chi phí abstraction. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho git_workflow, fullstack_feature, oop_modularity. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (git_workflow) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-fullstack / en-j_000003-R_008183-match-format-b

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — git_workflow

Trong các dự án game trước đây, bạn thường dùng Git branching workflow nào để quản lý mã nguồn và xử lý xung đột code với đồng đội?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `d88c4d0bb4e532f9f28ce853ae9c06fcae96ed60de64e738426c798e92c6dd4b`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo feature branch ngắn, commit nhỏ, mở pull request và resolve conflict sau khi fetch nhánh đích.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách một feature branch ngắn, fetch/rebase trước review nếu nhánh chỉ mình dùng; nhánh dùng chung không rewrite lịch sử. Khi conflict, đọc ý nghĩa hai thay đổi với tác giả rồi chạy test cả hai luồng, không chọn ours/theirs toàn bộ. Main được bảo vệ bằng review/CI, release theo commit/tag; revert có kiểm thử là đường lui khi merge lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

#### Câu 2 — fullstack_feature

Bạn đã từng trực tiếp xây dựng và bàn giao các tính năng Full Stack hoàn chỉnh trong môi trường doanh nghiệp như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `2f19757c2e359537125881f7cb34f9cefce295fe42cfd60063c5c615020ab941`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Kinh nghiệm liên quan hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chia tính năng thành form, API và bảng dữ liệu; thống nhất payload rồi kiểm tra tạo/xem kết quả.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập tính năng đặt hàng, tôi phụ trách form → API → transaction lưu đơn, thống nhất schema/mã lỗi với người review. Server kiểm tra quyền, validation và idempotency; frontend xử lý pending/error và chỉ cập nhật sau response hợp lệ. Tôi kiểm tra happy path, gửi trùng, thiếu quyền và rollback, bàn giao migration/contract cùng hướng dẫn staging, không coi màn hình chạy được là hoàn tất.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test.

#### Câu 3 — oop_runtime

Khi áp dụng các nguyên lý OOP vào hệ thống Java có quy mô lớn, bạn thường đánh đổi ra sao giữa tính linh hoạt của thiết kế và hiệu năng thực tế?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `3b9ccd173c09c6b7afa2e9a2413a8e6751eea4ab6b9a8a9a93a04f441325ebf2`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng interface ở ranh giới thay đổi, còn đường nóng sẽ đo trước khi thêm nhiều lớp trung gian.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Linh hoạt OOP so với runtime; profile chứ không đoán; contract và allocation.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng interface cho policy có nhiều biến thể để tăng khả năng thay thế, nhưng giữ data path nóng đơn giản. Profile allocation/dispatch và end-to-end latency trước khi giảm abstraction; không giả định OOP tự chậm. Tôi cân đối coupling/testability với object churn, benchmark trên workload thật và giữ contract tests khi đổi representation hoặc cache.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Linh hoạt OOP so với runtime; profile chứ không đoán; contract và allocation.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (git_workflow): Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert. Câu 2 (fullstack_feature): Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test. Câu 3 (oop_runtime): Linh hoạt OOP so với runtime; profile chứ không đoán; contract và allocation. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho git_workflow, fullstack_feature, oop_runtime. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (git_workflow) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-fullstack / en-j_000003-R_007527-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — git_workflow

Bạn thường áp dụng Git branch workflow nào khi làm việc với team trong các dự án trước?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `bd6a8070e03a507eff3910ee6272152ad49ebba8bc8bc9f048ecc3b4012c0600`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo feature branch ngắn, commit nhỏ, mở pull request và resolve conflict sau khi fetch nhánh đích.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách một feature branch ngắn, fetch/rebase trước review nếu nhánh chỉ mình dùng; nhánh dùng chung không rewrite lịch sử. Khi conflict, đọc ý nghĩa hai thay đổi với tác giả rồi chạy test cả hai luồng, không chọn ours/theirs toàn bộ. Main được bảo vệ bằng review/CI, release theo commit/tag; revert có kiểm thử là đường lui khi merge lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

#### Câu 2 — fullstack_feature

Bạn đã từng xử lý các tác vụ phát triển tính năng Full Stack cụ thể nào trong môi trường làm việc gần đây?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `489aa7f5683747e4a619783d2a605ecbea587f76c1bf07a2792ba5add5c79094`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Kinh nghiệm liên quan hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chia tính năng thành form, API và bảng dữ liệu; thống nhất payload rồi kiểm tra tạo/xem kết quả.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập tính năng đặt hàng, tôi phụ trách form → API → transaction lưu đơn, thống nhất schema/mã lỗi với người review. Server kiểm tra quyền, validation và idempotency; frontend xử lý pending/error và chỉ cập nhật sau response hợp lệ. Tôi kiểm tra happy path, gửi trùng, thiếu quyền và rollback, bàn giao migration/contract cùng hướng dẫn staging, không coi màn hình chạy được là hoàn tất.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test.

#### Câu 3 — oop_inheritance

Khi thiết kế các module bằng OOP, bạn đánh đổi như thế nào giữa tính kế thừa sâu và tính linh hoạt khi yêu cầu thay đổi?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `6ea85c63818a5d8f2b2b6887f8d42fbde62799d2768aa04deec21a207628d936`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tránh cây kế thừa sâu, dùng composition khi hành vi có thể thay đổi độc lập.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vấn đề deep inheritance; Liskov/composition; regression và tradeoff wiring.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập policy thanh toán, kế thừa sâu khiến sửa base class ảnh hưởng subclass không liên quan. Tôi thay bằng interface nhỏ và composition các policy, giữ Liskov ở implementation thay thế được. Kiểm thử invariant và trường hợp mở rộng mới trước/sau refactor; chấp nhận thêm wiring nhưng không tạo interface cho mọi class khi chưa cần thay thế.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vấn đề deep inheritance; Liskov/composition; regression và tradeoff wiring.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (git_workflow): Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert. Câu 2 (fullstack_feature): Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test. Câu 3 (oop_inheritance): Vấn đề deep inheritance; Liskov/composition; regression và tradeoff wiring. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho git_workflow, fullstack_feature, oop_inheritance. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (git_workflow) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-fullstack / en-j_000003-R_008398-hard-neighbor

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — git_workflow

Bạn thường áp dụng quy trình Git branching nào khi phối hợp nhóm trong các dự án tại công ty?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `b4bde26f18daf33f4eeeb9dd15358fa0f4bf564b164af5cb63cbbc0599dc202c`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo feature branch ngắn, commit nhỏ, mở pull request và resolve conflict sau khi fetch nhánh đích.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách một feature branch ngắn, fetch/rebase trước review nếu nhánh chỉ mình dùng; nhánh dùng chung không rewrite lịch sử. Khi conflict, đọc ý nghĩa hai thay đổi với tác giả rồi chạy test cả hai luồng, không chọn ours/theirs toàn bộ. Main được bảo vệ bằng review/CI, release theo commit/tag; revert có kiểm thử là đường lui khi merge lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

#### Câu 2 — oop_ci

Với các ngôn ngữ lập trình khác đã dùng, bạn tiếp cận việc áp dụng nguyên lý OOP và xây dựng pipeline CI/CD như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=fail, no_hallucination=pass.
Question SHA-256: `fb7b3f227e472287e44d2a5149c3e4c441c99f523230f3d70b2e0232ba8e51fe`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP, CI/CD, Java hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi áp dụng interface/module nhỏ trong ngôn ngữ mới và tạo pipeline lint, unit test rồi build.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Chuyển nguyên lý OOP giữa ngôn ngữ; pipeline thực hiện được; test và giới hạn kinh nghiệm.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dịch nguyên lý trách nhiệm đơn và dependency inversion sang cấu trúc module của ngôn ngữ đang dùng, không ép cú pháp Java vào mọi nơi. Với bài tập API nhỏ, tôi viết contract/unit tests và pipeline lint-test-build artifact trước deploy staging. Tôi kiểm tra rollback và dependency lock; ghi phần chưa có kinh nghiệm thay vì suy ra đã vận hành CI/CD production.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Chuyển nguyên lý OOP giữa ngôn ngữ; pipeline thực hiện được; test và giới hạn kinh nghiệm.

#### Câu 3 — docker_secure

Khi tối ưu hóa Docker container cho các ứng dụng trong hệ thống, bạn xử lý các bài toán về bảo mật và giảm dung lượng image ra sao?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `f223c1a9380a7a80396513cf8f70a3209cfe065340abf1837680f81f2dee6413`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Docker hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng multi-stage, image runtime nhỏ và non-root; không copy file chứa secret vào image.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Image size/dependency; least privilege/secret; scan, smoke và tradeoff vận hành.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi pin base image được cập nhật, dùng multi-stage, .dockerignore và chỉ cài runtime dependencies. Chạy non-root/read-only khi phù hợp, cấp secret lúc chạy và drop capabilities không cần. Tôi scan image, kiểm tra SBOM/dependency, smoke-test quyền đọc/ghi và đo cold start; không chọn distroless nếu làm mất khả năng vận hành mà chưa chuẩn bị debug.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Image size/dependency; least privilege/secret; scan, smoke và tradeoff vận hành.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (git_workflow): Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert. Câu 2 (oop_ci): Chuyển nguyên lý OOP giữa ngôn ngữ; pipeline thực hiện được; test và giới hạn kinh nghiệm. Câu 3 (docker_secure): Image size/dependency; least privilege/secret; scan, smoke và tradeoff vận hành. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho git_workflow, oop_ci, docker_secure. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (git_workflow) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-fullstack / en-j_000003-R_007455-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — oop_modularity

Trong hệ thống backend tại công ty cũ, bạn đã áp dụng các nguyên lý OOP nào vào thiết kế các module xử lý dữ liệu?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `7c25bf331ea3cf20d12e6a859817612d651faa3ef86d6d69b82363bdc41abc64`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách controller, service và repository; dùng interface để phần nghiệp vụ không phụ thuộc trực tiếp database.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: SRP/DIP và interface; composition; kiểm thử thay dependency và chi phí abstraction.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập Java, tôi tách PricingPolicy khỏi OrderService bằng interface nhỏ, repository chỉ lo persistence, constructor nhận dependency. Tôi dùng composition để thay chiến lược giá, không tạo superclass chứa mọi nghiệp vụ. Unit test bằng dependency stub và contract test repository xác nhận thay implementation không đổi hành vi; chỉ thêm abstraction khi có biến thể thật để tránh over-engineering.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: SRP/DIP và interface; composition; kiểm thử thay dependency và chi phí abstraction.

#### Câu 2 — git_ci

Bạn thường tổ chức quy trình làm việc với Git và pipeline CI/CD như thế nào để đảm bảo chất lượng code trước khi phát hành?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `bca5a80af2160ae230869e6b0940c46b072ee59d8f986cf66b3429792900d1e1`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git, CI/CD hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng feature branch, review pull request và CI chạy lint/unit test trước khi cho merge.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Git/review; CI gates và artifact; conflict, secrets và rollback.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi bảo vệ main bằng review và CI bắt buộc, dùng commit nhỏ và lockfile để build có thể tái lập. Pipeline kiểm tra lint/unit/contract, build artifact mang commit hash, deploy staging rồi promote cùng artifact. Conflict được giải quyết theo ý nghĩa với tác giả và chạy regression; secret không ở Git, rollback dùng artifact/tag trước chứ không sửa lịch sử main.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Git/review; CI gates và artifact; conflict, secrets và rollback.

#### Câu 3 — java_memory

Khi tối ưu hiệu năng hoặc quản lý bộ nhớ cho một ứng dụng Java lớn trong môi trường production, bạn thường cân nhắc những đánh đổi gì?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `ddd7c1d3518506b902dbce8c9c0bb0aecf674b1a19dce25b141e037b1ed592a3`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Java hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xem heap/GC log và profile code trước khi tăng heap hoặc thêm cache.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Phân loại vấn đề memory; CPU/latency/retention tradeoff; đo và test đồng thời.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phân biệt memory leak, allocation churn và heap thực sự thiếu bằng heap snapshot/GC log dưới tải đại diện. Cache hay object reuse có thể giảm CPU nhưng tăng retention và đồng bộ; tôi đặt giới hạn/TTL và đo p99, CPU, RSS sau warm-up. Tôi chạy correctness/concurrency tests, không tăng heap vô hạn hoặc đổi collector khi chưa biết nguyên nhân.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Phân loại vấn đề memory; CPU/latency/retention tradeoff; đo và test đồng thời.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (oop_modularity): SRP/DIP và interface; composition; kiểm thử thay dependency và chi phí abstraction. Câu 2 (git_ci): Git/review; CI gates và artifact; conflict, secrets và rollback. Câu 3 (java_memory): Phân loại vấn đề memory; CPU/latency/retention tradeoff; đo và test đồng thời. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho oop_modularity, git_ci, java_memory. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (oop_modularity) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-backend / en-j_000025-R_005403-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — git_workflow

Trong quá trình làm việc, bạn thường áp dụng quy trình Git branching nào để phối hợp với các thành viên khác?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `4c4ac814e93a3242c847834fa9e01c9c3704f0590684dcc8dda91568872d6116`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo feature branch ngắn, commit nhỏ, mở pull request và resolve conflict sau khi fetch nhánh đích.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách một feature branch ngắn, fetch/rebase trước review nếu nhánh chỉ mình dùng; nhánh dùng chung không rewrite lịch sử. Khi conflict, đọc ý nghĩa hai thay đổi với tác giả rồi chạy test cả hai luồng, không chọn ours/theirs toàn bộ. Main được bảo vệ bằng review/CI, release theo commit/tag; revert có kiểm thử là đường lui khi merge lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

#### Câu 2 — docker_basics

Bạn thường tiếp cận việc đóng gói ứng dụng với Docker trong các dự án trước đây như thế nào?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `24702ba61e63f1ab6cd15f795bb9f060c68a90ff08dc8bddd87cac7865b0b996`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Docker hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi viết Dockerfile, pin dependency, build image rồi chạy container với biến cấu hình và port mapping.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Quy trình đóng gói cụ thể; dependency/config; health, shutdown và kiểm thử image.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo Dockerfile multi-stage cho app mẫu, cache layer dependency theo lockfile, chỉ copy runtime cần thiết và chạy non-root. Cấu hình/secret đưa lúc chạy; health/readiness phân biệt tiến trình sống với dependency sẵn sàng. Tôi smoke-test image với DB test, SIGTERM và volume permissions, tag theo commit để tái lập và rollback.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Quy trình đóng gói cụ thể; dependency/config; health, shutdown và kiểm thử image.

#### Câu 3 — index_tradeoff

Khi tối ưu hóa hiệu năng cho các truy vấn Databases trên hệ thống lớn, bạn thường đánh đổi giữa việc thêm index và tốc độ ghi dữ liệu ra sao?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `e46832c39fe8520573f4bdb2a040dd70a67fd155c1f0f25310b825f6f25f0c8f`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Databases hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi thêm index cho truy vấn thường dùng rồi kiểm tra tốc độ đọc và cập nhật trước khi giữ lại.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Chọn index theo workload; chi phí ghi/WAL; benchmark hỗn hợp và migration.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi đọc plan/selectivity và workload để chọn composite/partial index theo predicate thật, tránh index trùng. Index giúp đọc nhưng tăng write amplification, WAL và dung lượng; tôi đo read p95, write throughput và lock dưới tải hỗn hợp. Tôi thử trên staging, kiểm tra migration/concurrent build phù hợp và chỉ giữ index có lợi ích rõ với correctness không đổi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Chọn index theo workload; chi phí ghi/WAL; benchmark hỗn hợp và migration.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (git_workflow): Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert. Câu 2 (docker_basics): Quy trình đóng gói cụ thể; dependency/config; health, shutdown và kiểm thử image. Câu 3 (index_tradeoff): Chọn index theo workload; chi phí ghi/WAL; benchmark hỗn hợp và migration. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho git_workflow, docker_basics, index_tradeoff. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (git_workflow) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-backend / en-j_000025-R_008123-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — git_workflow

Trong các dự án SaaS trước đây, bạn thường áp dụng quy trình Git branching và giải quyết xung đột mã nguồn như thế nào với các thành viên khác trong nhóm?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `1ecd44959d628c9325a518f7b2f8a2bf75b78bb3104922b0423906dd8a158a2e`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo feature branch ngắn, commit nhỏ, mở pull request và resolve conflict sau khi fetch nhánh đích.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách một feature branch ngắn, fetch/rebase trước review nếu nhánh chỉ mình dùng; nhánh dùng chung không rewrite lịch sử. Khi conflict, đọc ý nghĩa hai thay đổi với tác giả rồi chạy test cả hai luồng, không chọn ours/theirs toàn bộ. Main được bảo vệ bằng review/CI, release theo commit/tag; revert có kiểm thử là đường lui khi merge lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

#### Câu 2 — docker_incident

Bạn đã có kinh nghiệm tối ưu hóa hoặc xử lý sự cố liên quan đến Docker container chưa, và bạn thường tiếp cận việc đóng gói ứng dụng như thế nào?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `7455bf5c4c0856891c996069b130b2a7914a7174d40659ab43e3569f771a2be9`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Docker hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xem container logs, cấu hình cổng và biến môi trường, rồi kiểm tra giới hạn memory và image đang chạy.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Sự cố Docker có ví dụ; OOM/resource diagnosis; kiểm chứng và rollback.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập container bị OOM, tôi xác nhận exit reason, cgroup limit và peak RSS thay vì chỉ restart. Profile allocation và worker count, thử giới hạn batch/concurrency trước tăng memory. Tôi kiểm tra image/dependency version, health và SIGTERM; load-test cùng input, so sánh RSS/latency, giữ image trước để rollback khi tối ưu làm output đổi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Sự cố Docker có ví dụ; OOM/resource diagnosis; kiểm chứng và rollback.

#### Câu 3 — db_scaling

Khi thiết kế kiến trúc hệ thống lưu trữ với Databases cho tải cao, bạn cân nhắc những đánh đổi gì giữa việc scale-up và scale-out?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `6b420458665c4e0f0238438ccf08951e73a1886c597108b780395e4c9fa04f49`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Databases hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tối ưu query/index trước; scale-up đơn giản hơn, scale-out có thể tăng khả năng mở rộng nhưng khó đồng bộ.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Chẩn đoán trước scale; up/out/replica/shard; consistency, chi phí và failover.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi đo CPU/I-O, working set, query latency và write rate rồi tối ưu schema/index trước scale. Scale-up đơn giản nhưng có trần chi phí/sẵn sàng; read replicas thêm read capacity nhưng có lag, sharding thêm routing và cross-shard transaction. Tôi chọn theo mục tiêu RPO/RTO và consistency, test failover/rebalance và tải ghi chứ không coi thêm node là tự nhanh.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Chẩn đoán trước scale; up/out/replica/shard; consistency, chi phí và failover.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (git_workflow): Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert. Câu 2 (docker_incident): Sự cố Docker có ví dụ; OOM/resource diagnosis; kiểm chứng và rollback. Câu 3 (db_scaling): Chẩn đoán trước scale; up/out/replica/shard; consistency, chi phí và failover. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho git_workflow, docker_incident, db_scaling. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (git_workflow) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-backend / en-j_000025-R_007723-hard-neighbor

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — git_recovery

Trong quá trình làm việc với Git, bạn thường xử lý các xung đột mã nguồn phức tạp hoặc các lịch sử commit rối rắm như thế nào để đảm bảo tính ổn định cho nhánh chính?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `805c9843671ef935cc1abf17a0c2143846ffc3eeb68aa4d91f1c16df53251bde`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xem graph/log, tạo nhánh dự phòng rồi giải quyết conflict hoặc revert commit lỗi sau khi trao đổi với tác giả.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Git history phức tạp; backup/bisect; semantic conflict, revert và chống mất commit.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ backup ref, đọc log/graph và dùng bisect khi cần xác định commit gây regression. Rebase/cherry-pick chỉ trên nhánh phù hợp, so sánh diff sau resolve và chạy tests của cả hai thay đổi. Với main dùng chung, revert thay vì force-push; reflog dùng phục hồi local, không thay review. Sau sửa, kiểm tra ancestor và PR diff để tránh vô tình bỏ commit.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Git history phức tạp; backup/bisect; semantic conflict, revert và chống mất commit.

#### Câu 2 — docker_logistics

Bạn có kinh nghiệm tiếp cận và triển khai Docker trong việc đóng gói ứng dụng logistics không, và bạn thường giải quyết các vấn đề liên quan đến tối ưu dung lượng image ra sao?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `76b543f4c1fc39dda546e56ac16c708bf7c7ad0e66a1412ace9dd0c8dce3c16d`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Docker hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách dependency khỏi code trong Dockerfile và thử image xử lý một lô đơn hàng mẫu.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Docker cho worker logistics; size/resource; shutdown/retry và kết quả lô.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Với worker logistics giả lập, tôi pin thư viện, build multi-stage và chỉ giữ runtime cần thiết; không đưa dữ liệu vận đơn vào image. Giới hạn batch/concurrency theo peak RSS, SIGTERM dừng nhận job mới và hoàn tất/ trả lại job an toàn. Tôi đo image size/cold start và test retry idempotent, so sánh kết quả lô trước khi promote image.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Docker cho worker logistics; size/resource; shutdown/retry và kết quả lô.

#### Câu 3 — db_consistency

Khi thiết kế cấu trúc truy vấn và quản lý dữ liệu lớn cho các hệ thống Databases trong ngành logistics, bạn thường đưa ra các quyết định đánh đổi giữa tính nhất quán và hiệu năng như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `c1411b4f9f1110b756a33720c83ce4fc0c22a5aa93e6de4ca538a2e0c3f117e0`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Databases hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ transaction cho cập nhật trạng thái đơn, dùng cache/read replica cho dữ liệu có thể chấp nhận trễ.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Consistency theo nghiệp vụ logistics; transaction/outbox; lag, trùng và đối soát.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phân loại trạng thái tồn kho/giao nhận cần invariant mạnh với báo cáo có thể trễ. Ghi nghiệp vụ trong transaction có version/idempotency; phát sự kiện qua outbox, consumer xử lý trùng và thứ tự. Replica/cache giảm tải nhưng phải công bố lag và cơ chế đọc sau ghi. Tôi test mất kết nối, duplicate events và đối soát, không hy sinh invariant để tăng throughput.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Consistency theo nghiệp vụ logistics; transaction/outbox; lag, trùng và đối soát.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (git_recovery): Git history phức tạp; backup/bisect; semantic conflict, revert và chống mất commit. Câu 2 (docker_logistics): Docker cho worker logistics; size/resource; shutdown/retry và kết quả lô. Câu 3 (db_consistency): Consistency theo nghiệp vụ logistics; transaction/outbox; lag, trùng và đối soát. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho git_recovery, docker_logistics, db_consistency. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (git_recovery) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-backend / en-j_000025-R_005658-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — git_workflow

Trong các dự án logistics đã làm, bạn thường áp dụng quy trình Git branching nào để quản lý mã nguồn và xử lý xung đột với đội ngũ?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `a615e0c8cebe1ab2762af6cf5cb634bf1f43a393f508da97aa22f9563afb8365`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo feature branch ngắn, commit nhỏ, mở pull request và resolve conflict sau khi fetch nhánh đích.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách một feature branch ngắn, fetch/rebase trước review nếu nhánh chỉ mình dùng; nhánh dùng chung không rewrite lịch sử. Khi conflict, đọc ý nghĩa hai thay đổi với tác giả rồi chạy test cả hai luồng, không chọn ours/theirs toàn bộ. Main được bảo vệ bằng review/CI, release theo commit/tag; revert có kiểm thử là đường lui khi merge lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

#### Câu 2 — db_sync

Bạn đã từng tối ưu hiệu năng hoặc xử lý bài toán đồng bộ dữ liệu phức tạp với Databases nào trong thực tế chưa?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `fe552775afeaf6984a0402001e0b19e8d8c6903b1b251d12d66e614d34e47681`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Databases hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng transaction cập nhật dữ liệu, checkpoint khi đồng bộ theo batch và đối soát số bản ghi sau mỗi lượt.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Ví dụ đồng bộ DB; checkpoint/outbox/idempotency; sự kiện sai thứ tự và đối soát.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập đồng bộ trạng thái vận đơn, tôi dùng event id/version để deduplicate và checkpoint chỉ sau khi ghi bền vững. Outbox tránh mất sự kiện khi commit DB thành công nhưng gửi thất bại; retry có giới hạn và dead-letter để điều tra. Tôi test duplicate/out-of-order, đối soát trạng thái cuối và đo lag/throughput, không tuyên bố exactly-once chỉ vì có retry.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Ví dụ đồng bộ DB; checkpoint/outbox/idempotency; sự kiện sai thứ tự và đối soát.

#### Câu 3 — docker_build

Khi tối ưu image Docker cho các ứng dụng backend trong môi trường production, bạn thường đánh đổi giữa kích thước image và thời gian build như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `d5b529a78399e02b88fd8553c3af11593f0f748c519047cfbb67822c7fc9bd1d`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Docker hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng multi-stage và sắp xếp COPY dependency trước code để tận dụng cache, rồi so sánh thời gian build và kích thước image.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Image size so với build cache/time; runtime dependencies; phép đo clean/cached và smoke.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách dependency stable khỏi source, khóa cache theo lockfile và dùng multi-stage để bỏ compiler khỏi runtime. Gộp layer không đồng nghĩa image nhỏ nếu cache invalidation tệ; tôi đo cả clean/cached build, image size và cold start. Base nhỏ có thể khó debug hoặc thiếu thư viện; smoke/regression trên runtime thật và pin digest trước promote.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Image size so với build cache/time; runtime dependencies; phép đo clean/cached và smoke.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (git_workflow): Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert. Câu 2 (db_sync): Ví dụ đồng bộ DB; checkpoint/outbox/idempotency; sự kiện sai thứ tự và đối soát. Câu 3 (docker_build): Image size so với build cache/time; runtime dependencies; phép đo clean/cached và smoke. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho git_workflow, db_sync, docker_build. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (git_workflow) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-backend / en-j_000025-R_000314-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — git_workflow

Trong các dự án logistics đã qua, anh/chị thường áp dụng Git workflow như thế nào để phối hợp nhánh với nhóm?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `5753cb27303aeb9cfb88d68bf854c31de8a659cab981fa653fdb2a33e16dc3ad`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tạo feature branch ngắn, commit nhỏ, mở pull request và resolve conflict sau khi fetch nhánh đích.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phụ trách một feature branch ngắn, fetch/rebase trước review nếu nhánh chỉ mình dùng; nhánh dùng chung không rewrite lịch sử. Khi conflict, đọc ý nghĩa hai thay đổi với tác giả rồi chạy test cả hai luồng, không chọn ours/theirs toàn bộ. Main được bảo vệ bằng review/CI, release theo commit/tag; revert có kiểm thử là đường lui khi merge lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert.

#### Câu 2 — sql_nosql

Khi thiết kế hệ thống lưu trữ dữ liệu cho một ứng dụng có tải cao, anh/chị thường cân nhắc các yếu tố nào để chọn lựa giữa SQL và NoSQL Databases?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `c3028a215193f2b33d623144874f3b60db2799ecc54734a60c6cd6008f463544`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Databases hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chọn SQL khi cần quan hệ/transaction rõ, cân nhắc NoSQL khi access pattern và cấu trúc dữ liệu phù hợp.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: SQL/NoSQL theo yêu cầu; constraints/denormalization; tải, consistency và vận hành.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi bắt đầu từ invariant, access pattern, query ad-hoc và consistency chứ không từ tải cao đơn thuần. SQL thuận lợi cho transaction/constraints; document/key-value có thể hợp truy cập theo khóa nhưng denormalization cần quản lý đồng bộ. Tôi thử workload đại diện, đánh giá index, partition key, hot key, backup/failover và chi phí vận hành; không mặc định NoSQL tự mở rộng tốt hơn.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: SQL/NoSQL theo yêu cầu; constraints/denormalization; tải, consistency và vận hành.

#### Câu 3 — docker_prod

Khi tối ưu hóa hiệu năng và dung lượng image Docker cho dịch vụ backend, anh/chị thường áp dụng những chiến lược gì ở tầng production?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `1076f3678f7d82a97f5cc28174df5ff0025ea2095de6cbb01b2533b0a6a39461`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Docker hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng multi-stage, loại file thừa, pin dependency và kiểm tra image với cấu hình giống production.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Tách image/startup/runtime; hardening; size/performance/operability và test.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xác định bottleneck là image pull, startup hay runtime; dùng multi-stage, .dockerignore và cache layer để giảm phần không cần. Pin base/dependency, chạy non-root, cấp secret lúc chạy và đặt resource limits. Tôi đo size, cold start, RSS/latency dưới tải, kiểm tra health/SIGTERM và regression; image nhỏ nhất không nhất thiết là phương án vận hành tốt nhất.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Tách image/startup/runtime; hardening; size/performance/operability và test.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (git_workflow): Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert. Câu 2 (sql_nosql): SQL/NoSQL theo yêu cầu; constraints/denormalization; tải, consistency và vận hành. Câu 3 (docker_prod): Tách image/startup/runtime; hardening; size/performance/operability và test. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho git_workflow, sql_nosql, docker_prod. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (git_workflow) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-data / en-j_000029-R_007126-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — ab_finance

Bạn đã triển khai các dự án A/B Testing trong lĩnh vực FinTech như thế nào và đo lường kết quả ra sao?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `c3b7b0a9af2f82f70205366082e4357a6a69a755dd44d09238df80e7d9d51d33`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với A/B Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chia ngẫu nhiên người dùng, chọn metric chuyển đổi và so sánh hai nhóm sau khi thu đủ dữ liệu.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vai trò A/B cụ thể; randomization/power; effect/CI, SRM và guardrails.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong thử nghiệm FinTech giả lập, tôi phụ trách thiết kế A/B onboarding: random theo user, chốt conversion metric, minimum detectable effect và thời gian trước chạy. Tôi kiểm tra sample-ratio mismatch, báo effect size/CI, theo dõi fraud/error làm guardrail và không peek để dừng khi vừa có ý nghĩa. Chỉ rollout nếu chất lượng dữ liệu và guardrail đạt, không nhận đây là thử nghiệm thật trong CV.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vai trò A/B cụ thể; randomization/power; effect/CI, SRM và guardrails.

#### Câu 2 — excel_finance

Khi xử lý các tập dữ liệu lớn cần dùng Excel nâng cao cho báo cáo tài chính, bạn thường áp dụng các hàm hoặc công cụ nào để tối ưu hiệu suất?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `662140f9ce6237fc192fa2da553fb106a49b458092317675be67c4c79626a5e0`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Excel hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng Power Query chuẩn hóa dữ liệu, SUMIFS/XLOOKUP và PivotTable tổng hợp báo cáo tài chính.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Excel nâng cao cho tài chính; đối soát và lookup; performance không đánh đổi dữ liệu.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi nạp ledger bằng Power Query, chuẩn hóa ngày/currency và giữ bảng nguồn bất biến; dùng Data Model/pivot cho tổng hợp và tra cứu bằng khóa rõ. Tránh volatile formulas/toàn cột, đối soát tổng debit-credit và kiểm tra duplicate/missing keys. Tôi đo refresh/calculation time; chuyển aggregate sang SQL khi vượt khả năng Excel, không bỏ dòng để làm báo cáo nhanh.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Excel nâng cao cho tài chính; đối soát và lookup; performance không đánh đổi dữ liệu.

#### Câu 3 — stats_compute

Khi áp dụng các mô hình Statistics phức tạp, bạn cân nhắc những đánh đổi gì về thời gian tính toán và độ chính xác để đảm bảo hiệu quả vận hành?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `ce1654cf0c39e132af9234be0a0d3ca5d5cfb6e8229487ef7727086de4c7e65a`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Statistics hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chọn mô hình đơn giản làm baseline, so sánh độ chính xác và thời gian trước khi dùng mô hình phức tạp.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Baseline/holdout; độ chính xác và compute; uncertainty/calibration và SLA.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chốt loss và giới hạn thời gian, dùng mô hình đơn giản có calibration làm baseline; đánh giá mô hình phức tạp trên holdout đúng đơn vị/thời gian. Nếu dùng sampling/approximation, tôi báo sai số và kiểm tra ổn định qua seed. So sánh uncertainty, compute và khả năng giải thích, chọn phương án đáp ứng SLA chứ không chỉ accuracy cao trên train.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Baseline/holdout; độ chính xác và compute; uncertainty/calibration và SLA.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (ab_finance): Vai trò A/B cụ thể; randomization/power; effect/CI, SRM và guardrails. Câu 2 (excel_finance): Excel nâng cao cho tài chính; đối soát và lookup; performance không đánh đổi dữ liệu. Câu 3 (stats_compute): Baseline/holdout; độ chính xác và compute; uncertainty/calibration và SLA. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho ab_finance, excel_finance, stats_compute. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (ab_finance) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-data / en-j_000029-R_003274-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — ab_finance

Bạn đã áp dụng A/B Testing như thế nào trong các dự án tại công ty FinTech trước đây?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `43814a4f798367cdd1f00f4ad773be120169aea2f96b9cc0af7ed557b1ffe86b`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với A/B Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chia ngẫu nhiên người dùng, chọn metric chuyển đổi và so sánh hai nhóm sau khi thu đủ dữ liệu.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vai trò A/B cụ thể; randomization/power; effect/CI, SRM và guardrails.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong thử nghiệm FinTech giả lập, tôi phụ trách thiết kế A/B onboarding: random theo user, chốt conversion metric, minimum detectable effect và thời gian trước chạy. Tôi kiểm tra sample-ratio mismatch, báo effect size/CI, theo dõi fraud/error làm guardrail và không peek để dừng khi vừa có ý nghĩa. Chỉ rollout nếu chất lượng dữ liệu và guardrail đạt, không nhận đây là thử nghiệm thật trong CV.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vai trò A/B cụ thể; randomization/power; effect/CI, SRM và guardrails.

#### Câu 2 — small_sample

Bạn thường áp dụng các phương pháp Statistics nào để kiểm định giả thuyết khi quy mô dữ liệu nhỏ?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `8bff71e93dbf902e64933867f920815b97cc8652b6d44ee62452a092f4e3a1c5`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Statistics hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi kiểm tra phân phối, báo thống kê mô tả và dùng kiểm định phù hợp loại dữ liệu thay vì mặc định mẫu nào cũng dùng z-test.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Kiểm định theo dữ liệu/mẫu; assumptions; effect/CI và thiếu power.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xác định giả thuyết, independence và loại dữ liệu; mẫu nhỏ nhị phân có thể dùng Fisher exact, dữ liệu ghép cặp chọn paired test thích hợp. Với trung bình, kiểm tra giả định t hoặc dùng permutation/ước lượng CI có nêu giới hạn; không coi bootstrap là thuốc chữa mọi mẫu nhỏ. Báo effect size, power thấp và kết quả chưa đủ bằng chứng thay vì kết luận không có tác động.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Kiểm định theo dữ liệu/mẫu; assumptions; effect/CI và thiếu power.

#### Câu 3 — excel_limit

Khi xử lý bộ dữ liệu lớn với Excel vượt quá giới hạn hàng, bạn tối ưu hóa công thức hoặc thiết kế mô hình báo cáo như thế nào để đảm bảo hiệu năng?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `ec5f8b14f33dd2c709c56bed3d2c7d055de0199f365e0524db75ce86e21a7f84`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Excel hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi không ép dữ liệu vượt giới hạn hàng vào worksheet; dùng Power Query/Data Model hoặc tổng hợp ở SQL rồi đưa kết quả về Excel.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Giới hạn worksheet; query push-down/Data Model; đối soát và hiệu năng.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ dữ liệu lớn ở SQL/Parquet, push-down filter/aggregate qua Power Query và dùng Data Model cho pivot khi phù hợp. Worksheet chỉ chứa phần tóm tắt trong giới hạn, không chia sheet tùy tiện làm mất join. Tôi kiểm tra unique keys và tổng với nguồn, giảm volatile formulas, đo refresh/RAM và công bố kỳ dữ liệu; không tăng giới hạn hàng bằng cấu hình giả.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Giới hạn worksheet; query push-down/Data Model; đối soát và hiệu năng.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (ab_finance): Vai trò A/B cụ thể; randomization/power; effect/CI, SRM và guardrails. Câu 2 (small_sample): Kiểm định theo dữ liệu/mẫu; assumptions; effect/CI và thiếu power. Câu 3 (excel_limit): Giới hạn worksheet; query push-down/Data Model; đối soát và hiệu năng. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho ab_finance, small_sample, excel_limit. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (ab_finance) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-data / en-j_000029-R_003594-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — ab_logistics

Trong các dự án logistics đã qua, bạn đã thực hiện A/B Testing như thế nào và kết quả cụ thể ra sao?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `bcab8cfeb7866029bdbc017562172169db42f4f82108c8ab38928f51a5164d4e`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với A/B Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chọn hai phương án vận hành, chia nhóm theo đơn vị phù hợp và so sánh tỷ lệ giao đúng hẹn.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: A/B logistics cụ thể; interference/clustering; outcome/guardrail và không bịa số kết quả.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập logistics, tôi phụ trách thử cách phân tuyến; random theo depot/ngày để giảm nhiễu giữa tài xế, định nghĩa on-time rate và chi phí/chuyến trước chạy. Đối soát phân nhóm, tính effect/CI có xét clustering và mùa vụ; chỉ đề xuất rollout khi guardrail chi phí không xấu. Không nêu số tăng giả như kết quả thật; cần dữ liệu thử nghiệm để tính kết quả cụ thể.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: A/B logistics cụ thể; interference/clustering; outcome/guardrail và không bịa số kết quả.

#### Câu 2 — excel_quality

Bạn thường dùng công cụ hoặc hàm nào trên Excel để xử lý và kiểm tra dữ liệu khi khối lượng lớn?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `30cdcb47696dfa9884360a11ea4c9a8b1161eecabf7ab9a4fce6b05f145a91b3`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Excel hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng Power Query kiểm tra kiểu, trùng và thiếu; pivot/lookup để đối soát tổng, hạn chế công thức volatile.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ raw data riêng, dùng Power Query kiểm tra schema, missing/duplicate keys và nhập số/ngày đúng kiểu; báo lỗi thay vì tự thay tất cả bằng 0. Pivot/Data Model tổng hợp, đối soát count/tổng với nguồn và fixture tính tay. Hạn chế volatile formulas/toàn cột, đo refresh/RAM và kiểm tra link nguồn lỗi, phân quyền file trước chia sẻ báo cáo.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh.

#### Câu 3 — stats_noise

Khi áp dụng các mô hình Statistics cho dữ liệu phức tạp, bạn xử lý các đánh đổi về độ chính xác và nhiễu dữ liệu như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `0ed48e6dc1b302518fe523febb0923f01fc2f064801761ebf4eac1959b889aa4`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Statistics hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi kiểm tra dữ liệu thiếu và ngoại lệ, dùng baseline đơn giản và so sánh trên dữ liệu giữ lại.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Noise/outlier; bias-variance/robustness; leakage và kiểm chứng độc lập.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi phân biệt outlier thật với lỗi nhập, tách holdout trước biến đổi và fit preprocessing chỉ trên train. Cân nhắc robust estimator/regularization để giảm variance, nhưng báo bias và kiểm tra nhóm thiểu số. Tôi so sánh loss/CI qua thời kỳ hoặc seed, kiểm tra leakage và sensitivity; không xóa ngoại lệ chỉ vì metric tốt hơn.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Noise/outlier; bias-variance/robustness; leakage và kiểm chứng độc lập.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (ab_logistics): A/B logistics cụ thể; interference/clustering; outcome/guardrail và không bịa số kết quả. Câu 2 (excel_quality): Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh. Câu 3 (stats_noise): Noise/outlier; bias-variance/robustness; leakage và kiểm chứng độc lập. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho ab_logistics, excel_quality, stats_noise. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (ab_logistics) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-data / en-j_000029-R_009863-hard-neighbor

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — ab_health

Trong dự án healthcare trước đây, bạn đã áp dụng A/B Testing như thế nào để đo lường hiệu quả và kết quả cụ thể đạt được là gì?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `8ac5c9439bfa332702864a0ca91353a04322fd3fbc6fea02dbfa439988b53371`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với A/B Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chỉ thử thay đổi giao diện/quy trình không ảnh hưởng điều trị, chia nhóm và theo dõi kết quả cùng chỉ số an toàn.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Bối cảnh healthcare/an toàn; randomization/metric; CI và không bịa hiệu quả lâm sàng.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập healthcare, tôi thử thông báo nhắc lịch chứ không phân bổ điều trị: cần phê duyệt và bảo vệ dữ liệu, random theo đơn vị tránh contamination. Chốt attendance rate và guardrail hủy/complaint, kiểm tra SRM và báo effect/CI với cỡ mẫu. Không suy kết quả lâm sàng hay bịa mức cải thiện; dừng khi có rủi ro, kiểm chứng dữ liệu trước rollout.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Bối cảnh healthcare/an toàn; randomization/metric; CI và không bịa hiệu quả lâm sàng.

#### Câu 2 — tableau_stats

Bạn thường tiếp cận việc xây dựng dashboard trên Tableau và áp dụng các mô hình Statistics ra sao khi xử lý dữ liệu mới?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `733f2a9c9d75d6d54fc1b8e02ece9639e46ea6aaad0a2e5b103f6b38d96e6016`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Statistics, Tableau hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi kiểm tra schema và dữ liệu thiếu, tạo dashboard Tableau với filter rõ rồi so sánh phân bố theo nhóm.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Dữ liệu mới/Tableau; grain/freshness; thống kê và kiểm tra filter/aggregate.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chốt đơn vị quan sát và định nghĩa metric, profile thiếu/trùng và phân phối trước khi tạo Tableau dashboard. Chọn live/extract theo freshness, tính metric ở đúng grain để JOIN không nhân bản; biểu đồ kèm mẫu số/CI khi ước lượng. Tôi đối soát aggregate bằng SQL và kiểm tra filter/context, không chọn mô hình thống kê chỉ vì dashboard có sẵn chart.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Dữ liệu mới/Tableau; grain/freshness; thống kê và kiểm tra filter/aggregate.

#### Câu 3 — excel_quality

Khi làm việc với các tập dữ liệu lớn trên Excel, bạn tối ưu hiệu năng tính toán và xử lý các lỗi phát sinh như thế nào để đảm bảo báo cáo luôn chính xác?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `e4ca7f4852f36259bdf8e1447c5d70b04464c485c24076710a5d206eaebe8f75`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Excel hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng Power Query kiểm tra kiểu, trùng và thiếu; pivot/lookup để đối soát tổng, hạn chế công thức volatile.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ raw data riêng, dùng Power Query kiểm tra schema, missing/duplicate keys và nhập số/ngày đúng kiểu; báo lỗi thay vì tự thay tất cả bằng 0. Pivot/Data Model tổng hợp, đối soát count/tổng với nguồn và fixture tính tay. Hạn chế volatile formulas/toàn cột, đo refresh/RAM và kiểm tra link nguồn lỗi, phân quyền file trước chia sẻ báo cáo.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (ab_health): Bối cảnh healthcare/an toàn; randomization/metric; CI và không bịa hiệu quả lâm sàng. Câu 2 (tableau_stats): Dữ liệu mới/Tableau; grain/freshness; thống kê và kiểm tra filter/aggregate. Câu 3 (excel_quality): Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho ab_health, tableau_stats, excel_quality. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (ab_health) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-data / en-j_000029-R_007869-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — ab_health

Bạn đã trực tiếp thiết kế và thực hiện các thử nghiệm A/B Testing như thế nào trong các dự án chăm sóc sức khỏe trước đây?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `40c3d371f3af6e96ed462e41b4605fd653a97c3017fbe14ba33f8940a9392039`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với A/B Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi chỉ thử thay đổi giao diện/quy trình không ảnh hưởng điều trị, chia nhóm và theo dõi kết quả cùng chỉ số an toàn.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Bối cảnh healthcare/an toàn; randomization/metric; CI và không bịa hiệu quả lâm sàng.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập healthcare, tôi thử thông báo nhắc lịch chứ không phân bổ điều trị: cần phê duyệt và bảo vệ dữ liệu, random theo đơn vị tránh contamination. Chốt attendance rate và guardrail hủy/complaint, kiểm tra SRM và báo effect/CI với cỡ mẫu. Không suy kết quả lâm sàng hay bịa mức cải thiện; dừng khi có rủi ro, kiểm chứng dữ liệu trước rollout.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Bối cảnh healthcare/an toàn; randomization/metric; CI và không bịa hiệu quả lâm sàng.

#### Câu 2 — health_data

Nếu phải xử lý các tập dữ liệu lớn bằng SQL và trực quan hóa trên Tableau cho các bên liên quan trong ngành y tế, bạn sẽ tiếp cận các công cụ này ra sao?

Nguồn: rep 2, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `3389cc2e5fea61025e98edf9b4d9f5ca253add701e459611bc535be39bd620e0`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Tableau, SQL hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng SQL tổng hợp dữ liệu đã ẩn danh và dựng Tableau dashboard có filter theo kỳ, đối soát với bảng nguồn.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: SQL/Tableau healthcare; privacy/access và grain; đối soát/freshness, không chẩn đoán.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xác nhận mục đích/quyền truy cập, tối thiểu hóa dữ liệu bệnh nhân và tổng hợp SQL ở grain đã thống nhất. Dùng query plan/index, kiểm tra JOIN trùng và timezone; Tableau chỉ hiển thị aggregate với row-level access phù hợp, hạn chế nhóm quá nhỏ. Tôi đối soát tổng và filter bằng fixture, ghi freshness/giới hạn; không dùng dashboard để kết luận chẩn đoán.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: SQL/Tableau healthcare; privacy/access và grain; đối soát/freshness, không chẩn đoán.

#### Câu 3 — excel_quality

Khi xử lý các tập dữ liệu lớn bằng Excel cho các báo cáo quan trọng, bạn áp dụng những phương pháp tối ưu hóa nào để đảm bảo tính chính xác và hiệu suất?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `9fca85e31fa80d072b281a1401f53afa2d76bd1e44315232b94e295234f48924`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Excel hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng Power Query kiểm tra kiểu, trùng và thiếu; pivot/lookup để đối soát tổng, hạn chế công thức volatile.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ raw data riêng, dùng Power Query kiểm tra schema, missing/duplicate keys và nhập số/ngày đúng kiểu; báo lỗi thay vì tự thay tất cả bằng 0. Pivot/Data Model tổng hợp, đối soát count/tổng với nguồn và fixture tính tay. Hạn chế volatile formulas/toàn cột, đo refresh/RAM và kiểm tra link nguồn lỗi, phân quyền file trước chia sẻ báo cáo.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (ab_health): Bối cảnh healthcare/an toàn; randomization/metric; CI và không bịa hiệu quả lâm sàng. Câu 2 (health_data): SQL/Tableau healthcare; privacy/access và grain; đối soát/freshness, không chẩn đoán. Câu 3 (excel_quality): Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho ab_health, health_data, excel_quality. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (ab_health) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-software / en-j_000033-R_008146-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — oop_retail

Trong các dự án retail trước đây, bạn đã áp dụng nguyên tắc OOP như thế nào để tổ chức các module phần mềm?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `c61da1b2ae14ddccf97e3d6c40d91f87dfb37f045dce56cdcf6972ceb0cb2d62`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách sản phẩm, giỏ hàng và chính sách giá thành các thành phần riêng, tránh class xử lý mọi việc.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Ví dụ retail/e-commerce; SRP/policy/invariant; test biên và composition.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập bán lẻ, tôi phụ trách PricingPolicy và Cart: invariant giá/số lượng ở domain, repository tách persistence, discount qua interface/composition. Tôi test biên giá âm, làm tròn và hai policy thay thế được; integration test kiểm tra lưu/đọc giữ tổng đúng. Tôi tránh cây kế thừa theo mọi loại sản phẩm vì policy có thể kết hợp độc lập.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Ví dụ retail/e-commerce; SRP/policy/invariant; test biên và composition.

#### Câu 2 — software_delivery

Bạn từng đảm nhận vai trò và thực hiện những nhiệm vụ cụ thể nào liên quan đến phát triển phần mềm trong các hệ thống trước?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `4e7936a990d41f6fa9d2ff17417da0b28adedf34f8b51b9c5b9d42cd9afc1365`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Kinh nghiệm liên quan hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập, tôi phụ trách một API cùng test và tài liệu; trao đổi payload trước khi nối với giao diện.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Vai trò/nhiệm vụ cụ thể; phối hợp/bàn giao; test, review và giới hạn lời khai.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập xử lý đơn hàng, tôi nhận phần validate API và transaction, chia task cùng frontend bằng contract rõ. Tôi thêm test lỗi quyền/input, migration có rollback và log không lộ PII, mở PR để review rồi hỗ trợ smoke staging. Bàn giao gồm schema/mã lỗi và runbook ngắn; không nhận phần việc của team hoặc coi đây là lịch sử làm việc thật.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Vai trò/nhiệm vụ cụ thể; phối hợp/bàn giao; test, review và giới hạn lời khai.

#### Câu 3 — python_native

Khi xử lý các bài toán hiệu năng cao với Python, bạn thường đánh đổi giữa việc dùng thư viện C-extension và tối ưu hóa cấu trúc code như thế nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `04e7b47f33f03cd73c610a7022dc196ddc981bcd4b3c000b41ad5caa77bb91dd`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Python hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi profile Python, thử thuật toán và thư viện sẵn có trước khi viết C-extension cho phần CPU nặng.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Profile/thuật toán trước native; GIL/portability/safety; correctness và CPU-memory benchmark.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng profiler xác định hot loop CPU, tối ưu thuật toán/vectorization trước rồi mới benchmark C-extension. Native code có thể giảm interpreter overhead nhưng tăng chi phí build, memory safety và portability; GIL chỉ được giải phóng nếu implementation làm đúng. Tôi kiểm tra output/edge cases, RSS và deployment matrix trên cùng workload; không dùng native cho bottleneck I/O không hưởng lợi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Profile/thuật toán trước native; GIL/portability/safety; correctness và CPU-memory benchmark.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (oop_retail): Ví dụ retail/e-commerce; SRP/policy/invariant; test biên và composition. Câu 2 (software_delivery): Vai trò/nhiệm vụ cụ thể; phối hợp/bàn giao; test, review và giới hạn lời khai. Câu 3 (python_native): Profile/thuật toán trước native; GIL/portability/safety; correctness và CPU-memory benchmark. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho oop_retail, software_delivery, python_native. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (oop_retail) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-software / en-j_000033-R_001893-match

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — oop_retail

Trong các hệ thống E-commerce bạn từng tham gia, bạn đã áp dụng nguyên tắc OOP như thế nào để thiết kế các module cốt lõi?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `3ba6518f677dc23bbf118a11311fd7fc1c8d7dab8a83a50074c407e8e8264cf6`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách sản phẩm, giỏ hàng và chính sách giá thành các thành phần riêng, tránh class xử lý mọi việc.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Ví dụ retail/e-commerce; SRP/policy/invariant; test biên và composition.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập bán lẻ, tôi phụ trách PricingPolicy và Cart: invariant giá/số lượng ở domain, repository tách persistence, discount qua interface/composition. Tôi test biên giá âm, làm tròn và hai policy thay thế được; integration test kiểm tra lưu/đọc giữ tổng đúng. Tôi tránh cây kế thừa theo mọi loại sản phẩm vì policy có thể kết hợp độc lập.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Ví dụ retail/e-commerce; SRP/policy/invariant; test biên và composition.

#### Câu 2 — git_review

Khi làm việc nhóm với Git, bạn thường xử lý các xung đột mã nguồn phức tạp và quy trình review như thế nào để đảm bảo tiến độ?

Nguồn: rep 1, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `166302bbbd2760dc8046f33be75b163b437253706f1673bc2c07891e9d9f0a78`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi fetch nhánh đích, giải conflict cùng tác giả, chia PR nhỏ và chạy test trước khi xin review.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Semantic conflict; review/CI; tiến độ bằng tách scope thay vì nới chất lượng.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ PR theo một mục tiêu, xác định owner vùng conflict và đọc cả hai ý định trước resolve. Không force-push lịch sử dùng chung; sau resolve chạy regression liên quan và kiểm tra diff không bỏ thay đổi. Reviewer kiểm tra contract/migration/rủi ro, CI là gate; nếu tiến độ căng thì tách phần độc lập hoặc feature flag, không bỏ review để merge cho nhanh.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Semantic conflict; review/CI; tiến độ bằng tách scope thay vì nới chất lượng.

#### Câu 3 — python_scale

Với các ứng dụng Python xử lý tải lớn, bạn đánh giá các đánh đổi về hiệu năng và quản lý bộ nhớ như thế nào khi mở rộng hệ thống?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `1a10fa14b2da8afd2a8a50db0f50de34461cab06590f8e847313a7353b144635`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Python hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi đo CPU/RAM, dùng generator/chunking cho dữ liệu lớn và chọn concurrency theo phần việc CPU hay I/O.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Python CPU/I-O; memory/concurrency; backpressure và load/cancel tests.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi profile request và peak RSS theo concurrency, stream/chunk dữ liệu để tránh copy toàn bộ. Async/thread hợp I/O chờ, process có chi phí serialization/RAM cho CPU-bound; mỗi worker có pool hữu hạn và backpressure. Tôi load-test latency/throughput/RSS, kiểm tra timeout/cancel và output, không tăng worker vô hạn hoặc coi GIL là nguyên nhân mọi lần chậm.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Python CPU/I-O; memory/concurrency; backpressure và load/cancel tests.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (oop_retail): Ví dụ retail/e-commerce; SRP/policy/invariant; test biên và composition. Câu 2 (git_review): Semantic conflict; review/CI; tiến độ bằng tách scope thay vì nới chất lượng. Câu 3 (python_scale): Python CPU/I-O; memory/concurrency; backpressure và load/cancel tests. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho oop_retail, git_review, python_scale. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (oop_retail) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-software / en-j_000033-R_007503-hard-neighbor

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — oop_travel

Trong các dự án backend tại công ty du lịch vừa qua, bạn đã áp dụng các nguyên lý OOP cụ thể như thế nào để thiết kế mô hình dữ liệu?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `97f85c9f36f3439db3d6903897510ea99dcd6c72e23cbbeedc3ffc5cc7d3e55c`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách Booking, chính sách giá và repository; trạng thái đặt chỗ được thay đổi qua phương thức kiểm tra điều kiện.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: OOP travel cụ thể; invariant/interface; kiểm thử transition và tách persistence.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập du lịch, tôi phụ trách Booking giữ invariant ngày/khách và transition hợp lệ, PricingPolicy thay qua composition, repository tách SQL. Tôi test hủy sau xác nhận, trùng booking và provider timeout bằng stub, thêm integration test transaction. Mô hình domain không bê nguyên bảng DB vào superclass; ví dụ này không xác nhận đã làm hệ thống thật nêu trong câu hỏi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: OOP travel cụ thể; invariant/interface; kiểm thử transition và tách persistence.

#### Câu 2 — git_unit_tests

Khi làm việc nhóm với Git và Unit Testing, bạn thường xử lý các xung đột mã nguồn phức tạp và đảm bảo độ bao phủ test ra sao?

Nguồn: rep 2, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `b8e578e8fad01a18db3fefc18edcdd833a09dd010a551dfe5464d2b9b737d36a`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Git, Unit Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giải conflict theo logic của hai nhánh và chạy unit tests cho các hàm bị sửa, không chỉ nhìn phần trăm coverage.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Git conflict theo behavior; unit assertions/coverage; mock boundary và regression.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dựng reproduction cho behavior hai PR, thống nhất với tác giả rồi resolve và thêm test giữ cả hai yêu cầu. Review assertion/edge cases cùng branch coverage của phần thay đổi; mock chỉ ở boundary, không mock chính hàm đang kiểm tra. CI chạy suite liên quan và full regression trước merge; coverage cao không đảm bảo semantic conflict đã được giải đúng.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Git conflict theo behavior; unit assertions/coverage; mock boundary và regression.

#### Câu 3 — python_prod

Khi xây dựng hệ thống bằng Python chịu tải cao, bạn áp dụng các chiến lược tối ưu hiệu năng và quản lý bộ nhớ nào cho production?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `f1091033bcc9a83a7ce0e65bb29bc2a82381ae87d26ef6058e5a7556b23acd3b`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Python hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi profile CPU/memory, giới hạn worker và stream dữ liệu thay vì giữ toàn bộ trong RAM.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Python bottleneck; memory/pool/backpressure; tải, lỗi dependency và correctness.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xác định CPU, DB hay network bottleneck bằng trace/profiler; tối ưu thuật toán, batch hữu hạn và streaming trước scale. Giới hạn pool/queue, timeout/cancel và cache TTL để tránh bùng RSS; process cho CPU chỉ sau đo serialization cost. Load-test p95/p99, error rate và memory sau warm-up, kiểm tra correctness và phục hồi khi dependency chậm trước rollout.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Python bottleneck; memory/pool/backpressure; tải, lỗi dependency và correctness.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (oop_travel): OOP travel cụ thể; invariant/interface; kiểm thử transition và tách persistence. Câu 2 (git_unit_tests): Git conflict theo behavior; unit assertions/coverage; mock boundary và regression. Câu 3 (python_prod): Python bottleneck; memory/pool/backpressure; tải, lỗi dependency và correctness. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho oop_travel, git_unit_tests, python_prod. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (oop_travel) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-software / en-j_000033-R_001385-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — oop_travel

Trong hệ thống backend du lịch của bạn, nguyên tắc OOP nào đã được áp dụng rõ nhất để thiết kế các module nghiệp vụ?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `38a5ea81cf1fc12678627f6c91c0bbf16194c8732b3e7233ba5ac565ee9a14de`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách Booking, chính sách giá và repository; trạng thái đặt chỗ được thay đổi qua phương thức kiểm tra điều kiện.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: OOP travel cụ thể; invariant/interface; kiểm thử transition và tách persistence.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập du lịch, tôi phụ trách Booking giữ invariant ngày/khách và transition hợp lệ, PricingPolicy thay qua composition, repository tách SQL. Tôi test hủy sau xác nhận, trùng booking và provider timeout bằng stub, thêm integration test transaction. Mô hình domain không bê nguyên bảng DB vào superclass; ví dụ này không xác nhận đã làm hệ thống thật nêu trong câu hỏi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: OOP travel cụ thể; invariant/interface; kiểm thử transition và tách persistence.

#### Câu 2 — python_git

Khi làm việc với Python và Git trong các dự án trước đây, bạn xử lý việc đồng bộ nhánh và quản lý phiên bản mã nguồn cho nhóm như thế nào?

Nguồn: rep 3, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `ab7151b20247d490c4a611324e0dbb8c72a9d016787a15c273a5d6eaf0002091`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Python, Git hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng branch ngắn, pull/fetch trước review, pin dependency Python và tạo tag khi phát hành.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Python/Git versioning; lock/artifact/migration; review, secret và rollback.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách thay đổi Python thành commit nhỏ kèm tests, fetch/rebase nhánh cá nhân trước PR và resolve conflict với owner. Dependency khóa theo phiên bản, migration/schema compatibility ghi trong PR, artifact gắn commit/tag để biết code đang chạy. CI test/lint bắt buộc, không commit .env; rollback bằng artifact trước hoặc revert, không rewrite main để chữa deployment lỗi.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Python/Git versioning; lock/artifact/migration; review, secret và rollback.

#### Câu 3 — test_ci

Khi viết Unit Testing cho các hệ thống tải cao, bạn đánh đổi điều gì giữa độ bao phủ code và thời gian chạy CI/CD?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `aae54132fc2ffc0598d141eecaa6d952484807e2f10e316e06a9dcbe348c0c1b`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Unit Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi giữ unit tests nhanh ở mỗi PR, kiểm tra nhánh quan trọng và chạy suite dài riêng trước release.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Unit scope/assertion; coverage-runtime tradeoff; risk-based gates và không làm đẹp mẫu số.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi ưu tiên assertion theo rủi ro và branch thay đổi, bổ sung property/edge tests cho core logic; không chạy load test trong unit test. Cache/shard suite có kiểm soát, critical integration vẫn là gate và suite dài có lịch rõ. Tôi đo runtime/flaky/mutation hoặc defect detection khi có, review test trùng; không giảm coverage bằng loại các file khó khỏi mẫu số.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Unit scope/assertion; coverage-runtime tradeoff; risk-based gates và không làm đẹp mẫu số.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (oop_travel): OOP travel cụ thể; invariant/interface; kiểm thử transition và tách persistence. Câu 2 (python_git): Python/Git versioning; lock/artifact/migration; review, secret và rollback. Câu 3 (test_ci): Unit scope/assertion; coverage-runtime tradeoff; risk-based gates và không làm đẹp mẫu số. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho oop_travel, python_git, test_ci. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (oop_travel) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

## en-software / en-j_000033-R_004286-mismatch

- [x] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.

#### Câu 1 — python_travel

Trong các dự án phát triển phần mềm du lịch gần đây, bạn đã áp dụng Python để giải quyết bài toán cụ thể nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `6d6ad9623998f6c4ee0671460212919ded6a26bb745d0329b01e817363c041b5`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Python hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập du lịch, tôi dùng Python đọc lịch trình, kiểm tra ngày và tổng hợp dữ liệu đặt chỗ cho báo cáo.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Nhiệm vụ Python cụ thể; schema/idempotency; fixture và đối soát booking.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Trong bài tập giả lập, tôi phụ trách Python đồng bộ booking từ API: validate schema/timezone, deduplicate theo booking id/version và ghi transaction theo batch hữu hạn. Tôi dùng fixture lỗi mạng, duplicate và sai ngày để kiểm tra checkpoint/retry không làm mất/trùng booking; đối soát count và trạng thái cuối. Không khẳng định đây là thành tích thực tế của ứng viên.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Nhiệm vụ Python cụ thể; schema/idempotency; fixture và đối soát booking.

#### Câu 2 — oop_test_git

Bạn thường áp dụng các nguyên tắc OOP và viết Unit Testing như thế nào để đảm bảo chất lượng code trong quá trình quản lý mã nguồn qua Git?

Nguồn: rep 2, llm; grounded=fail, relevant=pass, practical=pass, no_hallucination=fail.
Question SHA-256: `11e651c90668b06ed0bdb7b9f790ca11149d742257c8b1e94076119f0746dbcd`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với OOP, Git, Unit Testing hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách logic khỏi I/O, unit-test service và dùng PR/CI để kiểm tra thay đổi trước merge.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: OOP boundaries; unit/contract assertions; Git review/CI và regression.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi tách policy khỏi repository bằng interface nhỏ, unit-test invariant/nhánh lỗi qua stub ở I/O boundary và contract-test implementation thật. Git PR chứa code/test cùng mục tiêu; sau resolve conflict chạy cả case mới và regression. Tôi review test có fail khi behavior sai, không chỉ coverage hay mock trả giá trị mong muốn; tag artifact và giữ đường revert.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: OOP boundaries; unit/contract assertions; Git review/CI và regression.

#### Câu 3 — docker_prod

Khi tối ưu hóa hiệu năng và dung lượng image Docker cho ứng dụng production, bạn thường cân nhắc những yếu tố nào?

Nguồn: rep 1, llm; grounded=pass, relevant=pass, practical=pass, no_hallucination=pass.
Question SHA-256: `46eeb4fa1e6d186d01b6e164e45ee5115cbb549a4a33c6371ed20d639a4a3462`.

**Đáp án mức 1/5 (đề xuất):** Tôi chưa mô tả được cách làm với Docker hoặc ví dụ kiểm chứng cho câu hỏi này.

Nhận xét: Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.

**Đáp án mức 3/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi dùng multi-stage, loại file thừa, pin dependency và kiểm tra image với cấu hình giống production.

Nhận xét: Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: Tách image/startup/runtime; hardening; size/performance/operability và test.

**Đáp án mức 5/5 (đề xuất):** [Bài tập giả lập, không phải lời khai/bằng chứng CV] Tôi xác định bottleneck là image pull, startup hay runtime; dùng multi-stage, .dockerignore và cache layer để giảm phần không cần. Pin base/dependency, chạy non-root, cấp secret lúc chạy và đặt resource limits. Tôi đo size, cold start, RSS/latency dưới tải, kiểm tra health/SIGTERM và regression; image nhỏ nhất không nhất thiết là phương án vận hành tốt nhất.

Nhận xét: Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: Tách image/startup/runtime; hardening; size/performance/operability và test.

**HR — tiếp tục:** Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, Câu 1 (python_travel): Nhiệm vụ Python cụ thể; schema/idempotency; fixture và đối soát booking. Câu 2 (oop_test_git): OOP boundaries; unit/contract assertions; Git review/CI và regression. Câu 3 (docker_prod): Tách image/startup/runtime; hardening; size/performance/operability và test. Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.

**HR — chưa đạt:** Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho python_travel, oop_test_git, docker_prod. Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.

**HR — chờ bổ sung:** Bài tập giả lập: mới có câu 1 (python_travel) ở mức 3; câu 2 và 3 chưa chấm. Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0.

Sau khi duyệt: chỉnh dữ liệu ở workflow_v3_followup.json nếu cần; đổi status thành approved, điền reviewer và reviewed_on theo ngày duyệt thật. Tick Markdown không tự sửa JSON.
