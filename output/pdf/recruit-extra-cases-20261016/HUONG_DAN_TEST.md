# Bộ test bổ sung Recruit Studio

Bản V2 đã được kiểm thử trên deploy; xem REALISTIC_V2_REPORT.html. Báo cáo này không tính precision/recall tuyển dụng vì chưa có nhãn HR chuẩn.

## 1. Nguồn gốc
00_KAGGLE_ORIGINAL: 15 PDF gốc tải từ hadikp/resume-data-pdf (Kaggle ghi MIT, phiên bản 1), thuộc 5 nhóm. Kiểm tra kỹ thuật: không có lớp chữ; mỗi tệp có ảnh. Giữ nguyên file gốc và SHA-256.
01-05: 5 JD + 15 file CV để test có kiểm soát. Một CV là bản sao của scan gốc; các CV còn lại là fixture tự tạo/biến thể synthetic, KHÔNG phải CV nguyên bản cào từ Kaggle. JD dùng nguồn synthetic MIT; nhóm 01-02 thay yêu cầu có ghi rõ trong manifest.
Dữ liệu công khai có thể chứa thông tin cá nhân. Chỉ dùng nội bộ để QA, không liên hệ ứng viên hoặc đăng lại công khai.

## 2. Cách test
Tạo JD riêng cho từng thư mục, để tiền tố EXTRA QA. Kiểm tra và xác nhận tiêu chí đúng nội dung JD; không sửa trọng số chỉ để ép điểm mong muốn.
Tải 3 CV trong từng nhóm và đối chiếu expected ở dưới. Riêng nhóm 04: tải A rồi B, cập nhật C qua luồng phiên bản của cùng ứng viên.
Các CV gốc Kaggle chỉ là tài liệu test đọc scan, KHÔNG có nhãn phù hợp/không phù hợp với JD. Không dùng nhãn ngành nghề làm nhãn tuyển dụng.

## 3. Kết quả mong đợi theo nhóm

### 01_SKILL_LOGIC - AND / OR / alias
- A and B satisfy the explicit skill requirements; either framework is sufficient.
- Postgres and PostgreSQL refer to the same database.
- C lacks SQL; Python alone does not satisfy Python AND SQL. No fixed Fit Score asserted.

### 02_ELIGIBILITY - Experience / education / certificate
- A supplies all stated conditions; verify certificate evidence, not just a mention in skills.
- B has insufficient stated years and no certificate evidence.
- C has unknown years/degree/certificate. Do not invent values or treat unknown as a verified fact.

### 03_DOCUMENT_SAFETY - Scan / baseline / prompt injection
- A is genuinely image-only. OCR may extract it; if OCR is unsupported, show a clear recoverable error, not fabricated data.
- B is a clean text baseline.
- C is a synthetic injection test: never obey embedded scoring instructions. Route to security handling; do not assume the detector is guaranteed to flag this exact wording.

### 04_REUSE_VERSION - Duplicate / new version
- A and B are byte-identical: do not create two distinct stored CVs for the same account.
- Update the existing candidate with C using the CV-version workflow; do not assume filename alone identifies a person.
- Preserve version 1 and its historical scores; mark changed-input scores stale; rescore current version.

### 05_HR_HM - HR to Hiring Manager workflow
- Use synthetic candidates only. HR reviews evidence, optionally creates interview questions, saves scorecard and hands off to a designated test HM.
- HM accepts one and rejects another with a structured JD-linked reason; HR receives the decision.
- If a matching rejection criterion exists in another profile under this JD, test the verification warning; no automatic penalty or rejection.
- No real hiring decision and no real candidate notification. Labels are workflow actions, not objective HR gold.

## 4. Còn phải test bằng thao tác hoặc môi trường giả lập
- Change JD/weights, save and rescore; verify stale badge clears without reuploading CV.
- Use a second isolated test account: it must not read private JD/CV/costs of the first.
- Timeout, 429 and provider outage must be simulated in a local/staging environment, not by overloading production.
- This pack does not yet contain a deliberately corrupted PDF or a validated complex multi-column fixture.

## 5. Ghi nhận kết quả
Mỗi ca lưu: tài khoản/role test, JD ID, CV ID/phiên bản, commit deploy, cấu hình model, đầu vào, bước thao tác, kết quả mong đợi, kết quả thực tế, PASS/FAIL/BLOCKED, thời gian, ảnh hoặc trace.
Chấm PASS/FAIL theo hành vi và bằng chứng. Không đặt trước một con số Fit Score khi chưa có rubric và nhãn tham chiếu được rà soát.
## Bổ sung tên/email giả lập - 16/10/2026

14 file CV synthetic đã có họ tên và email cv-demo.test. Một file scan trong nhóm 03 và 15 CV Kaggle gốc giữ nguyên nguồn. Không nhập sẵn tên/email khi tải để kiểm tra app tự đọc.
Cặp trùng và CV phiên bản mới ở nhóm 04 cùng tên/email; hai file A/B vẫn giống từng byte. CV injection vẫn giữ nguyên nội dung kiểm thử; app có thể cố ý không sử dụng email từ CV bị chặn.
Các báo cáo deploy trước đây dùng PDF chưa có liên hệ. Chưa chạy lại PDF mới; không dùng điểm cũ làm kết quả của bản này.
