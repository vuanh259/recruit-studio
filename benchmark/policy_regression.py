"""Offline structured scoring probe; synthetic labels are not HR certification."""
import argparse
import json
from pathlib import Path

from src.models.common import SourceEvidence
from src.models.cv import CVSkill, StructuredCV
from src.models.jd import SkillRequirement, StructuredJD
from src.services.matching_service import SemanticOverride, analyze_match


def evaluate(path):
    dataset = json.loads(path.read_text(encoding="utf-8"))
    results = []
    for case in dataset["cases"]:
        response = analyze_match(
            StructuredCV(skills=[CVSkill(name=name, evidence=[SourceEvidence(text=f"Skills: {name}")]) for name in case["cv_skills"]]),
            StructuredJD(required_skills=[SkillRequirement(name=name, evidence=[SourceEvidence(text=f"Required: {name}")]) for name in case["required"]],
                         preferred_skills=[SkillRequirement(name=name) for name in case["preferred"]]),
            semantic_overrides={key: SemanticOverride(*value) for key, value in case.get("overrides", {}).items()},
        )
        predictions = {item.requirement: item.matched for item in response.skill_assessments}
        results.append({"case_id": case["id"], "passed": all(predictions.get(k) == v for k, v in case["expected"].items()),
                        "expected": case["expected"], "predictions": predictions,
                        "response": response.model_dump(mode="json")})
    return {"scope": dataset["scope"], "label_status": dataset["label_status"], "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.dataset)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{sum(row['passed'] for row in report['results'])}/{len(report['results'])} synthetic policy cases passed")


if __name__ == "__main__":
    main()
