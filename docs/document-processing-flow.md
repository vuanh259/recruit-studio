# Document Processing Flow

Tài liệu này mô tả luồng xử lý và trách nhiệm của các model/service trên nhánh
`feature/document-processing`.

## 1. Phạm vi của nhánh

Nhánh này xử lý tài liệu từ lúc nhận bytes cho đến khi tạo dữ liệu CV/JD có cấu
trúc:

```mermaid
flowchart TD
    A[File bytes + filename] --> B[extract_document]
    B --> C{Phần mở rộng}
    C -->|PDF| D[_validate_pdf_signature]
    C -->|DOCX| E[_validate_docx_signature]
    C -->|Khác| X1[UNSUPPORTED_FILE_TYPE]

    D --> F[_extract_pdf]
    E --> G[_extract_docx]
    F --> H[ExtractedDocument]
    G --> H

    H --> I[classify_document]
    I --> J{DocumentCategory}
    J -->|CV| K[CVParser.parse]
    J -->|JD| L[JDParser.parse]
    J -->|OTHER| X2[Từ chối hoặc kiểm tra thủ công]

    K --> M[StructuredCV]
    L --> N[StructuredJD]
    M --> O[Skill normalization]
    N --> O
    O --> P[Evidence validation]
    P --> Q[Matching sau này]
```

Hiện chưa có một orchestration service tự động nối các bước. Caller sẽ gọi:

```python
document = extract_document(content, filename)
classification = classify_document(document.text)

if classification.category == DocumentCategory.CV:
    result = await CVParser().parse(document.text)
elif classification.category == DocumentCategory.JD:
    result = await JDParser().parse(document.text)
else:
    raise ValueError("Tài liệu không phải CV hoặc JD")
```

## 2. Model tài liệu

Source: [`src/models/document.py`](../src/models/document.py)

### `DocumentType`

Enum giới hạn định dạng được hỗ trợ:

```text
PDF
DOCX
```

Nhờ enum, các bước sau không phải xử lý các chuỗi không thống nhất như `Pdf`,
`word` hoặc `document`.

### `ExtractedDocument`

Output thống nhất sau khi đọc file:

| Field | Ý nghĩa |
|---|---|
| `filename` | Tên file gốc để hiển thị và truy vết |
| `document_type` | PDF hoặc DOCX |
| `text` | Nội dung văn bản đã trích xuất |
| `character_count` | Số ký tự, dùng phát hiện file gần như rỗng |
| `page_count` | Số trang PDF; DOCX để `None` |
| `metadata` | Vùng mở rộng như `drive_file_id` sau này |

## 3. Document extractor

Source: [`src/services/document_extractor.py`](../src/services/document_extractor.py)

### Hằng số

```python
MAX_FILE_SIZE = 2 * 1024 * 1024
MAX_PDF_PAGES = 2
MAX_DOCX_UNCOMPRESSED_SIZE = 20 * 1024 * 1024
MAX_DOCX_ENTRIES = 500
MIN_EXTRACTED_CHARACTERS = 50
```

- File lớn hơn 2 MB bị từ chối để bảo vệ batch upload.
- CV PDF dài hơn 2 trang bị từ chối.
- DOCX được giới hạn cả số entry và kích thước sau giải nén.
- Text dưới 50 ký tự được xem là không đủ dùng; thường là PDF scan hoặc file rỗng.

### `DocumentExtractionError`

Lỗi nghiệp vụ gồm `code` và `message`. Backend có thể chuyển trực tiếp thành
HTTP response mà không cần phụ thuộc exception của PyMuPDF/python-docx.

| Error code | Khi nào xảy ra |
|---|---|
| `EMPTY_FILE` | File không có bytes |
| `FILE_TOO_LARGE` | File vượt 2 MB |
| `PDF_TOO_MANY_PAGES` | CV PDF vượt 2 trang |
| `DOCX_TOO_MANY_ENTRIES` | DOCX có quá nhiều thành phần ZIP |
| `DOCX_ARCHIVE_TOO_LARGE` | DOCX vượt giới hạn sau giải nén |
| `UNSUPPORTED_FILE_TYPE` | Không phải PDF/DOCX |
| `INVALID_PDF_SIGNATURE` | File `.pdf` không có header PDF |
| `INVALID_DOCX_SIGNATURE` | File `.docx` không có cấu trúc Word |
| `PASSWORD_PROTECTED` | PDF yêu cầu mật khẩu |
| `INVALID_PDF` | PyMuPDF không đọc được PDF |
| `INVALID_DOCX` | python-docx không đọc được DOCX |
| `NO_EXTRACTABLE_TEXT` | File không có đủ text layer |

