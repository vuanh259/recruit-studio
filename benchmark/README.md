# Recruitment benchmark

Primary comparison: direct LLM-only versus the existing Recruit Studio parsing
and matching services. Both receive identical CV/JD text, MatchWeights and
MatchAnalysisResponse schema, and use the configured provider/model.

This is **service-pipeline evaluation**, not an end-to-end UI/upload/database
benchmark. It freshly parses both documents on every repetition, without cache.
Default matching flags mirror the UI (`use_embeddings=false`,
`enhance_with_llm=false`). Opt-in flags are recorded separately; do not mix
configurations in a comparison. Rule-based remains a future auxiliary baseline.

From the repository root, using the project's Python environment:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/example.json
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/example.json --live --repetitions 3
```

First command validates only, no network calls. `--live` explicitly sends CV/JD
text to the AI provider in `.env` and can incur cost. Use synthetic or authorized,
anonymized data. Reports may contain source documents and AI outputs; keep them
private. No application database is read or written.

The example's labels are provisional, NOT expert gold labels or measured results.
Have two reviewers independently label held-out cases and resolve disagreements;
set `label_status=reviewed` only after review. `expected_relevant=null` excludes a
case from relevance accuracy, not other metrics. Labels are never sent to the LLM.
Keep variants of the same candidate in one data split.

Reports in a unique `benchmark/runs/run_*` folder:

- `results.csv`: each attempt, latency, schema and label metrics.
- `raw_outputs.json`: outputs, parser snapshots and invalid LLM responses.
- `summary.json`, `summary.md`: rates and per-case score variation/recommendation counts.
- `metadata.json`: commit, dataset hash, model, temperature, prompt version, flags.
- `evidence_review.csv`: manual claim-support review template.

Missing outputs count as schema failures, not zero scores. Accuracy is conditional
on valid outputs: always read success rate alongside it. Quote presence checks
only whether an exact quotation occurs in CV text, NOT whether it supports the
claim. Review grounding manually. No quotes yields N/A, not a perfect score.
Stability is N/A with fewer than two successful repetitions. Token usage is kept
when exposed by the direct call; total cost remains N/A until pipeline usage and
verified pricing are available. Do not claim zero cost.

Latency covers text processing and configured provider retries. Execution order
alternates; default 3 repetitions (up to 5). Structured-output enforcement in
the product is an intentional architecture difference; direct LLM is asked for
the same schema. A single outer Markdown JSON fence can be removed; no fields
are repaired and no JSON is extracted from surrounding prose. Original output
is preserved; raw schema success and normalized schema success are separate.

Rate-limit handling: JD and CV parsing are sequential. Direct calls and both
parsers share a 6-second minimum request-start interval and up to 3 retries with
30/60/120-second exponential backoff plus small jitter. Provider-native retries
may also apply. Retry only transient errors (429/rate limit, selected server or
connection errors), not malformed output. Default overall method timeout is
360 seconds, including waiting. Provider attempts/backoff are saved per result.
The opt-in embedding/LLM-enhancement services retain their own retry settings.

For lower quotas, increase pacing without changing `.env`:

```powershell
.\.venv\Scripts\python.exe -m benchmark.run_benchmark benchmark/datasets/example.json --live --repetitions 3 --request-interval 15 --max-retries 3 --retry-backoff 30 --timeout 600
```

Waiting/retrying cannot bypass exhausted daily quota. If exhausted, stop and
wait for quota renewal or use a provider configuration with sufficient quota.
Do not compare this run's paced latency directly with an older unpaced run;
rerun both methods under the same settings. Previous run reports are untouched.

Cross-CV consistency groups predictions by identical JD text, skill requirement
and expected label, requiring at least two distinct cases. Majority agreement is
not correctness: all predictions can agree and still be wrong. The full groups
are saved in summary.json. Ranking metrics are not implemented in this version.
Interview quality and PDF/DOCX extraction require separate end-to-end test cases.

Offline tests:

```powershell
.\.venv\Scripts\python.exe -m pytest benchmark/tests -q
```
