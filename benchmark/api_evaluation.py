"""Frozen references and conservative grading for a small live HTTP evaluation."""
from __future__ import annotations

import hashlib
import json
import math
import statistics
from datetime import date
from pathlib import Path
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

from benchmark.metrics import assessment_key

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "benchmark/datasets/api_smoke10.json"
LABELS = {True: "fit", False: "not_fit", None: "insufficient_evidence"}
CRITERION_GROUPS = {
    "required_skills": ("Kỹ năng bắt buộc", {"skills", "skill"}),
    "relevant_experience": ("Kinh nghiệm liên quan", {"experience"}),
    "education": ("Học vấn", {"education"}),
    "preferred_projects": ("Kỹ năng ưu tiên và dự án", {"preferred", "skill"}),
    "certifications": ("Chứng chỉ & ngoại ngữ", {"certification"}),
}


class Expected(BaseModel):
    """Describe a source-based answer approved before any live output is viewed."""

    model_config = ConfigDict(extra="forbid")
    conclusion: Literal["fit", "not_fit", "insufficient_evidence"]
    minimum: float = Field(ge=0, le=100)
    maximum: float = Field(ge=0, le=100)
    tolerance: float = Field(ge=0, le=5)
    skills: dict[str, StrictBool] = Field(min_length=1)
    criteria: dict[str, str] = Field(min_length=1)

    @model_validator(mode="after")
    def ordered_score(self) -> Self:
        """Reject invalid score intervals instead of silently correcting the gold."""
        if self.minimum > self.maximum:
            raise ValueError("Reference minimum exceeds maximum")
        return self


class Case(BaseModel):
    """Keep input text, answer and source provenance separate from API requests."""

    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    source_dataset: str
    source_case_id: str
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    jd_text: str = Field(min_length=10)
    cv_text: str = Field(min_length=20)
    weights: dict[str, float]
    aliases: dict[str, list[str]] = Field(default_factory=dict)
    expected: Expected
    reviewed: bool = False


class Reference(BaseModel):
    """Make review and the secondary MVP goals explicit and immutable per run."""

    model_config = ConfigDict(extra="forbid")
    name: str = "http-upload-to-screening-10"
    status: Literal["draft", "approved"] = "draft"
    reviewer: str = ""
    reviewed_on: str = ""
    threshold: float = Field(default=70, gt=0, le=100)
    fair_accuracy: float = Field(default=0.7, gt=0, le=1)
    fair_completion: float = Field(default=0.9, gt=0, le=1)
    fair_p95_seconds: float = Field(default=40, gt=0)
    cases: list[Case] = Field(min_length=10, max_length=10)

    @model_validator(mode="after")
    def validate_contract(self) -> Self:
        """Require a balanced, unique sample and real human approval for live runs."""
        if len({case.id for case in self.cases}) != len(self.cases):
            raise ValueError("Duplicate case identities")
        if set(case.expected.conclusion for case in self.cases) != set(LABELS.values()):
            raise ValueError("All three conclusions must be represented")
        for case in self.cases:
            bounds = {"fit_score": case.expected.minimum, "score_maximum": case.expected.maximum}
            if actual_conclusion(bounds, self.threshold) != case.expected.conclusion:
                raise ValueError(f"Reference label and score bounds disagree: {case.id}")
        if self.status == "approved":
            date.fromisoformat(self.reviewed_on)
            if not self.reviewer.strip() or not all(case.reviewed for case in self.cases):
                raise ValueError("All ten cases and named reviewer must be approved")
        return self


def digest(value: bytes) -> str:
    """Hash an exact file or request artifact for later verification."""
    return hashlib.sha256(value).hexdigest()


def latency_statistics(values: list[float]) -> dict:
    """Summarize completed measurements without turning missing timings into zeroes."""
    samples = sorted(float(value) for value in values)
    if any(not math.isfinite(value) or value < 0 for value in samples):
        raise ValueError("Invalid latency sample")
    return {"count": len(samples), "mean": statistics.mean(samples) if samples else None,
            "median": statistics.median(samples) if samples else None,
            "p95": samples[math.ceil(.95 * len(samples)) - 1] if samples else None}


