# API reference — Recruit Studio

Có **32 API**. Sinh từ `src.main:app`. Đường dẫn bên dưới tính từ `http://127.0.0.1:8000`.

Hướng dẫn chạy và Postman: [README](README.md). Quy tắc nghiệp vụ: [quickstart](../backend-frontend-quickstart.md).

Mọi `/api/v1/*` cần `Authorization: Bearer <HR_API_TOKEN>`; `/health` công khai.

## Danh sách API

| Method | Path | Chức năng |
|---|---|---|
| GET | `/api/v1/jobs` | Get Jobs |
| POST | `/api/v1/jobs` | Create Job |
| POST | `/api/v1/jobs/upload` | Upload Jd |
| POST | `/api/v1/jobs/analyze-draft` | Analyze Draft Jd |
| GET | `/api/v1/jobs/{job_id}` | Get Job Detail |
| PUT | `/api/v1/jobs/{job_id}` | Update Job |
| PATCH | `/api/v1/jobs/{job_id}/status` | Update Job Status |
| PUT | `/api/v1/jobs/{job_id}/weights` | Update Job Weights |
| POST | `/api/v1/jobs/{job_id}/analyze` | Analyze Saved Job |
| POST | `/api/v1/jobs/{job_id}/criteria` | Confirm Job Criteria |
| GET | `/api/v1/jobs/{job_id}/candidates` | Get Job Candidates |
| POST | `/api/v1/applications/{application_id}/decision` | Submit Recruiter Decision |
| POST | `/api/v1/jobs/{job_id}/applications` | Attach Existing Cv |
| POST | `/api/v1/applications/{application_id}/screening` | Run Application Screening |
| GET | `/api/v1/applications/{application_id}/screening` | Get Application Screening |
| POST | `/api/v1/applications/{application_id}/criteria/{criterion_key}/review` | Review Ai Criterion |
| GET | `/api/v1/applications/{application_id}/interviews` | Get Candidate Interviews |
| POST | `/api/v1/applications/{application_id}/interviews/generate` | Generate Candidate Interviews |
| POST | `/api/v1/interviews/{evaluation_id}/variant` | Regenerate Interview Variant |
| PUT | `/api/v1/interviews/{evaluation_id}/score` | Submit Question Score |
| GET | `/api/v1/applications/{application_id}/scorecard` | Get Candidate Scorecard |
| GET | `/api/v1/analytics/campaign/{job_id}` | Get Job Campaign Analytics |
| GET | `/api/v1/talent-pool` | Get Talent Pool Candidates |
| POST | `/api/v1/resumes/upload` | Upload Cv |
| GET | `/api/v1/resumes/stream/{drive_file_id}` | Stream Document |
| GET | `/api/v1/resumes/library` | List Current Cvs |
| POST | `/api/v1/resumes/{resume_id}/process` | Process Uploaded Cv |
| POST | `/api/v1/resumes/import-drive` | Import Drive Cv |
| GET | `/api/v1/jds/{jd_id}/recommendations` | Recommend Candidates |
| POST | `/api/v1/chat` | Chat |
| GET | `/api/v1/status` | Agent Status |
| GET | `/health` | Health |

## GET /api/v1/jobs

Get Jobs

Không có request body.

Response thành công:
- HTTP 200; schema: `{"items": {"$ref": "#/components/schemas/JobResponse"}, "type": "array", "title": "Response Get Jobs Api V1 Jobs Get"}`.

## POST /api/v1/jobs

Create Job


Body: `application/json`

```json
{
  "title": "Backend Developer",
  "department": "Engineering",
  "hiring_manager": "HR Demo",
  "body": "Backend Developer. Required skills: Python, SQL.",
  "status": "OPEN"
}
```

Response thành công:
- HTTP 201; schema: `{"$ref": "#/components/schemas/JobResponse"}`.

## POST /api/v1/jobs/upload

Upload Jd


Body: `multipart/form-data`

```json
{
  "title": "example",
  "file": "example"
}
```

Trong Postman chọn **Body → form-data**; `file` phải đổi sang kiểu **File** và chọn PDF/DOCX thật. Các trường còn lại là Text.

Response thành công:
- HTTP 201; schema: `{"$ref": "#/components/schemas/JobResponse"}`.

