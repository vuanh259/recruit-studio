# Báo cáo bàn giao HireBrief

**Đội Magician · P-104 · VinUni AI20K Build Phase**
**Phạm vi hoạt động được đối chiếu: 11/09–18/10/2026**

## 1 Tổng quan hồ sơ

HireBrief hỗ trợ Recruiter quản lý JD, đọc CV, sàng lọc theo tiêu chí có bằng chứng và phối hợp với Hiring Manager. Hồ sơ này trình bày sản phẩm, kiến trúc, triển khai, đóng góp của nhóm và bằng chứng phát triển để chuẩn bị nộp BTC. Tên Recruit Studio trong lịch sử commit hoặc định danh kỹ thuật là tên trước đây của cùng dự án.

URL sản phẩm theo quy định đặt tên là **https://c4-app-104.onrender.com**. Service mới đã chạy ứng dụng độc lập trên Render; URL cũ https://recruit-studio-1.onrender.com/ là link backup. Hai service dùng chung database và storage. [S4]

| Hạng mục truy cập | Liên kết |
|---|---|
| Sản phẩm chính | https://c4-app-104.onrender.com |
| Đăng nhập | https://c4-app-104.onrender.com/login |
| API docs | https://c4-app-104.onrender.com/docs |
| Database probe | https://c4-app-104.onrender.com/health/db |
| Source repo đội | https://github.com/AI20K-Build-Phase-Cohort-4/P-104 |
| Video demo | https://drive.google.com/file/d/1Vzb-zsfsRHuBOFR3gpQENfUVDdMD0tqb/view |

README, architecture, journal, worklog và tài liệu deploy/video đã được bổ sung. Các trạng thái còn cần xác nhận được liệt kê trong bảng kiểm; hồ sơ không tự chứng nhận toàn bộ ứng dụng đã nghiệm thu hoặc đã được BTC tiếp nhận. Pitch deck đã có bản PowerPoint/PDF trong `presentation/`. Báo cáo đánh giá đã tích hợp kết quả benchmark, coverage và 10 phản hồi; kết quả kiểm tra lại ngày 18/10 nằm tại `docs/submission/VERIFICATION_20261018.md`. [S1, S2]

![Giao diện đăng nhập HireBrief](../assets/hirebrief-login.jpg)

## 2 Vấn đề và người sử dụng

Recruiter cần đối chiếu nhiều CV có cách trình bày khác nhau với các yêu cầu của JD. Một điểm tổng hợp khó giải thích nếu không biết hồ sơ đáp ứng yêu cầu nào, dựa vào đoạn văn nào và tiêu chí nào còn thiếu. Việc trao đổi với Hiring Manager cũng cần giữ được ngữ cảnh đánh giá và quyết định qua nhiều vòng.

Người dùng chính là Recruiter/HR trực tiếp phụ trách JD và hồ sơ. Hiring Manager là người dùng phối hợp: review hồ sơ được chuyển, đưa phản hồi và đánh giá phỏng vấn. Admin hỗ trợ vận hành tài khoản và quyền truy cập workspace. [S5]

Nhóm đã có hoạt động nghiên cứu đề tài và trao đổi với mentor trong bản xuất stand-up. Stand-up ngày 20/09 nêu khảo sát thị trường/người dùng là kế hoạch; chưa đủ căn cứ để công bố số người dùng khảo sát, quy mô thị trường hay thời gian tiết kiệm. Bộ dữ liệu benchmark không được dùng thay cho số người dùng thực tế. [S3]

### Giải pháp và quy trình chính

1. Recruiter tạo JD từ văn bản hoặc tài liệu, yêu cầu AI phân tích và xác nhận tiêu chí cùng trọng số.
2. Upload hoặc tái sử dụng CV; pipeline đọc PDF/DOCX và lưu bản phân tích có cấu trúc.
3. Scoring tính Fit Score bằng code và trả đánh giá theo tiêu chí; AI bổ sung giải thích và gợi ý câu hỏi.
4. Người dùng đối chiếu bằng chứng, review và đưa quyết định hoặc chuyển hồ sơ cho Hiring Manager.
5. Hiring Manager phản hồi; hệ thống lưu đánh giá, scorecard và hỗ trợ theo dõi campaign/kho CV.

AI phục vụ phân tích và gợi ý. Người dùng kiểm tra bằng chứng và chịu trách nhiệm về quyết định tuyển dụng. PDF scan không có text chưa được OCR tự động; phạm vi quyền và giới hạn được mô tả trong đặc tả. [S5]

## 3 Kiến trúc và công nghệ

Frontend React/Vite gọi REST API FastAPI bằng session token. PostgreSQL/pgvector lưu dữ liệu nghiệp vụ, phiên bản tài liệu và vector; storage lưu tệp gốc. Pipeline CV–JD được thực hiện qua các services tài liệu/matching. LangGraph phục vụ luồng chat riêng, không được mô tả thay thế cho toàn bộ scoring pipeline. [S5]

