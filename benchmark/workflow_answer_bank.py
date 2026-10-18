"""Explicit interview-intent fixtures, not keyword routing or real candidate testimony."""
from __future__ import annotations

# Each entry contains an actual basic reply, a detailed hypothetical reply and
# observable checks for reviewing the proposed maximum score. No measured project
# outcomes or production employment are inferred from the associated CV.
ANSWERS: dict[str, tuple[str, str, str]] = {
    "js_tests": (
        "Tôi dùng JavaScript viết bước đăng nhập, thao tác form và assert thông báo; chạy lại bộ test sau khi sửa giao diện.",
        "Tôi phụ trách fixture kiểm thử đăng nhập: tách page object và dữ liệu khỏi test, dùng locator ổn định, chờ điều kiện thay vì sleep. Tôi kiểm tra cả sai mật khẩu và request lỗi, reset tài khoản giữa test, lưu trace khi fail. Chạy lặp cùng dữ liệu để phân biệt flaky với lỗi chức năng; không tăng retry để che lỗi.",
        "Kiến trúc test; đồng bộ bất đồng bộ và dữ liệu; assert nhánh lỗi và kiểm tra flaky."),
    "postgres_jquery": (
        "Tôi xem truy vấn chậm, thêm index cho điều kiện lọc và giảm số lần cập nhật DOM bằng jQuery.",
        "Tôi tách hai tầng: dùng EXPLAIN ANALYZE và log truy vấn PostgreSQL để phát hiện scan/N+1; thử index trên bản sao dữ liệu. Với jQuery, gom cập nhật DOM, dùng event delegation và debounce request tìm kiếm. Tôi đối chiếu kết quả truy vấn, p95 API và thời gian render riêng; không quy mọi lỗi giao diện cho database.",
        "Tách bottleneck database/DOM; EXPLAIN và index; jQuery batching/delegation; kiểm tra đúng dữ liệu."),
    "java_capacity": (
        "Tôi theo dõi thời gian API và log lỗi, cấu hình connection pool rồi chạy thử với nhiều request.",
        "Tôi phụ trách endpoint đọc nhiều: đặt timeout và giới hạn thread/connection pool, kiểm tra cache có TTL và backpressure. Load test theo tải tăng dần; theo dõi p95/p99, error rate, queue, GC và query latency để định vị bottleneck. Tôi giữ correctness test và rollback cấu hình nếu throughput tăng nhưng lỗi hoặc latency đuôi xấu đi.",
        "Giới hạn tài nguyên/backpressure; quan sát Java và DB; kiểm tra tải và đánh đổi latency/lỗi."),
    "hibernate_queries": (
        "Tôi bật log SQL của Hibernate, tìm query lặp rồi thử fetch join và index trên PostgreSQL.",
        "Tôi kiểm tra SQL thực do Hibernate sinh và số query mỗi request, dùng EXPLAIN ANALYZE để tách N+1 khỏi thiếu index. Tôi thử projection/batch fetching hoặc fetch join đúng quan hệ; không join-fetch collection cùng phân trang tùy tiện. So sánh query count, p95 và bộ nhớ, kiểm tra số bản ghi/phân trang trước khi đưa vào staging.",
        "SQL do ORM sinh; N+1; pagination và fetch strategy; đo hiệu năng lẫn correctness."),
    "orm_sql": (
        "Tôi dùng Hibernate cho CRUD, còn báo cáo phức tạp sẽ thử SQL viết tay.",
        "Tôi giữ ORM cho nghiệp vụ CRUD cần mapping/transaction nhất quán, dùng projection hoặc native SQL cho truy vấn đã chứng minh là bottleneck. SQL tay cho quyền kiểm soát plan nhưng tăng coupling schema và chi phí bảo trì. Tôi đóng gói sau repository, kiểm tra injection/transaction và so sánh plan, p95, kết quả trên cùng workload trước khi chọn.",
        "ORM so với SQL tay; chi phí bảo trì/schema; transaction và benchmark cùng workload."),
    "java_web_stack": (
        "Tôi kiểm tra query PostgreSQL, API Java và request AJAX của jQuery theo từng màn hình.",
        "Với bài toán chi phí, tôi trace màn hình → AJAX → controller Spring/Struts → PostgreSQL. Tôi kiểm tra pagination/index và quyền truy cập ở server, cache theo phạm vi người dùng; jQuery gom DOM update, hủy request cũ. Tôi dùng contract test cho response và đối soát tổng tiền, đo thời gian DB/API/render riêng trước khi tối ưu.",
        "Liên kết Java framework/DB/jQuery; kiểm tra quyền và số tiền; đo từng tầng."),
    "java_gc_architecture": (
        "Tôi theo dõi heap và thời gian GC trước, rồi mới cân nhắc tách dịch vụ khi tải tăng.",
        "Tôi dùng GC log, allocation profile và load test để xác định pause do allocation/retention hay do I/O. Tối ưu object lifetime và heap trước khi tách dịch vụ. Phân tán có thể cô lập tải nhưng thêm network, retry và consistency; tôi chỉ chọn khi có ranh giới rõ, kiểm tra p99, lỗi khi dependency chậm và khả năng rollback.",
        "Phân biệt GC với I/O; tối ưu tại chỗ; chi phí phân tán và failure testing."),
    "java_project": (
        "Trong bài tập, tôi dùng Java viết một API CRUD và gọi database; phần tôi làm là controller và service.",
        "Trong bài tập quản lý đơn hàng, tôi phụ trách Java service tính tổng và lưu đơn; controller chỉ validate/request mapping, service giữ transaction, repository truy cập dữ liệu. Tôi viết test cho giá âm, tạo trùng và rollback khi lưu dòng hàng lỗi, rồi dùng integration test đối soát tổng tiền. Ví dụ này là mô phỏng, không xác nhận dự án thật trong CV.",
        "Vai trò trực tiếp; cấu trúc Java; ví dụ kiểm chứng transaction và đầu ra."),
    "legacy_web": (
        "Tôi tái hiện lỗi, xem console/network và thử giữ lại phiên bản thư viện đang hoạt động.",
        "Tôi tạo minimal reproduction, ghi phiên bản jQuery/JavaScript và dependency Spring, phân biệt lỗi browser với API. Tôi tìm plugin xung đột, bọc adapter hoặc nâng từng dependency thay vì nâng đồng loạt. Dùng regression test màn hình và API, đo render/query time, canary và rollback package nếu hành vi hoặc hiệu năng đổi ngoài dự kiến.",
        "Reproduction và phiên bản; tách frontend/backend; nâng có kiểm soát và regression."),
    "jenkins_speed": (
        "Tôi chia Jenkins thành build, test và deploy, cache dependency rồi chạy các test độc lập song song.",
        "Tôi xem thời gian từng stage và queue của Jenkins, cache dependency bằng khóa lockfile, chia test theo thời gian chạy và giới hạn executor. Build một artifact bất biến rồi promote qua staging; test lỗi, scan và approval vẫn là gate bắt buộc. So sánh thời gian hoàn tất, flaky rate và tài nguyên, không đổi lấy tốc độ bằng bỏ test quan trọng.",
        "Bottleneck stage/queue; cache và parallelism hữu hạn; artifact bất biến và quality gates."),
    "mysql_deadlock": (
        "Tôi dùng EXPLAIN tìm query chậm, thêm index và thử lại transaction khi gặp deadlock.",
        "Trong bài tập cập nhật tồn kho, tôi đọc deadlock report và thứ tự lock, giữ transaction ngắn và khóa các hàng theo cùng thứ tự. Tôi kiểm tra index bằng EXPLAIN, retry toàn transaction có giới hạn với idempotency. Hai worker chạy đồng thời phải giữ tổng tồn kho đúng; tôi theo dõi lock wait và p95 để tránh chỉ chữa triệu chứng bằng tăng timeout.",
        "Deadlock report/thứ tự khóa; transaction ngắn; retry an toàn và kiểm thử đồng thời."),
    "java_web_onboarding": (
        "Tôi bắt đầu bằng một màn hình gọi API Java qua JavaScript/jQuery, kiểm tra input và render kết quả.",
        "Tôi làm vertical slice form → jQuery AJAX → Java API → database, chốt request/response và mã lỗi trước. Server kiểm tra quyền và input; client xử lý loading/error, escape dữ liệu khi render và không nhúng secret. Tôi test cả request cũ trả chậm, lỗi validation và mất mạng, rồi tách component/service khi slice đã chạy đúng.",
        "Vertical slice Java/JS/jQuery; contract và quyền; lỗi bất đồng bộ và render an toàn."),
    "ml_docker": (
        "Tôi pin thư viện ML, copy model vào image và thử chạy inference với CPU/memory limit.",
        "Tôi tách build dependency khỏi runtime bằng multi-stage, chỉ cài thư viện inference cần thiết và version hóa model ngoài image nếu phù hợp. Profile thời gian load và peak RAM với batch size khác nhau; CPU/GPU runtime phải tương thích. Tôi đặt memory/CPU limits, readiness sau khi model load, so sánh output với baseline và rollback cả model/runtime khi sai.",
        "Dependency/model version; kích thước image; cold start, bộ nhớ và tương thích CPU/GPU."),
    "frontend_delivery": (
        "Tôi tạo pipeline frontend install, lint/test, build rồi deploy staging từ nhánh được review.",
        "Tôi phụ trách pipeline GitLab/Jenkins frontend: khóa dependency bằng lockfile, cache đúng phiên bản, chạy unit và smoke trước build. Artifact mang commit hash và được promote, không build lại lúc deploy; secret chỉ ở CI. Tôi kiểm tra router/assets ở staging, phân biệt cache miss với flaky test và giữ artifact trước để rollback.",
        "Pipeline frontend cụ thể; dependency/artifact; secret và smoke/rollback."),
    "frontend_render": (
        "Tôi dùng profiler, giảm DOM không cần thiết và kiểm tra layout ở kích thước màn hình khác nhau.",
        "Tôi tái hiện màn hình chậm bằng performance trace, tách network, JavaScript và layout. Dùng virtual list cho bảng dài, debounce filter và tránh đọc/ghi layout xen kẽ; HTML có cấu trúc, SCSS giới hạn scope. Tôi đo render time và interaction latency, kiểm tra keyboard/responsive và regression trước khi memoize thêm.",
        "Profiler theo tầng; layout thrashing/list dài; HTML/CSS và kiểm tra tương tác."),
    "vue_apis": (
        "Options API dễ theo dõi ở component nhỏ; Composition API giúp gom logic dùng lại trong composable.",
        "Tôi chọn Options API cho component đơn giản/team quen cấu trúc data-methods; Composition API khi nhiều tính năng chia sẻ reactive logic. Composable phải có contract, cleanup listener và dependency rõ; không đưa mọi state thành global. Tôi thử tách một feature, kiểm tra reactivity và test isolation, đánh giá khả năng đọc/bảo trì chứ không mặc định API nào nhanh hơn.",
        "So sánh hai API Vue; composable/reactivity; bảo trì và tradeoff thực tế."),
    "js_large_ui": (
        "Tôi phân trang dữ liệu lớn và tránh chạy toàn bộ tính toán đồng bộ trên main thread.",
        "Trong bài tập dashboard, tôi phụ trách filter bảng lớn; trace chỉ ra parse/filter chặn main thread. Tôi thử server pagination, Web Worker cho tính toán nặng và virtual list cho render, hủy kết quả filter cũ. Tôi đối soát kết quả với tập nhỏ, đo long tasks, RAM và thời gian tương tác; không chuyển toàn bộ dữ liệu nhạy cảm xuống browser.",
        "Vai trò/vấn đề cụ thể; CPU so với DOM; worker/pagination và kiểm chứng kết quả."),
    "css_system": (
        "Tôi dùng Tailwind cho utility, SCSS cho component đặc thù và thống nhất màu/spacing dùng chung.",
        "Tôi chốt design tokens rồi dùng Tailwind cho layout/utility, SCSS scoped cho component cần selector riêng. Kiểm soát reset, specificity và thứ tự layer; không lạm dụng important để chữa xung đột. Tôi kiểm tra responsive, semantic HTML, snapshot và CSS bundle; thử đổi token để chắc hệ thống không có hai nguồn định nghĩa giao diện trái nhau.",
        "HTML/SCSS/Tailwind; tokens/layers/specificity; regression và bundle."),
    "vue_state": (
        "Tôi giữ state chỉ dùng ở một component tại chỗ, state nhiều màn hình dùng chung thì đưa vào store.",
        "Tôi phân loại local UI state, URL state và server/shared state. Local state tránh coupling; store cho dữ liệu thật sự chia sẻ nhưng phải có owner, reset theo session và tránh bản sao lệch nhau. Tôi kiểm tra invalidation sau mutation, navigation và logout, đo số render; không chọn global store chỉ vì ứng dụng lớn.",
        "Ranh giới local/shared/URL; lifecycle/invalidation; tradeoff coupling và render."),
    "css_compat": (
        "Tôi kiểm tra breakpoint và thử layout trên nhiều browser, dùng Grid/Flex thay vì tọa độ cố định.",
        "Tôi chọn browser/viewport mục tiêu, dựng Grid/Flex với semantic HTML rồi test nội dung dài, zoom và keyboard. Dùng feature query/fallback cho CSS chưa hỗ trợ; kiểm tra overflow, focus và SCSS cascade thay vì sửa bằng pixel cố định. Tôi lưu screenshot regression trên các viewport và kiểm tra thủ công trường hợp lỗi để tách khác biệt font khỏi bố cục.",
        "Browser/viewport; Grid/Flex và fallback; accessibility và regression."),
    "release_tradeoff": (
        "Tôi chạy test nhanh ở pull request, test dài trên staging và chỉ phát hành khi gate bắt buộc đạt.",
        "Tôi phân tầng test theo rủi ro: unit/contract ở PR, critical-path smoke trước deploy, suite dài có lịch riêng. Cache/chia shard giúp giảm thời gian nhưng không bỏ gate cho auth hoặc giao dịch. Artifact bất biến được canary và rollback theo error rate; theo dõi cả lead time lẫn escaped defects để không tối ưu tốc độ build đơn lẻ.",
        "Phân tầng theo rủi ro; tốc độ so với độ tin cậy; canary/rollback và escaped defects."),
    "mobile_logic": (
        "Tôi dùng JavaScript xử lý form và gọi API, quản lý trạng thái loading và lỗi mạng.",
        "Trong bài tập mobile, tôi phụ trách đồng bộ form khi mạng chập chờn: tách business logic, queue thao tác có idempotency key và xử lý response đến sai thứ tự. Kiểm thử offline/reconnect, duplicate submit và app resume bằng fake network; profile JS thread khi danh sách lớn. Không suy việc dùng JavaScript thành kinh nghiệm Vue hay Web.",
        "Logic mobile cụ thể; bất đồng bộ/offline; test và không suy sang Web/Vue."),
    "vue_start": (
        "Tôi dựng một trang Vue hiển thị khóa học, dùng component và form HTML/CSS responsive rồi nối API.",
        "Tôi làm bài tập trang khóa học bằng Vue: tách course list, filter và enrollment form, dùng props/events trước khi cần store. HTML label/validation rõ, SCSS có scope; xử lý loading, lỗi và route không tồn tại. Tôi test keyboard, mobile, request lỗi và quyền đăng ký ở server; đây là cách tiếp cận giả lập, không chứng minh kinh nghiệm Web từ CV mobile.",
        "Vue component và form; HTML/SCSS; API/auth/error; giới hạn suy luận kinh nghiệm."),
    "stats_stakeholders": (
        "Tôi hỏi mục tiêu kinh doanh, thống kê trung vị và phân nhóm dữ liệu rồi trình bày biểu đồ cho người liên quan.",
        "Trong bài tập vận hành giao hàng, tôi phụ trách phân tích thời gian trễ: chốt định nghĩa trễ với stakeholder, kiểm tra thiếu/trùng và so sánh median/p90 theo tuyến. Tôi dùng khoảng tin cậy, tách mùa vụ và cỡ mẫu trước khi đề xuất thử thay đổi tuyến. Báo cáo nêu giới hạn và kiểm chứng trên thời kỳ giữ lại, không coi tương quan là nguyên nhân.",
        "Câu hỏi stakeholder; thống kê/phân nhóm; bất định, nhiễu và kiểm chứng đề xuất."),
    "sheets_canva": (
        "Tôi làm sạch cột trong Google Sheets, tạo pivot/chart rồi đưa hình và kết luận chính sang Canva.",
        "Tôi giữ bảng nguồn chỉ đọc, chuẩn hóa ngày/đơn vị và đối soát tổng trước khi dùng QUERY/pivot trong Sheets. Canva chỉ trình bày chart đã chốt, ghi kỳ dữ liệu và nguồn, không sửa số bằng tay. Tôi kiểm tra quyền chia sẻ, biểu đồ có denominator đúng và refresh không làm lệch tổng; chuyển xử lý ra SQL/Python nếu sheet quá lớn.",
        "Sheets xử lý/Canva trình bày; đối soát và nguồn; quyền truy cập/giới hạn dữ liệu."),
    "sql_large": (
        "Tôi đọc EXPLAIN, lọc sớm và thử index theo điều kiện JOIN/WHERE thay vì SELECT tất cả cột.",
        "Tôi lấy query plan trên dữ liệu đại diện, kiểm tra cardinality, scan, sort spill và index theo predicate thực. Thử projection, keyset pagination hoặc pre-aggregation, cân đối index với chi phí ghi và freshness. Tôi đối soát kết quả/NULL/duplicate, đo p95 và I/O trước-sau; partition hay replica chỉ thêm khi workload chứng minh cần.",
        "Plan/cardinality/I-O; tối ưu có mục đích; correctness và chi phí ghi/freshness."),
    "probability_visual": (
        "Tôi tính tỷ lệ và số mẫu trong Sheets, vẽ biểu đồ rồi dùng Canva trình bày kết quả và nguồn dữ liệu.",
        "Tôi dùng bài tập tỷ lệ giao trễ: trong Sheets tính số trễ trên tổng chuyến và khoảng tin cậy theo tuyến, không chỉ đưa phần trăm. Canva trình bày cùng mẫu số, kỳ đo và cảnh báo mẫu nhỏ; tôi đối soát một nhóm thủ công. Xác suất có điều kiện theo tuyến không chứng minh tuyến gây trễ; stakeholder cần thử nghiệm trước đổi quy trình.",
        "Xác suất/mẫu số; Sheets và Canva; biểu diễn bất định, không suy nhân quả."),
    "unfamiliar_data_tools": (
        "Tôi bắt đầu từ tập dữ liệu nhỏ, kiểm tra định nghĩa tỷ lệ rồi học QUERY/pivot trong Sheets và biểu đồ Canva.",
        "Tôi chọn bài tập chuyển đổi, viết định nghĩa sự kiện/mẫu số và tính tay một mẫu trước khi triển khai Sheets QUERY/pivot. Tôi kiểm tra xác suất có điều kiện theo cohort, đối soát SQL/Python nếu có; Canva chỉ dùng để truyền đạt. Tôi ghi phần chưa quen và yêu cầu peer review phép tính/biểu đồ, không tự nhận đã dùng thành thạo công cụ mới.",
        "Cách học công cụ mới; định nghĩa xác suất; đối soát và khai báo giới hạn."),
    "game_sql": (
        "Tôi lọc sự kiện theo ngày, GROUP BY người chơi/cohort và kiểm tra các phép JOIN trước khi tổng hợp.",
        "Trong bài tập game events, tôi dùng CTE xác định ngày cài đầu tiên, JOIN sự kiện theo player_id và GROUP BY cohort để tính active users; COUNT DISTINCT tránh đếm trùng do JOIN. Tôi kiểm tra timezone, late events và mẫu số trên fixture biết trước, xem plan/partition pruning trước khi mở rộng. Với truy vấn nặng, đánh đổi pre-aggregation lấy freshness có công bố.",
        "SQL game/cohort cụ thể; trùng dữ liệu/timezone; plan và freshness."),
    "probability_daily": (
        "Tôi tính tỷ lệ theo nhóm bằng pivot, kiểm tra số lượng mẫu và so sánh với kỳ trước.",
        "Tôi đặt câu hỏi xác suất người chơi quay lại theo cohort, xác định denominator và kiểm tra dữ liệu thiếu trước khi tính trong Sheets. Tôi báo số mẫu cùng khoảng tin cậy, phân tầng theo nguồn acquisition để tránh trộn nhóm lệch. Đối soát một cohort bằng SQL, kiểm tra mùa vụ; không kết luận cải thiện từ hai tỷ lệ có mẫu quá nhỏ.",
        "Xác suất/cohort; công cụ hằng ngày; mẫu, nhiễu và đối soát."),
    "python_game": (
        "Tôi dùng pandas tổng hợp sự kiện theo chunk, chỉ lấy cột cần thiết rồi so sánh kết quả với một mẫu nhỏ.",
        "Tôi profile pipeline game events để biết CPU hay I/O-bound, dùng columnar types/chunking rồi thử vectorization. Cách tối ưu phải giữ code đủ đọc được và kiểm tra cohort/late events như baseline; không thêm multiprocessing khi RAM hoặc serialization là bottleneck. Tôi đo runtime, peak memory và correctness trên cùng workload, giữ phương án đơn giản nếu lợi ích nhỏ.",
        "Profile và tối ưu Python; game event correctness; runtime/RAM so với độ phức tạp."),
    "game_stats": (
        "Tôi so sánh retention theo cohort và tỷ lệ rời bỏ giữa nhóm người chơi, kèm số người trong mỗi nhóm.",
        "Trong bài tập game, tôi phụ trách phân tích churn: thống nhất D1/D7 retention, mô tả phân phối session và phân tầng theo kênh/cohort. Tôi báo effect size và khoảng tin cậy, kiểm tra mùa vụ/selection bias rồi đề xuất thử nghiệm thay đổi onboarding. Không có bằng chứng trong câu hỏi để xác nhận một năm làm việc thật; kết quả này chỉ là kịch bản phân tích giả lập.",
        "Statistics hành vi game; retention/phân tầng; bất định và không nhận tiền đề kinh nghiệm chưa chứng minh."),
    "retention": (
        "Tôi chuyển dữ liệu khỏi Sheets sang Python, gộp theo người chơi và ngày cài để tính retention cho từng cohort.",
        "Tôi stream dữ liệu bằng Python/SQL, chốt timezone và ngày cài đầu tiên rồi đếm người quay lại đúng D1/D7 trên tổng cohort đủ tuổi quan sát. Loại duplicate events, không coi chưa đủ ngày là churn. Tôi kiểm tra một cohort tính tay, dùng khoảng tin cậy cho tỷ lệ retention và chỉ xuất aggregate về Sheets; không lấy mẫu tùy tiện làm sai mẫu số.",
        "Giới hạn Sheets; Python/cohort và censoring; xác suất/mẫu số và kiểm chứng."),
    "funnel_ltv": (
        "Tôi chia truy vấn thành cohort và các bước funnel, tổng hợp doanh thu theo người chơi rồi kiểm tra dữ liệu trùng.",
        "Tôi chốt thứ tự sự kiện và cửa sổ funnel, currency/refund và cohort window cho LTV; tách bảng player/cohort khỏi event để tránh fan-out. Dùng window/CTE rồi pre-aggregate có kiểm tra late events; xem plan, sort spill và partition pruning. Tôi đối soát funnel giảm dần và tổng doanh thu với fixture, đo p95/I-O, công bố tradeoff freshness khi materialize.",
        "Ngữ nghĩa funnel/LTV; SQL tránh fan-out; plan và đối soát doanh thu/freshness."),
    "automation_framework": (
        "Tôi tách test API/UI, dùng fixture chung và page object, chạy các luồng quan trọng trong CI.",
        "Trong bài tập web tải cao, tôi phụ trách framework có config theo môi trường, data factory, API client và page object riêng. Ưu tiên unit/API cho logic, UI cho critical paths; chạy song song có giới hạn với data tách biệt. Tôi lưu trace, đo flaky/runtime và không dùng UI functional tests thay cho load test; product teams dùng chung contract nhưng không chia sẻ state.",
        "Kiến trúc framework dùng chung; data isolation/concurrency; tách functional và load test."),
    "qa_partner": (
        "Tôi dùng SELECT/WHERE/JOIN đọc dữ liệu mẫu, dựng HTML/CSS đơn giản và nhờ đối tác kiểm tra hiển thị.",
        "Tôi xác nhận yêu cầu và quyền dữ liệu, dùng tài khoản read-only với SELECT cột cần thiết, WHERE theo tenant/id và LIMIT; kiểm tra JOIN không nhân bản hàng. Tôi dựng template HTML có label/escape output và CSS scope, không nhúng dữ liệu thật. Đối soát fixture và browser preview với đối tác, không sửa production để tạo dữ liệu test.",
        "SQL cơ bản/read-only; tenant/duplicate; HTML/CSS an toàn và nghiệm thu đối tác."),
    "jira_lifecycle": (
        "Tôi tạo bug có bước tái hiện, expected/actual và chuyển New → In Progress → Retest → Done.",
        "Tôi cấu hình Jira New/Triaged/In Progress/Ready for QA/Done, owner và điều kiện chuyển trạng thái rõ. Ticket bắt buộc môi trường, version, steps, expected/actual, severity/priority và evidence; không đồng nhất severity với lịch release. Tôi dùng dashboard aging/reopen, chỉ đóng sau retest/regression và kiểm tra workflow không cho bỏ qua QA khi mở rộng team.",
        "Jira states/fields/guards; severity so với priority; retest và dashboard chất lượng."),
    "flaky_tests": (
        "Tôi thay sleep bằng chờ điều kiện, reset dữ liệu và xem log những test lúc pass lúc fail.",
        "Tôi phân loại flaky do timing, dữ liệu chung hay môi trường bằng trace và lịch sử chạy; dùng explicit waits, clock có kiểm soát và fixture độc lập. Chạy test lặp có seed để tái hiện, gắn owner cho quarantine và thời hạn sửa. Retry chỉ dùng giới hạn để thu bằng chứng; tôi theo dõi failure trước retry, không báo suite ổn định vì retry che hết lỗi.",
        "Root cause flaky; cô lập thời gian/dữ liệu; retry không che lỗi, owner và số liệu."),
    "partner_web": (
        "Tôi dựng form HTML có label, CSS responsive và JavaScript kiểm tra input trước khi gọi API mẫu.",
        "Tôi chốt contract với đối tác rồi tạo template HTML semantic, CSS scoped và JS tách event/validation khỏi gọi API. Client validation chỉ hỗ trợ UX; server vẫn xác thực, phân quyền và kiểm tra input. Tôi test keyboard, nội dung dài, request lỗi và output escaping bằng dữ liệu giả; bàn giao ví dụ cấu hình nhưng không nhúng secret vào trang.",
        "HTML/CSS/JS theo contract; client/server validation; accessibility và XSS/secret."),
    "qa_database": (
        "Tôi tạo dữ liệu test nhỏ và có index theo truy vấn thường dùng, dọn dữ liệu sau mỗi lượt.",
        "Tôi tách test correctness với performance, dùng dataset có phân bố/volume đại diện và query plan để tránh fixture nhỏ che full scan. Mỗi worker có schema/transaction riêng, seed/reset có kiểm soát để tránh khóa chéo. Tôi đo query latency, lock wait và runtime suite, kiểm tra index không làm dữ liệu kỳ vọng đổi; không tối ưu bằng cách xóa các ca dữ liệu xấu.",
        "Dữ liệu đại diện; DB plan/lock; isolation và không làm đẹp suite bằng bỏ ca khó."),
    "frontend_bugs": (
        "Tôi tạo Jira ticket với ảnh lỗi, browser, bước tái hiện và expected/actual rồi theo dõi đến retest.",
        "Trong bài tập lỗi form, tôi ghi viewport/browser, commit, steps, expected/actual và console/network đã che dữ liệu riêng. Tôi phân biệt severity với priority, gán owner và liên kết pull request; trạng thái Ready for QA yêu cầu retest ở browser bị lỗi và regression luồng lân cận trước Done. Reopen phải giữ bằng chứng cũ, không tạo ticket trùng để mất lịch sử.",
        "Jira cho lỗi giao diện; bằng chứng tái hiện; retest và lịch sử."),
    "qa_transition": (
        "Tôi chọn một luồng manual ổn định, viết API/UI test nhỏ và dùng SQL read-only đối chiếu dữ liệu.",
        "Từ test manual, tôi ưu tiên luồng rủi ro cao nhưng ổn định, viết API contract test trước rồi UI assertions trên HTML semantic. Tách fixture, dùng DB read-only/transaction test để đối chiếu và reset, không phụ thuộc thứ tự chạy. Tôi review code với người có kinh nghiệm, đo flaky và maintenance trước mở rộng; không khẳng định đã có framework production chỉ từ nền tảng frontend/manual.",
        "Lộ trình manual/frontend sang automation; HTML/DB cụ thể; kiểm chứng và giới hạn kinh nghiệm."),
    "release_quality": (
        "Tôi giữ smoke các luồng quan trọng trước release, chạy test dài trên staging và theo dõi lỗi sau phát hành.",
        "Tôi xếp rủi ro theo ảnh hưởng người dùng và tần suất thay đổi, giữ critical-path/API/permission tests làm release gate. Suite dài có lịch riêng và owner cho flaky; không dùng coverage phần trăm thay cho chất lượng assertion. Canary theo error rate và user flow, rollback khi vi phạm guardrail; đánh giá cả lead time lẫn escaped defects và UX/accessibility.",
        "Chiến lược chất lượng/UX; rủi ro/gates; release speed, escaped defects và rollback."),
    "js_observation": (
        "Trong bài tập JavaScript, tôi phụ trách xử lý form và callback; kiểm tra input hợp lệ và lỗi API bằng test.",
        "Trong bài tập giả lập, phần tôi phụ trách là JS submit form: quyết định dùng AbortController để hủy request cũ và idempotency key để tránh gửi trùng. Tôi tạo fixture response đảo thứ tự, assert UI giữ đúng kết quả cuối và chỉ có một thao tác ghi; theo dõi số lỗi duplicate/stale. Đây không phải xác nhận vai trò hay số liệu công việc thật trong CV.",
        "Vai trò trực tiếp; quyết định JS; phép đo/fixture; không nhận tiền đề CV thành sự thật."),
    "automation_roi": (
        "Tôi ưu tiên tự động hóa luồng chạy thường xuyên và ổn định, giữ một phần exploratory testing thủ công.",
        "Tôi ước lượng giá trị từ rủi ro lỗi và số lần chạy so với chi phí viết/bảo trì, ưu tiên API/contract rồi mới UI nhiều biến động. Theo dõi flaky, escaped defects và thời gian sửa test; loại trùng ở đúng tầng nhưng không bỏ ca bảo mật/critical. Tôi review danh mục định kỳ và giữ exploratory/accessibility testing thay vì đặt mục tiêu tự động hóa mọi thứ.",
        "ROI theo rủi ro; cost/coverage tradeoff; maintenance và phần cần thủ công."),
    "git_workflow": (
        "Tôi tạo feature branch ngắn, commit nhỏ, mở pull request và resolve conflict sau khi fetch nhánh đích.",
        "Tôi phụ trách một feature branch ngắn, fetch/rebase trước review nếu nhánh chỉ mình dùng; nhánh dùng chung không rewrite lịch sử. Khi conflict, đọc ý nghĩa hai thay đổi với tác giả rồi chạy test cả hai luồng, không chọn ours/theirs toàn bộ. Main được bảo vệ bằng review/CI, release theo commit/tag; revert có kiểm thử là đường lui khi merge lỗi.",
        "Branch/PR workflow; conflict theo ngữ nghĩa; không rewrite nhánh chung; test và revert."),
    "fullstack_feature": (
        "Tôi chia tính năng thành form, API và bảng dữ liệu; thống nhất payload rồi kiểm tra tạo/xem kết quả.",
        "Trong bài tập tính năng đặt hàng, tôi phụ trách form → API → transaction lưu đơn, thống nhất schema/mã lỗi với người review. Server kiểm tra quyền, validation và idempotency; frontend xử lý pending/error và chỉ cập nhật sau response hợp lệ. Tôi kiểm tra happy path, gửi trùng, thiếu quyền và rollback, bàn giao migration/contract cùng hướng dẫn staging, không coi màn hình chạy được là hoàn tất.",
        "Vai trò Full Stack; frontend/backend/DB; auth/transaction/idempotency; bàn giao và test."),
    "oop_modularity": (
        "Tôi tách controller, service và repository; dùng interface để phần nghiệp vụ không phụ thuộc trực tiếp database.",
        "Trong bài tập Java, tôi tách PricingPolicy khỏi OrderService bằng interface nhỏ, repository chỉ lo persistence, constructor nhận dependency. Tôi dùng composition để thay chiến lược giá, không tạo superclass chứa mọi nghiệp vụ. Unit test bằng dependency stub và contract test repository xác nhận thay implementation không đổi hành vi; chỉ thêm abstraction khi có biến thể thật để tránh over-engineering.",
        "SRP/DIP và interface; composition; kiểm thử thay dependency và chi phí abstraction."),
    "oop_runtime": (
        "Tôi dùng interface ở ranh giới thay đổi, còn đường nóng sẽ đo trước khi thêm nhiều lớp trung gian.",
        "Tôi dùng interface cho policy có nhiều biến thể để tăng khả năng thay thế, nhưng giữ data path nóng đơn giản. Profile allocation/dispatch và end-to-end latency trước khi giảm abstraction; không giả định OOP tự chậm. Tôi cân đối coupling/testability với object churn, benchmark trên workload thật và giữ contract tests khi đổi representation hoặc cache.",
        "Linh hoạt OOP so với runtime; profile chứ không đoán; contract và allocation."),
    "oop_inheritance": (
        "Tôi tránh cây kế thừa sâu, dùng composition khi hành vi có thể thay đổi độc lập.",
        "Trong bài tập policy thanh toán, kế thừa sâu khiến sửa base class ảnh hưởng subclass không liên quan. Tôi thay bằng interface nhỏ và composition các policy, giữ Liskov ở implementation thay thế được. Kiểm thử invariant và trường hợp mở rộng mới trước/sau refactor; chấp nhận thêm wiring nhưng không tạo interface cho mọi class khi chưa cần thay thế.",
        "Vấn đề deep inheritance; Liskov/composition; regression và tradeoff wiring."),
    "oop_ci": (
        "Tôi áp dụng interface/module nhỏ trong ngôn ngữ mới và tạo pipeline lint, unit test rồi build.",
        "Tôi dịch nguyên lý trách nhiệm đơn và dependency inversion sang cấu trúc module của ngôn ngữ đang dùng, không ép cú pháp Java vào mọi nơi. Với bài tập API nhỏ, tôi viết contract/unit tests và pipeline lint-test-build artifact trước deploy staging. Tôi kiểm tra rollback và dependency lock; ghi phần chưa có kinh nghiệm thay vì suy ra đã vận hành CI/CD production.",
        "Chuyển nguyên lý OOP giữa ngôn ngữ; pipeline thực hiện được; test và giới hạn kinh nghiệm."),
    "docker_secure": (
        "Tôi dùng multi-stage, image runtime nhỏ và non-root; không copy file chứa secret vào image.",
        "Tôi pin base image được cập nhật, dùng multi-stage, .dockerignore và chỉ cài runtime dependencies. Chạy non-root/read-only khi phù hợp, cấp secret lúc chạy và drop capabilities không cần. Tôi scan image, kiểm tra SBOM/dependency, smoke-test quyền đọc/ghi và đo cold start; không chọn distroless nếu làm mất khả năng vận hành mà chưa chuẩn bị debug.",
        "Image size/dependency; least privilege/secret; scan, smoke và tradeoff vận hành."),
    "git_ci": (
        "Tôi dùng feature branch, review pull request và CI chạy lint/unit test trước khi cho merge.",
        "Tôi bảo vệ main bằng review và CI bắt buộc, dùng commit nhỏ và lockfile để build có thể tái lập. Pipeline kiểm tra lint/unit/contract, build artifact mang commit hash, deploy staging rồi promote cùng artifact. Conflict được giải quyết theo ý nghĩa với tác giả và chạy regression; secret không ở Git, rollback dùng artifact/tag trước chứ không sửa lịch sử main.",
        "Git/review; CI gates và artifact; conflict, secrets và rollback."),
    "java_memory": (
        "Tôi xem heap/GC log và profile code trước khi tăng heap hoặc thêm cache.",
        "Tôi phân biệt memory leak, allocation churn và heap thực sự thiếu bằng heap snapshot/GC log dưới tải đại diện. Cache hay object reuse có thể giảm CPU nhưng tăng retention và đồng bộ; tôi đặt giới hạn/TTL và đo p99, CPU, RSS sau warm-up. Tôi chạy correctness/concurrency tests, không tăng heap vô hạn hoặc đổi collector khi chưa biết nguyên nhân.",
        "Phân loại vấn đề memory; CPU/latency/retention tradeoff; đo và test đồng thời."),
    "docker_basics": (
        "Tôi viết Dockerfile, pin dependency, build image rồi chạy container với biến cấu hình và port mapping.",
        "Tôi tạo Dockerfile multi-stage cho app mẫu, cache layer dependency theo lockfile, chỉ copy runtime cần thiết và chạy non-root. Cấu hình/secret đưa lúc chạy; health/readiness phân biệt tiến trình sống với dependency sẵn sàng. Tôi smoke-test image với DB test, SIGTERM và volume permissions, tag theo commit để tái lập và rollback.",
        "Quy trình đóng gói cụ thể; dependency/config; health, shutdown và kiểm thử image."),
    "index_tradeoff": (
        "Tôi thêm index cho truy vấn thường dùng rồi kiểm tra tốc độ đọc và cập nhật trước khi giữ lại.",
        "Tôi đọc plan/selectivity và workload để chọn composite/partial index theo predicate thật, tránh index trùng. Index giúp đọc nhưng tăng write amplification, WAL và dung lượng; tôi đo read p95, write throughput và lock dưới tải hỗn hợp. Tôi thử trên staging, kiểm tra migration/concurrent build phù hợp và chỉ giữ index có lợi ích rõ với correctness không đổi.",
        "Chọn index theo workload; chi phí ghi/WAL; benchmark hỗn hợp và migration."),
    "docker_incident": (
        "Tôi xem container logs, cấu hình cổng và biến môi trường, rồi kiểm tra giới hạn memory và image đang chạy.",
        "Trong bài tập container bị OOM, tôi xác nhận exit reason, cgroup limit và peak RSS thay vì chỉ restart. Profile allocation và worker count, thử giới hạn batch/concurrency trước tăng memory. Tôi kiểm tra image/dependency version, health và SIGTERM; load-test cùng input, so sánh RSS/latency, giữ image trước để rollback khi tối ưu làm output đổi.",
        "Sự cố Docker có ví dụ; OOM/resource diagnosis; kiểm chứng và rollback."),
    "db_scaling": (
        "Tôi tối ưu query/index trước; scale-up đơn giản hơn, scale-out có thể tăng khả năng mở rộng nhưng khó đồng bộ.",
        "Tôi đo CPU/I-O, working set, query latency và write rate rồi tối ưu schema/index trước scale. Scale-up đơn giản nhưng có trần chi phí/sẵn sàng; read replicas thêm read capacity nhưng có lag, sharding thêm routing và cross-shard transaction. Tôi chọn theo mục tiêu RPO/RTO và consistency, test failover/rebalance và tải ghi chứ không coi thêm node là tự nhanh.",
        "Chẩn đoán trước scale; up/out/replica/shard; consistency, chi phí và failover."),
    "git_recovery": (
        "Tôi xem graph/log, tạo nhánh dự phòng rồi giải quyết conflict hoặc revert commit lỗi sau khi trao đổi với tác giả.",
        "Tôi giữ backup ref, đọc log/graph và dùng bisect khi cần xác định commit gây regression. Rebase/cherry-pick chỉ trên nhánh phù hợp, so sánh diff sau resolve và chạy tests của cả hai thay đổi. Với main dùng chung, revert thay vì force-push; reflog dùng phục hồi local, không thay review. Sau sửa, kiểm tra ancestor và PR diff để tránh vô tình bỏ commit.",
        "Git history phức tạp; backup/bisect; semantic conflict, revert và chống mất commit."),
    "docker_logistics": (
        "Tôi tách dependency khỏi code trong Dockerfile và thử image xử lý một lô đơn hàng mẫu.",
        "Với worker logistics giả lập, tôi pin thư viện, build multi-stage và chỉ giữ runtime cần thiết; không đưa dữ liệu vận đơn vào image. Giới hạn batch/concurrency theo peak RSS, SIGTERM dừng nhận job mới và hoàn tất/ trả lại job an toàn. Tôi đo image size/cold start và test retry idempotent, so sánh kết quả lô trước khi promote image.",
        "Docker cho worker logistics; size/resource; shutdown/retry và kết quả lô."),
    "db_consistency": (
        "Tôi giữ transaction cho cập nhật trạng thái đơn, dùng cache/read replica cho dữ liệu có thể chấp nhận trễ.",
        "Tôi phân loại trạng thái tồn kho/giao nhận cần invariant mạnh với báo cáo có thể trễ. Ghi nghiệp vụ trong transaction có version/idempotency; phát sự kiện qua outbox, consumer xử lý trùng và thứ tự. Replica/cache giảm tải nhưng phải công bố lag và cơ chế đọc sau ghi. Tôi test mất kết nối, duplicate events và đối soát, không hy sinh invariant để tăng throughput.",
        "Consistency theo nghiệp vụ logistics; transaction/outbox; lag, trùng và đối soát."),
    "db_sync": (
        "Tôi dùng transaction cập nhật dữ liệu, checkpoint khi đồng bộ theo batch và đối soát số bản ghi sau mỗi lượt.",
        "Trong bài tập đồng bộ trạng thái vận đơn, tôi dùng event id/version để deduplicate và checkpoint chỉ sau khi ghi bền vững. Outbox tránh mất sự kiện khi commit DB thành công nhưng gửi thất bại; retry có giới hạn và dead-letter để điều tra. Tôi test duplicate/out-of-order, đối soát trạng thái cuối và đo lag/throughput, không tuyên bố exactly-once chỉ vì có retry.",
        "Ví dụ đồng bộ DB; checkpoint/outbox/idempotency; sự kiện sai thứ tự và đối soát."),
    "docker_build": (
        "Tôi dùng multi-stage và sắp xếp COPY dependency trước code để tận dụng cache, rồi so sánh thời gian build và kích thước image.",
        "Tôi tách dependency stable khỏi source, khóa cache theo lockfile và dùng multi-stage để bỏ compiler khỏi runtime. Gộp layer không đồng nghĩa image nhỏ nếu cache invalidation tệ; tôi đo cả clean/cached build, image size và cold start. Base nhỏ có thể khó debug hoặc thiếu thư viện; smoke/regression trên runtime thật và pin digest trước promote.",
        "Image size so với build cache/time; runtime dependencies; phép đo clean/cached và smoke."),
    "sql_nosql": (
        "Tôi chọn SQL khi cần quan hệ/transaction rõ, cân nhắc NoSQL khi access pattern và cấu trúc dữ liệu phù hợp.",
        "Tôi bắt đầu từ invariant, access pattern, query ad-hoc và consistency chứ không từ tải cao đơn thuần. SQL thuận lợi cho transaction/constraints; document/key-value có thể hợp truy cập theo khóa nhưng denormalization cần quản lý đồng bộ. Tôi thử workload đại diện, đánh giá index, partition key, hot key, backup/failover và chi phí vận hành; không mặc định NoSQL tự mở rộng tốt hơn.",
        "SQL/NoSQL theo yêu cầu; constraints/denormalization; tải, consistency và vận hành."),
    "docker_prod": (
        "Tôi dùng multi-stage, loại file thừa, pin dependency và kiểm tra image với cấu hình giống production.",
        "Tôi xác định bottleneck là image pull, startup hay runtime; dùng multi-stage, .dockerignore và cache layer để giảm phần không cần. Pin base/dependency, chạy non-root, cấp secret lúc chạy và đặt resource limits. Tôi đo size, cold start, RSS/latency dưới tải, kiểm tra health/SIGTERM và regression; image nhỏ nhất không nhất thiết là phương án vận hành tốt nhất.",
        "Tách image/startup/runtime; hardening; size/performance/operability và test."),
    "ab_finance": (
        "Tôi chia ngẫu nhiên người dùng, chọn metric chuyển đổi và so sánh hai nhóm sau khi thu đủ dữ liệu.",
        "Trong thử nghiệm FinTech giả lập, tôi phụ trách thiết kế A/B onboarding: random theo user, chốt conversion metric, minimum detectable effect và thời gian trước chạy. Tôi kiểm tra sample-ratio mismatch, báo effect size/CI, theo dõi fraud/error làm guardrail và không peek để dừng khi vừa có ý nghĩa. Chỉ rollout nếu chất lượng dữ liệu và guardrail đạt, không nhận đây là thử nghiệm thật trong CV.",
        "Vai trò A/B cụ thể; randomization/power; effect/CI, SRM và guardrails."),
    "excel_finance": (
        "Tôi dùng Power Query chuẩn hóa dữ liệu, SUMIFS/XLOOKUP và PivotTable tổng hợp báo cáo tài chính.",
        "Tôi nạp ledger bằng Power Query, chuẩn hóa ngày/currency và giữ bảng nguồn bất biến; dùng Data Model/pivot cho tổng hợp và tra cứu bằng khóa rõ. Tránh volatile formulas/toàn cột, đối soát tổng debit-credit và kiểm tra duplicate/missing keys. Tôi đo refresh/calculation time; chuyển aggregate sang SQL khi vượt khả năng Excel, không bỏ dòng để làm báo cáo nhanh.",
        "Excel nâng cao cho tài chính; đối soát và lookup; performance không đánh đổi dữ liệu."),
    "stats_compute": (
        "Tôi chọn mô hình đơn giản làm baseline, so sánh độ chính xác và thời gian trước khi dùng mô hình phức tạp.",
        "Tôi chốt loss và giới hạn thời gian, dùng mô hình đơn giản có calibration làm baseline; đánh giá mô hình phức tạp trên holdout đúng đơn vị/thời gian. Nếu dùng sampling/approximation, tôi báo sai số và kiểm tra ổn định qua seed. So sánh uncertainty, compute và khả năng giải thích, chọn phương án đáp ứng SLA chứ không chỉ accuracy cao trên train.",
        "Baseline/holdout; độ chính xác và compute; uncertainty/calibration và SLA."),
    "small_sample": (
        "Tôi kiểm tra phân phối, báo thống kê mô tả và dùng kiểm định phù hợp loại dữ liệu thay vì mặc định mẫu nào cũng dùng z-test.",
        "Tôi xác định giả thuyết, independence và loại dữ liệu; mẫu nhỏ nhị phân có thể dùng Fisher exact, dữ liệu ghép cặp chọn paired test thích hợp. Với trung bình, kiểm tra giả định t hoặc dùng permutation/ước lượng CI có nêu giới hạn; không coi bootstrap là thuốc chữa mọi mẫu nhỏ. Báo effect size, power thấp và kết quả chưa đủ bằng chứng thay vì kết luận không có tác động.",
        "Kiểm định theo dữ liệu/mẫu; assumptions; effect/CI và thiếu power."),
    "excel_limit": (
        "Tôi không ép dữ liệu vượt giới hạn hàng vào worksheet; dùng Power Query/Data Model hoặc tổng hợp ở SQL rồi đưa kết quả về Excel.",
        "Tôi giữ dữ liệu lớn ở SQL/Parquet, push-down filter/aggregate qua Power Query và dùng Data Model cho pivot khi phù hợp. Worksheet chỉ chứa phần tóm tắt trong giới hạn, không chia sheet tùy tiện làm mất join. Tôi kiểm tra unique keys và tổng với nguồn, giảm volatile formulas, đo refresh/RAM và công bố kỳ dữ liệu; không tăng giới hạn hàng bằng cấu hình giả.",
        "Giới hạn worksheet; query push-down/Data Model; đối soát và hiệu năng."),
    "ab_logistics": (
        "Tôi chọn hai phương án vận hành, chia nhóm theo đơn vị phù hợp và so sánh tỷ lệ giao đúng hẹn.",
        "Trong bài tập logistics, tôi phụ trách thử cách phân tuyến; random theo depot/ngày để giảm nhiễu giữa tài xế, định nghĩa on-time rate và chi phí/chuyến trước chạy. Đối soát phân nhóm, tính effect/CI có xét clustering và mùa vụ; chỉ đề xuất rollout khi guardrail chi phí không xấu. Không nêu số tăng giả như kết quả thật; cần dữ liệu thử nghiệm để tính kết quả cụ thể.",
        "A/B logistics cụ thể; interference/clustering; outcome/guardrail và không bịa số kết quả."),
    "excel_quality": (
        "Tôi dùng Power Query kiểm tra kiểu, trùng và thiếu; pivot/lookup để đối soát tổng, hạn chế công thức volatile.",
        "Tôi giữ raw data riêng, dùng Power Query kiểm tra schema, missing/duplicate keys và nhập số/ngày đúng kiểu; báo lỗi thay vì tự thay tất cả bằng 0. Pivot/Data Model tổng hợp, đối soát count/tổng với nguồn và fixture tính tay. Hạn chế volatile formulas/toàn cột, đo refresh/RAM và kiểm tra link nguồn lỗi, phân quyền file trước chia sẻ báo cáo.",
        "Excel công cụ cụ thể; kiểm tra dữ liệu/lỗi; đối soát và thời gian refresh."),
    "stats_noise": (
        "Tôi kiểm tra dữ liệu thiếu và ngoại lệ, dùng baseline đơn giản và so sánh trên dữ liệu giữ lại.",
        "Tôi phân biệt outlier thật với lỗi nhập, tách holdout trước biến đổi và fit preprocessing chỉ trên train. Cân nhắc robust estimator/regularization để giảm variance, nhưng báo bias và kiểm tra nhóm thiểu số. Tôi so sánh loss/CI qua thời kỳ hoặc seed, kiểm tra leakage và sensitivity; không xóa ngoại lệ chỉ vì metric tốt hơn.",
        "Noise/outlier; bias-variance/robustness; leakage và kiểm chứng độc lập."),
    "ab_health": (
        "Tôi chỉ thử thay đổi giao diện/quy trình không ảnh hưởng điều trị, chia nhóm và theo dõi kết quả cùng chỉ số an toàn.",
        "Trong bài tập healthcare, tôi thử thông báo nhắc lịch chứ không phân bổ điều trị: cần phê duyệt và bảo vệ dữ liệu, random theo đơn vị tránh contamination. Chốt attendance rate và guardrail hủy/complaint, kiểm tra SRM và báo effect/CI với cỡ mẫu. Không suy kết quả lâm sàng hay bịa mức cải thiện; dừng khi có rủi ro, kiểm chứng dữ liệu trước rollout.",
        "Bối cảnh healthcare/an toàn; randomization/metric; CI và không bịa hiệu quả lâm sàng."),
    "tableau_stats": (
        "Tôi kiểm tra schema và dữ liệu thiếu, tạo dashboard Tableau với filter rõ rồi so sánh phân bố theo nhóm.",
        "Tôi chốt đơn vị quan sát và định nghĩa metric, profile thiếu/trùng và phân phối trước khi tạo Tableau dashboard. Chọn live/extract theo freshness, tính metric ở đúng grain để JOIN không nhân bản; biểu đồ kèm mẫu số/CI khi ước lượng. Tôi đối soát aggregate bằng SQL và kiểm tra filter/context, không chọn mô hình thống kê chỉ vì dashboard có sẵn chart.",
        "Dữ liệu mới/Tableau; grain/freshness; thống kê và kiểm tra filter/aggregate."),
    "health_data": (
        "Tôi dùng SQL tổng hợp dữ liệu đã ẩn danh và dựng Tableau dashboard có filter theo kỳ, đối soát với bảng nguồn.",
        "Tôi xác nhận mục đích/quyền truy cập, tối thiểu hóa dữ liệu bệnh nhân và tổng hợp SQL ở grain đã thống nhất. Dùng query plan/index, kiểm tra JOIN trùng và timezone; Tableau chỉ hiển thị aggregate với row-level access phù hợp, hạn chế nhóm quá nhỏ. Tôi đối soát tổng và filter bằng fixture, ghi freshness/giới hạn; không dùng dashboard để kết luận chẩn đoán.",
        "SQL/Tableau healthcare; privacy/access và grain; đối soát/freshness, không chẩn đoán."),
    "oop_retail": (
        "Tôi tách sản phẩm, giỏ hàng và chính sách giá thành các thành phần riêng, tránh class xử lý mọi việc.",
        "Trong bài tập bán lẻ, tôi phụ trách PricingPolicy và Cart: invariant giá/số lượng ở domain, repository tách persistence, discount qua interface/composition. Tôi test biên giá âm, làm tròn và hai policy thay thế được; integration test kiểm tra lưu/đọc giữ tổng đúng. Tôi tránh cây kế thừa theo mọi loại sản phẩm vì policy có thể kết hợp độc lập.",
        "Ví dụ retail/e-commerce; SRP/policy/invariant; test biên và composition."),
    "software_delivery": (
        "Trong bài tập, tôi phụ trách một API cùng test và tài liệu; trao đổi payload trước khi nối với giao diện.",
        "Trong bài tập xử lý đơn hàng, tôi nhận phần validate API và transaction, chia task cùng frontend bằng contract rõ. Tôi thêm test lỗi quyền/input, migration có rollback và log không lộ PII, mở PR để review rồi hỗ trợ smoke staging. Bàn giao gồm schema/mã lỗi và runbook ngắn; không nhận phần việc của team hoặc coi đây là lịch sử làm việc thật.",
        "Vai trò/nhiệm vụ cụ thể; phối hợp/bàn giao; test, review và giới hạn lời khai."),
    "python_native": (
        "Tôi profile Python, thử thuật toán và thư viện sẵn có trước khi viết C-extension cho phần CPU nặng.",
        "Tôi dùng profiler xác định hot loop CPU, tối ưu thuật toán/vectorization trước rồi mới benchmark C-extension. Native code có thể giảm interpreter overhead nhưng tăng chi phí build, memory safety và portability; GIL chỉ được giải phóng nếu implementation làm đúng. Tôi kiểm tra output/edge cases, RSS và deployment matrix trên cùng workload; không dùng native cho bottleneck I/O không hưởng lợi.",
        "Profile/thuật toán trước native; GIL/portability/safety; correctness và CPU-memory benchmark."),
    "git_review": (
        "Tôi fetch nhánh đích, giải conflict cùng tác giả, chia PR nhỏ và chạy test trước khi xin review.",
        "Tôi giữ PR theo một mục tiêu, xác định owner vùng conflict và đọc cả hai ý định trước resolve. Không force-push lịch sử dùng chung; sau resolve chạy regression liên quan và kiểm tra diff không bỏ thay đổi. Reviewer kiểm tra contract/migration/rủi ro, CI là gate; nếu tiến độ căng thì tách phần độc lập hoặc feature flag, không bỏ review để merge cho nhanh.",
        "Semantic conflict; review/CI; tiến độ bằng tách scope thay vì nới chất lượng."),
    "python_scale": (
        "Tôi đo CPU/RAM, dùng generator/chunking cho dữ liệu lớn và chọn concurrency theo phần việc CPU hay I/O.",
        "Tôi profile request và peak RSS theo concurrency, stream/chunk dữ liệu để tránh copy toàn bộ. Async/thread hợp I/O chờ, process có chi phí serialization/RAM cho CPU-bound; mỗi worker có pool hữu hạn và backpressure. Tôi load-test latency/throughput/RSS, kiểm tra timeout/cancel và output, không tăng worker vô hạn hoặc coi GIL là nguyên nhân mọi lần chậm.",
        "Python CPU/I-O; memory/concurrency; backpressure và load/cancel tests."),
    "oop_travel": (
        "Tôi tách Booking, chính sách giá và repository; trạng thái đặt chỗ được thay đổi qua phương thức kiểm tra điều kiện.",
        "Trong bài tập du lịch, tôi phụ trách Booking giữ invariant ngày/khách và transition hợp lệ, PricingPolicy thay qua composition, repository tách SQL. Tôi test hủy sau xác nhận, trùng booking và provider timeout bằng stub, thêm integration test transaction. Mô hình domain không bê nguyên bảng DB vào superclass; ví dụ này không xác nhận đã làm hệ thống thật nêu trong câu hỏi.",
        "OOP travel cụ thể; invariant/interface; kiểm thử transition và tách persistence."),
    "git_unit_tests": (
        "Tôi giải conflict theo logic của hai nhánh và chạy unit tests cho các hàm bị sửa, không chỉ nhìn phần trăm coverage.",
        "Tôi dựng reproduction cho behavior hai PR, thống nhất với tác giả rồi resolve và thêm test giữ cả hai yêu cầu. Review assertion/edge cases cùng branch coverage của phần thay đổi; mock chỉ ở boundary, không mock chính hàm đang kiểm tra. CI chạy suite liên quan và full regression trước merge; coverage cao không đảm bảo semantic conflict đã được giải đúng.",
        "Git conflict theo behavior; unit assertions/coverage; mock boundary và regression."),
    "python_prod": (
        "Tôi profile CPU/memory, giới hạn worker và stream dữ liệu thay vì giữ toàn bộ trong RAM.",
        "Tôi xác định CPU, DB hay network bottleneck bằng trace/profiler; tối ưu thuật toán, batch hữu hạn và streaming trước scale. Giới hạn pool/queue, timeout/cancel và cache TTL để tránh bùng RSS; process cho CPU chỉ sau đo serialization cost. Load-test p95/p99, error rate và memory sau warm-up, kiểm tra correctness và phục hồi khi dependency chậm trước rollout.",
        "Python bottleneck; memory/pool/backpressure; tải, lỗi dependency và correctness."),
    "python_git": (
        "Tôi dùng branch ngắn, pull/fetch trước review, pin dependency Python và tạo tag khi phát hành.",
        "Tôi tách thay đổi Python thành commit nhỏ kèm tests, fetch/rebase nhánh cá nhân trước PR và resolve conflict với owner. Dependency khóa theo phiên bản, migration/schema compatibility ghi trong PR, artifact gắn commit/tag để biết code đang chạy. CI test/lint bắt buộc, không commit .env; rollback bằng artifact trước hoặc revert, không rewrite main để chữa deployment lỗi.",
        "Python/Git versioning; lock/artifact/migration; review, secret và rollback."),
    "test_ci": (
        "Tôi giữ unit tests nhanh ở mỗi PR, kiểm tra nhánh quan trọng và chạy suite dài riêng trước release.",
        "Tôi ưu tiên assertion theo rủi ro và branch thay đổi, bổ sung property/edge tests cho core logic; không chạy load test trong unit test. Cache/shard suite có kiểm soát, critical integration vẫn là gate và suite dài có lịch rõ. Tôi đo runtime/flaky/mutation hoặc defect detection khi có, review test trùng; không giảm coverage bằng loại các file khó khỏi mẫu số.",
        "Unit scope/assertion; coverage-runtime tradeoff; risk-based gates và không làm đẹp mẫu số."),
    "python_travel": (
        "Trong bài tập du lịch, tôi dùng Python đọc lịch trình, kiểm tra ngày và tổng hợp dữ liệu đặt chỗ cho báo cáo.",
        "Trong bài tập giả lập, tôi phụ trách Python đồng bộ booking từ API: validate schema/timezone, deduplicate theo booking id/version và ghi transaction theo batch hữu hạn. Tôi dùng fixture lỗi mạng, duplicate và sai ngày để kiểm tra checkpoint/retry không làm mất/trùng booking; đối soát count và trạng thái cuối. Không khẳng định đây là thành tích thực tế của ứng viên.",
        "Nhiệm vụ Python cụ thể; schema/idempotency; fixture và đối soát booking."),
    "oop_test_git": (
        "Tôi tách logic khỏi I/O, unit-test service và dùng PR/CI để kiểm tra thay đổi trước merge.",
        "Tôi tách policy khỏi repository bằng interface nhỏ, unit-test invariant/nhánh lỗi qua stub ở I/O boundary và contract-test implementation thật. Git PR chứa code/test cùng mục tiêu; sau resolve conflict chạy cả case mới và regression. Tôi review test có fail khi behavior sai, không chỉ coverage hay mock trả giá trị mong muốn; tag artifact và giữ đường revert.",
        "OOP boundaries; unit/contract assertions; Git review/CI và regression."),
}

