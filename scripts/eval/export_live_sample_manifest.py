"""Export the exact JD/CV inputs and pair map for a private benchmark run."""

from __future__ import annotations

import csv
import json

from scripts.eval.run_live_product_benchmark import INPUT, OUTPUT, read_jsonl, selected_pairs


def main() -> None:
    pairs = selected_pairs()
    expected = json.loads((OUTPUT / "metadata.json").read_text(encoding="utf-8"))["selected_pair_ids"]
    if [pair["pair_id"] for pair in pairs] != expected:
        raise ValueError("Selection no longer matches the saved benchmark run")
    results = {row["key"]: row for row in read_jsonl(OUTPUT / "matched_pairs.jsonl")}
    if set(results) != set(expected):
        raise ValueError("Pair results are incomplete")

    jd_rows = {}
    cv_rows = {}
    for split in ("validation", "test"):
        for line, row in enumerate(read_jsonl(INPUT / f"jd_{split}.jsonl"), start=1):
            jd_rows[(split, row["id"])] = (line, row)
        for line, row in enumerate(read_jsonl(INPUT / f"cv_parser_{split}.jsonl"), start=1):
            cv_rows[(split, row["sample_id"])] = (line, row)

    docs = OUTPUT / "documents"
    docs.mkdir(exist_ok=True)
    for split, jd_id in sorted({(pair["split"], pair["jd_id"]) for pair in pairs}):
        row = jd_rows[(split, jd_id)][1]
        (docs / f"jd_{split}_{jd_id}.txt").write_text(row["jd_text"] + "\n", encoding="utf-8")
    for split, cv_id in sorted({(pair["split"], pair["cv_sample_id"]) for pair in pairs}):
        row = cv_rows[(split, cv_id)][1]
        (docs / f"cv_{split}_{cv_id}.txt").write_text(row["resume_text"] + "\n", encoding="utf-8")

    output_rows = []
    bucket_meaning = {
        "positive_candidate": "Cùng nhóm nghề; chưa xác nhận phù hợp",
        "hard_negative_candidate": "Nhóm nghề gần; chưa xác nhận không phù hợp",
        "easy_negative_candidate": "Nhóm nghề khác; chưa xác nhận không phù hợp",
    }
    for pair in pairs:
        split, jd_id, cv_id = pair["split"], pair["jd_id"], pair["cv_sample_id"]
        jd_line, jd = jd_rows[(split, jd_id)]
        cv_line, cv = cv_rows[(split, cv_id)]
        result = results[pair["pair_id"]]
        output_rows.append({
            "split": split,
            "jd_id": jd_id,
            "jd_title": jd["job_title"],
            "jd_role_family": pair["jd_role_family"],
            "jd_text_file": f"documents/jd_{split}_{jd_id}.txt",
            "jd_source_file": f"eval/datasets/external/curated/jd_{split}.jsonl",
            "jd_source_line": jd_line,
            "cv_sample_id": cv_id,
            "cv_desired_position": cv["desired_position"],
            "cv_text_file": f"documents/cv_{split}_{cv_id}.txt",
            "cv_source_file": f"eval/datasets/external/curated/cv_parser_{split}.jsonl",
            "cv_source_line": cv_line,
            "selection_bucket": pair["proposed_bucket"],
            "bucket_meaning": bucket_meaning[pair["proposed_bucket"]],
            "fit_score": result["product"]["fit_score"] if result["ok"] else "",
            "pair_id": pair["pair_id"],
        })

    with (OUTPUT / "sample_manifest.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)

    lines = [
        "# Exact documents used in the live MVP benchmark",
        "",
        "The 10 JD and 27 CV text files below are the exact strings sent to the product parsers. "
        "CVs may contain synthetic contact details; this directory is ignored by Git.",
        "The pair labels are sampling buckets based on role family, not HR relevance judgments.",
        "",
        "| Split | JD | JD title | Bucket | CV | Desired position | Fit Score |",
        "| --- | --- | --- | --- | --- | --- | ---: |",
    ]
    for row in output_rows:
        title = row["jd_title"].replace("|", "\\|").replace("\n", " ")
        position = row["cv_desired_position"].replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {row['split']} | [{row['jd_id']}]({row['jd_text_file']}) | {title} "
            f"| {row['bucket_meaning']} | [{row['cv_sample_id']}]({row['cv_text_file']}) "
            f"| {position} | {row['fit_score']} |"
        )
    lines.extend(["", "`sample_manifest.csv` also records the original JSONL file and line for every input.", ""])
    (OUTPUT / "sample_manifest.md").write_text("\n".join(lines), encoding="utf-8")
    print({"jds": len({row["jd_id"] for row in output_rows}),
           "cvs": len({(row["split"], row["cv_sample_id"]) for row in output_rows}),
           "pairs": len(output_rows), "manifest": str(OUTPUT / "sample_manifest.md")})


if __name__ == "__main__":
    main()
