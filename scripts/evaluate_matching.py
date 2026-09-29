"""Evaluate matching against an HR-labeled JSON dataset."""

import argparse
from pathlib import Path

from src.services.matching_evaluation import MatchingEvaluationDataset, evaluate_matching


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="JSON file following MatchingEvaluationDataset")
    parser.add_argument("--output", type=Path, help="Optional JSON report output path")
    args = parser.parse_args()

    dataset = MatchingEvaluationDataset.model_validate_json(args.dataset.read_text(encoding="utf-8"))
    report = evaluate_matching(dataset)
    rendered = report.model_dump_json(indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
