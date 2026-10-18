"""Build an unapproved, source-bound part 5/6 fixture without AI or database calls."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from benchmark.module_reports import REVIEW_FIELDS, question_rows, read_review, review_key
from benchmark.review_interviews import contextual_manager_profiles
from benchmark.run_jd_parsing import write_json
from benchmark.run_session import DATASET
from benchmark.workflow_answer_bank import ANSWERS, CASE_INTENTS
from benchmark.workflow_dataset import DEFAULT_REFERENCE, WorkflowReference, digest, validate_reference

SOURCE = Path("benchmark/reports/20261017/evidence/part3")
OUTPUT = Path("benchmark/datasets/workflow_v3_followup.json")
BASE_DIGEST = "8f0bba59403917cbaf5c4eaadebf5267e1848fdd03ced7af481eaf0ec6575404"
RESULTS_DIGEST = "9d7b630637dc864fe4fcfc0f579257316a422c0fd97d9c086a7e24e53a79cd1f"


def file_sha(path: Path) -> str:
    """Record file-byte hashes separately from canonical JSON hashes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_questions(directory: Path) -> tuple[dict, dict]:
    """Only the frozen part 3 answers-to-be source may use these curated intent bindings."""
    rows = json.loads((directory / "results.json").read_text(encoding="utf-8"))
    if digest(rows) != RESULTS_DIGEST:
        raise ValueError("Part 3 output changed; inspect questions and re-curate intent bindings")
    questions = question_rows(rows)
    if len(questions) != len({review_key(row) for row in questions}):
        raise ValueError("Duplicate source question identities")
    by_key = {review_key(row): row for row in questions}
    reviews = {review_key(row): row for row in read_review(directory / "question_review.csv")}
    if not set(by_key) <= set(reviews):
        raise ValueError("Missing current part 3 reviews")
    return by_key, reviews


def original_question(question: dict, context: dict, sources: tuple) -> tuple[dict, dict]:
    """Restore exact original wording, not the thirty previously adapted questions."""
    provenance = question["provenance"]
    matches = [(key, row) for key, row in sources[0].items()
               if row["case_id"] == context["case_id"] and row["level"] == question["level"]
               and row["repetition"] == provenance["repetition"]]
    if len(matches) != 1:
        raise ValueError("Source question must have a unique case/repetition/level identity")
    key, source = matches[0]
    if source["question_sha256"] != provenance["question_sha256"]:
        raise ValueError("Original question hash mismatch")
    if source["question"] != provenance["original_question"]:
        raise ValueError("Original question text changed")
    review = sources[1][key]
    if any(review.get(field) not in {"pass", "fail"} for field in REVIEW_FIELDS):
        raise ValueError("Source review must retain explicit pass/fail, not inferred approval")
    return source, review


def answer_payload(source: dict, intent: str) -> dict:
    """Propose three distinct answers and evidence comments; do not mark them as passed."""
    basic, detailed, checks = ANSWERS[intent]
    notice = "[Bài tập giả lập, không phải lời khai/bằng chứng CV] "
    answers = {"1": f"Tôi chưa mô tả được cách làm với {source['criterion']} hoặc ví dụ kiểm chứng cho câu hỏi này.",
               "3": notice + basic, "5": notice + detailed}
    comments = {"1": "Đề xuất 1/5: câu trả lời chưa nêu được cách làm hay ví dụ kiểm chứng; không suy ra thiếu mọi kỹ năng.",
                "3": "Đề xuất 3/5: có bước thực hiện cơ bản; chưa đủ các điểm kiểm chứng mức 5: " + checks,
                "5": "Đề xuất 5/5 trong bài tập giả lập; người duyệt cần đối chiếu: " + checks}
    return {"answers": answers, "recruiter_comments": comments, "review_checks": checks,
            "answer_intent": intent, "synthetic_answers": True, "human_confirmed": False}