![Kiến trúc HireBrief](../architecture/system-overview.svg)

| Lớp | Công nghệ | Vai trò |
|---|---|---|
| Frontend | React 19, React Router 7, Vite 6 | Workspace và build giao diện |
| API | Python 3.11, FastAPI, Uvicorn, Pydantic | Routing, validation, điều phối nghiệp vụ |
| Database | PostgreSQL, pgvector, psycopg2 | Persistence, phiên bản và vector retrieval |
| AI | OpenAI / Gemini, LangChain, LangGraph | Parse, giải thích, gợi ý câu hỏi và chat |
| Tài liệu | PyMuPDF, python-docx, docx-preview | Đọc và xem PDF/DOCX |
| Storage | Supabase Storage / Google Drive | Lưu file theo cấu hình |
| DevOps | Docker, Render, GitHub Actions | Build, deploy, CI và lịch health probe |
| Chất lượng | pytest, Ruff, Node test runner | Regression, lint và kiểm thử frontend |

Các kết quả screening có snapshot và phiên bản. Idempotency hỗ trợ retry; worker chuẩn hóa phản hồi HM dùng PostgreSQL outbox, lease và retry. Kiểm soát parser, budget API/AI, quarantine injection và hạn chế trace nhạy cảm được trình bày trong `SECURITY.md`. Các cơ chế hiện có không đồng nghĩa đã chứng nhận tuân thủ pháp lý hoặc cách ly tenant hoàn chỉnh. [S5]

## 4 Nhóm và đóng góp

Tên đội và đội trưởng được ghi nhận trong activity.txt; MSSV được hoàn thiện theo tiền tố chung và mã Vũ Anh do thành viên xác nhận. Đóng góp dựa trên Git và nhật ký nhóm, không phải phân công độc quyền. [S3, S6]

| Thành viên | MSSV | Vai trò và đóng góp ghi nhận |
|---|---|---|
| Nguyễn Vũ Anh | 2A202602502 | Đội trưởng; backend/database, workflow, tích hợp triển khai và tài liệu |
| Trương Việt Anh | 2A202602444 | Frontend, Gemini, benchmark và dữ liệu JD/CV QA |
| Nguyễn Thành Duy | 2A202602804 | Extraction/classification, CV/JD parser, UI tài khoản và screening freshness |
| Phạm Quang Đạt | 2A202602704 | Matching/scoring, document/RAG, kiểm thử và bảo mật pipeline |

Các Git author được dùng để truy vết là `vuanh259`, `Truong Viet Anh`, `Duy`, `datpq-alpha`. Git commit thể hiện thay đổi mã nguồn, không đại diện đầy đủ cho họp, nghiên cứu, review hoặc đóng góp không tạo commit.

### Cách đối chiếu báo cáo

- Stand-up dùng cho hoạt động nghiên cứu, thảo luận, mentor và kế hoạch đầu kỳ.
- Git dùng cho thay đổi cụ thể, tác giả và commit để tra cứu; giữ riêng ngày tác giả và ngày commit trong phụ lục JSON.
- Kiểm tra Render/HTTP dùng cho trạng thái deploy được quan sát, không suy ra từ commit đơn thuần.
- Ngày không có nguồn được ghi “chưa có bằng chứng”; không tự thêm công việc, số giờ hay kết quả khảo sát.

Phụ lục `docs/worklog.md` tổng hợp 37 ngày lịch từ 11/09 đến 17/10, gồm lịch sử 216 commit từ các ref tích hợp/triển khai được kiểm tra. `sources.json` lưu nguồn và hash để tra cứu, không chứa giá trị secret. [S3, S6]

## 5 Tiến trình phát triển

### 11 đến 20 tháng 09

Đội Magician được tạo và có đủ bốn thành viên trước khi triển khai. Stand-up 14–15/09 ghi lọc đề tài và tìm dữ liệu. Tối 16/09 có thông báo nhóm chọn BO-01 về sàng lọc/chấm CV theo JD. Ngày 17–19/09 tiếp tục nghiên cứu, tham khảo ứng dụng tương tự và chuẩn bị Gate G1. Ngày 20/09 có kế hoạch tiếp nhận feedback, phân vai và khảo sát; không ghi các kế hoạch này là đã hoàn tất nếu thiếu nguồn. [S3]

### 21 đến 27 tháng 09

Theo nhật ký nhóm đã cung cấp, nhóm brainstorm bản draft, làm demo HTML để diễn đạt luồng và xin feedback trước khi phát triển MVP. Nguồn là thông tin nhóm trong weekly journal; chưa có commit tương ứng được xác nhận cho toàn bộ hoạt động giai đoạn này. [S6]

