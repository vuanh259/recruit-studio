"""Aggregate human annotations without treating blank reviews as passing."""
import argparse
import csv
import json
from pathlib import Path


def boolean(value):
    if not value.strip():
        return None
    if value.strip().casefold() not in ("true", "false"):
        raise ValueError("Chỉ điền true, false hoặc để trống ở cột đánh giá")
    return value.strip().casefold() == "true"


def aggregate(directory):
    groups = {}
    for filename, fields in (("evidence_review.csv", ("supports_claim",)),
                             ("narrative_review.csv", ("grounded", "relevant", "useful"))):
        with (directory / filename).open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                kind = "evidence" if filename.startswith("evidence") else row["kind"].split("_level_")[0]
                for field in fields:
                    key = f"{row['method']}/{kind}/{field}"
                    groups.setdefault(key, []).append(boolean(row[field]))
    return {key: {"total": len(values), "reviewed": sum(v is not None for v in values),
                  "coverage": sum(v is not None for v in values) / len(values),
                  "pass_rate_reviewed_only": sum(v is True for v in values) / sum(v is not None for v in values)
                  if any(v is not None for v in values) else None}
            for key, values in groups.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    args = parser.parse_args()
    report = aggregate(args.run_directory)
    (args.run_directory / "human_review_summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    from benchmark.readiness import write_readiness
    write_readiness(args.run_directory)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
