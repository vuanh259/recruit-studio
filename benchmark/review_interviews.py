"""Apply explicit question assessments and draft traceable team workflow scenarios; no AI requests."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from benchmark.module_reports import REVIEW_FIELDS, export_module_results, question_rows, read_review, review_key
from benchmark.run_jd_parsing import write_json
from benchmark.workflow_dataset import WorkflowReference, digest

ASSISTED = "[AI-assisted; human confirmation pending]"
TEAM = {
    "Dat": {"style": "Hỏi ngắn, điềm tĩnh; yêu cầu bằng chứng và điều kiện kiểm chứng.", "tools": ["Codex"]},
    "Duy": {"style": "Trao đổi sôi nổi, hỏi tiếp tình huống triển khai và quyết định kỹ thuật.", "tools": ["Codex", "Claude"]},
    "Vuanh": {"style": "Thân thiện, có ví dụ gần gũi; vẫn yêu cầu minh chứng cụ thể.", "tools": ["Codex", "Gemini"]},
    "VietAnh": {"style": "Gợi mở, hỏi suy ngẫm và đánh đổi; kết luận theo cùng rubric.", "tools": ["Codex", "Antigravity"]},
}
ANSWER_RECIPES = {
    "delivery": ("Thiết lập build/test/deploy theo stage; chưa phân tích bottleneck, artifact hay cách rollback.",
        "Đo queue time và thời gian từng stage, cache dependency theo lockfile và chia test độc lập chạy song song. "
        "Build artifact một lần, kiểm tra quality/security gate trước promote; quản lý secret ngoài repo và thử rollback artifact đã xác minh."),
    "git": ("Tạo nhánh tính năng, commit và gửi pull request; chưa giải thích rõ conflict/revert.",
        "Tách feature branch ngắn, fetch nhánh đích trước PR, xử lý conflict theo từng thay đổi và chạy lại test. "
        "Yêu cầu review và CI trước merge; khi lỗi đã lên nhánh dùng chung thì revert có kiểm chứng, không rewrite lịch sử chung."),
    "oop": ("Tách lớp theo trách nhiệm và dùng interface; chưa phân tích tác động của dependency.",
        "Tách trách nhiệm và inject interface cho phụ thuộc ngoài; ưu tiên composition khi hành vi thay đổi độc lập. "
        "Dùng unit test qua contract để phát hiện coupling, so sánh độ phức tạp với thiết kế đơn giản trước khi thêm abstraction."),
    "docker": ("Tạo Dockerfile và chạy container; chưa mô tả kiểm thử bảo mật hay quản lý secret.",
        "Dùng multi-stage build, pin base image, tối ưu cache theo dependency, chạy non-root và không nhúng secret. "
        "So sánh kích thước image, thời gian build và cold-start; scan dependency rồi smoke-test image trước khi phát hành."),
    "database": ("Viết SELECT và thêm index cho truy vấn chậm; chưa đọc execution plan hoặc phân tích chi phí ghi.",
        "Đọc execution plan trên dữ liệu đại diện, kiểm tra index/selectivity và truy vấn N+1. "
        "Đo p95 truy vấn, chi phí ghi và lock trước/sau; thử thay đổi schema/index trong staging và chuẩn bị rollback migration."),
    "statistics": ("Nêu được giả thuyết và so sánh trung bình; chưa xử lý nhiễu hay lượng mẫu.",
        "Chốt giả thuyết, metric và đơn vị ngẫu nhiên hóa trước thử nghiệm; kiểm tra phân phối và lượng mẫu. "
        "Báo effect size cùng khoảng tin cậy, kiểm tra nhiễu/multiple testing và guardrail; không kết luận thắng chỉ từ p-value."),
    "excel": ("Dùng bảng, hàm tra cứu và PivotTable; chưa xử lý giới hạn kích thước hoặc kiểm soát dữ liệu lỗi.",
        "Chuẩn hóa kiểu dữ liệu, kiểm tra trùng/thiếu và dùng Power Query để nạp/biến đổi; khi vượt giới hạn worksheet "
        "thì dùng Data Model hoặc xử lý ngoài Excel, không cố tăng số hàng. Hạn chế volatile formulas, đối soát tổng và đo thời gian refresh."),
    "javascript": ("Dùng hàm, Promise và async/await; chưa chỉ ra cách kiểm tra race condition hoặc xử lý lỗi bất đồng bộ.",
        "Tách logic để unit-test, dùng async/await với timeout và xử lý lỗi rõ ràng; hủy request cũ khi dữ liệu đổi. "
        "Kiểm thử thứ tự hoàn thành bằng fake clock/network fixture, assert cả nhánh lỗi và dọn state sau test; profile bottleneck trước tối ưu."),
    "frontend": ("Tách component và kiểm tra giao diện; chưa có phép đo accessibility hoặc render.",
        "Tái hiện vấn đề trên trang/thiết bị cụ thể, đo render và network trong profiler, tách state theo phạm vi dùng. "
        "Kiểm tra responsive, keyboard accessibility và regression test; so sánh số liệu trước/sau thay vì tối ưu theo cảm giác."),
    "testing": ("Viết test theo luồng chính và báo bug; chưa mô tả dữ liệu, độ ổn định hay cách phối hợp.",
        "Phân tầng unit/API/UI theo rủi ro, cô lập test data và phân tích flaky failure từ log/trace trước khi tăng retry. "
        "Ghi bước tái hiện, expected/actual, severity và owner; dùng quality gate theo lỗi quan trọng, theo dõi thời gian chạy và escaped defects."),
    "bugs": ("Tạo ticket có mô tả lỗi và chuyển người phụ trách; chưa có quy tắc severity hay điều kiện đóng lỗi.",
        "Dùng luồng New/Triaged/In Progress/Ready for QA/Done, quy định owner và điều kiện chuyển trạng thái. "
        "Ticket có bước tái hiện, expected/actual, môi trường và bằng chứng; phân biệt severity với priority, chỉ đóng sau retest/regression."),
    "python": ("Viết hàm và dùng thư viện xử lý dữ liệu; chưa đo thời gian/bộ nhớ.",
        "Profile CPU, memory và I/O trước; chọn streaming/chunking hoặc vectorization tùy bottleneck. "
        "Phân biệt I/O-bound với CPU-bound khi chọn concurrency; so sánh latency/memory trên cùng workload và kiểm tra đầu ra không đổi."),
    "java": ("Tách module và thêm log; chưa đo GC, tải hay thread contention.",
        "Đo latency, throughput, heap/GC và thread contention trên tải đại diện trước khi thay đổi. "
        "Giới hạn connection/thread pool, kiểm tra backpressure và chọn cách tối ưu theo bottleneck; chạy regression và thử rollback cấu hình."),
    "general": ("Mô tả nhiệm vụ và đầu ra cơ bản; chưa có tiêu chí xác minh rõ.",
        "Nêu một tình huống cụ thể, vai trò trực tiếp, phương án đã cân nhắc và bằng chứng kiểm chứng kết quả. "
        "Tách điều bản thân thực hiện khỏi phần của nhóm, nêu giới hạn và xác định thông tin cần bổ sung trước khi kết luận."),
}


def resolve_assessment(row: dict, assessment: dict, active: set) -> tuple[str, str]:
    """Read an explicitly inspected verdict; never fill a missing annotation with pass."""
    if review_key(row) in active:
        case = assessment["cases"][row["case_id"]]
        flags = case["flags"][int(row["repetition"]) - 1].split()[int(row["index"]) - 1]
        note = case["notes"].get(f"{row['repetition']}.{row['index']}",
            "Đối chiếu toàn bộ CV/JD: câu hỏi kiểm chứng kỹ năng đã nêu hoặc đặt tình huống JD, không gán thành tích mới.")
    else:
        matches = [flag for prefix, flag in assessment["historical"].items() if row["question_sha256"].startswith(prefix)]
        if len(matches) != 1:
            raise ValueError("Historical question has no unique explicit assessment")
        flags = matches[0]
        note = "Lịch sử trước retry, không tính vào kết quả hiện tại. " + (
            "Cần bỏ tiền giả định về kỹ năng thiếu hoặc tách các chủ đề DB/frontend/automation."
            if "F" in flags else "Câu bám CV hoặc tình huống giả định JD; giữ nguyên nguồn LLM/fallback.")
    if len(flags) != len(REVIEW_FIELDS) or set(flags) - {"P", "F"}:
        raise ValueError("Four explicit pass/fail judgments are required")
    return flags, note


def apply_assessment(directory: Path, assessment: dict) -> None:
    """Preserve the original CSV and refuse replacing an existing human assessment."""
    results_path = directory / "results.json"
    if hashlib.sha256(results_path.read_bytes()).hexdigest() != assessment["results_sha256"]:
        raise ValueError("Question results changed after assessment; inspect new content first")
    rows = json.loads(results_path.read_text(encoding="utf-8"))
    active = {review_key(row) for row in question_rows(rows)}
    path = directory / "question_review.csv"
    reviews = read_review(path)
    if any(any(row.get(field) for field in REVIEW_FIELDS) and not row.get("notes", "").startswith(ASSISTED) for row in reviews):
        raise ValueError("Existing human judgments found; preserve them and resolve explicitly")
    for row in reviews:
        validate_review_text(row)
        flags, note = resolve_assessment(row, assessment, active)
        row.update({key: "pass" if flag == "P" else "fail" for key, flag in zip(REVIEW_FIELDS, flags, strict=True)})
        row.update(reviewer=assessment["reviewer"], notes=f"{ASSISTED} Codex; {note}")
    backup = directory / "question_review.before_assisted.csv"
    if not backup.exists():
        backup.write_bytes(path.read_bytes())
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(reviews[0]))
        writer.writeheader()
        writer.writerows(reviews)


def validate_review_text(row: dict) -> None:
    """A changed CSV question cannot inherit judgments for an older question hash."""
    text = row["question"]
    possibilities = (text, text[1:]) if text.startswith("'") else (text,)
    if not any(hashlib.sha256(value.encode()).hexdigest() == row["question_sha256"] for value in possibilities):
        raise ValueError("CSV question text differs from its assessed hash; inspect it before grading")


def recipe_for(topic: str) -> tuple[str, str]:
    """Synthetic answer drafts use a common rubric, never a person's personality as a score input."""
    key = topic.casefold()
    groups = {"delivery": ("ci/cd", "jenkins"), "git": ("git",), "oop": ("oop",), "docker": ("docker",),
              "statistics": ("statistics", "probability", "a/b testing"),
              "excel": ("excel",), "database": ("sql", "database"), "javascript": ("javascript",),
              "frontend": ("jquery", "html", "css", "vue", "js"), "bugs": ("jira", "trello"),
              "testing": ("testing",), "python": ("python",), "java": ("java",)}
    group = next((group for group, terms in groups.items() if any(term in key for term in terms)), "general")
    return ANSWER_RECIPES[group]


