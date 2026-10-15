# MVP40 v2 — phiếu duyệt đáp án tham chiếu

**Trạng thái: REVIEWED — Dat chấp thuận toàn bộ ngày 15/10/2026.**

Tên: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG.

Phạm vi xác nhận: Dat đã đọc khoảng 50% phiếu và yêu cầu chấp thuận nguyên trạng toàn bộ đề xuất còn lại. Các dấu [x] ghi nhận sự chấp thuận này, không có nghĩa từng mục còn lại đã được kiểm tra độc lập. Giữ nguyên 13 khoảng điểm/unknown và các giới hạn rubric đã nêu.

Không có kết quả chạy thật trong file này. Đừng sửa đáp án để khớp output hệ thống.

Xem MVP40_V2.md để biết rubric, giới hạn và bước chạy benchmark tiếp theo. Đáp án và điểm kỳ vọng không thay đổi trong lượt ghi nhận chấp thuận này.

## vi-java — Java Software Engineer - MSCV 233-2

### Quyết định cần duyệt

- [x] Duyệt Spring/Struts/Seasar2/Hibernate và PostgreSQL/MySQL là các nhóm OR, không phải tất cả bắt buộc.
- [x] 'Trên 3 năm' là >3, schema chỉ có minimum_years; mốc 3 là xấp xỉ và chưa có case biên đúng 3 năm.
- [x] Đề xuất Git, GitHub, Jenkins, Docker và ba công cụ automation là các yêu cầu riêng; xác nhận danh sách có tính minh họa không.
- [x] AI tools ở phần mô tả và ưu tiên được đề xuất là ưu tiên; tiếng Anh/Japanese working style không thành must-have.

### JD gốc

Tiêu đề: Java Software Engineer - MSCV 233-2
Địa điểm: Hồ Chí Minh
Loại công việc: Toàn thời gian
Mô tả công việc:
Công ty vốn Nhật chuyên cung cấp dịch vụ điện toán đám mây (SaaS) Nội dung công việc:Phát triển hệ thống quản lý chi phí và công tác phí dành cho các doanh nghiệp đang được sử dụng tại Nhật Bản - Nâng cao và cải thiện chất lượng sản phẩm - Nâng cao kỹ năng chuyên môn để có cơ hội thử thách trở thành Team Leader trong tương lai - Phối hợp với Team Leader và các thành viên trong nhóm để hoàn thànhdự án được giao đúng thời hạn. - Lập báo cáo hằng ngày để theo dõi và quản lý tiến độ - Chủ động sử dụng các công cụ AI như Github copilot, Gemini, Claude, Chat GPT,...trong công việc Thời gian làm việc: 80~ 170 (Thứ 2~ thứ 6) - Ngày nghỉ: Thứ 7, Chủ nhật và các ngày lễ Địa điểm làm việc: Phường Trung Mỹ Tây(Quận 12), TP. HCM
Yêu cầu ứng viên:
Yêu cầu: - Trên 3 năm kinh nghiệm về kiến thức và đam mê lập trình ứng dụng web với: + JavaScript, jQuery. + Các Frameworks như Spring hay Struts, Seasar2, Hibernate,.. + Ngôn ngữ: Java + PostgreSQL, MySQL... - Có khả năng research để giải quyết các vấn đề về kĩ thuật. - Có kinh nghiệm DevOps: Git, GitHub, Jenkins,Docker - Có khả năng tạo/trình bày tài liệu kỹ thuật dễ hiểu và chia sẻ kiến thức với đồng nghiệp - Có kinh nghiệm Automation test: Jmeter, JUnit, Selenium Ưu tiên: - Hiểu quy trình và phong cách làm việc tại công ty Nhật - Sử dụng hiệu quả các công cụ AI như Github copilot, Gemini, Claude, Chat GPT,... - Đọc hiểu tài liệu bằng tiếng Anh tốt - Có khả năng giao tiếp tốt - Có khả năng đọc, hiểu và phân tích yêu cầu nghiệp vụ từ phía khách hàng - Có khả năng phát hiện và giải quyết vấn đề tốt

### Các yêu cầu chấm điểm

- Bắt buộc: JavaScript
- Bắt buộc: jQuery
- Bắt buộc: Java
- Bắt buộc: Spring OR Struts OR Seasar2 OR Hibernate
- Bắt buộc: PostgreSQL OR MySQL
- Bắt buộc: Git
- Bắt buộc: GitHub
- Bắt buộc: Jenkins
- Bắt buộc: Docker
- Bắt buộc: Jmeter
- Bắt buộc: JUnit
- Bắt buộc: Selenium
- Ưu tiên: AI-assisted development

### vi-java-r00040-match-format-a

Điểm kỳ vọng đề xuất: **17.78**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 33.33 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 0.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| JavaScript | required | exact | JavaScript | JavaScript |
| jQuery | required | none | — | Không có bằng chứng |
| Java | required | exact | Java | Java |
| Spring | required | none | — | Không có bằng chứng |
| Struts | required | none | — | Không có bằng chứng |
| Seasar2 | required | none | — | Không có bằng chứng |
| Hibernate | required | none | — | Không có bằng chứng |
| PostgreSQL | required | none | — | Không có bằng chứng |
| MySQL | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| GitHub | required | none | — | Không có bằng chứng |
| Jenkins | required | exact | Jenkins | CI/CD (Gitlab, Jenkins) |
| Docker | required | exact | Docker | Docker |
| Jmeter | required | none | — | Không có bằng chứng |
| JUnit | required | none | — | Không có bằng chứng |
| Selenium | required | none | — | Không có bằng chứng |
| AI-assisted development | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Software Tester
Số năm kinh nghiệm: 17
Tóm tắt: Lead Software Tester with a long track record of building and steering quality assurance teams across regulated and high-traffic products. I enjoy turning vague acceptance criteria into clear, repeatable verification strategies and mentoring junior testers into confident specialists. My focus has always been on catching the defects that matter before they ever reach a customer.
Kỹ năng: Gitlab, Agile Scrum, Confluence, CI/CD (Gitlab, Jenkins), Docker, Python, Linux, JavaScript, Java, Cyber Security, WPF
Kinh nghiệm:
- Lead the quality assurance function for a suite of customer-facing applications, owning test strategy from planning through release sign-off. Coordinate a distributed team of testers, define risk-based coverage, and act as the final quality gate before deployment. Introduced structured exploratory sessions that surfaced several high-impact defects missed by scripted checks.
- Drove end-to-end testing for a multi-tenant platform serving enterprise clients, balancing manual and automated coverage. Partnered closely with developers to embed quality earlier in the delivery cycle and reduce late-stage rework. Established reusable test data practices that shortened regression cycles considerably.
- Designed and executed functional and integration test suites for a financial reporting product used by mid-size firms. Triaged incoming defects, reproduced edge cases, and worked with stakeholders to clarify ambiguous requirements. Helped formalise a defect lifecycle that improved traceability across releases.
Học vấn:
- Bachelor of Science — Computing and Software Systems

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-java-r00040-match-format-b

Điểm kỳ vọng đề xuất: **17.78**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 33.33 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 0.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| JavaScript | required | exact | JavaScript | JavaScript |
| jQuery | required | none | — | Không có bằng chứng |
| Java | required | exact | Java | Java |
| Spring | required | none | — | Không có bằng chứng |
| Struts | required | none | — | Không có bằng chứng |
| Seasar2 | required | none | — | Không có bằng chứng |
| Hibernate | required | none | — | Không có bằng chứng |
| PostgreSQL | required | none | — | Không có bằng chứng |
| MySQL | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| GitHub | required | none | — | Không có bằng chứng |
| Jenkins | required | exact | Jenkins | CI/CD (Gitlab, Jenkins) |
| Docker | required | exact | Docker | Docker |
| Jmeter | required | none | — | Không có bằng chứng |
| JUnit | required | none | — | Không có bằng chứng |
| Selenium | required | none | — | Không có bằng chứng |
| AI-assisted development | preferred | none | — | Không có bằng chứng |

CV gốc:

Số năm kinh nghiệm: 17
Tóm tắt: Lead Software Tester with a long track record of building and steering quality assurance teams across regulated and high-traffic products. I enjoy turning vague acceptance criteria into clear, repeatable verification strategies and mentoring junior testers into confident specialists. My focus has always been on catching the defects that matter before they ever reach a customer.
Kỹ năng: Gitlab, Agile Scrum, Confluence, CI/CD (Gitlab, Jenkins), Docker, Python, Linux, JavaScript, Java, Cyber Security, WPF
Kinh nghiệm:
- Lead the quality assurance function for a suite of customer-facing applications, owning test strategy from planning through release sign-off. Coordinate a distributed team of testers, define risk-based coverage, and act as the final quality gate before deployment. Introduced structured exploratory sessions that surfaced several high-impact defects missed by scripted checks.
- Drove end-to-end testing for a multi-tenant platform serving enterprise clients, balancing manual and automated coverage. Partnered closely with developers to embed quality earlier in the delivery cycle and reduce late-stage rework. Established reusable test data practices that shortened regression cycles considerably.
- Designed and executed functional and integration test suites for a financial reporting product used by mid-size firms. Triaged incoming defects, reproduced edge cases, and worked with stakeholders to clarify ambiguous requirements. Helped formalise a defect lifecycle that improved traceability across releases.
Học vấn:
- Bachelor of Science — Computing and Software Systems
Vị trí ứng tuyển: Software Tester

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-java-r00904-match

