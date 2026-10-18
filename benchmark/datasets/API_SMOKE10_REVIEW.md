# Duyệt HTTP smoke 10 ca

Đọc JD/CV và đáp án trước khi chạy; sửa JSON nếu cần.
Không kế thừa duyệt cũ: đổi `reviewed: true` từng ca, `status: approved`, `reviewer: Dat`,
`reviewed_on: YYYY-MM-DD` ở JSON sau khi chốt. Tick Markdown chỉ là ghi chú.

- [x] Chốt mức khá MVP: ≥70% ca pass, ≥90% hoàn tất, P95 CV ≤40s; vẫn báo target gốc >80%/<3s.
Một ca phải đúng kết luận, điểm, các skill/tiêu chí và hoàn tất giải thích LLM. Không sửa nhãn theo output.

## vi-java-r00040-match-format-a

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `not_fit`; điểm 16.41–16.41 ±2.0.
- Nguồn: `benchmark/datasets/mvp40_8jd_40cv_v3_smoke.json` / `vi-java-r00040-match-format-a`.

### JD

Tiêu đề: Java Software Engineer - MSCV 233-2
Địa điểm: Hồ Chí Minh
Loại công việc: Toàn thời gian
Mô tả công việc:
Công ty vốn Nhật chuyên cung cấp dịch vụ điện toán đám mây (SaaS) Nội dung công việc:Phát triển hệ thống quản lý chi phí và công tác phí dành cho các doanh nghiệp đang được sử dụng tại Nhật Bản - Nâng cao và cải thiện chất lượng sản phẩm - Nâng cao kỹ năng chuyên môn để có cơ hội thử thách trở thành Team Leader trong tương lai - Phối hợp với Team Leader và các thành viên trong nhóm để hoàn thànhdự án được giao đúng thời hạn. - Lập báo cáo hằng ngày để theo dõi và quản lý tiến độ - Chủ động sử dụng các công cụ AI như Github copilot, Gemini, Claude, Chat GPT,...trong công việc Thời gian làm việc: 80~ 170 (Thứ 2~ thứ 6) - Ngày nghỉ: Thứ 7, Chủ nhật và các ngày lễ Địa điểm làm việc: Phường Trung Mỹ Tây(Quận 12), TP. HCM
Yêu cầu ứng viên:
Yêu cầu: - Trên 3 năm kinh nghiệm về kiến thức và đam mê lập trình ứng dụng web với: + JavaScript, jQuery. + Các Frameworks như Spring hay Struts, Seasar2, Hibernate,.. + Ngôn ngữ: Java + PostgreSQL, MySQL... - Có khả năng research để giải quyết các vấn đề về kĩ thuật. - Có kinh nghiệm DevOps: Git, GitHub, Jenkins,Docker - Có khả năng tạo/trình bày tài liệu kỹ thuật dễ hiểu và chia sẻ kiến thức với đồng nghiệp - Có kinh nghiệm Automation test: Jmeter, JUnit, Selenium Ưu tiên: - Hiểu quy trình và phong cách làm việc tại công ty Nhật - Sử dụng hiệu quả các công cụ AI như Github copilot, Gemini, Claude, Chat GPT,... - Đọc hiểu tài liệu bằng tiếng Anh tốt - Có khả năng giao tiếp tốt - Có khả năng đọc, hiểu và phân tích yêu cầu nghiệp vụ từ phía khách hàng - Có khả năng phát hiện và giải quyết vấn đề tốt

### CV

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

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "JavaScript": true,
    "jQuery": false,
    "Java": true,
    "Spring / Struts / Seasar2 / Hibernate": false,
    "PostgreSQL": false,
    "MySQL": false,
    "Git": false,
    "GitHub": false,
    "Jenkins": true,
    "Docker": true,
    "Jmeter": false,
    "JUnit": false,
    "Selenium": false,
    "AI-assisted development": false
  },
  "criteria": {
    "required_skills": "err",
    "preferred_projects": "err",
    "relevant_experience": "unknown"
  }
}
```

## en-j_000003-R_008183-match-format-a

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `insufficient_evidence`; điểm 66.67–100.0 ±2.0.
- Nguồn: `benchmark/datasets/mvp40_8jd_40cv_v3_smoke.json` / `en-j_000003-R_008183-match-format-a`.

### JD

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

### CV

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

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "Git": true,
    "OOP": true,
    "CI/CD": true,
    "Java": true,
    "Docker": true
  },
  "criteria": {
    "required_skills": "match",
    "preferred_projects": "match",
    "relevant_experience": "unknown"
  }
}
```