### 28 tháng 09 đến 04 tháng 10

Nối backend workflow, PostgreSQL và luồng JD/CV đến screening, phỏng vấn và kho CV. Ví dụ: backend `dfa2021`, `e125a91`; extraction/parser `0773e5b`, `ec806ce`; matching/RAG `b938132`, `2263e77`; frontend/Gemini `e47a2f7`. Nhật ký giữ kết quả kiểm tra lịch sử kèm phạm vi giả lập, không dùng làm chứng nhận production hiện tại. [S6]

### 05 đến 11 tháng 10

Tập trung bằng chứng scoring, guard semantic matching, injection quarantine, giới hạn tài nguyên/chi phí và queue HM. Ví dụ: `4d7fdb0`, `0637527`, `59be064`, `86ffe8d`, `63e9c1d`. Các bài học chính là giữ lỗi provider rõ ràng và để cảnh báo HM hỗ trợ review thay vì tự động loại hồ sơ. [S6]

### 12 đến 17 tháng 10

Hoàn thiện hồ sơ mục tiêu, bằng chứng gắn JD, benchmark và bộ dữ liệu QA. Ngày 14–16/10 có báo cáo benchmark và sửa matching/parsing; ngày 17/10 có thử nghiệm evidence contract opt-in cùng deploy Render và hồ sơ bàn giao. Các báo cáo đánh giá hiện có được giữ nguyên để làm việc ở giai đoạn sau. Nhật ký hiện không suy diễn tiến độ ngày 18/10. [S6]

## 6 Triển khai và video demo

Service `c4-app-104` trên Render Free tại Singapore build ứng dụng bằng Dockerfile ở thư mục gốc, từ repo triển khai `vuanh259/recruit-studio`, nhánh `main`. Sau giai đoạn dùng proxy, 17 biến môi trường đã được sao chép và đối chiếu khớp; service mới chạy FastAPI độc lập. Không ghi giá trị cấu hình vào Git hay báo cáo. URL cũ là backup và dùng chung database/storage với URL chính thức. [S4]

### Phạm vi kiểm tra đã quan sát

| Kiểm tra | Kết quả | Giới hạn |
|---|---|---|
| Deploy service mới | Render báo Live, log Uvicorn startup complete | Không chứng nhận uptime dài hạn |
| Giao diện mới | Trang đăng nhập tải được | Chưa xác nhận phiên tài khoản BTC |
| Database hai URL | `/health/db` trả `status=ok` | Không thay cho test AI/storage hoặc full workflow |
| Keep alive | Lịch 5 phút, đã chạy thử thành công | GitHub Actions có thể trễ; hạn mức Free vẫn áp dụng |
| Video Drive | Có Demo_Project.mp4; public-by-link | Cần kiểm tra phát ở phiên chưa đăng nhập trước buổi demo |
| Bản video local | 03:00, 1920×1080, 30 fps, H.264/AAC | Chưa so hash với bản Drive, không chứng nhận nội dung/audio |

Hai service Free cùng dùng hạn mức 750 giờ của workspace mỗi tháng. Chạy song song liên tục có thể hết giờ trước cuối tháng; lịch ping chỉ giảm ngủ đông. Không tự cam kết “luôn chạy” hoặc thay đổi sang gói trả phí. [S7]

Tài khoản demo cho BTC cần được chuẩn bị riêng và gửi thông tin đăng nhập qua kênh riêng. Chưa xác nhận tài khoản BTC hoặc chạy đầy đủ luồng JD → CV → screening → HM review trong lượt đóng gói này. Hướng dẫn từng bước nằm tại `docs/deployment.md`. [S4]

## 7 Đối chiếu deliverables

| # | Deliverable | Trạng thái hồ sơ |
|---|---|---|
| 1 | Source code | Có cấu trúc, dependencies, Dockerfile và CI; regression sau tích hợp tại VERIFICATION_20261018.md |
| 2 | README | Đã bổ sung mục theo mẫu, bảng Team/MSSV, screenshot, deploy và video |
| 3 | Architecture | Có mô tả thành phần, Mermaid và SVG; đồng bộ tên HireBrief |
| 4 | AI logs | Nhóm tự quản lý và xác nhận; không rà soát trong đợt hoàn thiện này |
| 5 | Live URL | URL đúng mẫu đã chạy; còn bước tài khoản BTC và nghiệm thu trọn luồng |
| 6 | Video demo | Có link trực tiếp, bản local 3 phút; quyền Drive public-by-link được quan sát |
| 7 | Pitch deck | Có PowerPoint 10 slide và PDF trong presentation/ |
| 8 | Weekly journal | Kết hợp activity và Git, cập nhật đến 17/10; có mục tiêu, kết quả, khó khăn, bài học |
| 9 | Worklog | Có bảng ngày, tác giả, nội dung và bằng chứng; khoảng trống nguồn ghi rõ |
| 10 | Báo cáo đánh giá | Có metrics, test results, phản hồi và giới hạn tại eval/results/report.md |

