# API reference — Recruit Studio

Có **69 API**. Sinh từ `src.main:app`. Đường dẫn bên dưới tính từ `http://127.0.0.1:8000`.

Hướng dẫn chạy và Postman: [README](README.md). Quy tắc nghiệp vụ: [quickstart](../backend-frontend-quickstart.md).

Các API nghiệp vụ dưới `/api/v1/*` cần `Authorization: Bearer <session_token>`, lấy từ `POST /api/v1/auth/login`; `/health`, `/api/v1/auth/login` và `/api/v1/auth/register` không cần token.

## Danh sách API

| Method | Path | Chức năng |
|---|---|---|
| GET | `/api/v1/jobs/level-rubric` | Get Level Rubric |
| GET | `/api/v1/jobs` | Get Jobs |
| POST | `/api/v1/jobs` | Create Job |
| POST | `/api/v1/jobs/upload` | Upload Jd |
| POST | `/api/v1/jobs/analyze-draft` | Analyze Draft Jd |
| GET | `/api/v1/jobs/{job_id}` | Get Job Detail |
| PUT | `/api/v1/jobs/{job_id}` | Update Job |
| DELETE | `/api/v1/jobs/{job_id}` | Delete Job |
| PATCH | `/api/v1/jobs/{job_id}/status` | Update Job Status |
| PUT | `/api/v1/jobs/{job_id}/weights` | Update Job Weights |
| POST | `/api/v1/jobs/{job_id}/analyze` | Analyze Saved Job |
| POST | `/api/v1/jobs/{job_id}/criteria` | Confirm Job Criteria |
| GET | `/api/v1/jobs/{job_id}/criteria` | Get Job Criteria |
| GET | `/api/v1/results/applications` | Get All Candidate Results |
| GET | `/api/v1/jobs/{job_id}/candidates` | Get Job Candidates |
| POST | `/api/v1/applications/{application_id}/decision` | Submit Recruiter Decision |
| POST | `/api/v1/applications/{application_id}/forward` | Forward To Manager |
| POST | `/api/v1/applications/{application_id}/manager-decision` | Submit Manager Decision |
| POST | `/api/v1/applications/{application_id}/manager-feedback/read` | Read Manager Feedback |
| POST | `/api/v1/jobs/{job_id}/applications` | Attach Existing Cv |
| DELETE | `/api/v1/applications/{application_id}` | Detach Candidate From Job |
| POST | `/api/v1/applications/{application_id}/screening` | Run Application Screening |
| GET | `/api/v1/applications/{application_id}/screening` | Get Application Screening |
| POST | `/api/v1/applications/{application_id}/criteria/{criterion_key}/review` | Review Ai Criterion |
| GET | `/api/v1/applications/{application_id}/interviews` | Get Candidate Interviews |
| POST | `/api/v1/applications/{application_id}/interviews/generate` | Generate Candidate Interviews |
| POST | `/api/v1/applications/{application_id}/interviews/refresh` | Refresh Candidate Interviews |
| POST | `/api/v1/interviews/{evaluation_id}/variant` | Regenerate Interview Variant |
| PUT | `/api/v1/interviews/{evaluation_id}/score` | Submit Question Score |
| GET | `/api/v1/applications/{application_id}/scorecard` | Get Candidate Scorecard |
| GET | `/api/v1/analytics/campaign/{job_id}` | Get Job Campaign Analytics |
| GET | `/api/v1/talent-pool` | Get Talent Pool Candidates |
| POST | `/api/v1/jobs/{job_id}/screening/batch` | Run Job Screening Batch |
| POST | `/api/v1/matching/analyze` | Analyze Cv Against Jd |
| POST | `/api/v1/matching/rank` | Rank Cv Candidates |
| POST | `/api/v1/applications/{application_id}/screening/run` | Run Application Screening |
| POST | `/api/v1/applications/{application_id}/pipeline` | Run Connected Application Pipeline |
| POST | `/api/v1/documents/resumes/{resume_id}/process` | Process Resume |
| POST | `/api/v1/documents/jds/{jd_id}/process` | Process Jd |
| POST | `/api/v1/documents/jobs/{job_id}/jd/process` | Process Latest Job Jd |
| POST | `/api/v1/documents/knowledge` | Ingest Knowledge |
| POST | `/api/v1/documents/search` | Search Documents |
| POST | `/api/v1/documents/answer` | Answer From Documents |
| GET | `/api/v1/documents/resumes/{resume_id}/status` | Resume Processing Status |
| GET | `/api/v1/documents/jds/{jd_id}/status` | Jd Processing Status |
| POST | `/api/v1/resumes/preflight` | Preflight Cv |
| POST | `/api/v1/resumes/upload` | Upload Cv |
| POST | `/api/v1/resumes/check` | Check Stored Cvs |
| GET | `/api/v1/resumes/stream/{drive_file_id}` | Stream Document |
| GET | `/api/v1/resumes/library` | List Current Cvs |
| DELETE | `/api/v1/resumes/library/{candidate_id}` | Remove Candidate From Library |
| POST | `/api/v1/resumes/{resume_id}/process` | Process Uploaded Cv |
| POST | `/api/v1/resumes/import-drive` | Import Drive Cv |
| GET | `/api/v1/jds/{jd_id}/recommendations` | Recommend Candidates |
| GET | `/api/v1/manager-insights/summary` | Get Insights Summary |
| POST | `/api/v1/manager-insights/sync` | Sync Insights Summary |
| GET | `/api/v1/manager-insights/jobs/{job_id}` | Get Job Guidelines |
| POST | `/api/v1/chat` | Chat |
| GET | `/api/v1/status` | Agent Status |
| POST | `/api/v1/auth/register` | Register |
| POST | `/api/v1/auth/login` | Login |
| GET | `/api/v1/auth/me` | Me |
| POST | `/api/v1/auth/logout` | Logout |
| GET | `/api/v1/admin/users` | List Users |
| POST | `/api/v1/admin/users` | Create User By Admin |
| PATCH | `/api/v1/admin/users/{user_id}` | Update User |
| GET | `/api/v1/auth/members` | Get Org Members |
| GET | `/api/v1/auth/users/search` | Search Users |
| GET | `/health` | Health |

## GET /api/v1/jobs/level-rubric

Get Level Rubric

Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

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
  "hiring_manager": "Hiring Manager Demo",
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
  "hiring_manager": "Hiring Manager Demo",
  "body": "Backend Developer. Required skills: Python, SQL.",
  "status": "OPEN"
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/JobResponse"}`.

## DELETE /api/v1/jobs/{job_id}

Delete Job

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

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
  "relevant_experience": 0.25,
  "education": 0.1,
  "preferred_projects": 0.1,
  "certifications": 0.15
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

## GET /api/v1/jobs/{job_id}/criteria

Get Job Criteria

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/results/applications

Get All Candidate Results

Không có request body.

Response thành công:
- HTTP 200; schema: `{"items": {"$ref": "#/components/schemas/ApplicationListItemResponse"}, "type": "array", "title": "Response Get All Candidate Results Api V1 Results Applications Get"}`.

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

## POST /api/v1/applications/{application_id}/forward

Forward To Manager

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.

Body: `application/json`