## en-j_000003-R_007455-mismatch

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `not_fit`; điểm 26.67–60.0 ±2.0.
- Nguồn: `benchmark/datasets/mvp40_8jd_40cv_v3_smoke.json` / `en-j_000003-R_007455-mismatch`.

### JD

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

### CV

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

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "Git": false,
    "OOP": true,
    "CI/CD": false,
    "Java": true,
    "Docker": false
  },
  "criteria": {
    "required_skills": "warn",
    "preferred_projects": "err",
    "relevant_experience": "unknown"
  }
}
```

## vi-followup-backend-match

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `fit`; điểm 100.0–100.0 ±2.0.
- Nguồn: `benchmark/datasets/matching_followup_smoke_20261016.json` / `vi-followup-backend-match`.

### JD

JOB DESCRIPTION
Backend Platform Engineer
Phát triển API phục vụ quản lý đơn hàng, tối ưu truy vấn và triển khai dịch vụ nội bộ.
Kỹ năng bắt buộc:
- Python
- FastAPI
- PostgreSQL
- MySQL
- CI/CD
- Jenkins
- Docker
Kinh nghiệm bắt buộc:
- Ít nhất 3 năm kinh nghiệm làm việc toàn thời gian ở vai trò Backend Engineer.
Học vấn bắt buộc:
- Bachelor of Computer Science.
Chứng chỉ bắt buộc:
- CKA còn hiệu lực.
Kỹ năng ưu tiên:
- Terraform

### CV

CURRICULUM VITAE
NGUYEN QUANG HAI
Professional summary:
Backend Engineer with 5 years of professional experience.
Kỹ năng: Python, FastAPI, PostgreSQL, MySQL, CI/CD (GitLab, Jenkins), Docker, Terraform.
Work experience:
Backend Engineer | Meridian Software
2020-01 - 2025-01
- Backend Engineer làm việc toàn thời gian, xây dựng API quản lý đơn hàng.
- Tối ưu truy vấn PostgreSQL và MySQL; kiểm thử API bằng Python và FastAPI.
- Triển khai Docker bằng CI/CD (GitLab, Jenkins); quản lý hạ tầng bằng Terraform.
Education:
Bachelor of Computer Science | City Institute of Technology | 2015-09 - 2019-06
Certifications:
CKA | CNCF | issued 2025-01 | expires 2028-01

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "Python": true,
    "FastAPI": true,
    "PostgreSQL": true,
    "MySQL": true,
    "CI/CD": true,
    "Jenkins": true,
    "Docker": true,
    "Terraform": true
  },
  "criteria": {
    "required_skills": "match",
    "preferred_projects": "match",
    "relevant_experience": "match",
    "education": "match",
    "certifications": "match"
  }
}
```

## en-followup-ai-match

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `fit`; điểm 100.0–100.0 ±2.0.
- Nguồn: `benchmark/datasets/matching_followup_smoke_20261016.json` / `en-followup-ai-match`.

### JD

JOB DESCRIPTION
AI Engineer - Knowledge Applications
Build grounded document-search assistants, evaluate retrieval quality and maintain reliable APIs.
Required skills:
- Python
- FastAPI / Flask
- PostgreSQL
- RAG
- LLM
- Docker
Experience requirements:
- At least 3 years of full-time professional experience as an AI Engineer building LLM applications and RAG systems.
Education requirements:
- Bachelor of Computer Science.
Required certifications:
- A current CKA certification is required.
Preferred skills:
- MLflow

### CV