def draft_question(choices: list[dict], reviews: dict) -> dict:
    """Select an assessed real question; preserve its origin if adapting a failed question for a new draft."""
    selected = max(choices, key=lambda item: (sum(reviews[review_key(item)][field] == "pass" for field in REVIEW_FIELDS),
                                            item["source"] == "llm", -int(item["repetition"])))
    verdict = reviews[review_key(selected)]
    passes = all(verdict[field] == "pass" for field in REVIEW_FIELDS)
    topic = selected["criterion"].split(",")[0].strip()
    text = selected["question"] if passes else (
        f"Nếu được giao phần việc về {topic}, anh/chị sẽ bắt đầu từ đâu và kiểm chứng kết quả bằng cách nào? "
        "Nếu đã có kinh nghiệm, hãy nêu một ví dụ thực tế; nếu chưa, hãy mô tả cách tiếp cận dự kiến.")
    medium, strong = recipe_for(topic)
    return {"level": int(selected["level"]), "criterion": topic, "question": text,
        "answers": {"1": "Tôi chưa mô tả được cách làm hoặc đưa ra được ví dụ kiểm chứng.", "3": medium, "5": strong},
        "provenance": {"case_id": selected["case_id"], "repetition": int(selected["repetition"]),
            "question_sha256": selected["question_sha256"], "source": selected["source"],
            "original_question": selected["question"], "adapted_for_workflow": not passes,
            "assessment": {field: verdict[field] for field in REVIEW_FIELDS}},
        "synthetic_answers": True, "human_confirmed": False}