Điểm kỳ vọng đề xuất: **13.33**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 25.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 0.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| JavaScript | required | exact | JavaScript | JavaScript |
| jQuery | required | none | — | Không có bằng chứng |
| Java | required | exact | Java | Java |
| Spring | required | none | — | Không có bằng chứng |
| Struts | required | none | — | Không có bằng chứng |
| Seasar2 | required | none | — | Không có bằng chứng |
| Hibernate | required | none | — | Không có bằng chứng |
| PostgreSQL | required | none | — | Không có bằng chứng |
| MySQL | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| GitHub | required | none | — | Không có bằng chứng |
| Jenkins | required | none | — | Không có bằng chứng |
| Docker | required | exact | Docker | Docker |
| Jmeter | required | none | — | Không có bằng chứng |
| JUnit | required | none | — | Không có bằng chứng |
| Selenium | required | none | — | Không có bằng chứng |
| AI-assisted development | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Quality Assurance (QA) Engineer
Số năm kinh nghiệm: 12
Tóm tắt: A seasoned quality assurance engineer with a deep test-automation mindset and an eye for risk-based coverage. Thrives on building reliable test frameworks and embedding quality practices early in the delivery lifecycle.
Kỹ năng: Agile Scrum, Confluence, TypeScript, Python, JavaScript, Docker, Java, Gitlab, Haskell
Kinh nghiệm:
- Owns test strategy and automation frameworks for a portfolio of enterprise web services, balancing manual exploratory testing with automated coverage. Mentors the QA guild and partners with architects to bake quality gates into the delivery pipeline.
- Designed and maintained automated regression suites for a financial reporting platform and led release readiness reviews. Worked closely with developers to shift testing earlier and reduce escaped defects.
- Built end-to-end automated test coverage for customer-facing applications and integrated tests into continuous delivery. Investigated flaky tests and improved overall suite stability and run times.
Học vấn:
- Master of Science — Software Quality Engineering
- Bachelor of Science — Computer Science
- Professional Diploma — Information Technology

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-java-r00050-hard-neighbor

Điểm kỳ vọng đề xuất: **13.33**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 25.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 0.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| JavaScript | required | none | — | Không có bằng chứng |
| jQuery | required | none | — | Không có bằng chứng |
| Java | required | exact | Java | Java |
| Spring | required | none | — | Không có bằng chứng |
| Struts | required | none | — | Không có bằng chứng |
| Seasar2 | required | none | — | Không có bằng chứng |
| Hibernate | required | none | — | Không có bằng chứng |
| PostgreSQL | required | none | — | Không có bằng chứng |
| MySQL | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| GitHub | required | none | — | Không có bằng chứng |
| Jenkins | required | exact | Jenkins | CI/CD (Gitlab, Jenkins) |
| Docker | required | exact | Docker | Docker |
| Jmeter | required | none | — | Không có bằng chứng |
| JUnit | required | none | — | Không có bằng chứng |
| Selenium | required | none | — | Không có bằng chứng |
| AI-assisted development | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Quality Assurance (QA) Engineer
Số năm kinh nghiệm: 25
Kỹ năng: Jira, Java, Communication, CI/CD (Gitlab, Jenkins), Confluence, Gitlab, TypeScript, Docker, ASP.NET, Blazor
Kinh nghiệm:
- Lead a cross-functional quality group responsible for release readiness across several product lines. Defined the test strategy, owned the automation roadmap, and coached engineers on defect triage and root-cause analysis. Worked closely with delivery managers to keep quality gates aligned with shipping deadlines.
- Built and maintained regression suites for a portfolio of client applications and reduced manual test cycles through reusable frameworks. Mentored junior testers and standardized reporting so stakeholders could read coverage at a glance. Acted as the bridge between developers and analysts during stabilization phases.
- Managed a small testing team supporting enterprise releases and introduced a structured defect lifecycle that cut reopened tickets. Planned test cycles around tight delivery windows and reported risk clearly to project sponsors. Drove early adoption of automated smoke checks for nightly builds.
Học vấn:
- Master of Science — Software Engineering
- Bachelor of Science — Computer Systems and Networks
- Diploma — Applied Quality Management

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-java-r00703-mismatch

Điểm kỳ vọng đề xuất: **8.89**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 16.67 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 0.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| JavaScript | required | none | — | Không có bằng chứng |
| jQuery | required | none | — | Không có bằng chứng |
| Java | required | none | — | Không có bằng chứng |
| Spring | required | none | — | Không có bằng chứng |
| Struts | required | none | — | Không có bằng chứng |
| Seasar2 | required | none | — | Không có bằng chứng |
| Hibernate | required | none | — | Không có bằng chứng |
| PostgreSQL | required | none | — | Không có bằng chứng |
| MySQL | required | exact | MySQL | MySQL |
| Git | required | none | — | Không có bằng chứng |
| GitHub | required | none | — | Không có bằng chứng |
| Jenkins | required | none | — | Không có bằng chứng |
| Docker | required | exact | Docker | Docker |
| Jmeter | required | none | — | Không có bằng chứng |
| JUnit | required | none | — | Không có bằng chứng |
| Selenium | required | none | — | Không có bằng chứng |
| AI-assisted development | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Machine Learning Engineer
Số năm kinh nghiệm: 22
Tóm tắt: Machine learning engineer with more than two decades spent moving models from research curiosities into things people actually rely on. I have led teams through three or four shifts in what the field considered state of the art, and the lesson that stuck is that data discipline outlasts any single architecture. These days I care most about building groups that can ship responsibly without burning out.
Kỹ năng: Docker, Linux, Sql, Microsoft SQL, .NET 6, ASP.NET 4.5+, MySQL, Confluence, Python, Nginx
Kinh nghiệm:
- Lead a distributed ML platform team building the training and serving stack used across several product lines. Set the technical direction for how models are evaluated and monitored once they reach customers. Spend a good share of my time growing senior engineers into people who can own that bar themselves.
- Built the applied-ML function for a fast-growing analytics firm, hiring the first cohort and setting its working norms. Shipped the recommendation and forecasting systems that became the company's flagship offering. Established the review process that kept model quality steady as the team tripled in size.
- Owned the modeling pipeline for a regional data-services company, taking it from notebooks to a maintained system. Introduced reproducible training so results stopped depending on whoever ran them last. Partnered with product to translate vague accuracy goals into metrics the business could actually act on.
Học vấn:
- Master of Science — Applied Mathematics and Informatics
- Bachelor of Science — Computer Science

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG

## vi-frontend — Middle Frontend (Thu Nhập 18-25tr/Tháng, Nguyễn Tuân - Thanh Xuân)

### Quyết định cần duyệt

- [x] Đề xuất Vuex/Pinia và CSS3/SCSS là OR; không bắt buộc đồng thời Vue 2, Nuxt 2 và Vue 3.
- [x] HTML/CSS không tự chứng minh phiên bản HTML5/CSS3; Gitlab không tự chứng minh Git. Duyệt mức chặt này trước chạy.
- [x] API integration và frontend security là khái niệm có bằng chứng riêng; không suy từ mọi kinh nghiệm frontend.
- [x] REST/GraphQL/WebSocket/WebRTC/Supabase nằm trong mô tả, chưa biến tất cả thành must-have.
- [x] Debug, bundling và mock API là các ưu tiên chưa tách chấm riêng; cần HR chốt phạm vi ưu tiên.

### JD gốc

Tiêu đề: Middle Frontend (Thu Nhập 18-25tr/Tháng, Nguyễn Tuân - Thanh Xuân)
Địa điểm: Hà Nội
Loại công việc: Toàn thời gian
Mô tả công việc:
Làm việc, phối hợp công việc theo nhóm dưới sự phân công công việc của quản lý dự án. Tích hợp và xử lý logic nghiệp vụ trên frontend (BE for FE nếu cần). Trọng tâm: Ứng dụng AI trong công việcSử dụng AI tools (ChatGPT, Cursor, Claude, MCP tools …) để:- Tăng tốc độ phát triển tính năng- Hỗ trợ refactor & tối ưu code- Sinh test case, mock data, tài liệu, phân tích lỗi và cải thiện hiệu năng Làm việc với RESTful API / GraphQL, WebSocket, WebRTC, Supabase. Phối hợp chặt chẽ với các team backend, product, UI/UX. Tối ưu hiệu năng, cải thiện trải nghiệm người dùng trên nhiều thiết bị. Phát triển các sản phẩm về giáo dục trực tuyến của công ty, sử dụng VueJS, Html5, Css3, Javascript, jQuery.
Yêu cầu ứng viên:
Sử dụng Vue Router, Vuex/Pinia, làm việc với API, chuyển Figma → UI, Git & CI/CD cơ bản; Hiểu cơ chế hoạt động trình duyệt, bảo mật frontend (session, cookie, token…). Có tối thiểu 2 năm kinh nghiệm Frontend với Vue (ưu tiên Vue 2/Nuxt 2 hoặc Vue 3), JavaScript, HTML5, CSS3/SCSS, Tailwind. Bắt buộc sử dụng AI trong công việc để nâng cao hiệu suất. Ưu tiên: Có kinh nghiệm debug & tối ưu hiệu năng, bundling, thiết kế/mock API, unit test, tư duy UX tốt.