### `extract_document(content, filename)`

Hàm public chính của extractor.

Input:

- `content`: nội dung file dạng bytes.
- `filename`: tên file gốc có phần mở rộng.

Nhận bytes giúp service dùng được với FastAPI upload, Google Drive, object
storage và unit test mà không phụ thuộc đường dẫn local.

Thứ tự thực thi:

1. Kiểm tra file rỗng.
2. Kiểm tra giới hạn 2 MB.
3. Chuẩn hóa phần mở rộng bằng `Path(filename).suffix.lower()`.
4. Kiểm tra chữ ký file.
5. Đọc nội dung PDF/DOCX.
6. Kiểm tra text có tối thiểu 50 ký tự.
7. Trả `ExtractedDocument`.

### `_validate_pdf_signature(content)`

Kiểm tra 1.024 bytes đầu có header `%PDF-`. Một file text đổi tên thành `.pdf`
sẽ bị loại trước khi đưa vào PyMuPDF.

Header đúng chưa bảo đảm toàn bộ PDF hợp lệ; `_extract_pdf` vẫn chịu trách nhiệm
phát hiện cấu trúc PDF bị hỏng.

### `_validate_docx_signature(content)`

DOCX là một ZIP chứa XML. Hàm mở archive và yêu cầu hai entry:

```text
[Content_Types].xml
word/document.xml
```

Vì mọi ZIP đều có magic bytes `PK`, chỉ kiểm tra `PK` là chưa đủ. ZIP thông
thường đổi tên thành `.docx` vẫn bị từ chối.

### `_extract_pdf(content, filename)`

1. Mở PDF trực tiếp từ bytes bằng PyMuPDF.
2. Kiểm tra `document.needs_pass`.
3. Gọi `page.get_text("text")` trên từng trang.
4. Ghép các trang bằng hai ký tự xuống dòng.
5. Trả `ExtractedDocument` với `page_count`.

`DocumentExtractionError` được giữ nguyên. Exception kỹ thuật khác được bọc
thành `INVALID_PDF`.

### `_extract_docx(content, filename)`

1. Mở DOCX từ `BytesIO`.
2. Đọc tất cả paragraph không rỗng.
3. Đọc cả table vì nhiều CV dùng bố cục bảng.
4. Nối cell trong cùng hàng bằng ` | `.
5. Trả `ExtractedDocument`.

Exception từ python-docx được bọc thành `INVALID_DOCX`.

## 4. Document classifier

Models: [`src/models/classification.py`](../src/models/classification.py)

Service: [`src/services/document_classifier.py`](../src/services/document_classifier.py)

### `DocumentCategory`

```text
CV
JD
OTHER
```

### `DocumentClassification`

| Field | Ý nghĩa |
|---|---|
| `category` | CV, JD hoặc OTHER |
| `confidence` | Độ tự tin từ 0 đến 1 |
| `cv_score` | Điểm tín hiệu CV |
| `jd_score` | Điểm tín hiệu JD |
| `matched_signals` | Các phrase đã match |
| `reason` | Lý do dễ hiển thị/debug |

### `classify_document(text)`

Classifier rule-based, chưa gọi LLM:

1. Chuẩn hóa text.
2. Text dưới 80 ký tự trả `OTHER`.
3. Tính điểm CV và JD.
4. Điểm cao nhất dưới 3 trả `OTHER`.
5. Chênh lệch điểm dưới 2 trả `OTHER` vì mơ hồ.
6. Nếu có phía thắng rõ, trả `CV` hoặc `JD`.

Tín hiệu CV tiêu biểu:

```text
work experience       +3
kinh nghiệm làm việc  +3
education             +2
projects              +2
technical skills      +2
```

Tín hiệu JD tiêu biểu:

```text
job description       +3
job requirements      +3
responsibilities      +2
yêu cầu ứng viên      +3
benefits              +2
```

### `_normalize_text(text)`