def draft_context(context: dict, reviews: list[dict], index: int) -> dict:
    """Assign four distinct test HR identities; vary interview style, not scoring standards."""
    by_key = {review_key(row): row for row in reviews}
    questions = [draft_question([row for row in reviews if int(row["level"]) == level], by_key) for level in (1, 2, 3)]
    names = list(TEAM)
    roles = ("recruiter", "manager", "other_recruiter", "other_manager")
    return {**context, "questions": questions,
        "actors": {role: names[(index + offset) % len(names)] for offset, role in enumerate(roles)},
        "scenario_notice": "Tình huống phỏng vấn giả lập; câu trả lời không phải phát biểu thật hay dữ kiện CV."}


def prepare_team_workflow(directory: Path, path: Path) -> None:
    """Link new hypothetical workflows to assessed part 3 output, never approve them on behalf of humans."""
    reference = WorkflowReference.model_validate_json(path.read_text(encoding="utf-8"))
    if reference.status != "draft":
        raise ValueError("Preserve approved workflow references; use a new file")
    current = question_rows(json.loads((directory / "results.json").read_text(encoding="utf-8")))
    keys = {review_key(row) for row in current}
    reviews = [row for row in read_review(directory / "question_review.csv") if review_key(row) in keys]
    backup = directory / "workflow_reference.before_team.json"
    if not backup.exists():
        backup.write_bytes(path.read_bytes())
    reference.contexts = [draft_context(context, [row for row in reviews if row["case_id"] == context["case_id"]], index)
                          for index, context in enumerate(reference.contexts)]
    reference.team_personas = TEAM
    reference.question_source = {"run": directory.as_posix(), "results_sha256": digest(current),
        "prepared_by": "Codex", "coordinator": "Dat", "review_method": "ai_assisted_simulation", "human_confirmed": False,
        "prepared_at": datetime.now(UTC).isoformat(), "note": "Selected per level; not a recorded end-to-end interview."}
    reference.manager_profiles = contextual_manager_profiles(reference.manager_profiles)
    write_json(path, reference.model_dump(mode="json"))