CURRICULUM VITAE
TRAN MINH KHOA
Professional summary:
AI Engineer with 5 years of professional experience.
Technical skills: Python, Flask, PostgreSQL, RAG, LLM, Docker, MLflow.
Work experience:
AI Engineer | Meridian Software
2020-01 - 2025-01
- Full-time AI Engineer building LLM applications and RAG systems for enterprise search.
- Implemented retrieval evaluation and grounded answer checks for RAG systems.
- Served Python and Flask APIs with PostgreSQL and Docker; tracked experiments in MLflow.
Education:
Bachelor of Computer Science | City Institute of Technology | 2015-09 - 2019-06
Certifications:
CKA | CNCF | issued 2025-01 | expires 2028-01

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "Python": true,
    "FastAPI / Flask": true,
    "PostgreSQL": true,
    "RAG": true,
    "LLM": true,
    "Docker": true,
    "MLflow": true
  },
  "criteria": {
    "required_skills": "match",
    "preferred_projects": "match",
    "relevant_experience": "match",
    "education": "match",
    "certifications": "match"
  }
}
```

## en-followup-ai-mismatch

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `not_fit`; điểm 36.67–61.67 ±2.0.
- Nguồn: `benchmark/datasets/matching_followup_smoke_20261016.json` / `en-followup-ai-mismatch`.

### JD

JOB DESCRIPTION
AI Engineer - Knowledge Applications
Build grounded document-search assistants, evaluate retrieval quality and maintain reliable APIs.
Required skills:
- Python
- FastAPI / Flask
- PostgreSQL
- RAG
- LLM
- Docker
Experience requirements:
- At least 3 years of full-time professional experience as an AI Engineer building LLM applications and RAG systems.
Education requirements:
- Bachelor of Computer Science.
Required certifications:
- A current CKA certification is required.
Preferred skills:
- MLflow

### CV

CURRICULUM VITAE
LE QUOC NAM
Professional summary:
Backend Engineer with 4 years of professional experience.
Technical skills: Python, FastAPI, PostgreSQL, Docker, SQL, Git.
Work experience:
Backend Engineer | Meridian Software
2021-01 - 2025-01
- Full-time Backend Engineer building order-management REST APIs.
- Designed PostgreSQL schemas, SQL queries and automated Python tests.
- Deployed FastAPI services with Docker and maintained service monitoring.
Education:
Bachelor of Computer Science | City Institute of Technology | 2015-09 - 2019-06
Certifications:
AWS Certified Developer - Associate | AWS | issued 2025-01 | expires 2028-01

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "Python": true,
    "FastAPI / Flask": true,
    "PostgreSQL": true,
    "RAG": false,
    "LLM": false,
    "Docker": true,
    "MLflow": false
  },
  "criteria": {
    "required_skills": "warn",
    "preferred_projects": "err",
    "relevant_experience": "unknown",
    "education": "match",
    "certifications": "err"
  }
}
```

## vi-boundary-data-overlap

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `fit`; điểm 100.0–100.0 ±2.0.
- Nguồn: `benchmark/datasets/matching_boundary_smoke_20261016.json` / `vi-boundary-data-overlap`.

### JD

JOB DESCRIPTION
Data Engineer - Analytics Platform
Xây dựng nền tảng phân tích bán lẻ, pipeline dữ liệu và kiểm soát chất lượng dữ liệu.
Kỹ năng bắt buộc:
- Python
- SQL
- PostgreSQL
- Apache Airflow
- Docker
Kỹ năng ưu tiên:
- Apache Spark
- dbt
Kinh nghiệm:
Ít nhất 6 năm kinh nghiệm làm Data Engineer; thời gian công việc trùng nhau chỉ tính một lần.
Học vấn:
Bachelor of Computer Science.
Chứng chỉ:
Chứng chỉ AWS Certified Solutions Architect - Associate còn hiệu lực.

### CV

