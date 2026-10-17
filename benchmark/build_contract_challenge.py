"""Fixed synthetic development challenge, authored before model execution; not HR gold."""
import json
from pathlib import Path

from src.models.common import SourceEvidence
from src.models.jd import ExperienceRequirement, SkillRequirement, StructuredJD


def build():
    specs = [
        ("warehouse", "Inventory reconciliation", "Excel or LibreOffice", "warehouse operations",
         "I reconciled physical stock counts against the inventory ledger and investigated discrepancies. I used Excel to produce replenishment reports.",
         "I compared stock on shelves with system balances, tracked missing units, and prepared spreadsheet stock reports in LibreOffice."),
        ("maintenance", "Preventive maintenance", "PLC fault diagnosis", "industrial maintenance",
         "I performed scheduled lubrication and inspections to prevent machine breakdowns. I diagnosed PLC faults using controller diagnostics.",
         "Tôi lên lịch bảo dưỡng, thay dầu và kiểm tra máy để ngăn sự cố. Tôi chẩn đoán lỗi bộ điều khiển PLC bằng nhật ký lỗi và kiểm tra tín hiệu."),
        ("finance", "Bank reconciliation", "Accounts payable", "financial accounting",
         "I reconciled bank statements against the general ledger. I processed supplier invoices, validated approvals and scheduled vendor payments.",
         "Tôi đối chiếu sao kê ngân hàng với sổ cái, xử lý chênh lệch. Tôi kiểm tra hóa đơn nhà cung cấp, phê duyệt và lập lịch thanh toán công nợ."),
    ]
    cases, jds = [], {}
    for sector, skill, second, scope, clear, paraphrase in specs:
        source = f"Requirements:\n{skill}.\n{second}.\nAt least 2 years of {scope} experience."
        jd = StructuredJD(job_title=sector, required_skills=[SkillRequirement(name=value,
            evidence=[SourceEvidence(text=value)]) for value in (skill, second)],
            experience_requirements=[ExperienceRequirement(minimum_years_relevant=2, relevant_domains=[scope],
                evidence=[SourceEvidence(text=f"At least 2 years of {scope} experience.")])])
        jds[sector] = {"text": source, "structured": jd.model_dump()}
        descriptions = [
            ("clear", f"Work history: {scope}, 2020-01 to 2024-01. {clear}", "SUPPORTED"),
            ("paraphrase", f"Work history: {scope}, January 2020 to January 2024. {paraphrase}", "SUPPORTED"),
            ("negative", f"I have never performed {skill} or {second}. I have no experience in {scope}. My entire work history is one year in an unrelated sales role.", "NOT_SUPPORTED"),
            ("unknown", f"Career objective: {sector}. I am interested in {scope}. Education: a general diploma. The CV provides no employment dates or details about relevant duties.", "REVIEW"),
        ]
        for suffix, text, expected in descriptions:
            cases.append({"id": f"{sector}-{suffix}", "jd_id": sector, "cv_text": text,
                          "expected_decision": expected, "label_status": "provisional"})
    return {"version": "contract-challenge-v1", "status": "synthetic development challenge; no independent human labels",
            "protocol": {"threshold": 70, "repetitions": 1, "tuning_allowed": False,
                         "claims": "Functional evidence assessment only; no held-out generalization claim."},
            "jds": jds, "cases": cases}


if __name__ == "__main__":
    path = Path("output/part5-contract/challenge.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise SystemExit("Refusing to overwrite a frozen challenge")
    path.write_text(json.dumps(build(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)
