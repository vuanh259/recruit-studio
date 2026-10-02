# Recruit Studio architecture

## Runtime flow

```mermaid
flowchart LR
    Recruiter[Recruiter] --> React[React + Vite]
    React -->|Bearer HR token| API[FastAPI /api/v1]
    API --> Auth[HR token and role check]
    API --> Jobs[JD and criteria services]
    API --> Intake[Resume upload and import]
    Intake --> Storage[(Supabase Storage or Google Drive)]
    API --> Pipeline[Document processing and application pipeline]
    Pipeline --> LLM[Configured live LLM and embeddings]
    Pipeline --> DB[(PostgreSQL + pgvector)]
    Jobs --> DB
    API --> Decisions[Reviews, decisions, interviews, analytics]
    Decisions --> DB
```

The React workspace uses the authenticated API for every business record. The browser has no
seeded candidates, jobs, scorecards, or AI responses. Missing credentials or unavailable
services surface as errors; they never trigger a local fallback.

## Main application flow

1. Recruiter creates a job and JD. JD analysis uses the configured LLM; the recruiter edits and
   confirms the extracted criteria and role-level behavioral rubric.
2. Recruiter uploads a PDF/DOCX or imports a Drive file. The document is saved by the configured
   storage provider and the application is recorded in PostgreSQL.
3. The application pipeline extracts text, parses CV/JD, stores versioned structured snapshots,
   creates embeddings, evaluates criteria, validates evidence, computes the weighted Fit Score,
   and stores an immutable screening run.
4. The UI loads that run and source text from the API. Recruiter reviews evidence, records a
   decision, and can create and score an interview scorecard.
5. Analytics and talent-pool views query the same persisted recruitment records.

## Code layout

- `frontend/src/`: React pages, workflow components, API client, and shared workspace state.
- `src/api/routes/`: authenticated FastAPI routes.
- `src/services/`: document processing, AI providers, matching, persistence, and recruitment logic.
- `src/models/`: validated API and domain schemas.
- `migrations/`: PostgreSQL and pgvector schema changes.
- `tests/`: isolated unit and integration checks; test doubles are limited to tests.

## Required runtime configuration

Set `AI_MODE=live`, `AI_PROVIDER=openai`, `OPENAI_API_KEY`, `DATABASE_URL`, storage credentials,
`HR_API_TOKEN`, and `HR_AUTH_SUBJECT` in `.env`. See
[the live local workflow](docs/local-workflow.md) and
[the backend/frontend setup guide](docs/backend-frontend-quickstart.md).