```json
{
  "notes": "example",
  "hiring_manager_id": "example"
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/applications/{application_id}/manager-decision

Submit Manager Decision

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.

Body: `application/json`

```json
{
  "decision": "ACCEPTED",
  "notes": "example",
  "rejection_reasons": []
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/ManagerDecisionResponse"}`.

## POST /api/v1/applications/{application_id}/manager-feedback/read

Read Manager Feedback

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.

Body: `application/json`

```json
{
  "notification_id": "example"
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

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

## DELETE /api/v1/applications/{application_id}

Detach Candidate From Job

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
Không có request body.

Response thành công:
- HTTP 204; schema: `{}`.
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

## POST /api/v1/applications/{application_id}/interviews/refresh

Refresh Candidate Interviews

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"type": "array", "items": {"$ref": "#/components/schemas/InterviewEvaluationResponse"}, "title": "Response Refresh Candidate Interviews Api V1 Applications  Application Id  Interviews Refresh Post"}`.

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

## POST /api/v1/jobs/{job_id}/screening/batch

Run Job Screening Batch

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.

Body: `application/json`

```json
{
  "application_ids": [],
  "concurrency": 3,
  "embed": true,
  "use_embeddings": true,
  "enhance_with_llm": true,
  "semantic_threshold": 0.76
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/matching/analyze

Analyze Cv Against Jd


Body: `application/json`

```json
{
  "cv": {
    "schema_version": "1.0",
    "security": {
      "version": "cv-guard-v1",
      "status": "CLEAN",
      "reasons": []
    },
    "personal_info": {
      "full_name": "example",
      "email": "example",
      "phone": "example",
      "location": "example",
      "linkedin_url": "example",
      "portfolio_url": "example",
      "github_url": "example"
    },
    "professional_summary": "example",
    "total_experience_years": 0.0,
    "skills": [],
    "work_experience": [],
    "projects": [],
    "education": [],
    "certifications": [],
    "languages": [],
    "additional_sections": []
  },
  "jd": {
    "schema_version": "1.0",
    "job_title": "example",
    "department": "example",
    "seniority_level": "example",
    "behavioral_requirements": [],
    "employment_type": "example",
    "location": "example",
    "summary": "example",
    "responsibilities": [],
    "required_skills": [],
    "preferred_skills": [],
    "experience_requirements": [],
    "education_requirements": [],
    "certification_requirements": [],
    "language_requirements": [],
    "keywords": [],
    "additional_sections": []
  },
  "weights": {
    "required_skills": 0.4,
    "relevant_experience": 0.25,
    "education": 0.1,
    "preferred_projects": 0.1,
    "certifications": 0.15,
    "behavioral_competencies": 0.0
  },
  "semantic_threshold": 0.76,
  "use_embeddings": false,
  "enhance_with_llm": false
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/MatchAnalysisResponse"}`.

## POST /api/v1/matching/rank

Rank Cv Candidates


Body: `application/json`

```json
{
  "jd": {
    "schema_version": "1.0",
    "job_title": "example",
    "department": "example",
    "seniority_level": "example",
    "behavioral_requirements": [],
    "employment_type": "example",
    "location": "example",
    "summary": "example",
    "responsibilities": [],
    "required_skills": [],
    "preferred_skills": [],
    "experience_requirements": [],
    "education_requirements": [],
    "certification_requirements": [],
    "language_requirements": [],
    "keywords": [],
    "additional_sections": []
  },
  "candidates": [],
  "weights": {
    "required_skills": 0.4,
    "relevant_experience": 0.25,
    "education": 0.1,
    "preferred_projects": 0.1,
    "certifications": 0.15,
    "behavioral_competencies": 0.0
  },
  "semantic_threshold": 0.76
}
```

Response thành công:
- HTTP 200; schema: `{"items": {"$ref": "#/components/schemas/RankedCandidate"}, "type": "array", "title": "Response Rank Cv Candidates Api V1 Matching Rank Post"}`.

## POST /api/v1/applications/{application_id}/screening/run

Run Application Screening

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
- `idempotency-key` (header): tùy chọn; schema `{"anyOf": [{"type": "string", "format": "uuid"}, {"type": "null"}], "title": "Idempotency-Key"}`.

Body: `application/json`

```json
{
  "weights": {
    "required_skills": 0.4,
    "relevant_experience": 0.25,
    "education": 0.1,
    "preferred_projects": 0.1,
    "certifications": 0.15,
    "behavioral_competencies": 0.0
  },
  "semantic_threshold": 0.76,
  "use_embeddings": true,
  "enhance_with_llm": true
}
```

Response thành công:
- HTTP 201; schema: `{"$ref": "#/components/schemas/PersistedMatchResponse"}`.

## POST /api/v1/applications/{application_id}/pipeline

Run Connected Application Pipeline

- `application_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Application Id"}`.
- `idempotency-key` (header): tùy chọn; schema `{"anyOf": [{"type": "string", "format": "uuid"}, {"type": "null"}], "title": "Idempotency-Key"}`.

Body: `application/json`

```json
{
  "embed": true,
  "use_embeddings": true,
  "enhance_with_llm": true,
  "semantic_threshold": 0.76,
  "force": false
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/documents/resumes/{resume_id}/process

Process Resume

- `resume_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Resume Id"}`.

Body: `application/json`

```json
{
  "embed": false,
  "force": false
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/DocumentProcessingResponse"}`.

## POST /api/v1/documents/jds/{jd_id}/process

Process Jd

- `jd_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Jd Id"}`.

Body: `application/json`

```json
{
  "embed": false,
  "force": false
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/DocumentProcessingResponse"}`.

## POST /api/v1/documents/jobs/{job_id}/jd/process

Process Latest Job Jd

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.

Body: `application/json`

```json
{
  "embed": false,
  "force": false
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/DocumentProcessingResponse"}`.

## POST /api/v1/documents/knowledge

Ingest Knowledge


Body: `application/json`

```json
{
  "source_uri": "example",
  "content": "example",
  "embed": false
}
```

Response thành công:
- HTTP 201; schema: `{"$ref": "#/components/schemas/DocumentProcessingResponse"}`.

## POST /api/v1/documents/search

Search Documents


Body: `application/json`

```json
{
  "query": "example",
  "limit": 5,
  "source_type": "cv",
  "minimum_similarity": 0.0
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/RAGSearchResponse"}`.

## POST /api/v1/documents/answer

Answer From Documents


Body: `application/json`

```json
{
  "query": "example",
  "limit": 5,
  "source_type": "cv",
  "minimum_similarity": 0.0
}
```

Response thành công:
- HTTP 200; schema: `{"$ref": "#/components/schemas/RAGAnswerResponse"}`.

## GET /api/v1/documents/resumes/{resume_id}/status

Resume Processing Status

- `resume_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Resume Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/documents/jds/{jd_id}/status

Jd Processing Status

- `jd_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Jd Id"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/resumes/preflight

Preflight Cv


Body: `multipart/form-data`

```json
{
  "file": "example"
}
```

Trong Postman chọn **Body → form-data**; `file` phải đổi sang kiểu **File** và chọn PDF/DOCX thật. Các trường còn lại là Text.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/resumes/upload

Upload Cv


Body: `multipart/form-data`

```json
{
  "candidate_name": "",
  "candidate_email": "",
  "job_id": "example",
  "file": "example"
}
```

Trong Postman chọn **Body → form-data**; `file` phải đổi sang kiểu **File** và chọn PDF/DOCX thật. Các trường còn lại là Text.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/resumes/check

Check Stored Cvs


Body: `application/json`

```json
{
  "job_id": "example",
  "hashes": []
}
```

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

## DELETE /api/v1/resumes/library/{candidate_id}

Remove Candidate From Library

- `candidate_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Candidate Id"}`.
Không có request body.

Response thành công:
- HTTP 204; schema: `{}`.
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

## GET /api/v1/manager-insights/summary

Get Insights Summary

Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/manager-insights/sync

Sync Insights Summary

Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/manager-insights/jobs/{job_id}

Get Job Guidelines

- `job_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "Job Id"}`.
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

## POST /api/v1/auth/register

Register


Body: `application/json`

```json
{
  "email": "example",
  "password": "example",
  "full_name": "example",
  "role": "HIRING_MANAGER"
}
```

Response thành công:
- HTTP 201; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/auth/login

Login


Body: `application/json`

```json
{
  "email": "example",
  "password": "example"
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/auth/me

Me

Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/auth/logout

Logout

Không có request body.

Response thành công:
- HTTP 204; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/admin/users

List Users

Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## POST /api/v1/admin/users

Create User By Admin


Body: `application/json`

```json
{
  "email": "example",
  "password": "example",
  "full_name": "example",
  "role": "HIRING_MANAGER",
  "account_status": "ACTIVE"
}
```

Response thành công:
- HTTP 201; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## PATCH /api/v1/admin/users/{user_id}

Update User

- `user_id` (path): bắt buộc; schema `{"type": "string", "format": "uuid", "title": "User Id"}`.

Body: `application/json`

```json
{
  "role": "RECRUITER",
  "account_status": "PENDING"
}
```

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## GET /api/v1/auth/members

Get Org Members

Không có request body.

Response thành công:
- HTTP 200; schema: `{"items": {"$ref": "#/components/schemas/OrgMemberResponse"}, "type": "array", "title": "Response Get Org Members Api V1 Auth Members Get"}`.

## GET /api/v1/auth/users/search

Search Users

- `q` (query): bắt buộc; schema `{"type": "string", "minLength": 1, "title": "Q"}`.
Không có request body.

Response thành công:
- HTTP 200; schema: `{"type": "array", "items": {"$ref": "#/components/schemas/OrgMemberResponse"}, "title": "Response Search Users Api V1 Auth Users Search Get"}`.

## GET /health

Health

Không có request body.

Response thành công:
- HTTP 200; schema: `{}`.
  Route chưa khai báo response model trong OpenAPI; xem response thực tế và các mẫu trong README, không hiểu `{}` là body rỗng.

## Cấu trúc dữ liệu

`required` chỉ trường bắt buộc; `default`, `enum`, `minimum`, `maximum` là giới hạn do backend khai báo. Các UUID trong URL phải lấy từ response, không dùng tên ứng viên.

### AccountCreate

```json
{
  "properties": {
    "email": {
      "type": "string",
      "maxLength": 254,
      "minLength": 3,
      "title": "Email"
    },
    "password": {
      "type": "string",
      "maxLength": 128,
      "minLength": 6,
      "title": "Password"
    },
    "full_name": {
      "type": "string",
      "maxLength": 100,
      "minLength": 2,
      "title": "Full Name"
    },
    "role": {
      "type": "string",
      "enum": [
        "RECRUITER",
        "ADMIN",
        "HIRING_MANAGER"
      ],
      "title": "Role",
      "default": "HIRING_MANAGER"
    },
    "account_status": {
      "type": "string",
      "enum": [
        "PENDING",
        "ACTIVE",
        "DISABLED"
      ],
      "title": "Account Status",
      "default": "ACTIVE"
    }
  },
  "additionalProperties": false,
  "type": "object",
  "required": [
    "email",
    "password",
    "full_name"
  ],
  "title": "AccountCreate"
}
```

### AccountUpdate

```json
{
  "properties": {
    "role": {
      "type": "string",
      "enum": [
        "RECRUITER",
        "ADMIN",
        "HIRING_MANAGER"
      ],
      "title": "Role"
    },
    "account_status": {
      "type": "string",
      "enum": [
        "PENDING",
        "ACTIVE",
        "DISABLED"
      ],
      "title": "Account Status"
    }
  },
  "additionalProperties": false,
  "type": "object",
  "required": [
    "role",
    "account_status"
  ],
  "title": "AccountUpdate"
}
```

### AdditionalSection

```json
{
  "properties": {
    "title": {
      "type": "string",
      "minLength": 1,
      "title": "Title"
    },
    "content": {
      "type": "string",
      "minLength": 1,
      "title": "Content"
    }
  },
  "type": "object",
  "required": [
    "title",
    "content"
  ],
  "title": "AdditionalSection",
  "description": "Giữ lại section lạ không nằm trong schema cố định để tránh mất dữ liệu."
}
```

### ApplicationListItemResponse

```json
{
  "properties": {
    "security_status": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Security Status"
    },
    "application_id": {
      "type": "string",
      "format": "uuid",
      "title": "Application Id"
    },
    "screening_result_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Screening Result Id"
    },
    "resume_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Resume Id"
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
    "scoring_version": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Scoring Version"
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
    "file_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "File Name"
    },
    "cv_processing_status": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Cv Processing Status"
    },
    "cv_error_code": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Cv Error Code"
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
    "interview_answered": {
      "type": "integer",
      "title": "Interview Answered",
      "default": 0
    },
    "applied_at": {
      "type": "string",
      "format": "date-time",
      "title": "Applied At"
    },
    "org_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Org Id"
    },
    "forwarded_to_user_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Forwarded To User Id"
    },
    "forwarded_by_user_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Forwarded By User Id"
    },
    "forwarding_notes": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Forwarding Notes"
    },
    "sender_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Sender Name"
    },
    "sender_email": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Sender Email"
    },
    "recipient_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Recipient Name"
    },
    "recipient_email": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Recipient Email"
    },
    "forwarded_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Forwarded At"
    },
    "forwarded_to_manager": {
      "type": "boolean",
      "title": "Forwarded To Manager",
      "default": false
    },
    "manager_decision": {
      "type": "string",
      "title": "Manager Decision",
      "default": "PENDING"
    },
    "manager_notes": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Notes"
    },
    "manager_reviewed_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Reviewed At"
    },
    "manager_feedback_notification_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Feedback Notification Id"
    },
    "manager_feedback_read_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Feedback Read At"
    },
    "manager_reviewer_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Reviewer Name"
    },
    "screening_stale": {
      "type": "boolean",
      "title": "Screening Stale",
      "default": false
    },
    "decision_reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Decision Reason"
    },
    "has_hm_rejection_history": {
      "type": "boolean",
      "title": "Has Hm Rejection History",
      "default": false
    },
    "hm_rejected_count": {
      "type": "integer",
      "title": "Hm Rejected Count",
      "default": 0
    },
    "has_hm_rejection_risk": {
      "type": "boolean",
      "title": "Has Hm Rejection Risk",
      "default": false
    },
    "hm_risk_factors": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Hm Risk Factors"
    },
    "hm_risk_message": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Hm Risk Message"
    },
    "hm_risk_labels": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Hm Risk Labels"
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