AI logs do nhóm tự quản lý. Hồ sơ logs hiện có được giữ nguyên, không rà soát hoặc gửi lại trong đợt hoàn thiện này. [S6]

PDF checklist cũ nhắc mốc 35/50. Technical Book online chương 13 hiện mô tả sáu tiêu chí theo năm mức, đồng thời yêu cầu đối chiếu thông báo BTC từng cohort. Trang sách mở đầu ghi Cohort 3 trong khi bộ chọn tài khoản là Cohort 4. Hồ sơ này không tự quy đổi thang điểm hoặc cam kết đạt ngưỡng. [S1, S2]

## 8 Bàn giao và nguồn đối chiếu

### Kết quả kiểm tra bổ sung ngày 18/10

Code p6 và evaluation evidence đã có trên main và repo deploy. Regression: 1.784 test backend, 78 test Node, 6 test session và 154 test React đạt; lint và production build đạt. Hai URL trả frontend mới, database health ok và API schema p6. Chi tiết phạm vi, số đo HTTP và giới hạn: [biên bản nghiệm thu kỹ thuật](VERIFICATION_20261018.md).

### Các việc phải xác nhận trước khi nộp cuối cùng

1. Cung cấp tài khoản demo riêng cho BTC, nghiệm thu luồng chính trên URL mới và giữ secret ở kênh riêng.
2. Kiểm tra video bằng phiên chưa đăng nhập, rà soát âm thanh/nội dung và dữ liệu nhạy cảm trong khung hình.
3. AI logs do nhóm tự quản lý và xác nhận, ngoài phạm vi kiểm tra lần này.
4. Dùng pitch deck PowerPoint/PDF đã hoàn thiện và báo cáo đánh giá trên main; xem kết quả nghiệm thu 18/10 trước giờ demo.
5. Review diff và đưa hồ sơ lên đúng remote/nhánh BTC truy cập; file local không đồng nghĩa đã nộp. Không gửi biểu mẫu hoặc thông tin tài khoản cho BTC trong lượt này.

`.gitignore` đã bổ sung chặn `.elevenlabs-key` và `.demo-accounts.json`, cả đường dẫn demo cụ thể và biến thể trong thư mục con. Gói bàn giao không chứa `.env`, service account, video dung lượng lớn hay AI prompt thô.

### Nguồn

- **S1:** PDF “P-104 - Việc cần làm trước khi nộp cho BTC”, bốn trang, nhóm cung cấp, ngày ghi trên tài liệu 17/10/2026. Đây là checklist nội bộ, không tự thay thế thông báo BTC mới nhất.
- **S2:** [Technical Book chương 13](https://phoenix.note.transformerlabs.ai/technical-book/chapter-13), các mục 13.1, 13.2, 13.3 và chuẩn bị demo. Đối chiếu cùng `docs/guide/deliverables/checklist.md` và `README_boilerplate.md` trong repo.
- **S3:** activity.txt, bản xuất hoạt động 11–20/09/2026; tên thành viên, chọn đề tài và stand-up. MSSV hoàn thiện theo xác nhận của thành viên trong hội thoại.
- **S4:** Kiểm tra Render và HTTP trong phiên triển khai 17/10/2026: service mới Live, 17 biến cấu hình khớp, giao diện đăng nhập và health database trên hai URL. Bằng chứng giao diện: `docs/assets/hirebrief-login.jpg`.
- **S5:** `ARCHITECTURE.md`, `docs/specification-and-design.md`, source routes/services, `requirements.txt`, `frontend/package.json`, `SECURITY.md`. Đặc tả giữ mốc hành vi gốc 13/10; đổi tên sản phẩm không tự cập nhật mọi hành vi sau mốc đó.
- **S6:** `JOURNAL.md`, `WORKLOG.md`, `docs/weekly-logs.md`, `docs/worklog.md`, `evidence/commits.json`, `evidence/ai-log-metadata.json` và `evidence/sources.json`. Ref đối chiếu: HEAD, origin/main, personal/main; 216 commit thuộc phạm vi ngày tác giả UTC+7.
- **S7:** [Render Free documentation](https://render.com/docs/free), giới hạn ngủ đông và 750 giờ Free/workspace/tháng.
- **S8:** Drive Demo_Project.mp4 và metadata bản local cùng tên/kích thước; quyền public-by-link quan sát trên trang Drive. Video URL ở mục 1.

Gói tài liệu này hỗ trợ nhóm review và chuẩn bị nộp. Báo cáo đánh giá chất lượng và Pitch deck được liên kết riêng trong repo. Hồ sơ không tự chứng nhận quyền truy cập BTC hoặc các kiểm thử chưa thực hiện.