CURRICULUM VITAE
HOANG MINH DUC
Professional summary:
Data Engineer xây dựng pipeline dữ liệu và nền tảng báo cáo cho doanh nghiệp bán lẻ.
Kỹ năng: Python, SQL, PostgreSQL, Apache Airflow, Docker, Apache Spark, dbt.
Work experience:
Data Engineer | Harbor Analytics
01/2019 - 01/2022
- Data Engineer phát triển pipeline bằng Python, SQL và Apache Airflow.
- Xây dựng bảng phân tích PostgreSQL; vận hành Docker và kiểm thử dữ liệu bằng dbt.
Data Engineer | Orion Data Services
01/2021 - 01/2025
- Data Engineer phát triển xử lý dữ liệu bằng Apache Spark.
- Tối ưu pipeline Python và kiểm soát chất lượng dữ liệu bằng dbt.
Education:
Bachelor of Computer Science | Riverside Institute | 2014-09 - 2018-06
Certifications:
AWS Certified Solutions Architect - Associate | issued 2025-01 | expires 2028-01

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "Python": true,
    "SQL": true,
    "PostgreSQL": true,
    "Apache Airflow": true,
    "Docker": true,
    "Apache Spark": true,
    "dbt": true
  },
  "criteria": {
    "required_skills": "match",
    "preferred_projects": "match",
    "relevant_experience": "match",
    "education": "match",
    "certifications": "match"
  }
}
```

## en-boundary-devops-expired

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `fit`; điểm 85.0–85.0 ±2.0.
- Nguồn: `benchmark/datasets/matching_boundary_smoke_20261016.json` / `en-boundary-devops-expired`.

### JD

JOB DESCRIPTION
DevOps Engineer - Release Infrastructure
Maintain deployment infrastructure, release automation and production observability.
Required skills:
- Kubernetes
- Docker
- Terraform
- AWS
- GitHub Actions / Jenkins
- Prometheus
Preferred skills:
- Ansible
- Grafana
Experience requirements:
At least 4 years of professional experience as a DevOps Engineer.
Education requirements:
Bachelor of Computer Science.
Required certifications:
A current CKS certification is required; CKA or CKAD is not a substitute.

### CV

CURRICULUM VITAE
PHAM GIA LINH
Professional summary:
DevOps Engineer operating release infrastructure and service monitoring.
Technical skills: Kubernetes, Docker, Terraform, AWS, Jenkins, Prometheus, Ansible, Grafana.
Work experience:
DevOps Engineer | Atlas Release Systems
2020-02 - 2025-02
- DevOps Engineer maintaining Kubernetes deployments and Docker images on AWS.
- Managed Terraform infrastructure and Jenkins pipelines; monitored services with Prometheus and Grafana.
- Automated host configuration using Ansible.
Education:
Bachelor of Computer Science | Riverside Institute | 2014-09 - 2018-06
Certifications:
CKS (expired) | issued 2022-01 | expires 2024-01

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "Kubernetes": true,
    "Docker": true,
    "Terraform": true,
    "AWS": true,
    "GitHub Actions / Jenkins": true,
    "Prometheus": true,
    "Ansible": true,
    "Grafana": true
  },
  "criteria": {
    "required_skills": "match",
    "preferred_projects": "match",
    "relevant_experience": "match",
    "education": "match",
    "certifications": "err"
  }
}
```

## en-boundary-devops-mismatch

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `not_fit`; điểm 30.0–55.0 ±2.0.
- Nguồn: `benchmark/datasets/matching_boundary_smoke_20261016.json` / `en-boundary-devops-mismatch`.

### JD

JOB DESCRIPTION
DevOps Engineer - Release Infrastructure
Maintain deployment infrastructure, release automation and production observability.
Required skills:
- Kubernetes
- Docker
- Terraform
- AWS
- GitHub Actions / Jenkins
- Prometheus
Preferred skills:
- Ansible
- Grafana
Experience requirements:
At least 4 years of professional experience as a DevOps Engineer.
Education requirements:
Bachelor of Computer Science.
Required certifications:
A current CKS certification is required; CKA or CKAD is not a substitute.

### CV