### ApplicationPipelineRequest

```json
{
  "properties": {
    "embed": {
      "type": "boolean",
      "title": "Embed",
      "default": true
    },
    "use_embeddings": {
      "type": "boolean",
      "title": "Use Embeddings",
      "default": true
    },
    "enhance_with_llm": {
      "type": "boolean",
      "title": "Enhance With Llm",
      "default": true
    },
    "semantic_threshold": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.5,
      "title": "Semantic Threshold",
      "default": 0.76
    },
    "force": {
      "type": "boolean",
      "title": "Force",
      "default": false
    }
  },
  "type": "object",
  "title": "ApplicationPipelineRequest",
  "description": "Options for the connected upload -> parse -> match workflow."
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

### BatchScreeningRequest

```json
{
  "properties": {
    "application_ids": {
      "items": {
        "type": "string",
        "format": "uuid"
      },
      "type": "array",
      "maxItems": 100,
      "minItems": 1,
      "title": "Application Ids"
    },
    "concurrency": {
      "type": "integer",
      "maximum": 5.0,
      "minimum": 1.0,
      "title": "Concurrency",
      "default": 3
    },
    "embed": {
      "type": "boolean",
      "title": "Embed",
      "default": true
    },
    "use_embeddings": {
      "type": "boolean",
      "title": "Use Embeddings",
      "default": true
    },
    "enhance_with_llm": {
      "type": "boolean",
      "title": "Enhance With Llm",
      "default": true
    },
    "semantic_threshold": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.5,
      "title": "Semantic Threshold",
      "default": 0.76
    }
  },
  "type": "object",
  "required": [
    "application_ids"
  ],
  "title": "BatchScreeningRequest",
  "description": "Options for a bounded, streaming job screening batch."
}
```

### BehavioralRequirement

```json
{
  "properties": {
    "key": {
      "type": "string",
      "maxLength": 80,
      "minLength": 1,
      "title": "Key"
    },
    "label": {
      "type": "string",
      "maxLength": 120,
      "minLength": 1,
      "title": "Label"
    },
    "expectation": {
      "type": "string",
      "maxLength": 1000,
      "minLength": 1,
      "title": "Expectation"
    },
    "anchors": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "maxItems": 8,
      "title": "Anchors"
    }
  },
  "type": "object",
  "required": [
    "key",
    "label",
    "expectation"
  ],
  "title": "BehavioralRequirement"
}
```

### Body_preflight_cv_api_v1_resumes_preflight_post

```json
{
  "properties": {
    "file": {
      "type": "string",
      "contentMediaType": "application/octet-stream",
      "title": "File"
    }
  },
  "type": "object",
  "required": [
    "file"
  ],
  "title": "Body_preflight_cv_api_v1_resumes_preflight_post"
}
```

### Body_upload_cv_api_v1_resumes_upload_post

```json
{
  "properties": {
    "candidate_name": {
      "type": "string",
      "title": "Candidate Name",
      "default": ""
    },
    "candidate_email": {
      "type": "string",
      "title": "Candidate Email",
      "default": ""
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

### CVSkill

```json
{
  "properties": {
    "name": {
      "type": "string",
      "maxLength": 500,
      "minLength": 1,
      "title": "Name"
    },
    "normalized_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Normalized Name"
    },
    "proficiency": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Proficiency"
    },
    "years_experience": {
      "anyOf": [
        {
          "type": "number",
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Years Experience"
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "required": [
    "name"
  ],
  "title": "CVSkill",
  "description": "Một kỹ năng cùng mức độ và bằng chứng tìm thấy trong CV."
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

### Certification

```json
{
  "properties": {
    "name": {
      "type": "string",
      "minLength": 1,
      "title": "Name"
    },
    "issuer": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Issuer"
    },
    "issued_date": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Issued Date"
    },
    "expiration_date": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Expiration Date"
    },
    "credential_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Credential Url"
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "required": [
    "name"
  ],
  "title": "Certification",
  "description": "Chứng chỉ chuyên môn của ứng viên."
}
```

### CertificationRequirement

```json
{
  "properties": {
    "name": {
      "type": "string",
      "minLength": 1,
      "title": "Name"
    },
    "required": {
      "type": "boolean",
      "title": "Required",
      "default": true
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "required": [
    "name"
  ],
  "title": "CertificationRequirement",
  "description": "Chứng chỉ bắt buộc hoặc ưu tiên được nêu trong JD."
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
    },
    "certification_requirements": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "maxItems": 100,
      "title": "Certification Requirements"
    },
    "language_requirements": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "maxItems": 32,
      "title": "Language Requirements"
    },
    "seniority_level": {
      "anyOf": [
        {
          "type": "string",
          "enum": [
            "intern",
            "junior",
            "middle",
            "senior"
          ]
        },
        {
          "type": "null"
        }
      ],
      "title": "Seniority Level"
    },
    "behavioral_requirements": {
      "items": {
        "$ref": "#/components/schemas/BehavioralRequirement"
      },
      "type": "array",
      "maxItems": 10,
      "title": "Behavioral Requirements"
    }
  },
  "type": "object",
  "title": "ConfirmedCriteria"
}
```

### Credentials

```json
{
  "properties": {
    "email": {
      "type": "string",
      "maxLength": 254,
      "minLength": 3,
      "title": "Email"
    },
    "password": {
      "type": "string",
      "maxLength": 128,
      "minLength": 6,
      "title": "Password"
    }
  },
  "additionalProperties": false,
  "type": "object",
  "required": [
    "email",
    "password"
  ],
  "title": "Credentials"
}
```

### CriterionAssessment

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
    "weight": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Weight"
    },
    "score": {
      "type": "number",
      "maximum": 100.0,
      "minimum": 0.0,
      "title": "Score"
    },
    "state": {
      "type": "string",
      "title": "State"
    },
    "explanation": {
      "type": "string",
      "title": "Explanation"
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    },
    "ai_reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Ai Reason"
    }
  },
  "type": "object",
  "required": [
    "key",
    "label",
    "category",
    "weight",
    "score",
    "state",
    "explanation"
  ],
  "title": "CriterionAssessment"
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
    },
    "explanation": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Explanation"
    },
    "requirement": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Requirement"
    },
    "candidate_skill": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Candidate Skill"
    },
    "evidence": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "type": "array",
      "title": "Evidence"
    },
    "is_hm_rejection_risk": {
      "type": "boolean",
      "title": "Is Hm Rejection Risk",
      "default": false
    },
    "hm_risk_labels": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Hm Risk Labels"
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

### DocumentCategory

```json
{
  "type": "string",
  "enum": [
    "cv",
    "jd",
    "other"
  ],
  "title": "DocumentCategory",
  "description": "Các nhóm nội dung mà hệ thống chấp nhận sau bước extraction."
}
```

### DocumentClassification

```json
{
  "properties": {
    "category": {
      "$ref": "#/components/schemas/DocumentCategory"
    },
    "confidence": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Confidence"
    },
    "cv_score": {
      "type": "integer",
      "minimum": 0.0,
      "title": "Cv Score"
    },
    "jd_score": {
      "type": "integer",
      "minimum": 0.0,
      "title": "Jd Score"
    },
    "matched_signals": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Matched Signals"
    },
    "reason": {
      "type": "string",
      "minLength": 1,
      "title": "Reason"
    }
  },
  "type": "object",
  "required": [
    "category",
    "confidence",
    "cv_score",
    "jd_score",
    "reason"
  ],
  "title": "DocumentClassification",
  "description": "Kết quả phân loại cùng điểm và tín hiệu để có thể giải thích/debug."
}
```

### DocumentProcessingResponse

```json
{
  "properties": {
    "security": {
      "$ref": "#/components/schemas/DocumentSecurity"
    },
    "source_id": {
      "type": "string",
      "title": "Source Id"
    },
    "source_type": {
      "$ref": "#/components/schemas/ProcessingSourceType"
    },
    "status": {
      "type": "string",
      "title": "Status",
      "default": "READY"
    },
    "structured_id": {
      "type": "string",
      "title": "Structured Id"
    },
    "revision": {
      "type": "integer",
      "minimum": 1.0,
      "title": "Revision"
    },
    "chunk_count": {
      "type": "integer",
      "minimum": 0.0,
      "title": "Chunk Count"
    },
    "embedded_chunk_count": {
      "type": "integer",
      "minimum": 0.0,
      "title": "Embedded Chunk Count",
      "default": 0
    },
    "classification": {
      "anyOf": [
        {
          "$ref": "#/components/schemas/DocumentClassification"
        },
        {
          "type": "null"
        }
      ]
    }
  },
  "type": "object",
  "required": [
    "source_id",
    "source_type",
    "structured_id",
    "revision",
    "chunk_count"
  ],
  "title": "DocumentProcessingResponse"
}
```

### DocumentSecurity

```json
{
  "properties": {
    "version": {
      "type": "string",
      "title": "Version",
      "default": "cv-guard-v1"
    },
    "status": {
      "type": "string",
      "enum": [
        "CLEAN",
        "INJECTION"
      ],
      "title": "Status",
      "default": "CLEAN"
    },
    "reasons": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Reasons"
    }
  },
  "type": "object",
  "title": "DocumentSecurity",
  "description": "Local guard verdict, not an LLM judgement or proof of malicious intent."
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
      "title": "Candidate Name",
      "default": ""
    },
    "candidate_email": {
      "type": "string",
      "maxLength": 320,
      "title": "Candidate Email",
      "default": ""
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
    "job_id"
  ],
  "title": "DriveResumeImport"
}
```

### Education

```json
{
  "properties": {
    "institution": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Institution"
    },
    "degree": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Degree"
    },
    "field_of_study": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Field Of Study"
    },
    "start_date": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Start Date"
    },
    "end_date": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "End Date"
    },
    "grade": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Grade"
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "title": "Education",
  "description": "Một quá trình học tập hoặc bằng cấp được ghi trong CV."
}
```

### EducationRequirement

```json
{
  "properties": {
    "minimum_level": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Minimum Level"
    },
    "fields_of_study": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Fields Of Study"
    },
    "required": {
      "type": "boolean",
      "title": "Required",
      "default": true
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "title": "EducationRequirement",
  "description": "Yêu cầu học vấn; `required=False` biểu thị điều kiện ưu tiên."
}
```

### ExperienceRequirement

```json
{
  "properties": {
    "minimum_years_total": {
      "anyOf": [
        {
          "type": "number",
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Minimum Years Total"
    },
    "minimum_years_relevant": {
      "anyOf": [
        {
          "type": "number",
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Minimum Years Relevant"
    },
    "relevant_roles": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Relevant Roles"
    },
    "relevant_domains": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Relevant Domains"
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "title": "ExperienceRequirement",
  "description": "Yêu cầu kinh nghiệm tổng quát, vai trò hoặc domain của vị trí."
}
```

### ForwardToManagerRequest

```json
{
  "properties": {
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
      "description": "Ghi chú đính kèm của Recruiter"
    },
    "hiring_manager_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Hiring Manager Id",
      "description": "ID của Hiring Manager phụ trách"
    }
  },
  "type": "object",
  "title": "ForwardToManagerRequest",
  "description": "Yêu cầu chuyển tiếp ứng viên cho Hiring Manager."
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

### InterviewQuestionSuggestion

```json
{
  "properties": {
    "level": {
      "type": "integer",
      "maximum": 3.0,
      "minimum": 1.0,
      "title": "Level"
    },
    "criterion": {
      "type": "string",
      "title": "Criterion"
    },
    "question": {
      "type": "string",
      "title": "Question"
    },
    "reason": {
      "type": "string",
      "title": "Reason"
    },
    "priority": {
      "type": "string",
      "title": "Priority",
      "default": "Trung bình"
    }
  },
  "type": "object",
  "required": [
    "level",
    "criterion",
    "question",
    "reason"
  ],
  "title": "InterviewQuestionSuggestion"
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
          "type": "string",
          "maxLength": 100000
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
    "hiring_manager_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Hiring Manager Id"
    },
    "body": {
      "type": "string",
      "maxLength": 100000,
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
    "campaign_number": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Campaign Number"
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
    "hiring_manager_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Hiring Manager Id"
    },
    "hiring_manager_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Hiring Manager Name"
    },
    "hiring_manager_email": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Hiring Manager Email"
    },
    "recruiter_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Recruiter Id"
    },
    "recruiter_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Recruiter Name"
    },
    "recruiter_email": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Recruiter Email"
    },
    "org_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Org Id"
    },
    "org_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Org Name"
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

### KnowledgeIngestRequest

```json
{
  "properties": {
    "source_uri": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 1,
      "title": "Source Uri"
    },
    "content": {
      "type": "string",
      "maxLength": 500000,
      "minLength": 50,
      "title": "Content"
    },
    "embed": {
      "type": "boolean",
      "title": "Embed",
      "default": false
    }
  },
  "type": "object",
  "required": [
    "source_uri",
    "content"
  ],
  "title": "KnowledgeIngestRequest"
}
```

### LanguageRequirement

```json
{
  "properties": {
    "name": {
      "type": "string",
      "minLength": 1,
      "title": "Name"
    },
    "proficiency": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Proficiency"
    },
    "required": {
      "type": "boolean",
      "title": "Required",
      "default": true
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "required": [
    "name"
  ],
  "title": "LanguageRequirement",
  "description": "Ngoại ngữ và mức độ mà vị trí yêu cầu."
}
```

### LanguageSkill

```json
{
  "properties": {
    "name": {
      "type": "string",
      "minLength": 1,
      "title": "Name"
    },
    "proficiency": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Proficiency"
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "required": [
    "name"
  ],
  "title": "LanguageSkill",
  "description": "Ngoại ngữ và mức độ sử dụng được nêu trong CV."
}
```

### ManagerDecisionRequest

```json
{
  "properties": {
    "decision": {
      "type": "string",
      "enum": [
        "ACCEPTED",
        "REJECTED",
        "PENDING"
      ],
      "title": "Decision",
      "description": "Quyết định: ACCEPTED, REJECTED, PENDING"
    },
    "notes": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 2000
        },
        {
          "type": "null"
        }
      ],
      "title": "Notes",
      "description": "Ghi chú nhận xét của Hiring Manager"
    },
    "rejection_reasons": {
      "items": {
        "$ref": "#/components/schemas/ManagerRejectionReason"
      },
      "type": "array",
      "maxItems": 10,
      "title": "Rejection Reasons"
    }
  },
  "type": "object",
  "required": [
    "decision"
  ],
  "title": "ManagerDecisionRequest",
  "description": "Phản hồi và quyết định của Hiring Manager."
}
```

### ManagerDecisionResponse

```json
{
  "properties": {
    "application_id": {
      "type": "string",
      "format": "uuid",
      "title": "Application Id"
    },
    "decision": {
      "type": "string",
      "title": "Decision"
    },
    "manager_decision": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Decision"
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
    "manager_notes": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Notes"
    },
    "reviewed_at": {
      "type": "string",
      "format": "date-time",
      "title": "Reviewed At"
    },
    "manager_reviewed_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Reviewed At"
    },
    "recruiter_status": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Recruiter Status"
    }
  },
  "type": "object",
  "required": [
    "application_id",
    "decision",
    "reviewed_at"
  ],
  "title": "ManagerDecisionResponse"
}
```

### ManagerFeedbackReadRequest

```json
{
  "properties": {
    "notification_id": {
      "type": "string",
      "format": "uuid",
      "title": "Notification Id"
    }
  },
  "type": "object",
  "required": [
    "notification_id"
  ],
  "title": "ManagerFeedbackReadRequest"
}
```

### ManagerRejectionReason

```json
{
  "properties": {
    "category": {
      "type": "string",
      "enum": [
        "SKILL_GAP",
        "EXPERIENCE_GAP",
        "OTHER"
      ],
      "title": "Category"
    },
    "subject": {
      "type": "string",
      "maxLength": 200,
      "minLength": 1,
      "title": "Subject"
    },
    "evidence": {
      "type": "string",
      "maxLength": 1000,
      "title": "Evidence",
      "default": ""
    },
    "evidence_source": {
      "type": "string",
      "enum": [
        "CV",
        "INTERVIEW",
        "HM_ASSESSMENT",
        "LEGACY"
      ],
      "title": "Evidence Source",
      "default": "LEGACY"
    },
    "confirmed": {
      "type": "boolean",
      "title": "Confirmed",
      "default": false
    },
    "evidence_verified": {
      "type": "boolean",
      "title": "Evidence Verified",
      "default": false
    },
    "source_cv_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Source Cv Id"
    }
  },
  "type": "object",
  "required": [
    "category",
    "subject"
  ],
  "title": "ManagerRejectionReason"
}
```

### MatchAnalysisRequest

```json
{
  "properties": {
    "cv": {
      "$ref": "#/components/schemas/StructuredCV"
    },
    "jd": {
      "$ref": "#/components/schemas/StructuredJD"
    },
    "weights": {
      "$ref": "#/components/schemas/MatchWeights"
    },
    "semantic_threshold": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.5,
      "title": "Semantic Threshold",
      "default": 0.76
    },
    "use_embeddings": {
      "type": "boolean",
      "title": "Use Embeddings",
      "default": false
    },
    "enhance_with_llm": {
      "type": "boolean",
      "title": "Enhance With Llm",
      "default": false
    }
  },
  "type": "object",
  "required": [
    "cv",
    "jd"
  ],
  "title": "MatchAnalysisRequest"
}
```

### MatchAnalysisResponse

```json
{
  "properties": {
    "security": {
      "$ref": "#/components/schemas/DocumentSecurity"
    },
    "scoring_version": {
      "type": "string",
      "title": "Scoring Version",
      "default": "hybrid-fit-v3-cv-evidence"
    },
    "fit_score": {
      "type": "number",
      "maximum": 100.0,
      "minimum": 0.0,
      "title": "Fit Score"
    },
    "match_tier": {
      "type": "string",
      "title": "Match Tier"
    },
    "recommendation": {
      "type": "string",
      "title": "Recommendation"
    },
    "required_skills_coverage": {
      "type": "number",
      "maximum": 100.0,
      "minimum": 0.0,
      "title": "Required Skills Coverage"
    },
    "skill_assessments": {
      "items": {
        "$ref": "#/components/schemas/SkillAssessment"
      },
      "type": "array",
      "title": "Skill Assessments"
    },
    "criteria": {
      "items": {
        "$ref": "#/components/schemas/CriterionAssessment"
      },
      "type": "array",
      "title": "Criteria"
    },
    "strengths": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Strengths"
    },
    "gaps": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Gaps"
    },
    "explanation": {
      "type": "string",
      "title": "Explanation"
    },
    "seniority_level": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Seniority Level"
    },
    "overall_narrative": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Overall Narrative"
    },
    "interview_questions": {
      "items": {
        "$ref": "#/components/schemas/InterviewQuestionSuggestion"
      },
      "type": "array",
      "title": "Interview Questions"
    }
  },
  "type": "object",
  "required": [
    "fit_score",
    "match_tier",
    "recommendation",
    "required_skills_coverage",
    "explanation"
  ],
  "title": "MatchAnalysisResponse"
}
```

### MatchMethod

```json
{
  "type": "string",
  "enum": [
    "exact",
    "alias",
    "semantic",
    "none"
  ],
  "title": "MatchMethod"
}
```

### MatchWeights

```json
{
  "properties": {
    "required_skills": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Required Skills",
      "default": 0.4
    },
    "relevant_experience": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Relevant Experience",
      "default": 0.25
    },
    "education": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Education",
      "default": 0.1
    },
    "preferred_projects": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Preferred Projects",
      "default": 0.1
    },
    "certifications": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Certifications",
      "default": 0.15
    },
    "behavioral_competencies": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Behavioral Competencies",
      "default": 0.0
    }
  },
  "type": "object",
  "title": "MatchWeights",
  "description": "Weights used by the explainable Fit Score pipeline; criteria absent from the JD are excluded."
}
```

### OrgMemberResponse

```json
{
  "properties": {
    "id": {
      "type": "string",
      "format": "uuid",
      "title": "Id"
    },
    "full_name": {
      "type": "string",
      "title": "Full Name"
    },
    "email": {
      "type": "string",
      "title": "Email"
    },
    "role": {
      "type": "string",
      "title": "Role"
    }
  },
  "type": "object",
  "required": [
    "id",
    "full_name",
    "email",
    "role"
  ],
  "title": "OrgMemberResponse"
}
```

### PersistMatchRequest

```json
{
  "properties": {
    "weights": {
      "$ref": "#/components/schemas/MatchWeights"
    },
    "semantic_threshold": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.5,
      "title": "Semantic Threshold",
      "default": 0.76
    },
    "use_embeddings": {
      "type": "boolean",
      "title": "Use Embeddings",
      "default": true
    },
    "enhance_with_llm": {
      "type": "boolean",
      "title": "Enhance With Llm",
      "default": true
    }
  },
  "type": "object",
  "title": "PersistMatchRequest"
}
```

### PersistedMatchResponse

```json
{
  "properties": {
    "screening_result_id": {
      "type": "string",
      "title": "Screening Result Id"
    },
    "application_id": {
      "type": "string",
      "title": "Application Id"
    },
    "result": {
      "$ref": "#/components/schemas/MatchAnalysisResponse"
    }
  },
  "type": "object",
  "required": [
    "screening_result_id",
    "application_id",
    "result"
  ],
  "title": "PersistedMatchResponse"
}
```

### PersonalInfo

```json
{
  "properties": {
    "full_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Full Name"
    },
    "email": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Email"
    },
    "phone": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Phone"
    },
    "location": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Location"
    },
    "linkedin_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Linkedin Url"
    },
    "portfolio_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Portfolio Url"
    },
    "github_url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Github Url"
    }
  },
  "type": "object",
  "title": "PersonalInfo",
  "description": "Thông tin liên hệ; mọi field đều optional để parser không phải tự bịa."
}
```

### ProcessDocumentRequest

```json
{
  "properties": {
    "embed": {
      "type": "boolean",
      "title": "Embed",
      "default": false
    },
    "force": {
      "type": "boolean",
      "title": "Force",
      "default": false
    }
  },
  "type": "object",
  "title": "ProcessDocumentRequest"
}
```

### ProcessingSourceType

```json
{
  "type": "string",
  "enum": [
    "cv",
    "jd",
    "knowledge"
  ],
  "title": "ProcessingSourceType"
}
```

### ProjectExperience

```json
{
  "properties": {
    "name": {
      "type": "string",
      "minLength": 1,
      "title": "Name"
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Description"
    },
    "role": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Role"
    },
    "start_date": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Start Date"
    },
    "end_date": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "End Date"
    },
    "technologies": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Technologies"
    },
    "responsibilities": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Responsibilities"
    },
    "outcomes": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Outcomes"
    },
    "url": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Url"
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "required": [
    "name"
  ],
  "title": "ProjectExperience",
  "description": "Project cá nhân/học tập được tách riêng khỏi kinh nghiệm công việc.\n\nĐây thường là nguồn evidence quan trọng với sinh viên và fresher, nhưng bước\nscoring có thể gán trọng số thấp hơn kinh nghiệm làm việc chính thức."
}
```

### RAGAnswerResponse

```json
{
  "properties": {
    "query": {
      "type": "string",
      "title": "Query"
    },
    "answer": {
      "type": "string",
      "title": "Answer"
    },
    "model": {
      "type": "string",
      "title": "Model"
    },
    "sources": {
      "items": {
        "$ref": "#/components/schemas/RetrievedChunk"
      },
      "type": "array",
      "title": "Sources"
    }
  },
  "type": "object",
  "required": [
    "query",
    "answer",
    "model"
  ],
  "title": "RAGAnswerResponse"
}
```

### RAGSearchRequest

```json
{
  "properties": {
    "query": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 3,
      "title": "Query"
    },
    "limit": {
      "type": "integer",
      "maximum": 20.0,
      "minimum": 1.0,
      "title": "Limit",
      "default": 5
    },
    "source_type": {
      "anyOf": [
        {
          "$ref": "#/components/schemas/ProcessingSourceType"
        },
        {
          "type": "null"
        }
      ]
    },
    "minimum_similarity": {
      "type": "number",
      "maximum": 1.0,
      "minimum": -1.0,
      "title": "Minimum Similarity",
      "default": 0.0
    }
  },
  "type": "object",
  "required": [
    "query"
  ],
  "title": "RAGSearchRequest"
}
```

### RAGSearchResponse

```json
{
  "properties": {
    "query": {
      "type": "string",
      "title": "Query"
    },
    "model": {
      "type": "string",
      "title": "Model"
    },
    "results": {
      "items": {
        "$ref": "#/components/schemas/RetrievedChunk"
      },
      "type": "array",
      "title": "Results"
    }
  },
  "type": "object",
  "required": [
    "query",
    "model"
  ],
  "title": "RAGSearchResponse"
}
```

### RankedCandidate

```json
{
  "properties": {
    "rank": {
      "type": "integer",
      "minimum": 1.0,
      "title": "Rank"
    },
    "candidate_id": {
      "type": "string",
      "title": "Candidate Id"
    },
    "display_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Display Name"
    },
    "result": {
      "$ref": "#/components/schemas/MatchAnalysisResponse"
    }
  },
  "type": "object",
  "required": [
    "rank",
    "candidate_id",
    "result"
  ],
  "title": "RankedCandidate"
}
```

### RankingCandidate

```json
{
  "properties": {
    "candidate_id": {
      "type": "string",
      "title": "Candidate Id"
    },
    "display_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Display Name"
    },
    "cv": {
      "$ref": "#/components/schemas/StructuredCV"
    }
  },
  "type": "object",
  "required": [
    "candidate_id",
    "cv"
  ],
  "title": "RankingCandidate"
}
```

### RankingRequest

```json
{
  "properties": {
    "jd": {
      "$ref": "#/components/schemas/StructuredJD"
    },
    "candidates": {
      "items": {
        "$ref": "#/components/schemas/RankingCandidate"
      },
      "type": "array",
      "maxItems": 100,
      "minItems": 1,
      "title": "Candidates"
    },
    "weights": {
      "$ref": "#/components/schemas/MatchWeights"
    },
    "semantic_threshold": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.5,
      "title": "Semantic Threshold",
      "default": 0.76
    }
  },
  "type": "object",
  "required": [
    "jd",
    "candidates"
  ],
  "title": "RankingRequest"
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
        "SHORTLIST",
        "REJECT"
      ],
      "title": "Status"
    },
    "reason": {
      "type": "string",
      "maxLength": 1000,
      "title": "Reason",
      "description": "Ghi chú quyết định của HR (tùy chọn)",
      "default": ""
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
    "status"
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

### Registration

```json
{
  "properties": {
    "email": {
      "type": "string",
      "maxLength": 254,
      "minLength": 3,
      "title": "Email"
    },
    "password": {
      "type": "string",
      "maxLength": 128,
      "minLength": 6,
      "title": "Password"
    },
    "full_name": {
      "type": "string",
      "maxLength": 100,
      "minLength": 2,
      "title": "Full Name"
    },
    "role": {
      "type": "string",
      "enum": [
        "RECRUITER",
        "HIRING_MANAGER"
      ],
      "title": "Role",
      "default": "HIRING_MANAGER"
    }
  },
  "additionalProperties": false,
  "type": "object",
  "required": [
    "email",
    "password",
    "full_name"
  ],
  "title": "Registration"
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

### ResumeHashCheck

```json
{
  "properties": {
    "job_id": {
      "type": "string",
      "format": "uuid",
      "title": "Job Id"
    },
    "hashes": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Hashes"
    }
  },
  "type": "object",
  "required": [
    "job_id",
    "hashes"
  ],
  "title": "ResumeHashCheck"
}
```

### RetrievedChunk

```json
{
  "properties": {
    "chunk_id": {
      "type": "string",
      "title": "Chunk Id"
    },
    "source_type": {
      "$ref": "#/components/schemas/ProcessingSourceType"
    },
    "source_id": {
      "type": "string",
      "title": "Source Id"
    },
    "content": {
      "type": "string",
      "title": "Content"
    },
    "locator": {
      "additionalProperties": true,
      "type": "object",
      "title": "Locator"
    },
    "similarity": {
      "type": "number",
      "maximum": 1.0,
      "minimum": -1.0,
      "title": "Similarity"
    }
  },
  "type": "object",
  "required": [
    "chunk_id",
    "source_type",
    "source_id",
    "content",
    "locator",
    "similarity"
  ],
  "title": "RetrievedChunk"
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
    "security_status": {
      "type": "string",
      "title": "Security Status",
      "default": "CLEAN"
    },
    "security": {
      "$ref": "#/components/schemas/DocumentSecurity"
    },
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
    },
    "explanation": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Explanation"
    },
    "recommendation": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Recommendation"
    },
    "required_skills_coverage": {
      "anyOf": [
        {
          "type": "number"
        },
        {
          "type": "null"
        }
      ],
      "title": "Required Skills Coverage"
    },
    "skill_assessments": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "type": "array",
      "title": "Skill Assessments"
    },
    "seniority_level": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Seniority Level"
    },
    "overall_narrative": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Overall Narrative"
    },
    "hm_rejection_risk": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "title": "Hm Rejection Risk"
    },
    "hm_learned_guidelines": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "title": "Hm Learned Guidelines"
    },
    "manager_rejection_reasons": {
      "items": {
        "$ref": "#/components/schemas/ManagerRejectionReason"
      },
      "type": "array",
      "title": "Manager Rejection Reasons"
    },
    "decision_reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Decision Reason"
    },
    "forwarded_to_manager": {
      "type": "boolean",
      "title": "Forwarded To Manager",
      "default": false
    },
    "manager_decision": {
      "type": "string",
      "title": "Manager Decision",
      "default": "PENDING"
    },
    "manager_notes": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Notes"
    },
    "manager_reviewed_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Manager Reviewed At"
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

