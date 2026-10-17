# Main integration ? 18 October 2026

Requested by V? Anh: combine the current code and outstanding branches on main, resolving conflicts according to behavior and regression coverage.

## Sources

Baseline: `origin/main` at `ad2ca01` (submission documentation retained).

- `origin/fix/jd-matching-correctness` at `5f39899`: latest JD scoring and six-module benchmark.
- `origin/feature/part5-evidence-contract-benchmark` at `3b6d966`: opt-in evidence contract and regression coverage.
- `personal/main` at `8f278d8`: database health probe and keepalive workflow.
- `origin/feature/matching-ai-analysis`: historical batch API, interview and picker changes.
- `origin/fix/frontend-job-picker-inline-cv-selection`: scoped picker avatar styles.
- `origin/logo` and `personal/logo`: branding history; retain pixel-identical, smaller current PNG assets.
- `origin/feature/recruitment-security-hardening`: security helper refactoring.

## Conflict decisions

Preserve current document textbox/AlternateContent extraction, PDF quality and C2PA handling, source-grounded skill and technology checks, robust contact redaction, database pooling, async workflow execution and screening freshness. Combine both evidence regression suites and use scoring version `hybrid-fit-v23-unified-capability-evidence`.

Evidence contract remains opt-in. Keep current workflow progress and candidate re-screening UI. The batch streaming API uses current screening defaults and protects a newer login session from delayed authentication failures. Keep current navigation callbacks and guide styles.

Historical Gate 2 report is archived at `docs/archive/gate2-live-evaluation.md`; the current evaluation report is restored to the submission baseline. No new evaluation report or pitch deck is authored.

Pin LF for the two frozen benchmark builder sources so their provenance hashes are stable on Windows and Linux. Schedule automatic keepalive only in the deployment repository; allow manual checks in either repository.

## Validation

Validation results are recorded below after the complete integration run. Local database tests use a disposable PostgreSQL/pgvector container on localhost port 55432. Production databases are not used. External AI/staging checks require separate credentials and are not claimed as verified.

The integration is performed in a separate main worktree, preserving the original working directory and its uncommitted files. Updating team main does not by itself update the personal Render deployment repository.

### Recorded results

- Full Python suite with disposable PostgreSQL: 1,751 passed, 12 skipped, 2 failures in 98.26 seconds. The failures were the pre-atomization JD test expectation and a missing docstring on the newly extracted DOCX archive-size helper.
- After correcting those two issues, all 137 tests in the affected JD API, document extraction and evidence-validator modules passed (9.25 seconds). Together these runs cover all 1,753 runnable Python tests; external AI/staging checks remain skipped.
- Frontend: 73 tests passed; session tests: 5 passed, including a new delayed batch-auth regression; production build succeeded.
- Ruff: all checks passed. Python dependency audit: no known vulnerabilities. npm installation audit: zero vulnerabilities.
- No remaining unmerged remote branches after the integration. Historical reports retain their original evidence and dates; no new matching-quality claim is inferred from these regression counts.