def draft_question(question: dict, context: dict, sources: tuple) -> dict:
    """Keep LLM/fallback and failed question-quality flags visible in the follow-up."""
    source, review = original_question(question, context, sources)
    intent = CASE_INTENTS[context["case_id"]][question["level"] - 1]
    provenance = {**question["provenance"], "source": source["source"],
                  "adapted_for_workflow": False,
                  "restored_from_adapted_fixture": question["provenance"]["adapted_for_workflow"],
                  "assessment": {field: review[field] for field in REVIEW_FIELDS}}
    return {"level": source["level"], "criterion": source["criterion"], "question": source["question"],
            "provenance": provenance, **answer_payload(source, intent)}


def manager_notes(questions: list[dict]) -> dict[str, str]:
    """HR notes cite this case's questions, without asserting actual hire suitability."""
    checks = " ".join(f"Câu {q['level']} ({q['answer_intent']}): {q['review_checks']}" for q in questions)
    first = questions[0]["answer_intent"]
    return {"ACCEPTED": "Bài tập giả lập: ba câu được đề xuất mức 5; kiểm tra các căn cứ sau, " + checks
            + " Đề xuất tiếp tục quy trình, chưa phải quyết định tuyển thật; cần xác minh ví dụ công việc thực tế.",
            "REJECTED": "Bài tập giả lập: ba câu mức 1 chưa mô tả được cách làm/kiểm chứng cho "
            + ", ".join(q["answer_intent"] for q in questions)
            + ". Chưa đáp ứng trong lần quan sát này, không kết luận gian dối hoặc không có mọi kỹ năng.",
            "PENDING": f"Bài tập giả lập: mới có câu 1 ({first}) ở mức 3; câu 2 và 3 chưa chấm. "
            "Yêu cầu recruiter bổ sung hai lời đáp và bằng chứng trước khi duyệt, không đổi câu chưa chấm thành điểm 0."}


def draft_context(context: dict, sources: tuple) -> dict:
    """Answers and HR rationale share exactly one source-bound question set per case."""
    questions = [draft_question(question, context, sources) for question in context["questions"]]
    return {**context, "questions": questions, "manager_notes": manager_notes(questions),
            "scenario_notice": "Bài tập phỏng vấn giả lập; không chứng minh kinh nghiệm thật, "
            "không đổi nhãn matching và không lấy điểm matching để suy điểm phỏng vấn."}


def build_reference(directory: Path) -> WorkflowReference:
    """Keep the original reviewed reference immutable; the new one always starts draft."""
    original = json.loads(DEFAULT_REFERENCE.read_text(encoding="utf-8"))
    if digest(original) != BASE_DIGEST:
        raise ValueError("Base fixture changed; preserve edits and re-inspect before generating")
    reference = WorkflowReference.model_validate(original)
    if set(CASE_INTENTS) != {context["case_id"] for context in reference.contexts}:
        raise ValueError("Explicit answer bindings must cover all forty contexts")
    sources = source_questions(directory)
    reference.contexts = [draft_context(context, sources) for context in reference.contexts]
    reference.status, reference.reviewer, reference.reviewed_on = "draft", "", ""
    reference.rubric = {"1": "Chưa nêu được cách làm/ví dụ kiểm chứng cho chính câu hỏi.",
        "3": "Cách làm cơ bản đúng trọng tâm nhưng thiếu tradeoff, bằng chứng hoặc xử lý lỗi.",
        "5": "Đáp án giả lập cụ thể, xử lý đúng các ý hỏi, có kiểm chứng và giới hạn/tradeoff. "
             "Điểm là đề xuất cần duyệt; không xác nhận lịch sử làm việc, năng lực thật hay tính đúng của câu hỏi."}
    reference.manager_profiles = contextual_manager_profiles(reference.manager_profiles)
    reference.question_source = {"run": directory.as_posix(), "results_sha256": file_sha(directory / "results.json"),
        "results_canonical_sha256": RESULTS_DIGEST, "reviews_sha256": file_sha(directory / "question_review.csv"),
        "base_reference_canonical_sha256": BASE_DIGEST, "prepared_at": datetime.now(UTC).isoformat(),
        "review_method": "ai_assisted_draft", "human_confirmed": False,
        "note": "All 120 original questions retained, including source-quality failures/fallback; "
                "only synthetic answer fixtures and evidence comments are newly proposed."}
    validate_reference(reference, DATASET)
    return reference