### Các yêu cầu chấm điểm

- Bắt buộc: VueJS
- Bắt buộc: JavaScript
- Bắt buộc: HTML5
- Bắt buộc: CSS3 OR SCSS
- Bắt buộc: Tailwind
- Bắt buộc: Vue Router
- Bắt buộc: Vuex OR Pinia
- Bắt buộc: API integration
- Bắt buộc: Figma
- Bắt buộc: Git
- Bắt buộc: CI/CD
- Bắt buộc: Frontend security
- Bắt buộc: AI-assisted development
- Ưu tiên: Unit Testing

### vi-frontend-r00718-match

Điểm kỳ vọng đề xuất: **41.38**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 15.08 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| VueJS | required | alias | Vue.js | Vue.js |
| JavaScript | required | none | — | Không có bằng chứng |
| HTML5 | required | none | — | Không có bằng chứng |
| CSS3 | required | none | — | Không có bằng chứng |
| SCSS | required | none | — | Không có bằng chứng |
| Tailwind | required | none | — | Không có bằng chứng |
| Vue Router | required | none | — | Không có bằng chứng |
| Vuex | required | none | — | Không có bằng chứng |
| Pinia | required | none | — | Không có bằng chứng |
| API integration | required | none | — | Không có bằng chứng |
| Figma | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| CI/CD | required | exact | CI/CD | CI/CD (Gitlab, Jenkins) |
| Frontend security | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |
| Unit Testing | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Frontend Developer
Số năm kinh nghiệm: 19
Tóm tắt: Frontend lead with a long career building interfaces that feel fast and effortless to use. I care deeply about accessibility, component reuse, and helping teams ship confidently. After many years I still get a genuine kick out of polishing the last few pixels of an interaction.
Kỹ năng: Blazor, CSS, Communication, React, TypeScript, Html, Vue.js, CI/CD (Gitlab, Jenkins), Python, PHP, .NET
Kinh nghiệm:
- Lead the frontend practice for a product organisation, owning the shared component library and the standards everyone builds against. I guide architectural choices, run design-to-code reviews, and unblock engineers across several squads. A recent focus has been rebuilding our rendering approach to make pages noticeably quicker on slower devices.
- Set the frontend direction for a consumer platform serving a large daily audience. Drove a migration to a modular component model that cut duplication across teams. Mentored engineers and championed accessibility as a default rather than an afterthought.
- Built and maintained complex single-page applications for enterprise clients. Introduced a shared design-token system that kept products visually consistent. Frequently paired with backend teams to refine the contracts between services and the interface.
Học vấn:
- Diplom — Media Informatics

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-frontend-r00069-match

Điểm kỳ vọng đề xuất: **41.38**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 15.08 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| VueJS | required | alias | Vue.js | Vue.js |
| JavaScript | required | exact | JavaScript | JavaScript |
| HTML5 | required | none | — | Không có bằng chứng |
| CSS3 | required | none | — | Không có bằng chứng |
| SCSS | required | none | — | Không có bằng chứng |
| Tailwind | required | none | — | Không có bằng chứng |
| Vue Router | required | none | — | Không có bằng chứng |
| Vuex | required | none | — | Không có bằng chứng |
| Pinia | required | none | — | Không có bằng chứng |
| API integration | required | none | — | Không có bằng chứng |
| Figma | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| CI/CD | required | none | — | Không có bằng chứng |
| Frontend security | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |
| Unit Testing | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Frontend Developer
Số năm kinh nghiệm: 9
Kỹ năng: Html, Communication, JavaScript, Vue.js, TypeScript, Agile Scrum, Jira, C, Traefik
Kinh nghiệm:
- Lead frontend architecture for a complex analytics platform used by enterprise customers. Drove a migration to a component-based design system that cut duplicated UI work across teams. Mentor mid-level developers and set the standards for accessibility and performance across the codebase.
- Built and maintained the customer-facing dashboards for a data-heavy SaaS product. Rebuilt the rendering pipeline for large tables, which removed a long-standing source of lag on big datasets. Worked closely with designers to ship a consistent, responsive interface across devices.
- Developed feature-rich interfaces for several client web applications on a small agency team. Introduced a shared component approach that sped up delivery across concurrent projects. Took ownership of front-end performance and browser compatibility.
Học vấn:
- MSc — Human-Computer Interaction
- BSc — Media Informatics

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-frontend-r00727-hard-neighbor

Điểm kỳ vọng đề xuất: **41.38**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 15.08 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| VueJS | required | alias | Vue.js | Vue.js |
| JavaScript | required | none | — | Không có bằng chứng |
| HTML5 | required | none | — | Không có bằng chứng |
| CSS3 | required | none | — | Không có bằng chứng |
| SCSS | required | none | — | Không có bằng chứng |
| Tailwind | required | none | — | Không có bằng chứng |
| Vue Router | required | none | — | Không có bằng chứng |
| Vuex | required | none | — | Không có bằng chứng |
| Pinia | required | none | — | Không có bằng chứng |
| API integration | required | none | — | Không có bằng chứng |
| Figma | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| CI/CD | required | exact | CI/CD | CI/CD (Gitlab, Jenkins) |
| Frontend security | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |
| Unit Testing | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Frontend Developer
Số năm kinh nghiệm: 24
Tóm tắt: Seasoned frontend leader who has spent a long career turning complex product requirements into clean, maintainable interfaces. Comfortable mentoring teams, setting component standards, and partnering closely with design and backend groups. Still energized by hands-on work and the craft of building polished user experiences.
Kỹ năng: Jira, TypeScript, Confluence, Vue.js, Gitlab, Blazor, Communication, CI/CD (Gitlab, Jenkins), React, Microsoft SQL
Kinh nghiệm:
- Leads a cross-functional frontend group building the company's flagship customer portal. Owns the shared component library and the standards that keep multiple product teams consistent. Mentors developers through code review and pairs regularly with designers to refine interaction patterns.
- Set the technical direction for the client-facing web platform and guided a small team of engineers. Drove a long-running rebuild of the interface architecture that reduced duplicated work across products. Acted as the main liaison between product management and the engineering floor.
- Built and maintained interactive dashboards for enterprise customers. Introduced a structured review process that lifted code quality and onboarding speed. Collaborated with the design team to standardize a reusable pattern set.
Học vấn:
- Diplom — Media Informatics
- Bachelor — Computer Science
- Vocational Diploma — Information Technology

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-frontend-r00379-mismatch

Điểm kỳ vọng đề xuất: **8.2**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 15.38 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 0.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| VueJS | required | none | — | Không có bằng chứng |
| JavaScript | required | exact | JavaScript | JavaScript |
| HTML5 | required | none | — | Không có bằng chứng |
| CSS3 | required | none | — | Không có bằng chứng |
| SCSS | required | none | — | Không có bằng chứng |
| Tailwind | required | none | — | Không có bằng chứng |
| Vue Router | required | none | — | Không có bằng chứng |
| Vuex | required | none | — | Không có bằng chứng |
| Pinia | required | none | — | Không có bằng chứng |
| API integration | required | none | — | Không có bằng chứng |
| Figma | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| CI/CD | required | exact | CI/CD | CI/CD (Gitlab, Jenkins) |
| Frontend security | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |
| Unit Testing | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Software Tester
Số năm kinh nghiệm: 20
Tóm tắt: A lead software tester with two decades of experience building quality strategies for complex distributed systems. I take pride in growing test teams and embedding a culture where defects are caught early and release confidence stays high.
Kỹ năng: Linux, Docker, CI/CD (Gitlab, Jenkins), Agile Scrum, TypeScript, JavaScript, Confluence, Communication, Python, Ansible, WCF
Kinh nghiệm:
- Headed the quality assurance function for a multi-team platform delivery, defining test strategy and coverage goals. Coached testers on exploratory and risk-based approaches and championed earlier defect detection across the pipeline.
- Designed and executed test plans for high-traffic web services and coordinated regression cycles across releases. Worked alongside developers to triage defects and tighten acceptance criteria before each deployment.
- Built and maintained automated test suites that shortened feedback loops for the engineering team. Partnered with product owners to ensure scenarios reflected genuine user journeys.
Học vấn:
- Bachelor of Science — Software Engineering
- Diploma — Software Quality Assurance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-frontend-r00782-mismatch