# Explicit case/level bindings: no substring classifier may silently route a
# JavaScript question to Java, probability to an unrelated A/B recipe, or a
# Vue API tradeoff to a generic UI answer.
CASE_INTENTS: dict[str, tuple[str, str, str]] = {
    "vi-java-r00040-match-format-a": ("js_tests", "postgres_jquery", "java_capacity"),
    "vi-java-r00040-match-format-b": ("js_tests", "hibernate_queries", "orm_sql"),
    "vi-java-r00904-match": ("js_tests", "java_web_stack", "java_gc_architecture"),
    "vi-java-r00050-hard-neighbor": ("java_project", "legacy_web", "jenkins_speed"),
    "vi-java-r00703-mismatch": ("mysql_deadlock", "java_web_onboarding", "ml_docker"),
    "vi-frontend-r00718-match": ("frontend_delivery", "frontend_render", "vue_apis"),
    "vi-frontend-r00069-match": ("js_large_ui", "css_system", "vue_state"),
    "vi-frontend-r00727-hard-neighbor": ("frontend_delivery", "frontend_render", "vue_state"),
    "vi-frontend-r00379-mismatch": ("js_tests", "css_compat", "release_tradeoff"),
    "vi-frontend-r00782-mismatch": ("mobile_logic", "vue_start", "release_tradeoff"),
    "vi-data-R_004343-match-format-a": ("stats_stakeholders", "sheets_canva", "sql_large"),
    "vi-data-R_004343-match-format-b": ("stats_stakeholders", "probability_visual", "sql_large"),
    "vi-data-R_004223-match": ("stats_stakeholders", "unfamiliar_data_tools", "sql_large"),
    "vi-data-R_004984-hard-neighbor": ("game_sql", "probability_daily", "python_game"),
    "vi-data-R_002347-mismatch": ("game_stats", "retention", "funnel_ltv"),
    "vi-qa-r00278-match": ("automation_framework", "qa_partner", "jira_lifecycle"),
    "vi-qa-r00962-match": ("flaky_tests", "qa_partner", "jira_lifecycle"),
    "vi-qa-r00834-hard-neighbor": ("automation_framework", "partner_web", "qa_database"),
    "vi-qa-r00150-mismatch": ("frontend_bugs", "qa_transition", "release_quality"),
    "vi-qa-r00118-mismatch": ("js_observation", "qa_transition", "automation_roi"),
    "en-j_000003-R_008183-match-format-a": ("git_workflow", "fullstack_feature", "oop_modularity"),
    "en-j_000003-R_008183-match-format-b": ("git_workflow", "fullstack_feature", "oop_runtime"),
    "en-j_000003-R_007527-match": ("git_workflow", "fullstack_feature", "oop_inheritance"),
    "en-j_000003-R_008398-hard-neighbor": ("git_workflow", "oop_ci", "docker_secure"),
    "en-j_000003-R_007455-mismatch": ("oop_modularity", "git_ci", "java_memory"),
    "en-j_000025-R_005403-match": ("git_workflow", "docker_basics", "index_tradeoff"),
    "en-j_000025-R_008123-match": ("git_workflow", "docker_incident", "db_scaling"),
    "en-j_000025-R_007723-hard-neighbor": ("git_recovery", "docker_logistics", "db_consistency"),
    "en-j_000025-R_005658-mismatch": ("git_workflow", "db_sync", "docker_build"),
    "en-j_000025-R_000314-mismatch": ("git_workflow", "sql_nosql", "docker_prod"),
    "en-j_000029-R_007126-match": ("ab_finance", "excel_finance", "stats_compute"),
    "en-j_000029-R_003274-match": ("ab_finance", "small_sample", "excel_limit"),
    "en-j_000029-R_003594-match": ("ab_logistics", "excel_quality", "stats_noise"),
    "en-j_000029-R_009863-hard-neighbor": ("ab_health", "tableau_stats", "excel_quality"),
    "en-j_000029-R_007869-mismatch": ("ab_health", "health_data", "excel_quality"),
    "en-j_000033-R_008146-match": ("oop_retail", "software_delivery", "python_native"),
    "en-j_000033-R_001893-match": ("oop_retail", "git_review", "python_scale"),
    "en-j_000033-R_007503-hard-neighbor": ("oop_travel", "git_unit_tests", "python_prod"),
    "en-j_000033-R_001385-mismatch": ("oop_travel", "python_git", "test_ci"),
    "en-j_000033-R_004286-mismatch": ("python_travel", "oop_test_git", "docker_prod"),
}
