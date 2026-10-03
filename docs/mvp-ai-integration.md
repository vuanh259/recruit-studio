# MVP workflow and AI integration

The browser uses `/resumes/upload`, `/resumes/{id}/process` and
`/applications/{id}/screening`. Keep these API contracts when adding AI.

## Document & RAG

Implement `DocumentEngine` in `src/services/document_engine.py` and return it
from `get_document_engine()`. `extract(bytes, mime)` returns the exact source
text; `structure(text, known_skills)` returns JSON-serializable structured data.
Set `version` and `model` to the actual implementation. The existing service
owns file storage, processing state and immutable CV revisions.

RAG indexing/search can reuse the existing document-processing pipeline and
routes. The adapter must explicitly bridge that pipeline to the connected
workflow; adding files or changing AI_MODE alone does not wire it in. Do not
persist unrelated side effects inside an adapter while the caller transaction
may roll back. Changing parser version/model causes the next processing request to create a
new immutable revision. Changing matching version/model/prompt marks existing
results stale so the next screening run uses the new implementation.

## Matching & AI Analysis

Implement `ScreeningEngine` in `src/services/screening_engine.py` and return it
from `get_screening_engine()`. `assess_all(cv, jd, criteria, weights)` receives complete versioned CV/JD rows
(including structured `data`) once per run and returns a dict keyed by criterion ID.
Each value is a `CriterionAssessment`: score 0?100, MATCHED/MISSING/PARTIAL/UNKNOWN, source
evidence and explanation. Positive assessments require evidence. The service
owns weighting, immutable JD/CV references, idempotency and database writes.
Use actual version/model/prompt_version metadata. Adapters currently run
synchronously; bridge async providers inside an adapter or introduce a worker
without changing the browser-facing response contract.

The included implementation is deterministic text matching, not semantic AI.
Changing AI_MODE alone does not replace it. Add adapter-specific evaluation
before interpreting its score as recruiting quality.

## Persistence and retry

Selected files are drafts in IndexedDB until screening is started. They are not
available on another device. API failures retain drafts. Screening retries use
a stable idempotency key for the same application and JD/criteria/weights;
a successful request clears it. Exact repeated uploads without an email use a
content-derived synthetic identity to avoid creating duplicate applicants.

Scores and reviews displayed by the browser come from the backend. Cached
screening details are refreshed when opening a JD. CV review displays the JD
snapshot used for the result, with a stale-result notice after requirements
change. Session snapshots expire after 30 minutes; old persistent snapshots
are removed. Draft files remain local until sent or explicitly removed.

## Database installation

Run `python -m scripts.migrate`. The runner handles the known duplicate
`jobs.updated_at` declaration in the two 005 migrations only after checking
its type and nullability. Original migration files and recorded checksums are
preserved. The known 006 checksum discrepancy is accepted only when the exact expected
function body and enabled trigger definition are already installed; the original
checksum is preserved. Any other mismatch still stops migration.

## Verification

`node --test --experimental-test-isolation=none tests/frontend_workflow.test.cjs`

`python -m pytest tests/test_services/test_ai_engine_contracts.py tests/test_api/test_routes.py`

Database integration tests require TEST_DATABASE_URL and create isolated test
schemas. They do not require deleting application data.
