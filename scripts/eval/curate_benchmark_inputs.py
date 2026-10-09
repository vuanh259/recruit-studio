"""Build reproducible, unlabeled CV and JD input pools for benchmark review.

Requires pyarrow. Source Parquet files are documented in eval/datasets/SOURCES.md.
This script never infers CV-JD relevance labels.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
EXTERNAL = ROOT / "eval" / "datasets" / "external"
OUTPUT = EXTERNAL / "curated"
JD_FILE = EXTERNAL / "tinixai_vietnamese_job_descriptions" / "data.parquet"
CV_DIR = EXTERNAL / "sukhrobnurali_resume_parsing_vision"

# Exclusive title classification: ambiguous multi-role titles are set aside.
ROLE_PATTERNS = {
    "backend": r"backend|back[- ]end|lap trinh (?:vien )?(?:java|php|python|backend)|java developer|java software engineer",
    "frontend": r"frontend|front[- ]end|react(?:js)? developer|vue(?:js)? developer",
    "fullstack": r"fullstack|full[- ]stack",
    "data_science": r"data scientist|khoa hoc du lieu|nha khoa hoc du lieu",
    "ml_ai": r"machine learning|ai engineer|ky su ai|tri tue nhan tao",
    "devops": r"devops|site reliability|\bsre\b",
    "qa": r"qa engineer|quality assurance|software test|kiem thu phan mem|tester|\bqc\b|autotest",
    "system_admin": r"system administrator|quan tri he thong|system admin|sysadmin",
    "network": r"network engineer|network administrator|ky su mang|quan tri mang",
    "support": r"it support|technical support|helpdesk|help desk|ho tro ky thuat",
    "dba": r"database administrator|\bdba\b|quan tri co so du lieu",
    "business_analyst": r"business analyst|phan tich nghiep vu|\bba\b",
    "security": r"cybersecurity|security engineer|an ninh mang|bao mat thong tin|an toan thong tin",
    "project_manager": r"project manager|quan ly du an (?:phan mem|cntt|it)|quan tri du an (?:phan mem|cntt|it)",
}

CV_ROLES = {
    "Backend Developer": "backend",
    "Frontend Developer": "frontend",
    "Full Stack Developer": "fullstack",
    "Data Scientist": "data_science",
    "Machine Learning Engineer": "ml_ai",
    "DevOps": "devops",
    "DevOps Engineer": "devops",
    "Software Tester": "qa",
    "Automated QA": "qa",
    "Manual QA": "qa",
    "Quality Assurance (QA) Engineer": "qa",
    "System Administrator": "system_admin",
    "Networking Specialist": "network",
    "Support Specialist": "support",
    "DB Administrator": "dba",
    "Business Analyst": "business_analyst",
    "Security Specialist": "security",
    "Project Manager": "project_manager",
}

ADJACENT_FAMILIES = {
    "backend": {"frontend", "fullstack", "devops", "dba"},
    "frontend": {"backend", "fullstack", "qa"},
    "fullstack": {"backend", "frontend", "devops"},
    "data_science": {"ml_ai", "business_analyst", "dba"},
    "ml_ai": {"data_science", "devops"},
    "devops": {"system_admin", "network", "security", "backend"},
    "qa": {"frontend", "backend", "business_analyst"},
    "system_admin": {"network", "support", "devops", "dba"},
    "network": {"system_admin", "support", "security", "devops"},
    "support": {"system_admin", "network", "security"},
    "dba": {"system_admin", "data_science", "backend"},
    "business_analyst": {"project_manager", "data_science", "qa"},
    "security": {"network", "system_admin", "devops"},
    "project_manager": {"business_analyst", "qa"},
}

PAIR_BUCKETS = {
    "same_role": ("positive_candidate", True),
    "adjacent_role": ("hard_negative_candidate", False),
    "other_role": ("easy_negative_candidate", False),
}

SENSITIVE_REQUIREMENT = re.compile(
    r"\b(?:tuoi|do tuoi|gioi tinh|nam gioi|nu gioi|ngoai hinh|hon nhan|doc than)\b"
)
OUT_OF_SCOPE_TITLE = re.compile(r"\b(?:intern|internship|thuc tap|giang vien)\b")
TECHNICAL_TERMS = re.compile(
    r"\b(?:python|java|javascript|typescript|react|vue|angular|sql|postgresql|mysql|oracle|docker|kubernetes|linux|windows|aws|azure|gcp|ci/cd|api|testing|automation|security|mang|he thong|du lieu|phan mem|lap trinh|kiem thu|bao mat)\b"
)


def fold(value: str | None) -> str:
    value = (value or "").casefold().replace("đ", "d")
    return unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def vietnamese_mark_count(text: str) -> int:
    return sum(bool(unicodedata.combining(char)) for char in unicodedata.normalize("NFD", text))


def jd_family(title: str) -> str | None:
    hits = [family for family, pattern in ROLE_PATTERNS.items() if re.search(pattern, fold(title))]
    return hits[0] if len(hits) == 1 else None


def jd_quality(row: dict) -> tuple[bool, str]:
    industry = fold(row["job_industry"])
    if not any(term in industry for term in ("it phan mem", "it phan cung", "cong nghe thong tin")):
        return False, "non_it_industry"
    title = row["job_title"] or ""
    requirements = row["requirements"] or ""
    description = row["job_description"] or ""
    if not (120 <= len(requirements) <= 3500 and 120 <= len(description) <= 5000 and len(title) <= 150):
        return False, "missing_or_excessive_text"
    if vietnamese_mark_count(requirements + description) < 20:
        return False, "not_vietnamese_text"
    if SENSITIVE_REQUIREMENT.search(fold(requirements + "\n" + description)):
        return False, "sensitive_requirement"
    if OUT_OF_SCOPE_TITLE.search(fold(title)):
        return False, "out_of_scope_seniority_or_role"
    if not jd_family(title):
        return False, "unclear_or_ambiguous_role"
    if jd_family(title) == "backend" and "architect" in fold(title):
        return False, "architect_not_backend_role"
    if jd_family(title) == "system_admin" and "kinh doanh" in fold(title):
        return False, "business_system_not_it_admin"
    if jd_family(title) == "project_manager" and "product owner" in fold(title):
        return False, "multiple_management_roles"
    if jd_family(title) == "support" and re.search(r"software engineer|developer", fold(title)):
        return False, "multiple_technical_roles"
    if jd_family(title) == "ml_ai" and "aiops" in fold(title):
        return False, "operations_not_ml_role"
    if len(TECHNICAL_TERMS.findall(fold(requirements))) < 2:
        return False, "few_explicit_technical_terms"
    return True, "eligible"


def select_jds() -> tuple[list[dict], dict]:
    columns = ["id", "job_title", "job_industry", "job_position", "job_description", "requirements", "experience_level", "year"]
    source = pq.read_table(JD_FILE, columns=columns).to_pylist()
    rejection_counts = Counter()
    eligible_counts = Counter()
    by_family: dict[str, list[dict]] = defaultdict(list)
    seen_content = set()
    for row in source:
        valid, reason = jd_quality(row)
        if not valid:
            rejection_counts[reason] += 1
            continue
        family = jd_family(row["job_title"])
        fingerprint = hashlib.sha256(
            (fold(row["job_title"]) + "|" + fold(row["requirements"]) + "|" + fold(row["job_description"])).encode()
        ).hexdigest()
        if fingerprint in seen_content:
            rejection_counts["duplicate_content"] += 1
            continue
        seen_content.add(fingerprint)
        eligible_counts[family] += 1
        row["role_family"] = family
        row["content_sha256"] = fingerprint
        row["jd_text"] = "\n".join((f"Vị trí: {row['job_title']}", f"Mô tả công việc: {row['job_description']}", f"Yêu cầu ứng viên: {row['requirements']}"))
        row["selection_status"] = "automated_shortlist_unreviewed"
        # Ranking uses document quality only, never any CV or benchmark output.
        terms = len(set(TECHNICAL_TERMS.findall(fold(row["requirements"]))))
        row["selection_score"] = min(terms, 8) * 10 + min(len(row["requirements"]), 1200) / 120 + min(len(row["job_description"]), 1200) / 240
        by_family[family].append(row)
    selected = []
    for family in ROLE_PATTERNS:
        candidates = sorted(by_family[family], key=lambda row: (-row["selection_score"], row["id"]))
        chosen = []
        for candidate in candidates:
            if any(SequenceMatcher(None, fold(candidate["job_title"]), fold(existing["job_title"])).ratio() > 0.65 for existing in chosen):
                continue
            chosen.append(candidate)
            if len(chosen) == 3:
                break
        selected.extend(chosen)
    selected.sort(key=lambda row: (row["role_family"], row["id"]))
    audit = {
        "jd_source_rows": len(source),
        "jd_rejected_by_reason": dict(sorted(rejection_counts.items())),
        "jd_eligible_unique_by_family": dict(sorted(eligible_counts.items())),
        "jd_shortlist_by_family": dict(sorted(Counter(row["role_family"] for row in selected).items())),
        "jd_shortlist_count": len(selected),
        "jd_label_status": "unreviewed_input_shortlist",
    }
    return selected, audit


def select_cvs() -> tuple[dict[str, list[dict]], dict]:
    output = {}
    audit = {}
    for split in ("validation", "test"):
        columns = ["sample_id", "resume_text", "ground_truth", "desired_position", "years_experience", "split"]
        source = pq.read_table(CV_DIR / f"{split}.parquet", columns=columns).to_pylist()
        parser_rows = []
        matching_rows = []
        rejected = Counter()
        for row in source:
            if row["split"] != split:
                rejected["split_mismatch"] += 1
                continue
            text = row["resume_text"] or ""
            try:
                truth = json.loads(row["ground_truth"])
            except (TypeError, ValueError):
                rejected["invalid_ground_truth"] += 1
                continue
            if len(text.strip()) < 80 or not isinstance(truth, dict) or not truth.get("skills"):
                rejected["missing_text_or_skills"] += 1
                continue
            family = CV_ROLES.get(row["desired_position"])
            parser_rows.append({
                "sample_id": row["sample_id"], "split": split, "resume_text": text,
                "ground_truth": truth, "desired_position": row["desired_position"],
                "years_experience": row["years_experience"],
            })
            if family:
                matching_rows.append({
                    "sample_id": row["sample_id"], "split": split, "resume_text": text,
                    "desired_position": row["desired_position"], "role_family": family,
                    "years_experience": row["years_experience"],
                })
        output[f"cv_parser_{split}"] = parser_rows
        output[f"cv_matching_{split}"] = matching_rows
        audit[split] = {
            "source_rows": len(source), "parser_eligible": len(parser_rows),
            "matching_role_pool": len(matching_rows),
            "matching_role_counts": dict(sorted(Counter(row["role_family"] for row in matching_rows).items())),
            "excluded_from_matching_for_unmapped_role": len(parser_rows) - len(matching_rows),
            "rejected": dict(sorted(rejected.items())),
        }
    return output, audit


def pair_review_queue(jds: list[dict], cvs: list[dict], split: str) -> list[dict]:
    """Suggest role-based review coverage without assigning relevance labels."""
    rows = []
    for jd in jds:
        family = jd["role_family"]
        same = [cv for cv in cvs if cv["role_family"] == family]
        if not same:
            continue
        adjacent = [cv for cv in cvs if cv["role_family"] in ADJACENT_FAMILIES[family]]
        other = [cv for cv in cvs if cv["role_family"] != family and cv["role_family"] not in ADJACENT_FAMILIES[family]]
        for bucket, pool, count in (("same_role", same, 2), ("adjacent_role", adjacent, 2), ("other_role", other, 1)):
            ranked = sorted(pool, key=lambda cv: hashlib.sha256(f"{jd['id']}:{cv['sample_id']}".encode()).hexdigest())
            for cv in ranked[:count]:
                proposed_bucket, proposed_relevant = PAIR_BUCKETS[bucket]
                rows.append({
                    "pair_id": f"{split}:jd-{jd['id']}:cv-{cv['sample_id']}",
                    "split": split,
                    "jd_id": jd["id"],
                    "cv_sample_id": cv["sample_id"],
                    "jd_role_family": family,
                    "cv_role_family": cv["role_family"],
                    "review_bucket": bucket,
                    "proposed_bucket": proposed_bucket,
                    "proposed_relevant_by_role": proposed_relevant,
                    "proposal_basis": "title_role_family_only",
                    "expected_relevant": None,
                    "label_status": "unreviewed",
                })
    return rows


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    jds, jd_audit = select_jds()
    cvs, cv_audit = select_cvs()
    write_jsonl(OUTPUT / "jd_shortlist.jsonl", jds)
    for split in ("validation", "test"):
        write_jsonl(OUTPUT / f"cv_parser_{split}.jsonl", cvs[f"cv_parser_{split}"])
    by_family = defaultdict(list)
    for jd in jds:
        by_family[jd["role_family"]].append(jd)
    jd_splits = {"validation": [], "test": []}
    test_roles = set(cv_audit["test"]["matching_role_counts"])
    for family, family_jds in by_family.items():
        family_jds.sort(key=lambda row: row["id"])
        jd_splits["validation"].append(family_jds[0])
        if family in test_roles:
            jd_splits["test"].extend(family_jds[1:])
        else:
            jd_splits["validation"].extend(family_jds[1:])
    for split, rows in jd_splits.items():
        write_jsonl(OUTPUT / f"jd_{split}.jsonl", rows)
    queues = {
        split: pair_review_queue(jd_splits[split], cvs[f"cv_matching_{split}"], split)
        for split in ("validation", "test")
    }
    for split, rows in queues.items():
        write_jsonl(OUTPUT / f"pair_review_{split}.jsonl", rows)
    audit = {
        "selection_version": "input-curation-v4",
        "selection_policy": "IT role title, substantial Vietnamese JD text, explicit technical requirements, no sensitive requirements, exact deduplication; CV text and ground truth valid, published splits retained",
        "relevance_labels_created": False,
        "jd": jd_audit,
        "jd_split_counts": {split: len(rows) for split, rows in jd_splits.items()},
        "cv": cv_audit,
        "pair_review_queue": {
            split: {
                "pairs": len(rows),
                "jds_with_same_role_cv": len({row["jd_id"] for row in rows}),
                "bucket_counts": dict(sorted(Counter(row["review_bucket"] for row in rows).items())),
                "proposed_bucket_counts": dict(sorted(Counter(row["proposed_bucket"] for row in rows).items())),
            }
            for split, rows in queues.items()
        },
    }
    (OUTPUT / "selection_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
