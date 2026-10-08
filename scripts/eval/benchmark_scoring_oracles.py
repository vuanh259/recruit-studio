"""Check matching/scoring against small independently specified fact patterns."""

from __future__ import annotations

import json
from pathlib import Path

from src.models.cv import StructuredCV
from src.models.jd import StructuredJD
from src.services.matching_service import analyze_match

ROOT = Path(__file__).resolve().parents[2]
ORACLES = ROOT / "eval" / "datasets" / "scoring_oracles.json"


def main() -> None:
    cases = json.loads(ORACLES.read_text(encoding="utf-8"))["cases"]
    if len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Duplicate oracle case IDs")
    failures = []
    version = None
    for case in cases:
        result = analyze_match(
            StructuredCV.model_validate(case["cv"]),
            StructuredJD.model_validate(case["jd"]),
        )
        version = result.scoring_version
        skills = {item.requirement: item.matched for item in result.skill_assessments}
        criteria = {item.key: item.score for item in result.criteria}
        checks = {
            "skills": (skills, case["expected_skills"]),
            "criteria": (criteria, case["expected_criteria"]),
            "fit_score": (result.fit_score, case["expected_fit_score"]),
        }
        for name, (actual, expected) in checks.items():
            if actual != expected:
                failures.append({"case": case["id"], "check": name, "actual": actual, "expected": expected})
    report = {"scoring_version": version, "case_count": len(cases), "passed": len(cases) - len({failure["case"] for failure in failures}), "failures": failures}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
