# AI and matching runtime

The application has one runtime path: configured live providers, authenticated APIs, persistent
PostgreSQL records, and configured file storage. `AI_MODE` accepts only `live`; no deterministic
stand-in or local sample response is available to the product.

## JD analysis

`POST /api/v1/jobs/{job_id}/analyze` sends the actual JD text to `JDParser`, validates the
structured output, and returns skills, experience, education, and responsibilities for recruiter
review. The recruiter confirms the criteria before screening.

## CV pipeline

The browser calls `/api/v1/applications/{application_id}/pipeline`. The pipeline retrieves the
stored document, processes the current CV and JD versions, creates embeddings, scores criteria,
validates returned evidence against CV text, and persists an immutable screening result. Retries
reuse the `Idempotency-Key`; changed document, model, or scoring versions are reprocessed.

Matching uses exact and alias skill comparison with configured live embeddings for semantic
matches. The CV Fit Score uses only job-related skills, experience, education and projects;
active technical groups are normalized to 100%. Role-level behavior is never scored from the
CV. The LLM may surface a verifiable quotation as an interview lead, but cannot infer Senior
competence from it. Interview questions cover technical gaps and one level expectation; the
recruiter records the answer and score separately. Screening runs made with the older
`hybrid-fit-v2-level-rubric` formula retain their historical score and are marked as using the
old method until explicitly screened again. Unsupported AI provider configuration fails visibly.

## Local configuration

Set `AI_MODE=live`, `AI_PROVIDER=openai`, `OPENAI_API_KEY`, `MODEL_NAME`, and `EMBEDDING_MODEL`
in `.env`. Configure PostgreSQL/pgvector, account login (see [accounts](accounts.md)), and file storage as described in
[the live workflow](local-workflow.md). Do not use placeholders as credentials.
