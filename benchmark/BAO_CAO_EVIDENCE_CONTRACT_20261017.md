# Evidence-contract experiment — 17/10/2026

Public aggregate: [summary.json](reports/evidence-contract-20261017/summary.json).
Raw runs and source snapshots below are retained locally under
`output/part5-contract/`; they are not included in this commit. The packaged
runner makes historical replay optional via `--previous-run`; this packaging
change was made after the live trial and does not change assessment/scoring.

## Conclusion

The direction improves semantic evidence recognition and makes missing evidence
explicit. The current v2 prototype does not meet the proposed pilot gates:
positive detection is 2/6 on the small synthetic challenge and 7/12 cases need
review. It is an opt-in experiment, not enabled in production.

601 offline regression tests passed. The final live v2 trial produced 18/18 valid
results using Google `gemini-3.5-flash-lite`, with fallback disabled. No dataset
labels, weights or threshold were adjusted to make a result pass.

## Implementation

- Stable confirmed-JD contract, per-clause identity and full fingerprint.
- Atomic AND requirements, one clause per explicit OR group, and review flags
  for ambiguous slash alternatives, missing provenance and generic experience.
- Independent presence and qualification judgments with source quotations.
- Validation rejects missing/duplicate judgments, non-source quotes, missing
  evidence and inconsistent states. Raw verdicts are preserved alongside checks.
- Scoped duration is checked in code from source-dated, scope-bearing quotations;
  overlapping intervals are unioned. Career-total years do not establish scoped
  tenure. Unknown remains in the denominator and yields a score interval.
- Code owns scores. No model confidence or cosine value becomes an achievement
  percentage. Scoring is binary documentary support with uncertainty bounds.

This differs from production alias/semantic partial-credit policy. The trial
compares architectures, not a single isolated scoring change. The baseline uses
parsed CV; the alternative evaluates raw CV against the same pinned JD contract.

## Final v2 results

Run: `run_20261017T113042/`; summary: `run_20261017T113042/summary.json`.

New challenge: 12 synthetic cases, warehouse/maintenance/finance, including
English/Vietnamese paraphrases. Expected states: 6 supported, 3 explicitly
unsupported, 3 unknown/review. These are provisional authored labels with
repeated templates, not independent HR labels or a held-out test set.

| Measure | Baseline | Evidence-contract v2 |
| --- | --- | --- |
| Valid outputs | 12/12 | 12/12 |
| Positive cases reaching 70 | 0/6 | 2/6 |
| False positives among 3 explicit negatives | 0/3 | 0/3 |
| Correct supported/not-supported/review state | 3/12 | 8/12 |
| Review workload | 0/12 | 7/12 (58.3%) |

Baseline states in this comparison use the same interval rule: lower >=70 means
supported, upper <70 not supported, otherwise review. They are not the legacy
product recommendation labels, which use a different policy.

V2 correctly identified the 3 explicit negatives and the 3 cases missing data.
Two positives were supported; four positives became review due to insufficient
scoped-date evidence in the model's selected quotations. The source may contain
the necessary dates but quote granularity loses their association with duties.
This is a real recall/abstention failure and is retained without selecting a
more favorable retry.

Known cases: first saved JD contract pinned across three repeated assessments.
Baseline CV snapshots were reused; parser variation is excluded from this part.

| Known case | Previous v22 baseline | v2 evidence result, all 3 repetitions | Outcome |
| --- | --- | --- | --- |
| Vietnamese QA | 17.18, upper 29.74 | 34.67, upper 100 | Review |
| English Full Stack | 66.67, upper 100 | 66.67, upper 100 | Review |

QA increases because duties support automation testing and the degree/tool
evidence is recognized. Scoped seven-year tenure remains unknown. Full Stack
keeps generic experience unknown because JD scope is unresolved. These are known
development cases, not independent evidence of generalization. The new protocol
is not directly comparable to v2 gold point MAE without reconciling the rubric.

## Rejected v1 trial

`run_20261017T112421/` is retained in full. It appeared to achieve 12/12 synthetic
states and QA score 68. Manual inspection found the model had incorrectly used
the CV's total ten years plus a QA role claim to establish seven scoped years,
despite a prompt prohibition. The score is not accepted as quality evidence.

V2 added code validation and a separate rerun. Both the inflated first score and
the later recall loss remain in the record. V1 source snapshots and the audit
confirming their hashes before edits are stored in that run. V2 source hashes
also matched after completion. Dataset labels stayed fixed across both trials.

## Limits and next engineering step

The next engineering step should replace free-form date quotations with source
work-entry IDs: deterministic dated spans, explicit links between duties and
those spans, and overlap-aware duration calculation. The model should select
source entries and judge their relevance, rather than reconstruct tenure from
separate quotations. This addresses the observed recall loss while preserving
the total-versus-relevant-duration guard.

Before production use, evaluate the revised design on a new grouped test set
with independent HR labels. The current synthetic challenge is development data;
using it repeatedly for choices cannot establish absence of overfitting. Include
hard negatives, conflicting date statements, multiple simultaneous jobs, nearby
roles, new JD sources and positive Vietnamese cases. Review semantic entailment:
exact quote membership alone is not proof that the quote supports the judgment.

JD parser diagnostics returned 3 clauses for each of the 3 new JDs, with no
confirmation flags. This is a structural check, not a complete semantic parser
accuracy assessment. Token cost was not comprehensively measured. No production
DB, UI, upload/OCR, persistence or full 40-case live benchmark was exercised.

Code references: `src/models/evidence_contract.py`,
`src/services/evidence_contract.py`, `benchmark/run_contract_experiment.py`,
`benchmark/report_contract_experiment.py`, and
`tests/test_services/test_evidence_contract.py`.
Usage/policy: `docs/evidence-contract-experiment.md`.

No commit, push or deployment performed.
