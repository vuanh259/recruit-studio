"""Draft human-review references for modules absent from the matching golden dataset."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from benchmark.run_benchmark import Dataset

DEFAULT_REFERENCE = Path("benchmark/datasets/workflow_v3.json")
SCORE_PROFILES = {"strong": [5, 5, 5], "mixed": [5, 3, 1], "weak": [1, 1, 1],
                  "partial": [3, None, None], "empty": [None, None, None],
                  "invalid_zero": [0, None, None], "invalid_six": [6, None, None]}
MANAGER_PROFILES = {
    "accept": ("ACCEPTED", "manager", True, 200),
    "reject": ("REJECTED", "manager", True, 200),
    "pending": ("PENDING", "manager", True, 200),
    "not_forwarded": ("ACCEPTED", "manager", False, 404),
    "wrong_manager": ("ACCEPTED", "other_manager", True, 404),
    "recruiter_denied": ("ACCEPTED", "recruiter", True, 403),
    "admin": ("ACCEPTED", "admin", True, 200),
    "reject_without_reason": ("REJECTED", "manager", True, 422),
    "unconfirmed_reason": ("REJECTED", "manager", True, 422),
    "legacy_reason": ("REJECTED", "manager", True, 422),
}


class WorkflowReference(BaseModel):
    """A separate approval must cover synthetic answers, scores and manager decisions."""

    model_config = ConfigDict(extra="forbid")
    protocol: Literal["workflow-v3-reference-1"] = "workflow-v3-reference-1"
    source_sha256: str
    status: Literal["draft", "approved"] = "draft"
    reviewer: str = ""
    reviewed_on: str = ""
    rubric: dict[str, str]
    score_profiles: dict[str, list[int | None]]
    manager_profiles: dict[str, dict]
    contexts: list[dict] = Field(min_length=1)
    team_personas: dict[str, dict] = Field(default_factory=dict)
    question_source: dict = Field(default_factory=dict)


def digest(value: object) -> str:
    """Hash exact serialized payloads to bind approvals and resume to their contents."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def question_context(case: object, dataset: Dataset) -> dict:
    """Draft hypothetical interview examples, never assert answers are actual CV evidence."""
    jd = dataset.reference_jds[case.reference.jd_id].structured_jd
    topics = [skill.name for skill in jd.required_skills][:3]
    topics += ["Kiểm chứng kết quả công việc"] * (3 - len(topics))
    questions = []
    for level, topic in enumerate(topics, 1):
        questions.append({"level": level, "criterion": topic,
            "question": f"Anh/chị sẽ kiểm chứng phần việc liên quan {topic} như thế nào?",
            "answers": {"1": "Tôi chưa biết cách thực hiện và không đưa ra được ví dụ hay bước kiểm chứng.",
                "3": f"Với {topic}, tôi mô tả được bước thực hiện cơ bản và cách kiểm tra đầu ra; chưa nêu rủi ro hay phép đo cụ thể.",
                "5": f"Với {topic}, tôi xác định đầu vào và baseline, so sánh trên tập kiểm thử tách biệt, "
                     "đo chất lượng cùng latency trước/sau và kiểm tra lỗi; nếu không đạt ngưỡng đã thống nhất thì rollback."}})
    return {"case_id": case.id, "jd_id": case.reference.jd_id, "questions": questions}


def manager_profiles() -> dict[str, dict]:
    """Propose expected authorization/status behavior without reading product outputs."""
    return {name: {"decision": values[0], "actor": values[1], "forwarded": values[2],
            "expected_status": values[3], "notes": "" if name == "reject_without_reason" else
            "Tình huống giả lập: cần đối chiếu câu trả lời và bằng chứng trước quyết định cuối."}
            for name, values in MANAGER_PROFILES.items()}


def prepare_reference(source: Path, output: Path) -> WorkflowReference:
    """Write a new draft only; never overwrite human edits or inherit matching approval."""
    dataset = Dataset.model_validate_json(source.read_text(encoding="utf-8"))
    if any(case.reference is None for case in dataset.cases):
        raise ValueError("Structured v3 references are required")
    reference = WorkflowReference(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        rubric={"1": "Không thể mô tả cách làm/kiểm chứng; cần đào tạo căn bản.",
                "3": "Mô tả được bước cơ bản, thiếu phân tích rủi ro/đo lường cụ thể.",
                "5": "Có phương pháp, phép đo/kiểm thử, đánh đổi và phương án xử lý lỗi. "
                     "Phải được chuyên gia xác minh, không suy ra từ điểm matching."},
        score_profiles=SCORE_PROFILES, manager_profiles=manager_profiles(),
        contexts=[question_context(case, dataset) for case in dataset.cases])
    if output.exists():
        raise ValueError("Reference exists; preserve review edits or choose a new --reference")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(reference.model_dump_json(indent=2), encoding="utf-8")
    return reference