- Dùng `casefold()` để không phân biệt chữ hoa/thường.
- Gom nhiều khoảng trắng/xuống dòng thành một space.
- Xóa whitespace đầu cuối.

### `_score_signals(text, signals)`

Tìm các phrase có mặt trong text, cộng trọng số và trả:

```python
(total_score, matched_phrases)
```

Một phrase được tính một lần dù xuất hiện nhiều lần.

## 5. Model dùng chung

Source: [`src/models/common.py`](../src/models/common.py)

### `SourceEvidence`

Lưu đoạn văn nguồn chứng minh cho dữ liệu parser trích xuất:

```text
text
section
page_number
confidence
```

`confidence` phải nằm trong `[0, 1]`.

### `AdditionalSection`

Giữ các section không thuộc schema chính, ví dụ `Open Source Contributions`, để
không mất dữ liệu chỉ vì chưa có field cố định.

### `LanguageSkill`

Lưu tên ngoại ngữ, mức độ và evidence từ CV.

## 6. Structured CV

Source: [`src/models/cv.py`](../src/models/cv.py)

### `PersonalInfo`

Thông tin cá nhân/liên hệ. Tất cả field đều optional để parser không phải bịa:

```text
full_name, email, phone, location,
linkedin_url, portfolio_url, github_url
```

### `CVSkill`

Một kỹ năng gồm tên gốc, tên chuẩn hóa, proficiency, số năm và evidence.
`years_experience` không được âm.

### `WorkExperience`

Kinh nghiệm làm việc chính thức:

```text
company, position, start_date, end_date, is_current,
description, responsibilities, achievements, technologies, evidence
```

Ngày được giữ dạng chuỗi vì CV có nhiều cách biểu diễn như `01/2023`, `Jan 2023`
hoặc `Present`. Normalization sẽ xử lý sau.

### `ProjectExperience`

Project cá nhân/học tập được tách khỏi kinh nghiệm chính thức:

```text
name, description, role, start_date, end_date,
technologies, responsibilities, outcomes, url, evidence
```

Việc tách riêng cho phép scoring sau này gán trọng số evidence khác nhau.

### `Education`

Lưu trường, bằng cấp, ngành, thời gian, điểm và evidence.

### `Certification`

Lưu tên chứng chỉ, tổ chức cấp, ngày cấp/hết hạn, URL và evidence.

### `StructuredCV`

Model tổng:

```text
schema_version
personal_info
professional_summary
total_experience_years
skills
work_experience
projects
education
certifications
languages
additional_sections
```

Các list dùng `default_factory=list` để mỗi CV sở hữu list riêng.

## 7. Structured JD

Source: [`src/models/jd.py`](../src/models/jd.py)

### `SkillRequirement`

Tên kỹ năng, tên chuẩn hóa, số năm tối thiểu, proficiency và evidence.

### `ExperienceRequirement`

Phân biệt tổng số năm, số năm liên quan, vai trò liên quan và domain liên quan.

### `EducationRequirement`

Lưu trình độ tối thiểu, ngành học và `required`. `required=False` nghĩa là chỉ ưu
tiên, không phải điều kiện bắt buộc.

### `CertificationRequirement`

Lưu tên chứng chỉ, trạng thái bắt buộc/ưu tiên và evidence.

### `LanguageRequirement`

Lưu tên ngoại ngữ, proficiency, trạng thái bắt buộc/ưu tiên và evidence.

### `StructuredJD`

Model tổng:

```text
schema_version
job_title
department
seniority_level
employment_type
location
summary
responsibilities
required_skills
preferred_skills
experience_requirements
education_requirements
certification_requirements
language_requirements
keywords
additional_sections
```

`required_skills` và `preferred_skills` được tách để matching/scoring không phải
suy luận lại mức độ quan trọng.

## 8. LLM service

Source: [`src/services/llm.py`](../src/services/llm.py)

### `get_llm()`

Đọc model, API key và temperature từ `Settings`, sau đó tạo một `ChatOpenAI`.
Parser dùng chung hàm này để không phân tán cấu hình provider ở nhiều file.

## 9. CV Parser

Source: [`src/services/cv_parser.py`](../src/services/cv_parser.py)

### `CVParsingError`