Điểm kỳ vọng đề xuất: **8.2**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 15.38 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 0.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| VueJS | required | none | — | Không có bằng chứng |
| JavaScript | required | exact | JavaScript | JavaScript |
| HTML5 | required | none | — | Không có bằng chứng |
| CSS3 | required | none | — | Không có bằng chứng |
| SCSS | required | none | — | Không có bằng chứng |
| Tailwind | required | none | — | Không có bằng chứng |
| Vue Router | required | none | — | Không có bằng chứng |
| Vuex | required | none | — | Không có bằng chứng |
| Pinia | required | none | — | Không có bằng chứng |
| API integration | required | none | — | Không có bằng chứng |
| Figma | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| CI/CD | required | exact | CI/CD | CI/CD (Gitlab, Jenkins) |
| Frontend security | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |
| Unit Testing | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Mobile Developer(IOS/Android)
Số năm kinh nghiệm: 16
Tóm tắt: Mobile developer and team lead with a long career building iOS and Android apps from first commit to store release. I enjoy shaping small, focused teams and keeping the architecture simple enough that the next developer can move fast. After many years I still get a kick out of the moment an app finally feels smooth in the hand.
Kỹ năng: Agile Scrum, CI/CD (Gitlab, Jenkins), Linux, Swift, Gitlab, Xamarin/MAUI, Communication, iOS Development (Swift, Objective-C), Avalonia, JavaScript, .NET 7, CSS
Kinh nghiệm:
- Lead a cross-platform mobile team delivering consumer apps for several long-term clients. I set the technical direction, run code reviews, and keep release cadence steady across both stores. Much of my effort goes into coaching mid-level developers and untangling legacy modules nobody wanted to touch.
- Owned the architecture of a flagship Android application used daily by field staff. I rebuilt the offline-sync layer so the app stayed usable in areas with patchy connectivity. I also stood up the team's automated build and signing process, which removed a recurring release headache.
- Built and maintained several iOS apps in the consumer services space. I focused on smooth navigation and tight memory behavior on older devices, where most of our users were. I mentored two junior developers through their first full app releases.
Học vấn:
- Master of Science — Software Engineering
- Bachelor of Science — Computer Systems
- Diploma — Information Technology

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG

## vi-data — Data Analyst Intern (Game Industry)

### Quyết định cần duyệt

- [x] Sinh viên năm cuối được chấp nhận: không tự thêm điều kiện đã tốt nghiệp Bachelor hoặc số năm tối thiểu.
- [x] MSc/MBA/BA không nêu ngành hoặc năm tốt nghiệp: education chưa xác định, cần duyệt, không tự cho 100 hay 0.
- [x] Business Analyst không tự tương đương Data Analyst; kinh nghiệm chung ở CV không đủ kết luận, dùng khoảng điểm.
- [x] Bốn BI tools là OR; game monetization là ưu tiên; không suy tiếng Anh từ việc CV viết bằng tiếng Anh.
- [x] Điều kiện full-time tại văn phòng, mới tốt nghiệp và gắn bó không nằm trong Fit Score kỹ thuật này.

### JD gốc

Tiêu đề: Data Analyst Intern (Game Industry)
Địa điểm: Hà Nội
Loại công việc: Toàn thời gian
Mô tả công việc:
Lên kế hoạch, thực thi và phân tích sâu kết quả A/B test (gameplay, MO), thiết lập tracking và remote config cho các sản phẩm game. Theo dõi hiệu suất game, phân tích chỉ số (retention, funnel, LTV...) và đề xuất cải tiến vận hành. Dựa vào dữ liệu, hỗ trợ ra quyết định xây dựng luồng monetization: thiết kế shop IAP, hỗ trợ quảng cáo IAA, cấu hình network ads. Xử lý, phân tích dữ liệu thô và trực quan hóa theo yêu cầu từ các bộ phận. Phối hợp với các team để tư vấn về sản phẩm dựa trên dữ liệu, báo cáo kết quả và chia sẻ insight nội bộ.
Yêu cầu ứng viên:
Kiến thức (Knowledge) Có nền tảng vững về xác suất – thống kê và tư duy phân tích Có khả năng làm việc full- time 100% tại văn phòng Sinh viên năm cuối hoặc mới tốt nghiệp các chuyên ngành Phân tích dữ liệu, Phân tích kinh doanh, Thống kê, Toán- Tin, Khoa học máy tính hoặc lĩnh vực liên quan Hiểu biết cơ bản về Monetization model và quy trình phát hành game là lợi thế Có kinh nghiệm làm việc thực tế tại vị trí tương đương Ưu tiên ứng viên có hiểu biết về game mobile hoặc casual Kỹ năng (Skill) Thành thạo các công cụ phân tích dữ liệu như SQL, Python Biết sử dụng Power BI / Tableau / Looker / AppScript là điểm cộng Tỉ mỉ, có kỹ năng tổ chức và quản lý công việc tốt Sử dụng thành thạo Google Sheets, Excel, Canva Giao tiếp tiếng Anh thành thạo Kỹ năng phân tích và lập kế hoạch tốt, có khả năng chuyển hóa dữ liệu phức tạp thành insight thực tiễn Có khả năng làm việc độc lập và làm việc nhóm hiệu quả Kỹ năng giao tiếp tốt bằng cả ngôn ngữ nói và viết Thái độ (Attitude) Cẩn thận, trung thực Tích cực, chủ động và có trách nhiệm trong công việc Có thể làm việc trong môi trường tốc độ cao Cam kết gắn bó lâu dài với công ty Thích nghi nhanh, có khả năng chịu được áp lực công việc Tư duy hệ thống, độc lập, khả năng tự học và quản lý công việc cá nhân tốt

### Các yêu cầu chấm điểm

- Bắt buộc: Statistics
- Bắt buộc: SQL
- Bắt buộc: Python
- Bắt buộc: Google Sheets
- Bắt buộc: Excel
- Bắt buộc: Canva
- Ưu tiên: Power BI OR Tableau OR Looker OR AppScript
- Ưu tiên: Game monetization

### vi-data-R_004343-match-format-a

Điểm kỳ vọng đề xuất: **[31.67, 66.67] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 66.67 | 0.4000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 50.0 | 0.1000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.2500 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | unknown [0,100] | 0.1000 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |
| certifications | 0.0 | 0.1500 | CV không khai ngoại ngữ/chứng chỉ tương ứng: không có tín dụng; ngôn ngữ viết CV không chứng minh English fluent. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Statistics | required | exact | Statistics | Statistics |
| SQL | required | exact | SQL | SQL |
| Python | required | exact | Python | Python |
| Google Sheets | required | none | — | Không có bằng chứng |
| Excel | required | exact | Excel | Excel |
| Canva | required | none | — | Không có bằng chứng |
| Power BI | preferred | none | — | Không có bằng chứng |
| Tableau | preferred | exact | Tableau | Tableau |
| Looker | preferred | none | — | Không có bằng chứng |
| AppScript | preferred | none | — | Không có bằng chứng |
| Game monetization | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Business Analyst
Seniority: Senior
Years of experience: 12
Industry: Logistics
Education: MSc
Summary: Business Analyst with 12 years of experience in Logistics.
Skills: ETL, Statistics, Excel, Data Visualization, Pandas, Python, Tableau, SQL
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-data-R_004343-match-format-b

Điểm kỳ vọng đề xuất: **[31.67, 66.67] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 66.67 | 0.4000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 50.0 | 0.1000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.2500 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | unknown [0,100] | 0.1000 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |
| certifications | 0.0 | 0.1500 | CV không khai ngoại ngữ/chứng chỉ tương ứng: không có tín dụng; ngôn ngữ viết CV không chứng minh English fluent. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Statistics | required | exact | Statistics | Statistics |
| SQL | required | exact | SQL | SQL |
| Python | required | exact | Python | Python |
| Google Sheets | required | none | — | Không có bằng chứng |
| Excel | required | exact | Excel | Excel |
| Canva | required | none | — | Không có bằng chứng |
| Power BI | preferred | none | — | Không có bằng chứng |
| Tableau | preferred | exact | Tableau | Tableau |
| Looker | preferred | none | — | Không có bằng chứng |
| AppScript | preferred | none | — | Không có bằng chứng |
| Game monetization | preferred | none | — | Không có bằng chứng |

CV gốc:

Seniority: Senior
Years of experience: 12
Industry: Logistics
Education: MSc
Summary: Business Analyst with 12 years of experience in Logistics.
Skills: ETL, Statistics, Excel, Data Visualization, Pandas, Python, Tableau, SQL
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance
Vị trí ứng tuyển: Business Analyst

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-data-R_004223-match