### SkillAssessment

```json
{
  "properties": {
    "requirement": {
      "type": "string",
      "title": "Requirement"
    },
    "candidate_skill": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Candidate Skill"
    },
    "method": {
      "$ref": "#/components/schemas/MatchMethod",
      "default": "none"
    },
    "similarity": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Similarity",
      "default": 0.0
    },
    "required": {
      "type": "boolean",
      "title": "Required",
      "default": true
    },
    "matched": {
      "type": "boolean",
      "title": "Matched",
      "default": false
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    },
    "match_reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Match Reason"
    },
    "assessment_status": {
      "type": "string",
      "enum": [
        "supported",
        "needs_verification"
      ],
      "title": "Assessment Status",
      "readOnly": true
    }
  },
  "type": "object",
  "required": [
    "requirement",
    "assessment_status"
  ],
  "title": "SkillAssessment"
}
```

### SkillRequirement

```json
{
  "properties": {
    "name": {
      "type": "string",
      "maxLength": 500,
      "minLength": 1,
      "title": "Name"
    },
    "normalized_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Normalized Name"
    },
    "minimum_years": {
      "anyOf": [
        {
          "type": "number",
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Minimum Years"
    },
    "proficiency": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Proficiency"
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "required": [
    "name"
  ],
  "title": "SkillRequirement",
  "description": "Một kỹ năng JD yêu cầu, kèm mức độ và số năm tối thiểu nếu có."
}
```