def proposed_case(source: Path, case: dict) -> Case:
    """Copy existing reviewed facts without consulting product scoring output."""
    data = json.loads(source.read_text(encoding="utf-8"))
    score = case["reference"]["expected_score"]
    return Case(id=case["id"], source_dataset=source.relative_to(ROOT).as_posix(),
                source_case_id=case["id"], source_sha256=digest(source.read_bytes()),
                jd_text=case["jd_text"], cv_text=case["cv_text"], weights=data["weights"],
                aliases=case.get("skill_label_aliases", {}),
                expected=Expected(conclusion=LABELS[case.get("expected_relevant")],
                                  minimum=score["minimum"], maximum=score["maximum"], tolerance=score["tolerance"],
                                  skills=case["expected_skill_matches"], criteria=case["expected_criterion_states"]))


def draft_reference() -> Reference:
    """Select nine prior smoke cases and one ambiguous Data Analyst case, without results."""
    cases = []
    for name in ("mvp40_8jd_40cv_v3_smoke.json", "matching_followup_smoke_20261016.json",
                 "matching_boundary_smoke_20261016.json"):
        source = ROOT / "benchmark/datasets" / name
        data = json.loads(source.read_text(encoding="utf-8"))
        cases.extend(proposed_case(source, case) for case in data["cases"])
    source = ROOT / "benchmark/datasets/mvp40_8jd_40cv_v3.json"
    extra = next(case for case in json.loads(source.read_text(encoding="utf-8"))["cases"]
                 if case["id"] == "vi-data-R_004343-match-format-a")
    return Reference(cases=[*cases, proposed_case(source, extra)])


def actual_conclusion(detail: dict, threshold: float) -> str:
    """Classify the score interval, preserving uncertainty instead of forcing a negative."""
    low = float(detail["fit_score"])
    if not math.isfinite(low) or not 0 <= low <= 100:
        raise ValueError("Invalid product score")
    high = detail.get("score_maximum")
    if high is None and detail.get("score_status") == "preliminary":
        return "insufficient_evidence"
    high = float(low if high is None else high)
    if not math.isfinite(low) or not math.isfinite(high) or not 0 <= low <= high <= 100:
        raise ValueError("Invalid product score interval")
    return "fit" if low >= threshold else "not_fit" if high < threshold else "insufficient_evidence"


def skill_failures(case: Case, detail: dict) -> list[str]:
    """Require every predeclared skill, reject missing or contradictory judgments."""
    failures = []
    for name, expected in case.expected.skills.items():
        names = {assessment_key(label) for label in [name, *case.aliases.get(name, [])]}
        votes = [row.get("matched") for row in detail.get("skill_assessments", [])
                 if assessment_key(row.get("requirement", "")) in names]
        if not votes or any(type(value) is not bool or value != expected for value in votes):
            failures.append(f"skill:{name}")
    return failures


def criterion_group(item: dict) -> str | None:
    """Map internal keys or persisted UUIDs using exact group labels and compatible categories."""
    key, label, category = item.get("key"), item.get("label"), item.get("category")
    if not isinstance(key, str):
        return None
    direct = key if key in CRITERION_GROUPS else None
    if direct is None:
        try:
            UUID(key)
        except ValueError:
            return None
        if not isinstance(label, str) or not isinstance(category, str):
            return None
    for group, (expected_label, categories) in CRITERION_GROUPS.items():
        if direct is not None and group != direct:
            continue
        if label is not None and (not isinstance(label, str) or label.strip().casefold() != expected_label.casefold()):
            continue
        if category is not None and (not isinstance(category, str) or category.strip().casefold() not in categories):
            continue
        return group
    return None