def contextual_manager_profiles(profiles: dict) -> dict:
    """Business comments explicitly refer to simulated recruiter evidence, not CV-only inference."""
    notes = {"ACCEPTED": "Phỏng vấn giả lập: ba câu trả lời theo rubric mức 5, có cách làm và phép kiểm chứng; "
             "đề xuất tiếp tục tuyển dụng, cần đối chiếu ví dụ công việc thực trước quyết định thật.",
             "REJECTED": "Phỏng vấn giả lập: ba câu ở mức 1, chưa mô tả được cách làm hoặc ví dụ kiểm chứng; "
             "chưa đáp ứng năng lực được hỏi, không suy luận ứng viên gian dối hay không có mọi kỹ năng.",
             "PENDING": "Phỏng vấn giả lập: mới có một câu ở mức 3, hai câu chưa chấm; "
             "yêu cầu recruiter bổ sung câu trả lời và bằng chứng trước khi duyệt."}
    return {name: {**profile, "notes": "" if name == "reject_without_reason" else notes[profile["decision"]]}
            for name, profile in profiles.items()}


def main() -> None:
    """Apply inspected CSV labels and optionally prepare the requested team simulation; no DB or AI calls."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--assessment", type=Path, required=True)
    parser.add_argument("--workflow-reference", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.directory / "session.json").read_text(encoding="utf-8"))
    if manifest["spec"].get("part") != 3:
        raise ValueError("Only part 3 question output is supported")
    assessment = json.loads(args.assessment.read_text(encoding="utf-8"))
    if assessment.get("review_method") != "ai_assisted" or assessment.get("human_confirmed") is not False:
        raise ValueError("This command applies AI-assisted drafts, not human signatures")
    apply_assessment(args.directory, assessment)
    if args.workflow_reference:
        prepare_team_workflow(args.directory, args.workflow_reference)
    print(export_module_results(args.directory, manifest, Path("benchmark"))[0])


if __name__ == "__main__":
    main()