### SourceEvidence

```json
{
  "properties": {
    "text": {
      "type": "string",
      "minLength": 1,
      "title": "Text"
    },
    "section": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Section"
    },
    "page_number": {
      "anyOf": [
        {
          "type": "integer",
          "minimum": 1.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Page Number"
    },
    "confidence": {
      "anyOf": [
        {
          "type": "number",
          "maximum": 1.0,
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Confidence"
    },
    "requirement": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Requirement"
    },
    "candidate_skill": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Candidate Skill"
    }
  },
  "type": "object",
  "required": [
    "text"
  ],
  "title": "SourceEvidence",
  "description": "Đoạn văn bản nguồn chứng minh cho dữ liệu mà parser trích xuất.\n\nEvidence giúp bước matching và giải thích kết quả không phải tin hoàn toàn\nvào dữ liệu do LLM sinh ra. Mỗi nhận định quan trọng có thể truy ngược về CV/JD."
}
```

### StructuredCV

```json
{
  "properties": {
    "schema_version": {
      "type": "string",
      "title": "Schema Version",
      "default": "1.0"
    },
    "security": {
      "$ref": "#/components/schemas/DocumentSecurity"
    },
    "personal_info": {
      "$ref": "#/components/schemas/PersonalInfo"
    },
    "professional_summary": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Professional Summary"
    },
    "total_experience_years": {
      "anyOf": [
        {
          "type": "number",
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Total Experience Years"
    },
    "skills": {
      "items": {
        "$ref": "#/components/schemas/CVSkill"
      },
      "type": "array",
      "maxItems": 512,
      "title": "Skills"
    },
    "work_experience": {
      "items": {
        "$ref": "#/components/schemas/WorkExperience"
      },
      "type": "array",
      "maxItems": 64,
      "title": "Work Experience"
    },
    "projects": {
      "items": {
        "$ref": "#/components/schemas/ProjectExperience"
      },
      "type": "array",
      "maxItems": 64,
      "title": "Projects"
    },
    "education": {
      "items": {
        "$ref": "#/components/schemas/Education"
      },
      "type": "array",
      "maxItems": 32,
      "title": "Education"
    },
    "certifications": {
      "items": {
        "$ref": "#/components/schemas/Certification"
      },
      "type": "array",
      "maxItems": 64,
      "title": "Certifications"
    },
    "languages": {
      "items": {
        "$ref": "#/components/schemas/LanguageSkill"
      },
      "type": "array",
      "maxItems": 32,
      "title": "Languages"
    },
    "additional_sections": {
      "items": {
        "$ref": "#/components/schemas/AdditionalSection"
      },
      "type": "array",
      "maxItems": 64,
      "title": "Additional Sections"
    }
  },
  "type": "object",
  "title": "StructuredCV",
  "description": "Dữ liệu CV chuẩn để matching mà vẫn giữ evidence và section mở rộng."
}
```