CURRICULUM VITAE
DO ANH TU
Professional summary:
DevOps Engineer maintaining container images and infrastructure definitions.
Technical skills: Docker, Terraform, AWS, GitLab CI.
Work experience:
DevOps Engineer | Nimbus Retail
- Maintained Docker images and Terraform definitions on AWS.
- Operated release pipelines with GitLab CI.
Education:
Bachelor of Computer Science | Riverside Institute | 2014-09 - 2018-06
Certifications:
CKAD | issued 2025-01 | expires 2028-01

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "Kubernetes": false,
    "Docker": true,
    "Terraform": true,
    "AWS": true,
    "GitHub Actions / Jenkins": false,
    "Prometheus": false,
    "Ansible": false,
    "Grafana": false
  },
  "criteria": {
    "required_skills": "warn",
    "preferred_projects": "err",
    "relevant_experience": "unknown",
    "education": "match",
    "certifications": "err"
  }
}
```

## vi-data-R_004343-match-format-a

- [x] Đã duyệt toàn bộ input/đáp án.
- Kết luận: `insufficient_evidence`; điểm 2.5–75.36 ±2.0.
- Nguồn: `benchmark/datasets/mvp40_8jd_40cv_v3.json` / `vi-data-R_004343-match-format-a`.

### JD

Tiêu đề: Data Analyst Intern (Game Industry)
Địa điểm: Hà Nội
Loại công việc: Toàn thời gian
Mô tả công việc:
Lên kế hoạch, thực thi và phân tích sâu kết quả A/B test (gameplay, MO), thiết lập tracking và remote config cho các sản phẩm game. Theo dõi hiệu suất game, phân tích chỉ số (retention, funnel, LTV...) và đề xuất cải tiến vận hành. Dựa vào dữ liệu, hỗ trợ ra quyết định xây dựng luồng monetization: thiết kế shop IAP, hỗ trợ quảng cáo IAA, cấu hình network ads. Xử lý, phân tích dữ liệu thô và trực quan hóa theo yêu cầu từ các bộ phận. Phối hợp với các team để tư vấn về sản phẩm dựa trên dữ liệu, báo cáo kết quả và chia sẻ insight nội bộ.
Yêu cầu ứng viên:
Kiến thức (Knowledge) Có nền tảng vững về xác suất – thống kê và tư duy phân tích Có khả năng làm việc full- time 100% tại văn phòng Sinh viên năm cuối hoặc mới tốt nghiệp các chuyên ngành Phân tích dữ liệu, Phân tích kinh doanh, Thống kê, Toán- Tin, Khoa học máy tính hoặc lĩnh vực liên quan Hiểu biết cơ bản về Monetization model và quy trình phát hành game là lợi thế Có kinh nghiệm làm việc thực tế tại vị trí tương đương Ưu tiên ứng viên có hiểu biết về game mobile hoặc casual Kỹ năng (Skill) Thành thạo các công cụ phân tích dữ liệu như SQL, Python Biết sử dụng Power BI / Tableau / Looker / AppScript là điểm cộng Tỉ mỉ, có kỹ năng tổ chức và quản lý công việc tốt Sử dụng thành thạo Google Sheets, Excel, Canva Giao tiếp tiếng Anh thành thạo Kỹ năng phân tích và lập kế hoạch tốt, có khả năng chuyển hóa dữ liệu phức tạp thành insight thực tiễn Có khả năng làm việc độc lập và làm việc nhóm hiệu quả Kỹ năng giao tiếp tốt bằng cả ngôn ngữ nói và viết Thái độ (Attitude) Cẩn thận, trung thực Tích cực, chủ động và có trách nhiệm trong công việc Có thể làm việc trong môi trường tốc độ cao Cam kết gắn bó lâu dài với công ty Thích nghi nhanh, có khả năng chịu được áp lực công việc Tư duy hệ thống, độc lập, khả năng tự học và quản lý công việc cá nhân tốt

### CV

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

### Kỹ năng và tiêu chí phải đúng

```json
{
  "skills": {
    "Probability": false,
    "Statistics": true,
    "SQL": true,
    "Python": true,
    "Google Sheets": false,
    "Excel": true,
    "Canva": false,
    "Power BI / Tableau / Looker / AppScript": true,
    "Game monetization": false,
    "Game publishing": false,
    "Mobile games / Casual games": false
  },
  "criteria": {
    "required_skills": "unknown",
    "preferred_projects": "err",
    "relevant_experience": "unknown",
    "education": "unknown",
    "certifications": "unknown"
  }
}
```