Điểm kỳ vọng đề xuất: **[31.67, 66.67] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 66.67 | 0.4000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 50.0 | 0.1000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.2500 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | unknown [0,100] | 0.1000 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |
| certifications | 0.0 | 0.1500 | CV không khai ngoại ngữ/chứng chỉ tương ứng: không có tín dụng; ngôn ngữ viết CV không chứng minh English fluent. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Statistics | required | exact | Statistics | Statistics |
| SQL | required | exact | SQL | SQL |
| Python | required | exact | Python | Python |
| Google Sheets | required | none | — | Không có bằng chứng |
| Excel | required | exact | Excel | Excel |
| Canva | required | none | — | Không có bằng chứng |
| Power BI | preferred | exact | Power BI | Power BI |
| Tableau | preferred | exact | Tableau | Tableau |
| Looker | preferred | none | — | Không có bằng chứng |
| AppScript | preferred | none | — | Không có bằng chứng |
| Game monetization | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Business Analyst
Seniority: Senior
Years of experience: 12
Industry: Cybersecurity
Education: MSc
Summary: Business Analyst with 12 years of experience in Cybersecurity.
Skills: Statistics, Pandas, Data Visualization, Power BI, Tableau, Python, SQL, Excel
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-data-R_004984-hard-neighbor

Điểm kỳ vọng đề xuất: **[43.33, 53.33] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 33.33 | 0.4000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 50.0 | 0.1000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.2500 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | unknown [0,100] | 0.1000 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |
| certifications | 0.0 | 0.1500 | CV không khai ngoại ngữ/chứng chỉ tương ứng: không có tín dụng; ngôn ngữ viết CV không chứng minh English fluent. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Statistics | required | none | — | Không có bằng chứng |
| SQL | required | exact | SQL | SQL |
| Python | required | exact | Python | Python |
| Google Sheets | required | none | — | Không có bằng chứng |
| Excel | required | none | — | Không có bằng chứng |
| Canva | required | none | — | Không có bằng chứng |
| Power BI | preferred | exact | Power BI | Power BI |
| Tableau | preferred | none | — | Không có bằng chứng |
| Looker | preferred | none | — | Không có bằng chứng |
| AppScript | preferred | none | — | Không có bằng chứng |
| Game monetization | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Data Analyst
Seniority: Junior
Years of experience: 1
Industry: Gaming
Education: MBA
Summary: Data Analyst with 1 years of experience in Gaming.
Skills: Python, Power BI, Data Visualization, ETL, SQL
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-data-R_002347-mismatch

Điểm kỳ vọng đề xuất: **[18.33, 53.33] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 33.33 | 0.4000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 50.0 | 0.1000 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.2500 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | unknown [0,100] | 0.1000 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |
| certifications | 0.0 | 0.1500 | CV không khai ngoại ngữ/chứng chỉ tương ứng: không có tín dụng; ngôn ngữ viết CV không chứng minh English fluent. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Statistics | required | exact | Statistics | Statistics |
| SQL | required | exact | SQL | SQL |
| Python | required | none | — | Không có bằng chứng |
| Google Sheets | required | none | — | Không có bằng chứng |
| Excel | required | none | — | Không có bằng chứng |
| Canva | required | none | — | Không có bằng chứng |
| Power BI | preferred | exact | Power BI | Power BI |
| Tableau | preferred | none | — | Không có bằng chứng |
| Looker | preferred | none | — | Không có bằng chứng |
| AppScript | preferred | none | — | Không có bằng chứng |
| Game monetization | preferred | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Business Analyst
Seniority: Junior
Years of experience: 1
Industry: Gaming
Education: BA
Summary: Business Analyst with 1 years of experience in Gaming.
Skills: ETL, Statistics, Power BI, SQL, A/B Testing, Pandas
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG

## vi-qa — Senior QA (Automation Tester) - Lương Up To 40M

### Quyết định cần duyệt

- [x] Jira/Trello được đề xuất OR, CSDL là năng lực chung (MySQL là bằng chứng), không coi mọi DB là tương đương nhau.
- [x] Ưu tiên >=2 năm Team Lead giữ ở additional_sections, không biến thành minimum bắt buộc hoặc suy từ tổng số năm.
- [x] Đề xuất Computer Science/Software Engineering/Software and Systems Engineering thuộc ngành liên quan IT; HR cần chốt.
- [x] Diplom — Informatics không có ánh xạ bậc học chắc chắn; education dùng khoảng 0–100.
- [x] Manual QA có kinh nghiệm QA nhưng không tự có Automation Testing; chấm hai nhóm riêng.

### JD gốc

Tiêu đề: Senior QA (Automation Tester) - Lương Up To 40M
Địa điểm: Hà Nội
Loại công việc: Toàn thời gian
Mô tả công việc:
VỀ AWING AWING là công ty công nghệ về quảng cáo tiên phong xây dựng một kênh truyền thông (media platform) hoàn toàn mới tại Việt Nam và Đông Nam Á – không dựa vào nội dung để tạo traffic, mà sử dụng công nghệ và dữ liệu vị trí người dùng thực tế để tạo ra kết nối hiệu quả giữa thương hiệu và hơn 40 triệu người tiêu dùng. Với sự đầu tư chiến lược từ NTT e- Asia (thuộc tập đoàn NTT – Nhật Bản), AWING đang mở rộng mạnh mẽ trong khu vực ASEAN. Vị trí Senior QA là mắt xích quan trọng để đảm bảo tính ổn định và tin cậy của hệ thống khi sản phẩm vươn ra thị trường quốc tế. CHI TIẾT CÔNG VIỆC Xây dựng đội ngũ & Chuẩn hóa quy trình Xây dựng bộ tiêu chuẩn đánh giá chất lượng sản phẩm trước khi đưa ra thị trường. Thiết lập và tối ưu hóa quy trình phối hợp giữa team QA/QC và bộ phận Phát triển (Dev). Kiểm soát chất lượng toàn diện Giám sát và trực tiếp thực hiện kiểm thử các tính năng mới, đảm bảo trải nghiệm người dùng liền mạch và không phát sinh lỗi logic. Chủ trì lập kế hoạch kiểm thử (Test Plan), thiết kế kịch bản (Test Case) cho các nền tảng Web và App trong hệ sinh thái AWING. Hỗ trợ kỹ thuật chuyên sâu Hỗ trợ các team nội bộ, đối tác truy vấn dữ liệ và trích xuất báo cáo kỹ thuật theo yêu cầu. Hỗ trợ team nội bộ, đối tác setup các mẫu HTML/CSS/JS cơ bản theo yêu cầu. Tiếp nhận và trực tiếp hướng dẫn đối tác sử dụng sản phẩm. Làm việc chặt chẽ với đội ngũ Developer để truyền đạt thông tin lỗi một cách chính xác, giúp rút ngắn thời gian fix bug.
Yêu cầu ứng viên:
Tối thiểu 7 năm làm QA/QC, thế mạnh về automation test, ưu tiên có ít nhất 2 năm kinh nghiệm ở vị trí Team Lead hoặc quản lý nhóm. Khả năng chịu áp lực cao. Có khả năng làm việc với CSDL phổ biến. Có khả năng code FE cơ bản (HTML/CSS/JS). Tư duy quản trị tốt, giao tiếp khéo léo nhưng quyết liệt trong việc bảo vệ chất lượng sản phẩm. Kỹ năng quản lý Bug chặt chẽ trên các công cụ như Jira, Trello... Sử dụng thành thạo các tool AI hỗ trợ phục vụ công việc chuyên môn. Khả năng đọc hiểu tài liệu bằng tiếng Anh tốt là lợi thế. Tốt nghiệp đại học chuyên ngành công nghệ thông tin hoặc các chuyên ngành khác liên quan

### Các yêu cầu chấm điểm

- Bắt buộc: Automation Testing
- Bắt buộc: Databases
- Bắt buộc: HTML
- Bắt buộc: CSS
- Bắt buộc: JS
- Bắt buộc: Jira OR Trello
- Bắt buộc: AI-assisted development

### vi-qa-r00278-match

Điểm kỳ vọng đề xuất: **69.22**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 42.29 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | 100.0 | 0.1333 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Automation Testing | required | exact | Automation Testing | Drove the test automation effort |
| Databases | required | none | — | Không có bằng chứng |
| HTML | required | none | — | Không có bằng chứng |
| CSS | required | none | — | Không có bằng chứng |
| JS | required | alias | JavaScript | JavaScript |
| Jira | required | exact | Jira | Jira |
| Trello | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Quality Assurance (QA) Engineer
Số năm kinh nghiệm: 10
Tóm tắt: A senior QA engineer who cares as much about why a defect happened as about catching it. I have spent the past decade building test practices that give teams the confidence to release often without nasty surprises.
Kỹ năng: TypeScript, JavaScript, CI/CD (Gitlab, Jenkins), Confluence, Gitlab, Docker, Java, Jira, Nginx, Golang
Kinh nghiệm:
- Own the test strategy across two product squads, balancing exploratory testing with a maintainable automation suite. I coach developers to write better checks at the unit level so the team catches problems earlier. Much of my impact comes from turning flaky, slow pipelines into ones people actually trust.
- Led quality for a customer portal rebuild, setting the entry and exit criteria for each release. I introduced risk-based test planning that focused effort where defects hurt most. Mentored two testers from manual roles into confident automation contributors.
- Drove the test automation effort for a high-traffic web application, replacing brittle scripts with a stable, layered suite. I worked closely with developers to make testability a design concern rather than an afterthought. Owned the reporting that gave stakeholders a clear view of release readiness.
Học vấn:
- Bachelor of Science — Computer Science
- Postgraduate Certificate — Software Quality and Testing
- Diploma — Information Technology

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-qa-r00962-match