| Error code | Ý nghĩa |
|---|---|
| `CV_TEXT_TOO_SHORT` | Text dưới 80 ký tự |
| `CV_TEXT_TOO_LONG` | Text trên 100.000 ký tự |
| `INVALID_CV_STRUCTURE` | LLM trả dữ liệu sai schema |
| `CV_PARSE_FAILED` | Provider hoặc lời gọi LLM thất bại |

### `CVParser.__init__(llm=None)`

- Nếu caller truyền LLM/fake LLM, parser dùng dependency đó.
- Nếu không, parser gọi `get_llm()`.
- `with_structured_output(StructuredCV)` buộc output theo Pydantic schema.

Dependency injection giúp unit test không gọi API thật.

### `CVParser.parse(text)`

1. Trim text.
2. Validate độ dài từ 80 đến 100.000 ký tự.
3. Tạo system prompt chống bịa dữ liệu.
4. Đưa CV vào human message.
5. Gọi `ainvoke()`.
6. Nếu output là `StructuredCV`, trả trực tiếp.
7. Nếu output là dict, gọi `StructuredCV.model_validate()`.
8. Lỗi validation thành `INVALID_CV_STRUCTURE`.
9. Lỗi provider thành `CV_PARSE_FAILED`.

Prompt yêu cầu không bịa field, tách project khỏi work experience, thêm evidence
nguyên văn và không chấm điểm ứng viên.

## 10. JD Parser

Source: [`src/services/jd_parser.py`](../src/services/jd_parser.py)

### `JDParsingError`

| Error code | Ý nghĩa |
|---|---|
| `JD_TEXT_TOO_SHORT` | Text dưới 80 ký tự |
| `JD_TEXT_TOO_LONG` | Text trên 100.000 ký tự |
| `INVALID_JD_STRUCTURE` | LLM trả dữ liệu sai schema |
| `JD_PARSE_FAILED` | Provider hoặc lời gọi LLM thất bại |

### `JDParser.__init__(llm=None)`

Hoạt động giống CV Parser nhưng structured output là `StructuredJD`.

### `JDParser.parse(text)`

1. Validate độ dài.
2. Tạo system/human message.
3. Gọi LLM bất đồng bộ.
4. Chấp nhận `StructuredJD` hoặc dict.
5. Validate bằng Pydantic.
6. Chuyển lỗi thành error code nghiệp vụ.

Prompt yêu cầu phân biệt required/preferred skills, tách responsibility khỏi
requirement, không tự thêm số năm/bằng cấp/chứng chỉ và không chấm ứng viên.

## 11. Test coverage

### Normalization và evidence validation

Sau khi Pydantic validate output, parser chuẩn hóa alias skill rồi chỉ giữ các
`SourceEvidence.text` thực sự xuất hiện trong tài liệu nguồn. So sánh evidence
chuẩn hóa Unicode, chữ hoa/thường, whitespace và dấu gạch nối do PDF xuống dòng;
không dùng fuzzy matching để tránh coi paraphrase là trích dẫn nguyên văn.

Evidence sai bị loại riêng lẻ thay vì làm hỏng toàn bộ CV/JD. Model đầu vào được
deep-copy để phục vụ debug và audit nếu cần.

Test hiện chạy bằng:

```powershell
.venv\Scripts\python.exe -m pytest -p no:cacheprovider
.venv\Scripts\python.exe -m ruff check src tests
```

Các nhóm test:

- Extractor: PDF/DOCX hợp lệ, table, file rỗng, sai định dạng, scan và file đổi đuôi.
- Classifier: CV/JD tiếng Việt/Anh, OTHER, text ngắn và trường hợp mơ hồ.
- Schema: project/evidence, required/preferred, list độc lập và constraint số.
- Parser: dict/model output, input ngắn, output sai schema và provider error.

Parser test dùng fake LLM nên không gọi OpenAI API và không tốn token.

Kết quả gần nhất:

```text
36 tests passed
Ruff passed
```

## 12. Ngoài phạm vi nhánh

Nhánh hiện dừng tại `StructuredCV/StructuredJD`. Chưa có:

- API upload và authentication.
- Google Drive hoặc database.
- Skill/date normalization.
- Chunking và embedding.
- RAG/evidence retrieval.
- CV-JD matching, Fit Score và ranking.
- LangGraph orchestration.
- Integration test với LLM thật.

Các phần trên nên được triển khai ở các nhánh tiếp theo hoặc phối hợp với Backend
& Data và Matching & AI Analysis.
