"""Short reports with explicit coverage, unsupported TN and pending human question reviews."""
from __future__ import annotations

import csv
import hashlib
from datetime import UTC, datetime
from pathlib import Path

from benchmark.jd_parsing_metrics import pooled
from benchmark.module_metrics import guard_metrics, ranking_summary
from benchmark.quality import classification, percentile
from benchmark.reference import reference_summary
from benchmark.run_jd_parsing import VIETNAM_TIME, percent, write_json
from benchmark.session import read_records, record_key

REVIEW_FIELDS = ("grounded", "relevant", "practical", "no_hallucination")


def read_review(path: Path) -> list[dict]:
    """Close review files before appending or a Windows editor tries to access them."""
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_cell(value: object) -> object:
    """Render untrusted model/source strings literally in spreadsheet review exports."""
    return "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else value


def question_rows(rows: list[dict]) -> list[dict]:
    """Use exact question hashes, so retries never inherit approval for changed questions."""
    records = []
    for row in rows:
        for index, question in enumerate((row.get("metrics") or {}).get("questions", []), start=1):
            records.append({"case_id": row["case_id"], "repetition": row["repetition"], "index": index,
                "question_sha256": hashlib.sha256(question["question"].encode()).hexdigest(), **question,
                **{key: "" for key in REVIEW_FIELDS}, "reviewer": "", "notes": ""})
    return records


def review_key(row: dict) -> tuple:
    """CSV and JSON identities use the same stable string key."""
    return tuple(str(row[key]) for key in ("case_id", "repetition", "index", "question_sha256"))


def update_question_review(directory: Path, rows: list[dict]) -> dict:
    """Append blank review rows without overwriting any human edits or obsolete review history."""
    path = directory / "question_review.csv"
    old = read_review(path)
    current = question_rows(rows)
    known = {review_key(row) for row in old}
    new = [row for row in current if review_key(row) not in known]
    if new:
        with path.open("a", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(old[0]) if old else list(current[0]))
            if not old:
                writer.writeheader()
            writer.writerows({key: csv_cell(value) for key, value in row.items()} for row in new)
    active = {review_key(row) for row in current}
    reviewed = [row for row in old if review_key(row) in active and row.get("reviewer", "").strip()
                and all(row.get(key) in {"pass", "fail"} for key in REVIEW_FIELDS)]
    return question_review_summary(reviewed, len(current))


def question_review_summary(reviewed: list[dict], total: int) -> dict:
    """Do not report AI-assisted draft annotations as completed independent human review."""
    assisted = [row for row in reviewed if row.get("notes", "").startswith("[AI-assisted; human confirmation pending]")]
    human = [row for row in reviewed if row not in assisted]
    return {"question_count": total, "human_reviewed": len(human),
            "human_reviewers": sorted({row["reviewer"] for row in human}), "human_pass_rate": question_pass_rate(human),
            "ai_assisted_reviewed": len(assisted), "ai_assisted_pass_rate": question_pass_rate(assisted),
            "review_coordinators": sorted({row["reviewer"] for row in assisted}),
            "ai_assisted_per_criterion": {key: {"pass": sum(row[key] == "pass" for row in assisted),
                "fail": sum(row[key] == "fail" for row in assisted)} for key in REVIEW_FIELDS}}


def question_pass_rate(rows: list[dict]) -> float | None:
    """All four semantic criteria must pass; an empty assessed set is undefined."""
    return sum(all(row[key] == "pass" for key in REVIEW_FIELDS) for row in rows) / len(rows) if rows else None


def summarize_part2(rows: list[dict]) -> dict:
    """Separate guard classification from CV field metrics on accepted, labeled documents."""
    cvs = [row["metrics"]["cv"] for row in rows if row.get("schema_valid") and (row.get("metrics") or {}).get("cv")]
    quarantine = [row["metrics"]["quarantine_contract"] for row in rows if "quarantine_contract" in (row.get("metrics") or {})]
    decisions = [row["metrics"]["guard"] for row in rows if row.get("schema_valid")]
    return {"guard": guard_metrics(rows), "cv_skill_identity": pooled([item["skill_identity"] for item in cvs]),
            "cv_facts": pooled([item["all_facts"] for item in cvs]), "cv_compared": len(cvs),
            "cv_expected": sum(row["gold_cv"] for row in rows),
            "quarantine_passed": sum(quarantine), "quarantine_assessed": len(quarantine),
            "kind_correct": sum(item["kind_correct"] for item in decisions), "kind_assessed": len(decisions)}