Điểm kỳ vọng đề xuất: **63.51**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 42.29 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 82.86 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | 100.0 | 0.1333 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Automation Testing | required | exact | Automation Testing | Designed and maintained automated regression suites |
| Databases | required | none | — | Không có bằng chứng |
| HTML | required | none | — | Không có bằng chứng |
| CSS | required | none | — | Không có bằng chứng |
| JS | required | alias | JavaScript | JavaScript |
| Jira | required | exact | Jira | Jira |
| Trello | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Quality Assurance (QA) Engineer
Số năm kinh nghiệm: 4
Tóm tắt: QA engineer focused on building reliable test coverage and catching defects before they reach customers. I value clear reproduction steps, maintainable automation, and close collaboration with developers.
Kỹ năng: Communication, Java, Confluence, Linux, Gitlab, JavaScript, Jira, TypeScript, Scala, Docker
Kinh nghiệm:
- Designed and maintained automated regression suites for a multi-team product and triaged defects across releases. Partnered with developers to add testability hooks and reduced flaky tests substantially. Reported quality metrics that shaped release go/no-go decisions.
- Wrote and executed test plans for web features and coordinated exploratory testing sessions before each release. Built a reusable set of API test cases that improved coverage of backend services. Worked closely with support to reproduce and verify field-reported issues.
- Executed manual test cases and logged detailed defect reports for a growing mobile and web product. Learned automation basics and contributed scripts for repetitive smoke checks. Helped maintain the team's test case repository and documentation.
Học vấn:
- Bachelor of Engineering — Software and Systems Engineering

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-qa-r00834-hard-neighbor

Điểm kỳ vọng đề xuất: **[48.57, 61.9] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 28.57 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | unknown [0,100] | 0.1333 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Automation Testing | required | exact | Automation Testing | Leads the automation strategy |
| Databases | required | documented | MySQL | MySQL |
| HTML | required | none | — | Không có bằng chứng |
| CSS | required | none | — | Không có bằng chứng |
| JS | required | none | — | Không có bằng chứng |
| Jira | required | none | — | Không có bằng chứng |
| Trello | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Automated QA
Số năm kinh nghiệm: 21
Tóm tắt: Test automation leader with two decades of experience building quality engineering practices from the ground up. Has guided teams through the shift from manual regression to fully automated, continuously running suites. Cares most about giving developers fast, trustworthy feedback.
Kỹ năng: Spring, Gitlab, C, Communication, MySQL, Confluence, Docker, C#, Laravel
Kinh nghiệm:
- Leads the automation strategy for several product teams, building a shared framework that runs regression suites on every change. Coaches engineers on writing maintainable tests and reviews coverage gaps each release. Drove the move to fully automated release gating.
- Designed and maintained end-to-end automated suites for a large web platform and cut nightly run times through parallel execution. Partnered with developers to make features testable by design. Mentored the team on debugging flaky tests.
- Built the first automated regression layer for a product that had relied entirely on manual checks. Integrated the suite into the build pipeline so failures surfaced immediately. Reported quality trends to the engineering leads each sprint.
Học vấn:
- Diplom — Informatics

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-qa-r00150-mismatch

Điểm kỳ vọng đề xuất: **20.95**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 14.29 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 0.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | 100.0 | 0.1333 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Automation Testing | required | none | — | Không có bằng chứng |
| Databases | required | none | — | Không có bằng chứng |
| HTML | required | none | — | Không có bằng chứng |
| CSS | required | none | — | Không có bằng chứng |
| JS | required | none | — | Không có bằng chứng |
| Jira | required | exact | Jira | Jira |
| Trello | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Frontend Developer
Số năm kinh nghiệm: 17
Tóm tắt: Lead frontend developer with a long history of shipping accessible, performant interfaces and bringing junior engineers along the way. I care about the craft of the front end, from interaction detail down to bundle size, and about leading teams that ship without burning out.
Kỹ năng: Jira, React, Confluence, CI/CD (Gitlab, Jenkins), Linux, Agile Scrum, Communication, Gitlab, Ansible, Android Development (Java, Kotlin), Laravel
Kinh nghiệm:
- Lead the frontend architecture for a multi-product web platform and set the standards the wider team builds against. Drove a rebuild of the component library that cut duplicated UI work and noticeably improved load performance on key pages.
- Owned the front end of a customer-facing dashboard and mentored two mid-level developers. Led an accessibility overhaul that brought the product up to a far stronger standard without slowing delivery.
- Built and maintained responsive interfaces for several client products and championed a shared design-token approach. Reworked the front-end build pipeline so the team shipped smaller, faster bundles.
Học vấn:
- Bachelor of Science — Software Engineering

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### vi-qa-r00118-mismatch

Điểm kỳ vọng đề xuất: **53.98**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 13.71 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |
| education | 100.0 | 0.1333 | QA: Bachelor và ngành IT/CS/SE liên quan đề xuất 100; Diplom chưa rõ bậc học: unknown. Data Intern: thiếu ngành/recency, chưa xác định; không tự suy từ MSc/MBA/BA. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Automation Testing | required | none | — | Không có bằng chứng |
| Databases | required | none | — | Không có bằng chứng |
| HTML | required | none | — | Không có bằng chứng |
| CSS | required | none | — | Không có bằng chứng |
| JS | required | alias | JavaScript | JavaScript |
| Jira | required | none | — | Không có bằng chứng |
| Trello | required | none | — | Không có bằng chứng |
| AI-assisted development | required | none | — | Không có bằng chứng |

CV gốc:

Vị trí ứng tuyển: Manual QA
Số năm kinh nghiệm: 17
Tóm tắt: Lead manual QA with a long track record of building test processes from scratch and raising quality bars across teams. I care about catching the issues real users would hit and about mentoring testers to think critically rather than just follow scripts.
Kỹ năng: Docker, Python, Linux, Gitlab, Agile Scrum, CI/CD (Gitlab, Jenkins), JavaScript, Azure, Blazor
Kinh nghiệm:
- Lead a team of manual testers across several product lines, owning test strategy, planning, and release sign-off. Built a structured test-case library and review process that improved coverage and reduced escaped defects. Coordinate closely with developers and product owners to prioritize testing against business risk.
- Designed and executed manual test plans for web and mobile applications across multiple release cycles. Introduced exploratory testing sessions that surfaced usability issues automated checks were missing. Mentored junior testers and helped define the team's defect triage workflow.
- Tested customer-facing features against requirements and reported defects with clear, reproducible steps. Maintained regression suites and verified fixes ahead of each deployment. Worked with support to investigate and reproduce issues reported from production.
Học vấn:
- Bachelor of Science — Computer Science
- Professional Diploma — Software Quality Assurance
- Certificate of Higher Education — Information Technology

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG

## en-fullstack — Full Stack Engineer

### Quyết định cần duyệt

- [x] Cybersecurity là bối cảnh công ty, chưa phải điều kiện kinh nghiệm domain bắt buộc.
- [x] CV summary gắn vai trò và số năm được dùng như lời khai, không phải kinh nghiệm đã xác minh; không gán vai trò đó cho từng employment.
- [x] Software/Backend Engineer có thể liên quan Full Stack nhưng CV không đủ scope; dùng khoảng 0–100 cho experience.
- [x] Junior không tự chuyển thành số năm hoặc bằng cấp; không tự yêu cầu tiếng Anh từ ngôn ngữ tài liệu.

### JD gốc

Job title: Full Stack Engineer
Seniority: Junior
Industry: Cybersecurity
Description: We are hiring a Full Stack Engineer to support teams in Cybersecurity.
Must-have skills: Git, OOP, CI/CD, Java
Nice-to-have skills: Docker
Responsibilities:
- Deliver high-quality work aligned with goals and timelines
- Collaborate with stakeholders and communicate progress clearly
- Improve processes and contribute to measurable outcomes
Requirements:
- Relevant experience and ability to learn quickly
- Strong communication and ownership mindset
- Comfort working with tools, data, and cross-functional teams

### Các yêu cầu chấm điểm

- Bắt buộc: Git
- Bắt buộc: OOP
- Bắt buộc: CI/CD
- Bắt buộc: Java
- Ưu tiên: Docker