def select_contexts(reference: WorkflowReference, options: object) -> list[dict]:
    """Select one JD for smoke, or the requested JD; do not alter golden contents."""
    keys = list(dict.fromkeys(item["jd_id"] for item in reference.contexts))
    if options.smoke and options.jd_batch is not None:
        raise ValueError("Choose --smoke or --jd-batch")
    batch = 1 if options.smoke else options.jd_batch
    if batch is not None and not 1 <= batch <= len(keys):
        raise ValueError("--jd-batch is outside the reference JD list")
    selected = [item for item in reference.contexts if batch is None or item["jd_id"] == keys[batch - 1]]
    return selected[:1] if options.smoke else selected


def validate_reference(reference: WorkflowReference, dataset: Path) -> None:
    """Reject stale contexts, duplicate identities or invalid approval metadata."""
    if hashlib.sha256(dataset.read_bytes()).hexdigest() != reference.source_sha256:
        raise ValueError("v3 changed; create/review a new workflow reference")
    source = Dataset.model_validate_json(dataset.read_text(encoding="utf-8"))
    cases = {case.id: case for case in source.cases}
    ids = [item["case_id"] for item in reference.contexts]
    if len(ids) != len(set(ids)) or set(ids) != set(cases):
        raise ValueError("Workflow contexts must link every v3 case exactly once")
    for context in reference.contexts:
        if context["jd_id"] != cases[context["case_id"]].reference.jd_id:
            raise ValueError("Workflow JD linkage differs from v3")
        if [item["level"] for item in context["questions"]] != [1, 2, 3]:
            raise ValueError("Exactly three ordered interview levels are required")
    if reference.status == "approved" and (not reference.reviewer.strip() or not reference.reviewed_on.strip()):
        raise ValueError("Approval needs reviewer and reviewed_on")
    validate_profiles(reference)


def validate_profiles(reference: WorkflowReference) -> None:
    """Reject malformed editable profiles before test database activity begins."""
    if not reference.score_profiles or not reference.manager_profiles:
        raise ValueError("Both workflow profile families must be nonempty")
    for scores in reference.score_profiles.values():
        if len(scores) != 3 or any(value is not None and type(value) is not int for value in scores):
            raise ValueError("Each score profile needs exactly three integer/null entries")
        if any(value is not None and not 1 <= value <= 5 for value in scores) and (
                scores[0] not in (0, 6) or scores[1:] != [None, None]):
            raise ValueError("Invalid-boundary controls must be a single initial score of 0 or 6")
        for context in reference.contexts:
            if any(score is not None and 1 <= score <= 5 and not question["answers"].get(str(score), "").strip()
                   for question, score in zip(context["questions"], scores, strict=True)):
                raise ValueError("Every scored question requires its synthetic answer")
    for profile in reference.manager_profiles.values():
        validate_evidence_profile(profile)
        if profile["decision"] not in {"ACCEPTED", "REJECTED", "PENDING"} or profile["actor"] not in {
                "manager", "other_manager", "recruiter", "admin"}:
            raise ValueError("Invalid manager decision/actor")
        if profile["expected_status"] not in {200, 403, 404, 422} or type(profile["forwarded"]) is not bool:
            raise ValueError("Invalid expected status/forwarding flag")


def validate_evidence_profile(profile: dict) -> None:
    """Optional new controls need independent labels and a stable reference level, not saved database IDs."""
    if 'expected_evidence_warning' in profile and type(profile['expected_evidence_warning']) is not bool:
        raise ValueError('Evidence warning expectation must be an independently reviewed boolean')
    if (profile.get('rationale') or {}).get('evidence_source') == 'INTERVIEW':
        if type(profile.get('interview_level')) is not int or profile['interview_level'] not in (1, 2, 3):
            raise ValueError('Interview rationale needs an explicit reference level 1-3')