def question_review_lines(question: dict) -> list[str]:
    """Make exact source questions and all three answer/grade proposals easy to inspect."""
    provenance = question["provenance"]
    flags = ", ".join(f"{field}={value}" for field, value in provenance["assessment"].items())
    lines = [f"#### Câu {question['level']} — {question['answer_intent']}", "", question["question"], "",
             f"Nguồn: rep {provenance['repetition']}, {provenance['source']}; {flags}.",
             f"Question SHA-256: `{provenance['question_sha256']}`.", ""]
    for score in ("1", "3", "5"):
        lines += [f"**Đáp án mức {score}/5 (đề xuất):** {question['answers'][score]}", "",
                  f"Nhận xét: {question['recruiter_comments'][score]}", ""]
    return lines


def review_packet(reference: WorkflowReference) -> str:
    """Checkboxes are for human review; generating this packet never approves the dataset."""
    lines = ["# Part 5–6 follow-up — phiếu duyệt", "", "Trạng thái: DRAFT; chưa chạy DB/AI, chưa phải kết quả benchmark.",
        "Câu hỏi giữ nguyên output part 3; câu trả lời và điểm là giả lập cần duyệt, không phải thông tin ứng viên thật.",
        "Các fail chất lượng câu hỏi vẫn giữ nguyên. Không dùng bộ mới để sửa kết quả cũ hoặc bảo đảm một tỷ lệ pass.", "",
        "- [ ] Đồng ý rubric 1/3/5 và giới hạn chỉ chấm bài tập giả lập, không chứng nhận kinh nghiệm thật.",
        "- [ ] Đồng ý giữ nguyên các control thiếu câu trả lời/điểm sai/quyền sai; không coi partial là đủ bằng chứng.",
        "- [ ] Đồng ý cách part 6 dựng scorecard từ cùng fixture, không đọc kết quả part 5 và không phải E2E.", ""]
    for context in reference.contexts:
        lines += [f"## {context['jd_id']} / {context['case_id']}", "",
                  "- [ ] Đã đối chiếu đủ 3 câu, 9 đáp án, nhận xét và lý do HR bên dưới.", ""]
        for question in context["questions"]:
            lines.extend(question_review_lines(question))
        lines += ["**HR — tiếp tục:** " + context["manager_notes"]["ACCEPTED"], "",
                  "**HR — chưa đạt:** " + context["manager_notes"]["REJECTED"], "",
                  "**HR — chờ bổ sung:** " + context["manager_notes"]["PENDING"], ""]
    lines += ["Sau khi duyệt: chỉnh dữ liệu ở workflow_v3_followup.json nếu cần; đổi status thành approved, "
              "điền reviewer và reviewed_on theo ngày duyệt thật. Tick Markdown không tự sửa JSON.", ""]
    return "\n".join(lines)


def main() -> None:
    """Refuse overwriting edits or approvals; only generate new local benchmark inputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part3-dir", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    review = args.output.with_name(args.output.stem + "_REVIEW.md")
    if args.output.exists() or review.exists():
        raise ValueError("Output/review exists; keep edits and choose another --output")
    reference = build_reference(args.part3_dir)
    write_json(args.output, reference.model_dump(mode="json"))
    review.write_text(review_packet(reference), encoding="utf-8")
    print(f"Draft: {args.output}\nReview: {review}\n40 contexts / 120 questions / 360 answers; no DB/AI calls")


if __name__ == "__main__":
    main()