### en-j_000003-R_008183-match-format-a

Điểm kỳ vọng đề xuất: **100.0**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 100.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | exact | Git | Git |
| OOP | required | exact | OOP | OOP |
| CI/CD | required | exact | CI/CD | CI/CD |
| Java | required | exact | Java | Java |
| Docker | preferred | exact | Docker | Docker |

CV gốc:

Role: Full Stack Engineer
Seniority: Mid
Years of experience: 2
Industry: Gaming
Education: BA
Summary: Full Stack Engineer with 2 years of experience in Gaming.
Skills: Java, OOP, Git, JavaScript, Databases, CI/CD, Unit Testing, Docker
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000003-R_008183-match-format-b

Điểm kỳ vọng đề xuất: **100.0**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 100.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | exact | Git | Git |
| OOP | required | exact | OOP | OOP |
| CI/CD | required | exact | CI/CD | CI/CD |
| Java | required | exact | Java | Java |
| Docker | preferred | exact | Docker | Docker |

CV gốc:

Seniority: Mid
Years of experience: 2
Industry: Gaming
Education: BA
Summary: Full Stack Engineer with 2 years of experience in Gaming.
Skills: Java, OOP, Git, JavaScript, Databases, CI/CD, Unit Testing, Docker
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance
Role: Full Stack Engineer

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000003-R_007527-match

Điểm kỳ vọng đề xuất: **100.0**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 100.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | exact | Git | Git |
| OOP | required | exact | OOP | OOP |
| CI/CD | required | exact | CI/CD | CI/CD |
| Java | required | exact | Java | Java |
| Docker | preferred | exact | Docker | Docker |

CV gốc:

Role: Full Stack Engineer
Seniority: Junior
Years of experience: 1
Industry: Gaming
Education: High School
Summary: Full Stack Engineer with 1 years of experience in Gaming.
Skills: Databases, OOP, Docker, Java, Git, CI/CD, REST APIs, Unit Testing
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000003-R_008398-hard-neighbor

Điểm kỳ vọng đề xuất: **[26.67, 60.0] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 25.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | exact | Git | Git |
| OOP | required | none | — | Không có bằng chứng |
| CI/CD | required | none | — | Không có bằng chứng |
| Java | required | none | — | Không có bằng chứng |
| Docker | preferred | exact | Docker | Docker |

CV gốc:

Role: Software Engineer
Seniority: Junior
Years of experience: 2
Industry: Cybersecurity
Education: MSc
Summary: Software Engineer with 2 years of experience in Cybersecurity.
Skills: Python, JavaScript, Git, Databases, Docker
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000003-R_007455-mismatch

Điểm kỳ vọng đề xuất: **[26.67, 60.0] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 50.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | none | — | Không có bằng chứng |
| OOP | required | exact | OOP | OOP |
| CI/CD | required | none | — | Không có bằng chứng |
| Java | required | exact | Java | Java |
| Docker | preferred | none | — | Không có bằng chứng |

CV gốc:

Role: Backend Engineer
Seniority: Junior
Years of experience: 2
Industry: Cybersecurity
Education: High School
Summary: Backend Engineer with 2 years of experience in Cybersecurity.
Skills: OOP, Python, Unit Testing, Java, REST APIs
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG

## en-backend — Backend Engineer

### Quyết định cần duyệt

- [x] Logistics là bối cảnh, không tự thành must-have; Senior không có số năm định lượng.
- [x] Software Engineer không tự được gán Backend Engineer; dùng khoảng điểm kinh nghiệm nếu scope chưa rõ.
- [x] CV summary là lời khai về role/years, không tạo company, dates hoặc gán title cho ba bullet chung.

### JD gốc

Job title: Backend Engineer
Seniority: Senior
Industry: Logistics
Description: We are hiring a Backend Engineer to support teams in Logistics.
Must-have skills: Git, Docker, Databases
Nice-to-have skills: Java
Responsibilities:
- Deliver high-quality work aligned with goals and timelines
- Collaborate with stakeholders and communicate progress clearly
- Improve processes and contribute to measurable outcomes
Requirements:
- Relevant experience and ability to learn quickly
- Strong communication and ownership mindset
- Comfort working with tools, data, and cross-functional teams

### Các yêu cầu chấm điểm

- Bắt buộc: Git
- Bắt buộc: Docker
- Bắt buộc: Databases
- Ưu tiên: Java

### en-j_000025-R_005403-match

Điểm kỳ vọng đề xuất: **82.22**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 66.67 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | exact | Git | Git |
| Docker | required | none | — | Không có bằng chứng |
| Databases | required | exact | Databases | Databases |
| Java | preferred | exact | Java | Java |

CV gốc:

Role: Backend Engineer
Seniority: Senior
Years of experience: 10
Industry: Retail
Education: MBA
Summary: Backend Engineer with 10 years of experience in Retail.
Skills: Git, Databases, Java, OOP, Python
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000025-R_008123-match

Điểm kỳ vọng đề xuất: **82.22**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 66.67 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | exact | Git | Git |
| Docker | required | none | — | Không có bằng chứng |
| Databases | required | exact | Databases | Databases |
| Java | preferred | exact | Java | Java |

CV gốc:

Role: Backend Engineer
Seniority: Senior
Years of experience: 9
Industry: SaaS
Education: High School
Summary: Backend Engineer with 9 years of experience in SaaS.
Skills: Git, OOP, Python, Java, JavaScript, REST APIs, Databases, Unit Testing
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000025-R_007723-hard-neighbor

Điểm kỳ vọng đề xuất: **[35.56, 68.89] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 66.67 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | exact | Git | Git |
| Docker | required | none | — | Không có bằng chứng |
| Databases | required | exact | Databases | Databases |
| Java | preferred | none | — | Không có bằng chứng |

CV gốc:

Role: Software Engineer
Seniority: Senior
Years of experience: 12
Industry: Logistics
Education: BA
Summary: Software Engineer with 12 years of experience in Logistics.
Skills: JavaScript, Python, OOP, CI/CD, Unit Testing, Git, Databases
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000025-R_005658-mismatch

Điểm kỳ vọng đề xuất: **[35.56, 68.89] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 66.67 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | exact | Git | Git |
| Docker | required | exact | Docker | Docker |
| Databases | required | none | — | Không có bằng chứng |
| Java | preferred | none | — | Không có bằng chứng |

CV gốc:

Role: Software Engineer
Seniority: Senior
Years of experience: 12
Industry: Logistics
Education: High School
Summary: Software Engineer with 12 years of experience in Logistics.
Skills: Git, REST APIs, CI/CD, JavaScript, Python, Docker
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000025-R_000314-mismatch

Điểm kỳ vọng đề xuất: **[35.56, 68.89] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 66.67 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| Git | required | exact | Git | Git |
| Docker | required | exact | Docker | Docker |
| Databases | required | none | — | Không có bằng chứng |
| Java | preferred | none | — | Không có bằng chứng |

CV gốc:

Role: Software Engineer
Seniority: Senior
Years of experience: 12
Industry: Logistics
Education: BA
Summary: Software Engineer with 12 years of experience in Logistics.
Skills: OOP, CI/CD, JavaScript, REST APIs, Git, Docker, Python, Unit Testing
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG

## en-data — Data Analyst

### Quyết định cần duyệt

- [x] Healthcare là bối cảnh; Business Analyst có overlap nhưng CV chung chưa đủ chứng minh Data Analyst: experience dùng khoảng điểm.
- [x] Không coi Power BI tương đương Tableau, Python tương đương Pandas hoặc nhiều năm tương đương đủ kỹ năng.
- [x] Không suy bằng cấp/ngành học bắt buộc khi JD không nêu.

### JD gốc

Job title: Data Analyst
Seniority: Junior
Industry: Healthcare
Description: We are hiring a Data Analyst to support teams in Healthcare.
Must-have skills: A/B Testing, Excel, Statistics, Tableau, SQL
Nice-to-have skills: Pandas
Responsibilities:
- Deliver high-quality work aligned with goals and timelines
- Collaborate with stakeholders and communicate progress clearly
- Improve processes and contribute to measurable outcomes
Requirements:
- Relevant experience and ability to learn quickly
- Strong communication and ownership mindset
- Comfort working with tools, data, and cross-functional teams

### Các yêu cầu chấm điểm

- Bắt buộc: A/B Testing
- Bắt buộc: Excel
- Bắt buộc: Statistics
- Bắt buộc: Tableau
- Bắt buộc: SQL
- Ưu tiên: Pandas

### en-j_000029-R_007126-match

Điểm kỳ vọng đề xuất: **89.33**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 80.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| A/B Testing | required | exact | A/B Testing | A/B Testing |
| Excel | required | none | — | Không có bằng chứng |
| Statistics | required | exact | Statistics | Statistics |
| Tableau | required | exact | Tableau | Tableau |
| SQL | required | exact | SQL | SQL |
| Pandas | preferred | exact | Pandas | Pandas |