def summarize_part3(directory: Path, rows: list[dict]) -> dict:
    """Rules and live-source checks cannot establish semantic quality; human results stay N/A."""
    values = [row["metrics"] for row in rows if row.get("metrics")]
    return {"rules_passed": sum(value["rules_pass"] for value in values), "rules_assessed": len(values),
            "fully_llm_generated": sum(value["fallback_count"] == 0 for value in values),
            "fallback_questions": sum(value["fallback_count"] for value in values),
            **update_question_review(directory, rows), **question_retry_summary(directory, rows)}


def question_retry_summary(directory: Path, rows: list[dict]) -> dict:
    """Show initial versus latest outcomes without erasing a failed first attempt."""
    journal = read_records(directory)
    first = {}
    for row in journal:
        first.setdefault(record_key(row), row)
    return {"initial_successful": sum(row["schema_valid"] for row in first.values()),
            "retry_attempts": len(journal) - len(first),
            "remaining_fallbacks": [{"case_id": row["case_id"], "repetition": row["repetition"],
                "criteria": [q["criterion"] for q in (row.get("metrics") or {}).get("questions", []) if q["source"] != "llm"]}
                for row in rows if not row["schema_valid"]]}


def summarize_part4(rows: list[dict]) -> dict:
    """Preserve unknown labels/intervals; no midpoint labels and no fabricated positive recall."""
    valid = [row for row in rows if row.get("schema_valid")]
    values = [row["metrics"] for row in valid]
    pairs = [(item["expected_relevant"], item["predicted_relevant"]) for item in values]
    skill_pairs = [(label, item["skill_predictions"].get(key)) for item in values for key, label in item["skill_labels"].items()]
    arithmetic = values  # Current product gates alter recommendation, not the weighted score formula.
    return {"relevance": classification(pairs), "skill_classification": classification(skill_pairs),
            "skill_labels": sum(item["skill_label_count"] for item in values),
            "skill_missing": sum(item["skill_missing_count"] for item in values),
            "unknown_relevance": sum(item["expected_relevant"] is None for item in values),
            "arithmetic_assessed": len(arithmetic), "arithmetic_passed": sum(item["arithmetic_delta"] <= .05 for item in arithmetic),
            "arithmetic_max_delta": max((item["arithmetic_delta"] for item in arithmetic), default=None),
            **reference_summary(values), **ranking_summary(valid)}


def count_row(label: str, value: dict) -> str:
    """Display genuine classification TN only; extraction TN remains undefined."""
    return (f"| {label} | {value['tp']} | {value['fp']} | {value['fn']} | {value.get('tn', 'N/A')} | "
            f"{percent(value['precision'])} | {percent(value['recall'])} | {percent(value['f1'])} | "
            f"{percent(value.get('accuracy'))} |")


def number(value: float | None, digits: int = 2) -> str:
    """Human-readable numeric metrics keep unknown as N/A and avoid floating-point tails."""
    return "N/A" if value is None else f"{value:.{digits}f}"


