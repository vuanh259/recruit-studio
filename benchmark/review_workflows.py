"""Apply explicit AI-assisted business judgments to frozen workflow evidence, awaiting human acceptance."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from benchmark.module_reports import read_review
from benchmark.workflow_dataset import digest
from benchmark.workflow_reports import REVIEW_FIELDS, export_results, human_key, review_entries


def score_judgment(content: dict, annotation: dict) -> tuple[dict, str]:
    """Use inspected per-question judgments, not the scenario name as a semantic passing grade."""
    evidence = content["evidence"]
    scores = [item["score"] for item in evidence]
    if scores not in ([5, 5, 5], [5, 3, 1], [1, 1, 1], [3]):
        raise ValueError("No explicit assessment for this score profile")
    supported, useful = [], []
    for index, item in enumerate(evidence):
        score = item["score"]
        if score == 1:
            supported.append(True)
            useful.append(True)
        else:
            supported.append(annotation["five" if score == 5 else "three"][index] == "P")
            useful.append(annotation["useful"][index] == "P")
    values = {"score_supported": all(supported),
              "evidence_complete": len(evidence) == 3 and all(supported), "comment_useful": all(useful)}
    if scores == [1, 1, 1]:
        note = "Ba câu có lời đáp không mô tả được cách làm/ví dụ, đủ căn cứ ghi mức tối thiểu trong mô phỏng; không suy ra ứng viên thật hoàn toàn không có kỹ năng."
    else:
        note = annotation["reason"]
    if len(evidence) < 3:
        note += " Hai câu chưa chấm: thiếu bằng chứng cho scorecard đầy đủ, không đồng nghĩa hai câu bị 0 điểm."
    note += " Ghi chú lưu nguyên lời đáp là bằng chứng tham khảo, chưa phải nhận định độc lập của recruiter."
    return values, note


def manager_judgment(content: dict, annotation: dict) -> tuple[dict, str]:
    """Judge the stated HR rationale against recorded interview evidence, not SQL success or personalities."""
    decision = content["profile"]["decision"]
    scores = [item["score"] for item in content["recruiter_evidence"]]
    if decision == "PENDING" and scores == [3]:
        return {key: True for key in REVIEW_FIELDS[6]}, (
            "Chờ bổ sung là hợp lý: chỉ có một câu mức 3, hai câu chưa chấm. Ghi chú yêu cầu recruiter bổ sung lời đáp/bằng chứng, không nhầm thiếu dữ liệu thành điểm 0.")
    if decision == "REJECTED" and scores == [1, 1, 1]:
        return {key: True for key in REVIEW_FIELDS[6]}, (
            "Lý do từ chối bám ba lời đáp không mô tả được cách làm ở các năng lực được hỏi. Quyết định trong tình huống giả lập rõ ràng, không gán gian dối hay khẳng định ứng viên không có mọi kỹ năng.")
    if decision != "ACCEPTED" or scores != [5, 5, 5]:
        raise ValueError("No explicit assessment for this manager scenario")
    justified = all(flag == "P" for flag in annotation["five"])
    return {"decision_supported": justified, "reason_grounded": justified, "followup_clear": True}, (
        ("Ba đáp án có phương pháp phù hợp câu hỏi; đủ cơ sở đề xuất tiếp tục quy trình có điều kiện, không phải quyết định tuyển chính thức. "
         if justified else "Lý do chấp thuận dựa vào ba điểm 5, nhưng ít nhất một đáp án chưa đủ căn cứ cho mức tối đa. " + annotation["reason"] + " ")
        + "Bước sau được nêu: đối chiếu ví dụ công việc thực trước quyết định thật. Quyền admin không làm thay đổi tiêu chuẩn nghiệp vụ.")


def verify_annotation(annotation: dict) -> None:
    """Missing or malformed semantic judgments must never default to passing."""
    for key in ("five", "three", "useful"):
        if len(annotation[key]) != 3 or set(annotation[key]) - {"P", "F"}:
            raise ValueError("Three explicit P/F judgments are required for each answer dimension")
    if not annotation["reason"].strip():
        raise ValueError("A semantic assessment requires a reason")


def draft_rows(rows: list[dict], assessment: dict, expected: dict) -> list[dict]:
    """Preserve evidence bytes, bind draft decisions to exact content hashes and protect human edits."""
    output = []
    for row in rows:
        if human_key(row) not in expected:
            raise ValueError("Historical/unrecognized review row requires a separate explicit assessment")
        content = json.loads(row["content"])
        if digest(content) != row["content_sha256"] or content != json.loads(expected[human_key(row)]["content"]):
            raise ValueError("Review evidence changed; assess the actual new content first")
        part = 5 if "evidence" in content else 6
        if any(row.get(field) for field in REVIEW_FIELDS[part]) and row.get("review_status") != "draft":
            raise ValueError("Existing manual/accepted judgments must not be overwritten")
        annotation = assessment["cases"][row["source_case_id"]]
        verify_annotation(annotation)
        values, note = (score_judgment if part == 5 else manager_judgment)(content, annotation)
        verdicts = {key: "pass" if value else "fail" for key, value in values.items()}
        output.append({**row, **verdicts, "reviewer": assessment["review_owner"], "review_status": "draft",
                       "notes": "[draft; AI-assisted by Codex; awaiting Dat] " + note})
    return output


def apply_draft(directory: Path, assessment: dict) -> None:
    """Only derived CSV/report artifacts change; raw outputs, reference and product scores remain intact."""
    path = directory / "results.json"
    if hashlib.sha256(path.read_bytes()).hexdigest() != assessment["sources"][directory.name]:
        raise ValueError("Frozen results changed after assessment")
    manifest = json.loads((directory / "session.json").read_text(encoding="utf-8"))
    part = manifest["spec"]["part"]
    if part not in (5, 6):
        raise ValueError("Only interview-evaluation and manager-review workflows are supported")
    expected = {human_key(row): row for row in review_entries(json.loads(path.read_text(encoding="utf-8")), part)}
    csv_path = directory / "human_review.csv"
    original = read_review(csv_path)
    if len(original) != len(expected) or len({human_key(row) for row in original}) != len(original):
        raise ValueError("Review queue must cover each active identity exactly once")
    updated = draft_rows(original, assessment, expected)
    backup = directory / "human_review.before_draft.csv"
    if not backup.exists():
        backup.write_bytes(csv_path.read_bytes())
    with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(updated[0]))
        writer.writeheader()
        writer.writerows(updated)
    print(export_results(directory, manifest, Path("benchmark")))


def main() -> None:
    """No provider/database calls; a human must explicitly accept or revise draft judgments later."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+", type=Path)
    parser.add_argument("--assessment", required=True, type=Path)
    args = parser.parse_args()
    assessment = json.loads(args.assessment.read_text(encoding="utf-8"))
    if assessment.get("status") != "draft" or assessment.get("method") != "ai_assisted":
        raise ValueError("This tool applies draft AI-assisted annotations, not human signatures")
    for directory in args.directories:
        apply_draft(directory, assessment)


if __name__ == "__main__":
    main()