def grade(case: Case, detail: dict, threshold: float) -> dict:
    """A pass requires conclusion, point/range and every frozen critical condition."""
    actual = actual_conclusion(detail, threshold)
    expected = case.expected
    score = float(detail["fit_score"])
    failures = skill_failures(case, detail)
    if actual != expected.conclusion:
        failures.append("conclusion")
    if not expected.minimum - expected.tolerance <= score <= expected.maximum + expected.tolerance:
        failures.append("score_range")
    for key, state in expected.criteria.items():
        values = [item.get("state") for item in detail.get("criteria", []) if criterion_group(item) == key]
        if values != [state]:
            failures.append(f"criterion:{key}")
    if detail.get("security_status") == "INJECTION" or detail.get("screening_stale"):
        failures.append("unexpected_security_or_stale")
    return {"actual": actual, "pass": not failures, "failures": failures, "score": score}


def summary(reference: Reference, rows: list[dict]) -> dict:
    """Count every planned case; summarize successful latency separately from failures."""
    total = len(reference.cases)
    identities = [row["case_id"] for row in rows]
    if len(set(identities)) != len(identities) or not set(identities) <= {case.id for case in reference.cases}:
        raise ValueError("Unknown or duplicate evidence identities")
    completed = [row for row in rows if row.get("completed")]
    elapsed = sorted(row["elapsed_seconds"] for row in completed)
    accuracy = sum(row.get("pass") is True for row in rows) / total
    p95 = elapsed[math.ceil(.95 * len(elapsed)) - 1] if elapsed else None
    complete = len(rows) == total
    fair = complete and accuracy >= reference.fair_accuracy and len(completed) / total >= reference.fair_completion
    fair = fair and p95 is not None and p95 <= reference.fair_p95_seconds
    full = sorted(row["full_case_elapsed_seconds"] for row in completed)
    return {"planned": total, "recorded": len(rows), "completed": len(completed), "accuracy": accuracy,
            "passed": sum(row.get("pass") is True for row in rows), "completion_rate": len(completed) / total,
            "median_seconds": (elapsed[(len(elapsed) - 1) // 2] + elapsed[len(elapsed) // 2]) / 2 if elapsed else None,
            "p95_seconds": p95, "latency_sample": len(elapsed), "finished": complete,
            "full_case_p95_seconds": full[math.ceil(.95 * len(full)) - 1] if full else None,
            "original_accuracy_met": complete and accuracy > .8,
            "original_latency_met": complete and len(completed) == total and p95 is not None and p95 < 3,
            "fair_mvp_met": bool(fair)}


def review_markdown(reference: Reference) -> str:
    """Show all input text and proposed answers before the operator authorizes AI calls."""
    lines = ["# Duyệt HTTP smoke 10 ca", "", "Đọc JD/CV và đáp án trước khi chạy; sửa JSON nếu cần.",
             "Không kế thừa duyệt cũ: đổi `reviewed: true` từng ca, `status: approved`, `reviewer: Dat`,",
             "`reviewed_on: YYYY-MM-DD` ở JSON sau khi chốt. Tick Markdown chỉ là ghi chú.", "",
             f"- [ ] Chốt mức khá MVP: ≥70% ca pass, ≥90% hoàn tất, P95 CV ≤{reference.fair_p95_seconds:g}s; vẫn báo target gốc >80%/<3s.",
             "Một ca phải đúng kết luận, điểm, các skill/tiêu chí và hoàn tất giải thích LLM. Không sửa nhãn theo output.", ""]
    for case in reference.cases:
        expected = case.expected
        lines += [f"## {case.id}", "", "- [ ] Đã duyệt toàn bộ input/đáp án.",
                  f"- Kết luận: `{expected.conclusion}`; điểm {expected.minimum}–{expected.maximum} ±{expected.tolerance}.",
                  f"- Nguồn: `{case.source_dataset}` / `{case.source_case_id}`.", "", "### JD", "", case.jd_text, "",
                  "### CV", "", case.cv_text, "", "### Kỹ năng và tiêu chí phải đúng", "",
                  "```json", json.dumps({"skills": expected.skills, "criteria": expected.criteria}, ensure_ascii=False, indent=2), "```", ""]
    return "\n".join(lines)