## POST /api/v1/jobs/analyze-draft

Analyze Draft Jd


Body: `application/json`

```json
{
  "body": "Backend Developer. Required skills: Python, SQL."
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/jobs/{job_id}

Get Job Detail

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/JobResponse"}`.

## PUT /api/v1/jobs/{job_id}

Update Job

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.

Body: `application/json`

```json
{
  "title": "Backend Developer",
  "department": "Engineering",
  "hiring_manager": "HR Demo",
  "body": "Backend Developer. Required skills: Python, SQL.",
  "status": "OPEN"
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/JobResponse"}`.

## PATCH /api/v1/jobs/{job_id}/status

Update Job Status

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.

Body: `application/json`

```json
{
  "status": "OPEN"
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/JobResponse"}`.

## PUT /api/v1/jobs/{job_id}/weights

Update Job Weights

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.

Body: `application/json`

```json
{
  "required_skills": 0.4,
  "relevant_experience": 0.3,
  "education": 0.15,
  "preferred_projects": 0.15
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/jobs/{job_id}/analyze

Analyze Saved Job

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/jobs/{job_id}/criteria

Confirm Job Criteria

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.

Body: `application/json`

```json
{
  "required_skills": [
    "Python",
    "SQL"
  ],
  "preferred_skills": [],
  "experience_requirements": [],
  "education_requirements": []
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/jobs/{job_id}/candidates

Get Job Candidates

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.
- `status` (query): tùy chọn; schema `{"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Status"}`.
- `search` (query): tùy chọn; schema `{"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Search"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"type": "array", "items": {"$ref": "#/components/schemas/ApplicationListItemResponse"}, "title": "Response Get Job Candidates Api V1 Jobs  Job Id  Candidates Get"}`.

## POST /api/v1/applications/{application_id}/decision

Submit Recruiter Decision

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.

Body: `application/json`

```json
{
  "status": "REJECT",
  "reason": "Chưa phù hợp đợt tuyển hiện tại",
  "reason_category": "OTHER"
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/RecruiterDecisionResponse"}`.

## POST /api/v1/jobs/{job_id}/applications

Attach Existing Cv

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.

Body: `application/json`

```json
{
  "resume_id": "{{resume_id}}"
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/applications/{application_id}/screening

Run Application Screening

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
- `idempotency-key` (header): tùy chọn; schema `{"anyOf": [{"type": "string", "format": "uuid"}, {"type": "null"}], "title": "Idempotency-Key"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/applications/{application_id}/screening

Get Application Screening

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/ScreeningDetailResponse"}`.

## POST /api/v1/applications/{application_id}/criteria/{criterion_key}/review

Review Ai Criterion

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
- `criterion_key` (path): bắt buộc; schema `{"type": "string", "title": "Criterion Key"}`.

Body: `application/json`

```json
{
  "review": "accepted",
  "note": "HR đã kiểm tra bằng chứng"
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/CriterionReviewResponse"}`.

## GET /api/v1/applications/{application_id}/interviews

Get Candidate Interviews

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"type": "array", "items": {"$ref": "#/components/schemas/InterviewEvaluationResponse"}, "title": "Response Get Candidate Interviews Api V1 Applications  Application Id  Interviews Get"}`.

## POST /api/v1/applications/{application_id}/interviews/generate

Generate Candidate Interviews

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"type": "array", "items": {"$ref": "#/components/schemas/InterviewEvaluationResponse"}, "title": "Response Generate Candidate Interviews Api V1 Applications  Application Id  Interviews Generate Post"}`.

## POST /api/v1/interviews/{evaluation_id}/variant

Regenerate Interview Variant

- `evaluation_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Evaluation Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/InterviewEvaluationResponse"}`.

## PUT /api/v1/interviews/{evaluation_id}/score

Submit Question Score

- `evaluation_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Evaluation Id"}`.

Body: `application/json`

```json
{
  "score": 4,
  "notes": "Trả lời đúng và có ví dụ"
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/InterviewEvaluationResponse"}`.

## GET /api/v1/applications/{application_id}/scorecard

Get Candidate Scorecard

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/ScorecardSummaryResponse"}`.

## GET /api/v1/analytics/campaign/{job_id}

Get Job Campaign Analytics

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/CampaignAnalyticsResponse"}`.

## GET /api/v1/talent-pool

Get Talent Pool Candidates

- `search` (query): tùy chọn; schema `{"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Search"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"type": "array", "items": {"$ref": "#/components/schemas/TalentPoolCandidateResponse"}, "title": "Response Get Talent Pool Candidates Api V1 Talent Pool Get"}`.

## POST /api/v1/resumes/upload

Upload Cv


Body: `multipart/form-data`

```json
{
  "candidate_name": "example",
  "candidate_email": "example",
  "job_id": "example",
  "file": "example"
}
```

Trong Postman chọn **Body → form-data**; `file` phải đổi sang kiểu **File** và chọn PDF/DOCX thật. Các trường còn lại là Text.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/resumes/stream/{drive_file_id}

Stream Document

- `drive_file_id` (path): bắt buộc; schema `{"type": "string", "title": "Drive File Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/resumes/library

List Current Cvs

- `limit` (query): tùy chọn; schema `{"type": "integer", "default": 50, "title": "Limit"}`.
- `offset` (query): tùy chọn; schema `{"type": "integer", "default": 0, "title": "Offset"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/resumes/{resume_id}/process

Process Uploaded Cv

- `resume_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Resume Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/resumes/import-drive

Import Drive Cv


Body: `application/json`

```json
{
  "url": "{{drive_url}}",
  "candidate_name": "{{candidate_name}}",
  "candidate_email": "{{candidate_email}}",
  "job_id": "{{job_id}}"
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/jds/{jd_id}/recommendations

Recommend Candidates

- `jd_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Jd Id"}`.
- `min_score` (query): tùy chọn; schema `{"type": "number", "maximum": 100, "minimum": 85, "default": 85, "title": "Min Score"}`.
- `limit` (query): tùy chọn; schema `{"type": "integer", "maximum": 100, "minimum": 1, "default": 50, "title": "Limit"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/chat

Chat


Body: `application/json`

```json
{
  "message": "Hướng dẫn sàng lọc hồ sơ"
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/ChatResponse"}`.

## GET /api/v1/status

Agent Status

Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /health

Health

Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## Cấu trúc dữ liệu

`required` chỉ trường bắt buộc; `default`, `enum`, `minimum`, `maximum` là giới hạn do backend khai báo. Các UUID trong URL phải lấy từ response, không dùng tên ứng viên.

### ApplicationListItemResponse

```json
{
  "properties": {
    "application_id": {
      "type": "string",
      "format": "uuid",
      "title": "Application Id"
    },
    "candidate_id": {
      "type": "string",
      "format": "uuid",
      "title": "Candidate Id"
    },
    "candidate_name": {
      "type": "string",
      "title": "Candidate Name"
    },
    "candidate_email": {
      "type": "string",
      "title": "Candidate Email"
    },
    "job_id": {
      "type": "string",
      "format": "uuid",
      "title": "Job Id"
    },
    "job_title": {
      "type": "string",
      "title": "Job Title"
    },
    "cv_version": {
      "type": "integer",
      "title": "Cv Version"
    },
    "fit_score": {
      "anyOf": [
        {
          "type": "number"
        },
        {
          "type": "null"
        }
      ],
      "title": "Fit Score"
    },
    "adjusted_score": {
      "anyOf": [
        {
          "type": "number"
        },
        {
          "type": "null"
        }
      ],
      "title": "Adjusted Score"
    },
    "match_tier": {
      "type": "string",
      "title": "Match Tier"
    },
    "recruiter_status": {
      "type": "string",
      "title": "Recruiter Status"
    },
    "drive_file_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Drive File Id"
    },
    "interview_status": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Interview Status"
    },
    "interview_score": {
      "anyOf": [
        {
          "type": "number"
        },
        {
          "type": "null"
        }
      ],
      "title": "Interview Score"
    },
    "applied_at": {
      "type": "string",
      "format": "date-time",
      "title": "Applied At"
    }
  },
  "type": "object",
  "required": [
    "application_id",
    "candidate_id",
    "candidate_name",
    "candidate_email",
    "job_id",
    "job_title",
    "cv_version",
    "fit_score",
    "match_tier",
    "recruiter_status",
    "applied_at"
  ],
  "title": "ApplicationListItemResponse"
}
```

### AttachResumeRequest

```json
{
  "properties": {
    "resume_id": {
      "type": "string",
      "format": "uuid",
      "title": "Resume Id"
    }
  },
  "type": "object",
  "required": [
    "resume_id"
  ],
  "title": "AttachResumeRequest"
}
```

### Body_upload_cv_api_v1_resumes_upload_post

```json
{
  "properties": {
    "candidate_name": {
      "type": "string",
      "maxLength": 200,
      "minLength": 1,
      "title": "Candidate Name"
    },
    "candidate_email": {
      "type": "string",
      "maxLength": 320,
      "minLength": 3,
      "title": "Candidate Email"
    },
    "job_id": {
      "type": "string",
      "format": "uuid",
      "title": "Job Id"
    },
    "file": {
      "type": "string",
      "contentMediaType": "application/octet-stream",
      "title": "File"
    }
  },
  "type": "object",
  "required": [
    "candidate_name",
    "candidate_email",
    "job_id",
    "file"
  ],
  "title": "Body_upload_cv_api_v1_resumes_upload_post"
}
```

### Body_upload_jd_api_v1_jobs_upload_post

```json
{
  "properties": {
    "title": {
      "type": "string",
      "maxLength": 255,
      "minLength": 2,
      "title": "Title"
    },
    "file": {
      "type": "string",
      "contentMediaType": "application/octet-stream",
      "title": "File"
    }
  },
  "type": "object",
  "required": [
    "title",
    "file"
  ],
  "title": "Body_upload_jd_api_v1_jobs_upload_post"
}
```

### CampaignAnalyticsResponse

```json
{
  "properties": {
    "job_id": {
      "type": "string",
      "format": "uuid",
      "title": "Job Id"
    },
    "job_title": {
      "type": "string",
      "title": "Job Title"
    },
    "funnel": {
      "$ref": "#/components/schemas/CampaignFunnelResponse"
    },
    "rejection_reasons": {
      "items": {
        "$ref": "#/components/schemas/RejectionReasonBreakdown"
      },
      "type": "array",
      "title": "Rejection Reasons"
    }
  },
  "type": "object",
  "required": [
    "job_id",
    "job_title",
    "funnel",
    "rejection_reasons"
  ],
  "title": "CampaignAnalyticsResponse"
}
```

### CampaignFunnelResponse

```json
{
  "properties": {
    "job_id": {
      "type": "string",
      "format": "uuid",
      "title": "Job Id"
    },
    "job_title": {
      "type": "string",
      "title": "Job Title"
    },
    "total_applications": {
      "type": "integer",
      "title": "Total Applications"
    },
    "screened_count": {
      "type": "integer",
      "title": "Screened Count"
    },
    "approved_count": {
      "type": "integer",
      "title": "Approved Count"
    },
    "interviewed_count": {
      "type": "integer",
      "title": "Interviewed Count"
    },
    "offer_ready_count": {
      "type": "integer",
      "title": "Offer Ready Count"
    }
  },
  "type": "object",
  "required": [
    "job_id",
    "job_title",
    "total_applications",
    "screened_count",
    "approved_count",
    "interviewed_count",
    "offer_ready_count"
  ],
  "title": "CampaignFunnelResponse"
}
```

### ChatRequest

```json
{
  "properties": {
    "message": {
      "type": "string",
      "maxLength": 5000,
      "minLength": 1,
      "title": "Message",
      "description": "Tin nhắn từ user"
    }
  },
  "type": "object",
  "required": [
    "message"
  ],
  "title": "ChatRequest"
}
```

### ChatResponse

```json
{
  "properties": {
    "response": {
      "type": "string",
      "title": "Response",
      "description": "Phản hồi từ agent"
    },
    "analysis": {
      "type": "string",
      "title": "Analysis",
      "description": "Phân tích nội bộ",
      "default": ""
    }
  },
  "type": "object",
  "required": [
    "response"
  ],
  "title": "ChatResponse"
}
```

### ConfirmedCriteria

```json
{
  "properties": {
    "required_skills": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "maxItems": 100,
      "title": "Required Skills"
    },
    "preferred_skills": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "maxItems": 100,
      "title": "Preferred Skills"
    },
    "experience_requirements": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "maxItems": 100,
      "title": "Experience Requirements"
    },
    "education_requirements": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "maxItems": 100,
      "title": "Education Requirements"
    }
  },
  "type": "object",
  "title": "ConfirmedCriteria"
}
```

### CriterionEvidence

```json
{
  "properties": {
    "key": {
      "type": "string",
      "title": "Key"
    },
    "label": {
      "type": "string",
      "title": "Label"
    },
    "category": {
      "type": "string",
      "title": "Category"
    },
    "state": {
      "type": "string",
      "title": "State"
    },
    "weight": {
      "type": "number",
      "title": "Weight"
    },
    "score": {
      "type": "number",
      "title": "Score"
    },
    "quote": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Quote"
    },
    "locator": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Locator"
    },
    "recruiter_review": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Recruiter Review"
    },
    "review_note": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Review Note"
    }
  },
  "type": "object",
  "required": [
    "key",
    "label",
    "category",
    "state",
    "weight",
    "score"
  ],
  "title": "CriterionEvidence"
}
```

### CriterionReviewRequest

```json
{
  "properties": {
    "review": {
      "type": "string",
      "enum": [
        "accepted",
        "rejected"
      ],
      "title": "Review"
    },
    "note": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Note",
      "description": "Ghi chú phản biện hoặc xác nhận"
    }
  },
  "type": "object",
  "required": [
    "review"
  ],
  "title": "CriterionReviewRequest"
}
```

### CriterionReviewResponse

```json
{
  "properties": {
    "application_id": {
      "type": "string",
      "format": "uuid",
      "title": "Application Id"
    },
    "criterion_key": {
      "type": "string",
      "title": "Criterion Key"
    },
    "review": {
      "type": "string",
      "title": "Review"
    },
    "note": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Note"
    },
    "original_score": {
      "type": "number",
      "title": "Original Score"
    },
    "adjusted_score": {
      "type": "number",
      "title": "Adjusted Score"
    },
    "updated_at": {
      "type": "string",
      "format": "date-time",
      "title": "Updated At"
    }
  },
  "type": "object",
  "required": [
    "application_id",
    "criterion_key",
    "review",
    "original_score",
    "adjusted_score",
    "updated_at"
  ],
  "title": "CriterionReviewResponse"
}
```

### DriveResumeImport

```json
{
  "properties": {
    "url": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 1,
      "title": "Url"
    },
    "candidate_name": {
      "type": "string",
      "maxLength": 200,
      "minLength": 1,
      "title": "Candidate Name"
    },
    "candidate_email": {
      "type": "string",
      "maxLength": 320,
      "minLength": 3,
      "title": "Candidate Email"
    },
    "job_id": {
      "type": "string",
      "format": "uuid",
      "title": "Job Id"
    }
  },
  "type": "object",
  "required": [
    "url",
    "candidate_name",
    "candidate_email",
    "job_id"
  ],
  "title": "DriveResumeImport"
}
```

### HTTPValidationError

```json
{
  "properties": {
    "detail": {
      "items": {
        "$ref": "#/components/schemas/ValidationError"
      },
      "type": "array",
      "title": "Detail"
    }
  },
  "type": "object",
  "title": "HTTPValidationError"
}
```

### InterviewEvaluationResponse

```json
{
  "properties": {
    "id": {
      "type": "string",
      "format": "uuid",
      "title": "Id"
    },
    "application_id": {
      "type": "string",
      "format": "uuid",
      "title": "Application Id"
    },
    "interviewer_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Interviewer Id"
    },
    "level": {
      "type": "integer",
      "title": "Level"
    },
    "question_index": {
      "type": "integer",
      "title": "Question Index"
    },
    "criterion": {
      "type": "string",
      "title": "Criterion"
    },
    "question": {
      "type": "string",
      "title": "Question"
    },
    "variant_version": {
      "type": "integer",
      "title": "Variant Version",
      "default": 0
    },
    "priority": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Priority"
    },
    "reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reason"
    },
    "score": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Score"
    },
    "notes": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Notes"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    },
    "updated_at": {
      "type": "string",
      "format": "date-time",
      "title": "Updated At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "application_id",
    "level",
    "question_index",
    "criterion",
    "question",
    "created_at",
    "updated_at"
  ],
  "title": "InterviewEvaluationResponse"
}
```

### InterviewScoreSubmit

```json
{
  "properties": {
    "score": {
      "type": "integer",
      "maximum": 5.0,
      "minimum": 1.0,
      "title": "Score",
      "description": "Điểm đánh giá từ 1 đến 5"
    },
    "notes": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Notes",
      "description": "Ghi chú thêm của người phỏng vấn"
    }
  },
  "type": "object",
  "required": [
    "score"
  ],
  "title": "InterviewScoreSubmit",
  "description": "Chấm điểm câu hỏi phỏng vấn thang 1–5."
}
```

### JDAnalysisRequest

```json
{
  "properties": {
    "body": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Body",
      "description": "Văn bản JD cần phân tích nếu chưa lưu Job"
    }
  },
  "type": "object",
  "title": "JDAnalysisRequest"
}
```

### JobCreate

```json
{
  "properties": {
    "title": {
      "type": "string",
      "maxLength": 255,
      "minLength": 2,
      "title": "Title",
      "description": "Tiêu đề vị trí tuyển dụng"
    },
    "department": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 100
        },
        {
          "type": "null"
        }
      ],
      "title": "Department",
      "description": "Phòng ban tuyển dụng"
    },
    "hiring_manager": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 100
        },
        {
          "type": "null"
        }
      ],
      "title": "Hiring Manager",
      "description": "Hiring Manager phụ trách"
    },
    "body": {
      "type": "string",
      "minLength": 10,
      "title": "Body",
      "description": "Mô tả công việc và yêu cầu tuyển dụng"
    },
    "status": {
      "type": "string",
      "enum": [
        "DRAFT",
        "OPEN",
        "PAUSED",
        "CLOSED"
      ],
      "title": "Status",
      "default": "OPEN"
    }
  },
  "type": "object",
  "required": [
    "title",
    "body"
  ],
  "title": "JobCreate"
}
```

### JobResponse

```json
{
  "properties": {
    "id": {
      "type": "string",
      "format": "uuid",
      "title": "Id"
    },
    "title": {
      "type": "string",
      "title": "Title"
    },
    "department": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Department"
    },
    "hiring_manager": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Hiring Manager"
    },
    "body": {
      "type": "string",
      "title": "Body"
    },
    "status": {
      "type": "string",
      "title": "Status"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    },
    "updated_at": {
      "type": "string",
      "format": "date-time",
      "title": "Updated At"
    },
    "total_applications": {
      "type": "integer",
      "title": "Total Applications",
      "default": 0
    },
    "pending_count": {
      "type": "integer",
      "title": "Pending Count",
      "default": 0
    },
    "approved_count": {
      "type": "integer",
      "title": "Approved Count",
      "default": 0
    },
    "rejected_count": {
      "type": "integer",
      "title": "Rejected Count",
      "default": 0
    },
    "jd_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Jd Id"
    },
    "jd_version": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Jd Version"
    },
    "weights": {
      "$ref": "#/components/schemas/WeightsConfig"
    }
  },
  "type": "object",
  "required": [
    "id",
    "title",
    "body",
    "status",
    "created_at",
    "updated_at"
  ],
  "title": "JobResponse"
}
```

### JobStatusUpdate

```json
{
  "properties": {
    "status": {
      "type": "string",
      "enum": [
        "DRAFT",
        "OPEN",
        "PAUSED",
        "CLOSED"
      ],
      "title": "Status"
    }
  },
  "type": "object",
  "required": [
    "status"
  ],
  "title": "JobStatusUpdate"
}
```

### ReapplicationImprovement

```json
{
  "properties": {
    "title": {
      "type": "string",
      "title": "Title"
    },
    "before": {
      "type": "string",
      "title": "Before"
    },
    "after": {
      "type": "string",
      "title": "After"
    },
    "impact": {
      "type": "string",
      "title": "Impact"
    }
  },
  "type": "object",
  "required": [
    "title",
    "before",
    "after",
    "impact"
  ],
  "title": "ReapplicationImprovement"
}
```

### RecruiterDecisionRequest

```json
{
  "properties": {
    "status": {
      "type": "string",
      "enum": [
        "PENDING",
        "REVIEW",
        "SHORTLIST",
        "REJECT",
        "HIRED",
        "WITHDRAWN"
      ],
      "title": "Status"
    },
    "reason": {
      "type": "string",
      "minLength": 1,
      "title": "Reason",
      "description": "Lý do đưa ra quyết định"
    },
    "reason_category": {
      "anyOf": [
        {
          "type": "string",
          "enum": [
            "SKILL_GAP",
            "EXPERIENCE_GAP",
            "EDUCATION_GAP",
            "PRODUCTION_CLOUD",
            "RAG_LLM",
            "INTERVIEW_SCORE",
            "CULTURE_FIT",
            "OTHER"
          ]
        },
        {
          "type": "null"
        }
      ],
      "title": "Reason Category",
      "description": "Phân loại lý do phục vụ Analytics: SKILL_GAP, EXPERIENCE_GAP, PRODUCTION_CLOUD, RAG_LLM, INTERVIEW_SCORE, CULTURE_FIT, OTHER"
    }
  },
  "type": "object",
  "required": [
    "status",
    "reason"
  ],
  "title": "RecruiterDecisionRequest",
  "description": "Quyết định trạng thái ứng viên từ Recruiter."
}
```

### RecruiterDecisionResponse

```json
{
  "properties": {
    "application_id": {
      "type": "string",
      "format": "uuid",
      "title": "Application Id"
    },
    "old_status": {
      "type": "string",
      "title": "Old Status"
    },
    "new_status": {
      "type": "string",
      "title": "New Status"
    },
    "reason": {
      "type": "string",
      "title": "Reason"
    },
    "reason_category": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reason Category"
    },
    "updated_at": {
      "type": "string",
      "format": "date-time",
      "title": "Updated At"
    }
  },
  "type": "object",
  "required": [
    "application_id",
    "old_status",
    "new_status",
    "reason",
    "reason_category",
    "updated_at"
  ],
  "title": "RecruiterDecisionResponse"
}
```

### RejectionReasonBreakdown

```json
{
  "properties": {
    "category": {
      "type": "string",
      "title": "Category"
    },
    "count": {
      "type": "integer",
      "title": "Count"
    },
    "percentage": {
      "type": "number",
      "title": "Percentage"
    }
  },
  "type": "object",
  "required": [
    "category",
    "count",
    "percentage"
  ],
  "title": "RejectionReasonBreakdown"
}
```

### ScorecardSummaryResponse

```json
{
  "properties": {
    "application_id": {
      "type": "string",
      "format": "uuid",
      "title": "Application Id"
    },
    "job_id": {
      "type": "string",
      "format": "uuid",
      "title": "Job Id"
    },
    "candidate_id": {
      "type": "string",
      "format": "uuid",
      "title": "Candidate Id"
    },
    "candidate_name": {
      "type": "string",
      "title": "Candidate Name"
    },
    "job_title": {
      "type": "string",
      "title": "Job Title"
    },
    "total_questions": {
      "type": "integer",
      "title": "Total Questions"
    },
    "answered_questions": {
      "type": "integer",
      "title": "Answered Questions"
    },
    "total_score": {
      "type": "integer",
      "title": "Total Score"
    },
    "average_score": {
      "type": "number",
      "title": "Average Score"
    },
    "level1_average": {
      "type": "number",
      "title": "Level1 Average"
    },
    "level2_average": {
      "type": "number",
      "title": "Level2 Average"
    },
    "level3_average": {
      "type": "number",
      "title": "Level3 Average"
    },
    "last_evaluated_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Last Evaluated At"
    }
  },
  "type": "object",
  "required": [
    "application_id",
    "job_id",
    "candidate_id",
    "candidate_name",
    "job_title",
    "total_questions",
    "answered_questions",
    "total_score",
    "average_score",
    "level1_average",
    "level2_average",
    "level3_average"
  ],
  "title": "ScorecardSummaryResponse"
}
```

### ScreeningDetailResponse

```json
{
  "properties": {
    "application_id": {
      "type": "string",
      "format": "uuid",
      "title": "Application Id"
    },
    "screening_result_id": {
      "type": "string",
      "format": "uuid",
      "title": "Screening Result Id"
    },
    "scoring_version": {
      "type": "string",
      "title": "Scoring Version"
    },
    "scoring_config": {
      "additionalProperties": true,
      "type": "object",
      "title": "Scoring Config"
    },
    "screening_stale": {
      "type": "boolean",
      "title": "Screening Stale"
    },
    "candidate_name": {
      "type": "string",
      "title": "Candidate Name"
    },
    "candidate_email": {
      "type": "string",
      "title": "Candidate Email"
    },
    "job_title": {
      "type": "string",
      "title": "Job Title"
    },
    "fit_score": {
      "type": "number",
      "title": "Fit Score"
    },
    "adjusted_score": {
      "type": "number",
      "title": "Adjusted Score"
    },
    "match_tier": {
      "type": "string",
      "title": "Match Tier"
    },
    "recruiter_status": {
      "type": "string",
      "title": "Recruiter Status"
    },
    "cv_text": {
      "type": "string",
      "title": "Cv Text"
    },
    "jd_body": {
      "type": "string",
      "title": "Jd Body"
    },
    "criteria": {
      "items": {
        "$ref": "#/components/schemas/CriterionEvidence"
      },
      "type": "array",
      "title": "Criteria"
    },
    "gaps": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Gaps"
    },
    "strengths": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Strengths"
    },
    "history_note": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "History Note"
    }
  },
  "type": "object",
  "required": [
    "application_id",
    "screening_result_id",
    "scoring_version",
    "scoring_config",
    "screening_stale",
    "candidate_name",
    "candidate_email",
    "job_title",
    "fit_score",
    "adjusted_score",
    "match_tier",
    "recruiter_status",
    "cv_text",
    "jd_body",
    "criteria",
    "gaps",
    "strengths"
  ],
  "title": "ScreeningDetailResponse"
}
```

### TalentPoolCandidateResponse

```json
{
  "properties": {
    "id": {
      "type": "string",
      "title": "Id"
    },
    "candidate_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Candidate Id"
    },
    "name": {
      "type": "string",
      "title": "Name"
    },
    "email": {
      "type": "string",
      "title": "Email"
    },
    "skills": {
      "type": "string",
      "title": "Skills"
    },
    "previous_role": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Previous Role"
    },
    "last_applied": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Last Applied"
    },
    "outcome": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Outcome"
    },
    "reapplied": {
      "type": "boolean",
      "title": "Reapplied",
      "default": false
    },
    "current_application": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Current Application"
    },
    "ai_match": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Ai Match"
    },
    "backend_match": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Backend Match"
    },
    "gaps": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Gaps",
      "default": []
    },
    "improvements": {
      "items": {
        "$ref": "#/components/schemas/ReapplicationImprovement"
      },
      "type": "array",
      "title": "Improvements",
      "default": []
    }
  },
  "type": "object",
  "required": [
    "id",
    "name",
    "email",
    "skills"
  ],
  "title": "TalentPoolCandidateResponse"
}
```

### ValidationError

```json
{
  "properties": {
    "loc": {
      "items": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "integer"
          }
        ]
      },
      "type": "array",
      "title": "Location"
    },
    "msg": {
      "type": "string",
      "title": "Message"
    },
    "type": {
      "type": "string",
      "title": "Error Type"
    },
    "input": {
      "title": "Input"
    },
    "ctx": {
      "type": "object",
      "title": "Context"
    }
  },
  "type": "object",
  "required": [
    "loc",
    "msg",
    "type"
  ],
  "title": "ValidationError"
}
```

### WeightsConfig

```json
{
  "properties": {
    "required_skills": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Required Skills",
      "description": "Kỹ năng bắt buộc (Required Skills)",
      "default": 0.4
    },
    "relevant_experience": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Relevant Experience",
      "description": "Kinh nghiệm liên quan (Relevant Experience)",
      "default": 0.3
    },
    "education": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Education",
      "description": "Học vấn & Chứng chỉ (Education / Cert)",
      "default": 0.15
    },
    "preferred_projects": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Preferred Projects",
      "description": "Kỹ năng bổ trợ & Dự án (Preferred / Projects)",
      "default": 0.15
    }
  },
  "type": "object",
  "title": "WeightsConfig",
  "description": "Khung trọng số linh hoạt tương thích với Step 2 trong Frontend."
}
```