### StructuredJD

```json
{
  "properties": {
    "schema_version": {
      "type": "string",
      "title": "Schema Version",
      "default": "1.0"
    },
    "job_title": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Job Title"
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
    "seniority_level": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Seniority Level"
    },
    "behavioral_requirements": {
      "items": {
        "$ref": "#/components/schemas/BehavioralRequirement"
      },
      "type": "array",
      "maxItems": 10,
      "title": "Behavioral Requirements"
    },
    "employment_type": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Employment Type"
    },
    "location": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Location"
    },
    "summary": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Summary"
    },
    "responsibilities": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Responsibilities"
    },
    "required_skills": {
      "items": {
        "$ref": "#/components/schemas/SkillRequirement"
      },
      "type": "array",
      "maxItems": 128,
      "title": "Required Skills"
    },
    "preferred_skills": {
      "items": {
        "$ref": "#/components/schemas/SkillRequirement"
      },
      "type": "array",
      "maxItems": 128,
      "title": "Preferred Skills"
    },
    "experience_requirements": {
      "items": {
        "$ref": "#/components/schemas/ExperienceRequirement"
      },
      "type": "array",
      "maxItems": 100,
      "title": "Experience Requirements"
    },
    "education_requirements": {
      "items": {
        "$ref": "#/components/schemas/EducationRequirement"
      },
      "type": "array",
      "maxItems": 100,
      "title": "Education Requirements"
    },
    "certification_requirements": {
      "items": {
        "$ref": "#/components/schemas/CertificationRequirement"
      },
      "type": "array",
      "maxItems": 100,
      "title": "Certification Requirements"
    },
    "language_requirements": {
      "items": {
        "$ref": "#/components/schemas/LanguageRequirement"
      },
      "type": "array",
      "maxItems": 32,
      "title": "Language Requirements"
    },
    "keywords": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Keywords"
    },
    "additional_sections": {
      "items": {
        "$ref": "#/components/schemas/AdditionalSection"
      },
      "type": "array",
      "title": "Additional Sections"
    }
  },
  "type": "object",
  "title": "StructuredJD",
  "description": "Các tiêu chí được trích xuất từ JD để matching và tính điểm sau này."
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
    "resume_id": {
      "anyOf": [
        {
          "type": "string",
          "format": "uuid"
        },
        {
          "type": "null"
        }
      ],
      "title": "Resume Id"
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
      "description": "Kỹ năng bắt buộc",
      "default": 0.4
    },
    "relevant_experience": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Relevant Experience",
      "description": "Kinh nghiệm liên quan",
      "default": 0.25
    },
    "education": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Education",
      "description": "Học vấn",
      "default": 0.1
    },
    "preferred_projects": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Preferred Projects",
      "description": "Kỹ năng bổ trợ & Dự án",
      "default": 0.1
    },
    "certifications": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Certifications",
      "description": "Chứng chỉ & ngoại ngữ",
      "default": 0.15
    },
    "behavioral_competencies": {
      "type": "number",
      "maximum": 1.0,
      "minimum": 0.0,
      "title": "Behavioral Competencies",
      "description": "Giữ để tương thích với dữ liệu cũ; không chấm từ CV",
      "default": 0.0
    }
  },
  "type": "object",
  "title": "WeightsConfig",
  "description": "Khung trọng số linh hoạt tương thích với Step 2 trong Frontend."
}
```

### WorkExperience

```json
{
  "properties": {
    "company": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Company"
    },
    "position": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Position"
    },
    "start_date": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Start Date"
    },
    "end_date": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "End Date"
    },
    "is_current": {
      "type": "boolean",
      "title": "Is Current",
      "default": false
    },
    "description": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Description"
    },
    "responsibilities": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Responsibilities"
    },
    "achievements": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Achievements"
    },
    "technologies": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Technologies"
    },
    "evidence": {
      "items": {
        "$ref": "#/components/schemas/SourceEvidence"
      },
      "type": "array",
      "title": "Evidence"
    }
  },
  "type": "object",
  "title": "WorkExperience",
  "description": "Kinh nghiệm làm việc chính thức tại một công ty hoặc tổ chức."
}
```
