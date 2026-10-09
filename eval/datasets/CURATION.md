# Benchmark input curation

Mục tiêu benchmark chính là kiểm tra trích xuất CV/JD, đối chiếu tiêu chí và tính `fit_score` theo [BENCHMARK_SCOPE.md](BENCHMARK_SCOPE.md). Các cặp CV–JD dưới đây là đầu vào để chạy luồng đó. Nhãn phù hợp do HR đánh giá là một nghiên cứu bổ sung, không phải điều kiện để kiểm tra công thức điểm.

Run from the repository root after downloading the Parquet files listed in [SOURCES.md](SOURCES.md):

```powershell
.\.venv\Scripts\python.exe -m pip install 'pyarrow>=20,<26'
.\.venv\Scripts\python.exe -m scripts.eval.curate_benchmark_inputs
```

The script writes local files under `eval/datasets/external/curated/`, which Git ignores:

- `jd_shortlist.jsonl`: 41 JD records across 14 IT role families, with source ID, title, full JD text, and selection metadata. Each family has three records except DBA, which has two distinct eligible titles.
- `jd_validation.jsonl`, `jd_test.jsonl`: disjoint JD sets with 18 and 23 records. Backend and fullstack have no same-role CV in the published test split, so their JD records remain in validation.
- `cv_parser_validation.jsonl`, `cv_parser_test.jsonl`: all 75 published CVs in each split, including `resume_text` and source `ground_truth` for parser evaluation.
- `pair_review_validation.jsonl`, `pair_review_test.jsonl`: 83 and 113 CV–JD pairs. Despite the legacy filename, these are unlabeled **sampling queues**, not HR review sheets. Each row records one of three buckets: same role (29/44), adjacent role (36/46), or other role (18/23).
- **Every `expected_relevant` value is null** until a pair is reviewed against the actual JD and CV.
- `selection_audit.json`: counts and exclusion reasons.

JD filtering requires an IT industry, a single recognizable role in the title, substantial Vietnamese description and requirements, and at least two explicit technical terms. It excludes exact duplicate content, internship/teaching roles, selected ambiguous titles, and text with explicit age, gender, appearance, or marital-status requirements. The technical-term score prioritizes clear requirements; this shortlist is therefore not a representative random sample of the full JD dataset. The role-family rules and all selection criteria are in the script.

The CV dataset is synthetic and in English. The matching pairs are cross-language (Vietnamese JD, English CV). `proposed_relevant_by_role` is a role-only proxy, not a benchmark label. A shared role is only a candidate for a positive judgment: years, seniority, skills, and actual evidence still need review. An adjacent role is only a candidate for a hard negative; it may be relevant. Two JD families (`backend` and `fullstack`) have no same-role CV in the published test split, so they are absent from the test pair queue and must not receive a ranking score from that queue.

The pair queue is an input selection artifact, **not a labeled benchmark or a benchmark result**. For extraction and score-calculation evaluation, use field and score oracles described in [BENCHMARK_SCOPE.md](BENCHMARK_SCOPE.md). The MVP has no HR relevance review, so do not interpret pair sampling buckets or Fit Score as validated hiring decisions. Keep validation and test results separate.

The three sampling buckets can be read directly from `pair_review_{validation,test}.jsonl`; separate bucket files and provisional role-label datasets are unnecessary for the MVP. The live benchmark uses them only to select a balanced sample, never as ground truth for hiring suitability.