CV gốc:

Role: Data Analyst
Seniority: Senior
Years of experience: 7
Industry: FinTech
Education: BA
Summary: Data Analyst with 7 years of experience in FinTech.
Skills: Tableau, A/B Testing, ETL, SQL, Power BI, Data Visualization, Pandas, Statistics
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000029-R_003274-match

Điểm kỳ vọng đề xuất: **89.33**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 80.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| A/B Testing | required | exact | A/B Testing | A/B Testing |
| Excel | required | exact | Excel | Excel |
| Statistics | required | none | — | Không có bằng chứng |
| Tableau | required | exact | Tableau | Tableau |
| SQL | required | exact | SQL | SQL |
| Pandas | preferred | exact | Pandas | Pandas |

CV gốc:

Role: Data Analyst
Seniority: Junior
Years of experience: 2
Industry: FinTech
Education: BSc
Summary: Data Analyst with 2 years of experience in FinTech.
Skills: Tableau, Pandas, A/B Testing, SQL, Excel
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000029-R_003594-match

Điểm kỳ vọng đề xuất: **76.0**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 80.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| A/B Testing | required | exact | A/B Testing | A/B Testing |
| Excel | required | none | — | Không có bằng chứng |
| Statistics | required | exact | Statistics | Statistics |
| Tableau | required | exact | Tableau | Tableau |
| SQL | required | exact | SQL | SQL |
| Pandas | preferred | none | — | Không có bằng chứng |

CV gốc:

Role: Data Analyst
Seniority: Senior
Years of experience: 11
Industry: Logistics
Education: MSc
Summary: Data Analyst with 11 years of experience in Logistics.
Skills: Python, Power BI, SQL, A/B Testing, Statistics, ETL, Tableau, Data Visualization
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000029-R_009863-hard-neighbor

Điểm kỳ vọng đề xuất: **[32.0, 65.33] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 60.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| A/B Testing | required | exact | A/B Testing | A/B Testing |
| Excel | required | exact | Excel | Excel |
| Statistics | required | none | — | Không có bằng chứng |
| Tableau | required | none | — | Không có bằng chứng |
| SQL | required | exact | SQL | SQL |
| Pandas | preferred | none | — | Không có bằng chứng |

CV gốc:

Role: Business Analyst
Seniority: Junior
Years of experience: 2
Industry: Healthcare
Education: High School
Summary: Business Analyst with 2 years of experience in Healthcare.
Skills: A/B Testing, Data Visualization, ETL, SQL, Excel
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000029-R_007869-mismatch

Điểm kỳ vọng đề xuất: **[32.0, 65.33] (chưa chốt)**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 60.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | unknown [0,100] | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| A/B Testing | required | exact | A/B Testing | A/B Testing |
| Excel | required | exact | Excel | Excel |
| Statistics | required | exact | Statistics | Statistics |
| Tableau | required | none | — | Không có bằng chứng |
| SQL | required | none | — | Không có bằng chứng |
| Pandas | preferred | none | — | Không có bằng chứng |

CV gốc:

Role: Business Analyst
Seniority: Junior
Years of experience: 2
Industry: Healthcare
Education: BSc
Summary: Business Analyst with 2 years of experience in Healthcare.
Skills: A/B Testing, ETL, Data Visualization, Python, Excel, Statistics, Power BI
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG

## en-software — Software Engineer

### Quyết định cần duyệt

- [x] Travel là bối cảnh, không tự thành điều kiện bắt buộc.
- [x] Backend Engineer là vai trò hẹp có liên quan Software Engineer, nhưng CV bullet chung: đề xuất experience 100, cần HR duyệt.
- [x] Không suy Unit Testing từ CI/CD, Git từ Gitlab, hoặc Python từ Java.

### JD gốc

Job title: Software Engineer
Seniority: Mid
Industry: Travel
Description: We are hiring a Software Engineer to support teams in Travel.
Must-have skills: OOP, Python, Git, Unit Testing
Nice-to-have skills: Docker
Responsibilities:
- Deliver high-quality work aligned with goals and timelines
- Collaborate with stakeholders and communicate progress clearly
- Improve processes and contribute to measurable outcomes
Requirements:
- Relevant experience and ability to learn quickly
- Strong communication and ownership mindset
- Comfort working with tools, data, and cross-functional teams

### Các yêu cầu chấm điểm

- Bắt buộc: OOP
- Bắt buộc: Python
- Bắt buộc: Git
- Bắt buộc: Unit Testing
- Ưu tiên: Docker

### en-j_000033-R_008146-match

Điểm kỳ vọng đề xuất: **100.0**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 100.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| OOP | required | exact | OOP | OOP |
| Python | required | exact | Python | Python |
| Git | required | exact | Git | Git |
| Unit Testing | required | exact | Unit Testing | Unit Testing |
| Docker | preferred | exact | Docker | Docker |

CV gốc:

Role: Software Engineer
Seniority: Mid
Years of experience: 5
Industry: Retail
Education: MSc
Summary: Software Engineer with 5 years of experience in Retail.
Skills: Databases, Python, Git, Docker, Unit Testing, REST APIs, JavaScript, OOP
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000033-R_001893-match

Điểm kỳ vọng đề xuất: **86.67**; tolerance: ±2.0.
Nhãn technical relevance cũ: True; đề xuất mới: True.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 75.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| OOP | required | exact | OOP | OOP |
| Python | required | exact | Python | Python |
| Git | required | none | — | Không có bằng chứng |
| Unit Testing | required | exact | Unit Testing | Unit Testing |
| Docker | preferred | exact | Docker | Docker |

CV gốc:

Role: Software Engineer
Seniority: Senior
Years of experience: 12
Industry: E-commerce
Education: MSc
Summary: Software Engineer with 12 years of experience in E-commerce.
Skills: Docker, OOP, CI/CD, Python, Unit Testing
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000033-R_007503-hard-neighbor

Điểm kỳ vọng đề xuất: **60.0**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 50.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| OOP | required | exact | OOP | OOP |
| Python | required | exact | Python | Python |
| Git | required | none | — | Không có bằng chứng |
| Unit Testing | required | none | — | Không có bằng chứng |
| Docker | preferred | none | — | Không có bằng chứng |

CV gốc:

Role: Backend Engineer
Seniority: Mid
Years of experience: 6
Industry: Travel
Education: BA
Summary: Backend Engineer with 6 years of experience in Travel.
Skills: OOP, JavaScript, Python, REST APIs, Java
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000033-R_001385-mismatch

Điểm kỳ vọng đề xuất: **60.0**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 50.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 0.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| OOP | required | exact | OOP | OOP |
| Python | required | none | — | Không có bằng chứng |
| Git | required | none | — | Không có bằng chứng |
| Unit Testing | required | exact | Unit Testing | Unit Testing |
| Docker | preferred | none | — | Không có bằng chứng |

CV gốc:

Role: Backend Engineer
Seniority: Mid
Years of experience: 6
Industry: Travel
Education: MBA
Summary: Backend Engineer with 6 years of experience in Travel.
Skills: Databases, Unit Testing, Java, CI/CD, OOP
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG


### en-j_000033-R_004286-mismatch

Điểm kỳ vọng đề xuất: **60.0**; tolerance: ±2.0.
Nhãn technical relevance cũ: False; đề xuất mới: False.

| Tiêu chí | Điểm đề xuất | Weight normalized | Căn cứ |
| --- | --- | --- | --- |
| required_skills | 25.0 | 0.5333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| preferred_projects | 100.0 | 0.1333 | Trung bình tín dụng của từng nhóm; OR lấy max, không cộng điểm từng phương án. |
| relevant_experience | 100.0 | 0.3333 | Vai trò/bằng chứng liên quan được đối chiếu thủ công. Có mốc năm: 40% years + 60% role; không liên quan: 0. QA 4/7 năm: 40% × (4/7 × 100) + 60% × 100 = 82.86. Scope không đủ rõ: unknown 0–100, không tự gán employment title. |

| Yêu cầu | Loại | Đáp án | Candidate | Trích dẫn CV |
| --- | --- | --- | --- | --- |
| OOP | required | none | — | Không có bằng chứng |
| Python | required | exact | Python | Python |
| Git | required | none | — | Không có bằng chứng |
| Unit Testing | required | none | — | Không có bằng chứng |
| Docker | preferred | exact | Docker | Docker |

CV gốc:

Role: Software Engineer
Seniority: Mid
Years of experience: 5
Industry: Travel
Education: BSc
Summary: Software Engineer with 5 years of experience in Travel.
Skills: Python, Docker, Databases, REST APIs, Java
Experience:
- Delivered results using structured workflows and clear communication
- Collaborated with stakeholders to define needs and execute tasks
- Maintained reporting and documentation to support team performance

- [x] Đã duyệt structured_cv, pairing, criterion và tổng điểm.
- Người duyệt: Dat; ngày: 15/10; ghi chú/chỉnh sửa: KHÔNG