def details_table(part: int, summary: dict) -> list[str]:
    """One concise confusion/extraction table, with operational quality separately stated."""
    head = ["| Phép đo | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    if part == 2:
        return [*head, count_row("Guard: phải chặn = dương", summary["guard"]),
            count_row("Tên kỹ năng CV", summary["cv_skill_identity"]), count_row("Thông tin CV", summary["cv_facts"]), "",
            f"CV có golden đã đối chiếu: {summary['cv_compared']}/{summary['cv_expected']}; "
            f"đúng loại từ chối: {summary['kind_correct']}/{summary['kind_assessed']}; "
            f"quarantine 0 điểm/0 AI: {summary['quarantine_passed']}/{summary['quarantine_assessed']}.",
            f"Guard coverage: {percent(summary['guard']['coverage'])}; chặn nhầm: {percent(summary['guard']['false_block_rate'])}."]
    if part == 3:
        return question_quality_table(summary)
    return [*head, count_row(f"Fit score ≥ {summary['threshold']:g}", summary["relevance"]),
        count_row("Matching kỹ năng", summary["skill_classification"]), "",
        f"MAE: {number(summary['score_mae'])} ({summary['reference_point_count']} điểm chuẩn); "
        f"trong khoảng golden: {percent(summary['score_interval_compatibility_rate'])}; "
        f"nhãn phù hợp unknown: {summary['unknown_relevance']}; skill thiếu đánh giá: {summary['skill_missing']}.",
        f"Kiểm tra số học: {summary['arithmetic_passed']}/{summary['arithmetic_assessed']}; "
        f"thứ tự khoảng tách biệt: {percent(summary['interval_order_accuracy'])}; "
        f"Spearman điểm chuẩn: {number(summary['spearman_points'], 3)}; nDCG@3: {number(summary['binary_ranking']['ndcg_at_3'], 3)}."]


def question_quality_table(summary: dict) -> list[str]:
    """Separate generation contracts, human assessments and AI-assisted draft assessments."""
    return ["| Chỉ số | Kết quả |", "| --- | ---: |",
        f"| Bộ đạt rule | {summary['rules_passed']}/{summary['rules_assessed']} |",
        f"| Bộ hoàn toàn từ LLM | {summary['fully_llm_generated']}/{summary['rules_assessed']} |",
        f"| Câu fallback cục bộ | {summary['fallback_questions']} |",
        f"| Câu đã được người duyệt | {summary['human_reviewed']}/{summary['question_count']} |",
        f"| Người duyệt câu hỏi | {', '.join(summary['human_reviewers']) or 'chưa duyệt'} |",
        f"| Chất lượng đạt trên câu đã duyệt | {percent(summary['human_pass_rate'])} |",
        f"| Câu được AI hỗ trợ đánh giá, chờ người xác nhận | {summary.get('ai_assisted_reviewed', 0)}/{summary['question_count']} |",
        f"| Người phụ trách review | {', '.join(summary.get('review_coordinators', [])) or 'chưa phân công'} |",
        f"| Đạt cả 4 tiêu chí theo AI hỗ trợ | {percent(summary.get('ai_assisted_pass_rate'))} |",
        *assisted_criteria_table(summary), *question_findings(summary)]


def question_findings(summary: dict) -> list[str]:
    """Remaining local fallback is a product outcome, not a transport failure disguised as success."""
    if not summary.get("ai_assisted_reviewed"):
        return []
    remaining = summary.get("remaining_fallbacks", [])
    lines = ["", "## Kết luận", "",
        f"Ban đầu {summary.get('initial_successful', 0)}/{summary.get('attempted', summary['rules_assessed'])} bộ đạt contract; "
        f"đã retry {summary.get('retry_attempts', 0)} lượt. "
        f"Hiện còn {len(remaining)} bộ fallback; không đổi nhãn để coi là LLM sinh thành công.",
        "Lỗi nội dung chính: giả định ứng viên đã dùng công nghệ CV chưa nêu; ghép nhiều tác vụ độc lập "
        "vào một câu; đôi chỗ đặt hai khái niệm kỹ thuật không cùng trục thành phương án thay thế.",
        "CSV có 4 tiêu chí chất lượng. Reviewer/phụ trách: Dat; người thực hiện đánh giá hỗ trợ: Codex. "
        "Các nhãn AI là đề xuất, chưa thay thế xác nhận của Dat hay chuyên gia HR."]
    if remaining:
        lines += ["", "| Case còn fallback | Lần | Tiêu chí |", "|---|---:|---|"]
        lines += [f"| {row['case_id']} | {row['repetition']} | {', '.join(row['criteria'])} |" for row in remaining]
        lines += ["", "Đã tái hiện rule không chấp nhận `JavaScript` khi keyword là `JS`; "
            "đây là điểm cần sửa alias riêng, không phải lý do tự chấm pass. Chưa sửa prompt/rule sản phẩm trong lượt này."]
    return lines


def assisted_criteria_table(summary: dict) -> list[str]:
    """Keep AI-assisted rubric judgments explicit and separate from human-reviewed evidence."""
    counts = summary.get("ai_assisted_per_criterion", {})
    if not summary.get("ai_assisted_reviewed"):
        return []
    return ["", "| Tiêu chí — AI hỗ trợ, chờ Dat xác nhận | Pass | Fail |", "|---|---:|---:|"] + [
        f"| {key} | {value['pass']} | {value['fail']} |" for key, value in counts.items()]


def write_module_report(directory: Path, metadata: dict, summary: dict) -> Path:
    """Publish actual results only, distinguishing code checks from human semantic judgment."""
    spec = metadata["spec"]
    names = {2: "CV Parsing & Guardrails", 3: "Interview Questions", 4: "Matching & Scoring"}
    methods = {2: "File → extractor/guard/classifier/CVParser thật → code đối chiếu facts v3; không chấm PII.",
        3: "Facts v3 cố định → bộ sinh câu hỏi thật; code chấm rule, con người chấm ngữ nghĩa trong question_review.csv.",
        4: "Facts v3 cố định → backend chấm quy tắc + embedding nếu bật; không LLM chấm điểm, không parse lại."}
    times = [datetime.fromisoformat(metadata[key]).astimezone(VIETNAM_TIME) for key in ("started_at", "finished_at")]
    path = directory / f"BAO_CAO_PART{spec['part']}_{metadata['run_name']}.md"
    lines = [f"# Benchmark phần {spec['part']} — {names[spec['part']]}", "",
        f"- Chấm: {len(spec['case_ids'])} case × {spec['repetitions']} lần; {methods[spec['part']]}",
        f"- Người chạy: {spec['operator']}; duyệt v3: {', '.join(spec['reference_reviewers']) or 'chưa duyệt'}; "
        "nhãn guard theo recipe; rubric câu hỏi cần người duyệt riêng.",
        f"- Chat: `{spec['provider']}/{spec['model']}` (phần 4 không dùng); embedding bật: {spec['embeddings']}; "
        f"model embedding: `{spec['embedding_provider']}/{spec['embedding_model']}`.",
        f"- Thời gian: {times[0]:%d/%m/%Y %H:%M:%S} → {times[1]:%d/%m/%Y %H:%M:%S} (Việt Nam).",
        f"- Contract thành công: {summary['successful']}/{summary['attempted']}; tiến độ: "
        f"{summary['attempted']}/{len(spec['case_ids']) * spec['repetitions']}; P95 (gồm chờ/retry): {number(summary['latency_p95'], 1)} giây.",
        "", *details_table(spec["part"], summary), "",
        "TN trích xuất là N/A; TN classification dùng nhãn âm được định nghĩa. Output lỗi/nhãn unknown không được "
        "biến thành 0 hoặc negative. Không lấy midpoint khoảng golden. Code/rule đạt không chứng minh chất lượng ngữ nghĩa.",
        f"Chi tiết, raw output, sai khác và review: `{metadata['run_path']}`. DOCX tái dựng không phải file CV gốc."]
    directory.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def export_module_results(directory: Path, manifest: dict, report_dir: Path) -> tuple[Path, list[dict]]:
    """Regenerate derived reports; never edit original attempts, human review or golden files."""
    rows = list({record_key(row): row for row in read_records(directory)}.values())
    spec = manifest["spec"]
    summary = {"attempted": len(rows), "successful": sum(row["schema_valid"] for row in rows),
               "latency_p95": percentile([row["latency_seconds"] for row in rows], .95)}
    if spec["part"] == 2:
        summary.update(summarize_part2(rows))
    elif spec["part"] == 3:
        summary.update(summarize_part3(directory, rows))
    else:
        summary.update(summarize_part4(rows))
        summary["threshold"] = spec["threshold"]
    metadata = {**manifest, "updated_at": datetime.now(UTC).isoformat(), "run_name": directory.name,
                "run_path": directory.as_posix(), "journal_attempts": len(read_records(directory)),
                "finished_at": max((row["recorded_at"] for row in rows), default=manifest["started_at"])}
    write_json(directory / "results.json", rows)
    write_json(directory / "summary.json", summary)
    write_json(directory / "metadata.json", metadata)
    export_csv(directory, rows)
    return write_module_report(report_dir, metadata, summary), rows


def export_csv(directory: Path, rows: list[dict]) -> None:
    """A compact per-attempt table links to full metrics in results.json."""
    columns = ("case_id", "repetition", "schema_valid", "error_type", "error_code", "latency_seconds")
    with (directory / "results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows({key: row.get(key) for key in columns} for row in rows)
