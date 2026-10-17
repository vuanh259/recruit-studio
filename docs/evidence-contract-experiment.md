# Evidence-contract experiment v2

This is an opt-in research path. The production matching endpoint and stored
screening runs continue using their existing protocol. No API toggle or automatic
deployment is included in this experiment.

## Contract

`compile_contract` converts a versioned structured JD to stable clauses grouped
by the existing five scoring weights. Explicit alternatives remain one OR clause;
AND becomes separate clauses. The fingerprint covers the complete contract,
including JD quotes. Compile once for a confirmed JD and reuse across candidates.

Missing/invalid JD provenance, generic relevant experience without a defined
scope, and slash alternatives without explicit OR wording require confirmation.
Their contribution remains unknown, and the result requires review.

## Assessment

The model sees the contract and CV text, never labels or expected scores. It
returns presence and qualification independently, plus exact CV quotations.
Qualification must cover the whole condition, including proficiency and duration.
Summary role claims do not establish employment or scoped tenure. Missing
information is unknown; contradiction requires explicit incompatible evidence.

Code rejects non-source quotations, missing quotes for affirmative judgments,
missing/duplicate clauses and inconsistent states. Unknown clauses stay in the
denominator. Original and validated verdicts are both retained for audit.

V2 additionally checks scoped tenure in code. A supporting quotation must
contain a valid dated interval and the requested role/domain; overlapping
intervals are unioned before comparing with the minimum. A career-total header
plus a separate role statement cannot establish related tenure. If the model
omits the dated span or separates its scope, the result conservatively becomes
unknown even when the original CV might contain enough information. This
tradeoff must be measured, not hidden by selecting a better retry.

The first v1 live trial incorrectly credited QA tenure from total years despite
the prompt. That trial is retained as a failed experiment; its QA score of 68
is not accepted as evidence of quality improvement. V2 is a separate replay
using the same saved baseline and unchanged challenge labels.

Quote membership is a necessary check, not a guarantee that the quote entails
the judgment. This remains a semantic model judgment requiring human evaluation.

## Scoring protocol

Within each group, confirmed support contributes 100, explicit contradiction 0,
and unknown contributes [0, 100]. Group means are combined with MatchWeights.
The model never chooses points, confidence percentages or total scores.

At the fixed experimental threshold 70:

- lower bound >=70: supported, subject to confirmed JD and hard conditions;
- upper bound <70: not supported by the assessed documentary record;
- otherwise: review.

These are documentary screening states, not hiring decisions. Track review rate,
resolved-clause coverage and errors alongside recall. A system that reviews
everything has not solved screening. The score protocol differs from production
cosine/alias credit; do not merge its results into historical metric reports.

## Frozen experiment and its limits

`benchmark.build_contract_challenge` writes 12 synthetic cases across warehouse,
industrial maintenance and finance, with clear support, paraphrases, explicit
contradictions and missing data. The generator refuses to overwrite the frozen
file. Labels are provisional, use repeated templates and were authored before
the first live call. They are not independent HR gold or a held-out test set.

`benchmark.run_contract_experiment` runs baseline CV parsing/scoring and the new
raw-text evidence assessor against the same confirmed JD. Separate JD parsing
diagnostics record extraction before scoring. Six additional known-case trials
reuse the first saved JD contract for each case and prior parsed CV snapshots.
This tests repeated judgments with a pinned contract, not parser stability.

Known-case replay is optional: pass `--previous-run <raw_outputs.json>` with an
adjacent `dataset_snapshot.json`. Without it the runner evaluates only the 12
generated challenge cases, so a fresh checkout needs no private historical run.
`--reuse-baseline <prior_contract_run_directory>` reuses saved CV/baseline results.

Run metadata contains provider/model, fixed threshold, dataset/source hashes and
transport events. Provider fallback is disabled. Failed records remain failed;
no best-of selection or output-based changes to the protocol are allowed.

Offline: `python -m pytest tests/test_services/test_evidence_contract.py -q`.
Generate challenge: `python -m benchmark.build_contract_challenge` (once).
Validate: `python -m benchmark.run_contract_experiment`.
Live: set `AI_QUOTA_FALLBACK_ENABLED=false` in the process environment, then
`python -m benchmark.run_contract_experiment --live`.
Report: `python -m benchmark.report_contract_experiment <run_directory>`.

Before enabling in production: freeze a policy approved by HR, commission an
independent grouped test set, review semantic evidence accuracy, bound review
workload and measure false positives, latency and cost. These steps cannot be
certified by the synthetic smoke results alone.
