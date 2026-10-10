"""HM-confirmed feedback; DB is authoritative, JSON is a private export."""
from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import unicodedata
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from src.core.access import require_job
from src.core.config import settings
from src.services.db_utils import rows

logger = logging.getLogger(__name__)
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / settings.DATABASE_SCHEMA
SUMMARY_JSON_FILE = DATA_DIR / "hiring_manager_decisions_summary.json"


SKILL_ALIASES = {
    "k8s": "kubernetes",
    "kubernetes": "kubernetes",
    "golang": "go",
    "go": "go",
    "reactjs": "react",
    "react.js": "react",
    "react": "react",
    "nodejs": "node.js",
    "node.js": "node.js",
    "node": "node.js",
    "postgres": "postgresql",
    "postgresql": "postgresql",
    "psql": "postgresql",
    "aws": "amazon web services",
    "amazon web services": "amazon web services",
    "gcp": "google cloud",
    "google cloud": "google cloud",
    "google cloud platform": "google cloud",
    "azure": "azure",
    "microsoft azure": "azure",
    "ci/cd": "cicd",
    "cicd": "cicd",
    "ci / cd": "cicd",
    "rest api": "rest api",
    "restful api": "rest api",
    "rest": "rest api",
    "vue": "vue",
    "vuejs": "vue",
    "vue.js": "vue",
    "typescript": "typescript",
    "ts": "typescript",
    "javascript": "javascript",
    "js": "javascript",
    "docker": "docker",
    "mongodb": "mongodb",
    "mongo": "mongodb",
    "redis": "redis",
    "kafka": "kafka",
    "apache kafka": "kafka",
    "spark": "spark",
    "apache spark": "spark",
    "graphql": "graphql",
    "machine learning": "machine learning",
    "ml": "machine learning",
    "deep learning": "deep learning",
    "dl": "deep learning",
    "artificial intelligence": "ai",
    "ai": "ai",
}


def _clean_gap_text(text):
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFC", text).strip()
    prefix_with_colon = (
        r"^(?:Thiếu hoặc chưa đủ bằng chứng|Khoảng trống|"
        r"Thiếu kỹ năng bắt buộc|Kỹ năng bắt buộc|Yêu cầu bắt buộc|"
        r"Thiếu kinh nghiệm bắt buộc|Kinh nghiệm bắt buộc|"
        r"Thiếu kỹ năng|Kỹ năng|Thiếu kinh nghiệm|Kinh nghiệm|"
        r"Thiếu|Yêu cầu|Required skills?|Required|Missing skills?|Missing)"
        r"\s*[:\-\.]\s*"
    )
    prefix_deficiency = r"^(?:Thiếu hoặc chưa đủ bằng chứng|Khoảng trống|Thiếu|Missing)\s+"
    prefix_skill_name = r"^(?:Kỹ năng|Kinh nghiệm)\s+(?!bắt buộc\b|yêu cầu\b|ưu tiên\b)"

    prev = None
    while prev != text:
        prev = text
        text = re.sub(prefix_with_colon, "", text, flags=re.I).strip()
        text = re.sub(prefix_deficiency, "", text, flags=re.I).strip()
        text = re.sub(prefix_skill_name, "", text, flags=re.I).strip()
    return re.sub(r":\s*cần xác minh trong phỏng vấn.*$", "", text, flags=re.I).strip()


def canonical_skill_name(term: str) -> str:
    cleaned = _clean_gap_text(term).strip().casefold()
    if not cleaned:
        return ""
    if cleaned in SKILL_ALIASES:
        return SKILL_ALIASES[cleaned]
    no_dot = cleaned.replace(".", "")
    if no_dot in SKILL_ALIASES:
        return SKILL_ALIASES[no_dot]
    return cleaned


def fetch_all_manager_decisions(conn, current_user=None, *, job_id=None, export=False):
    filters = ["j.deleted_at IS NULL", "a.recruiter_status <> 'WITHDRAWN'",
               "a.manager_decision IN ('ACCEPTED', 'REJECTED')", "a.manager_reviewed_at IS NOT NULL"]
    params = []
    if not export:
        if not current_user:
            return []
        role = current_user.get("role")
        if role == "HIRING_MANAGER":
            filters.extend(["a.forwarded_to_manager=true", "a.forwarded_to_user_id=%s"])
            params.append(str(current_user["id"]))
        elif role == "RECRUITER":
            filters.append("j.recruiter_id=%s")
            params.append(str(current_user["id"]))
        elif role != "ADMIN":
            return []
    if job_id:
        filters.append("a.job_id=%s")
        params.append(str(job_id))
    data = rows(conn, """
        SELECT a.id AS application_id, a.job_id, j.title AS job_title, j.department,
               c.full_name AS candidate_name, c.email AS candidate_email,
               a.manager_decision AS decision, a.manager_notes, a.manager_reviewed_at,
               a.manager_rejection_reasons AS rejection_reasons, s.fit_score
        FROM job_applications a
        JOIN jobs j ON j.id=a.job_id
        JOIN candidates c ON c.id=a.candidate_id
        LEFT JOIN LATERAL (
            SELECT fit_score FROM screening_results
            WHERE application_id=a.id AND status='COMPLETED'
              AND completed_at <= a.manager_reviewed_at
            ORDER BY completed_at DESC, id DESC LIMIT 1
        ) s ON true
        WHERE """ + " AND ".join(filters) + " ORDER BY a.manager_reviewed_at DESC,a.id", tuple(params))
    for item in data:
        item["application_id"] = str(item["application_id"])
        item["job_id"] = str(item["job_id"])
        item["manager_reviewed_at"] = item["manager_reviewed_at"].isoformat()
        item["fit_score"] = float(item["fit_score"]) if item["fit_score"] is not None else None
        item["rejection_reasons"] = item.get("rejection_reasons") or []
    return data


def aggregate_decisions(decisions):
    # The current decision supersedes earlier decisions on the same application.
    decisions = [d for d in decisions if d["decision"] in ("ACCEPTED", "REJECTED")]
    by_job = {}
    for decision in decisions:
        by_job.setdefault(str(decision["job_id"]), []).append(decision)
    guidelines = {}
    for job_id, reviews in by_job.items():
        rejected = [d for d in reviews if d["decision"] == "REJECTED"]
        accepted = [d for d in reviews if d["decision"] == "ACCEPTED"]
        counts = Counter()
        evidence_by_reason = {}
        for decision in rejected:
            seen = set()
            for reason in decision.get("rejection_reasons", []):
                if not reason.get("confirmed") or reason.get("evidence_source") not in ("CV", "INTERVIEW", "HM_ASSESSMENT"):
                    continue
                if reason.get("evidence_source") == "CV" and not reason.get("evidence_verified"):
                    continue
                subject = reason.get("subject", "").strip()
                evidence = reason.get("evidence", "").strip() or f"HM xác nhận lý do: {subject}"
                category = reason.get("category")
                if not subject or category not in ("SKILL_GAP", "EXPERIENCE_GAP", "OTHER"):
                    continue
                key = (category, subject.casefold())
                if key in seen:
                    continue
                seen.add(key)
                counts[key] += 1
                evidence_by_reason.setdefault(key, {"category": category, "subject": subject, "examples": [], "normalizations": []})
                if reason.get("_normalization_version"):
                    evidence_by_reason[key]["normalizations"].append({
                        "version": reason["_normalization_version"], "skills": reason.get("_resolved_skills", [])})
                evidence_by_reason[key]["examples"].append({
                    "application_id": decision["application_id"], "evidence": evidence,
                    "reviewed_at": decision.get("manager_reviewed_at"),
                    "evidence_source": reason["evidence_source"],
                    "evidence_verified": bool(reason.get("evidence_verified")),
                    "source_cv_id": reason.get("source_cv_id"),
                })
        reasons = [dict(evidence_by_reason[key], count=count) for key, count in counts.most_common()]
        notes = list(dict.fromkeys(d["manager_notes"].strip() for d in rejected if (d.get("manager_notes") or "").strip()))

        def average(items):
            scores = [d["fit_score"] for d in items if d.get("fit_score") is not None]
            return round(sum(scores) / len(scores), 1) if scores else None

        guidelines[job_id] = {
            "job_id": job_id, "job_title": reviews[0]["job_title"], "department": reviews[0].get("department") or "",
            "total_reviews": len(reviews), "accepted_count": len(accepted), "rejected_count": len(rejected),
            "rejection_rate": f"{len(rejected) / len(reviews) * 100:.1f}%",
            "avg_rejected_score": average(rejected), "avg_accepted_score": average(accepted),
            "confirmed_reasons": reasons,
            "top_rejection_reasons": [f"{r['subject']} — HM xác nhận trong {r['count']}/{len(rejected)} hồ sơ bị từ chối" for r in reasons],
            "recurrent_missing_skills": [r["subject"] for r in reasons if r["category"] == "SKILL_GAP"],
            "manager_direct_feedback": notes,
            "unstructured_rejection_count": sum(not any(
                r.get("confirmed") and r.get("evidence_source") in ("INTERVIEW", "HM_ASSESSMENT", "CV")
                and (r.get("evidence_source") != "CV" or r.get("evidence_verified"))
                for r in d.get("rejection_reasons", [])
            ) for d in rejected),
            "hr_screening_rules": [f"Xác minh '{r['subject']}' theo JD và bằng chứng của ứng viên hiện tại." for r in reasons],
            "advice_summary": "Tiền lệ chỉ hỗ trợ xác minh; HR/HM quyết định theo JD và bằng chứng hiện tại. Không suy ra ngưỡng Fit Score.",
        }
    accepted_count = sum(d["decision"] == "ACCEPTED" for d in decisions)
    return {
        "version": "2.0", "last_updated": datetime.now(UTC).isoformat(),
        "meta": {"total_decisions": len(decisions), "accepted_count": accepted_count,
                 "rejected_count": len(decisions) - accepted_count, "jobs_count": len(guidelines),
                 "acceptance_rate": f"{accepted_count / len(decisions) * 100:.1f}%" if decisions else "0%",
                 "source": "database", "scope": "authorized_resources"},
        "guidelines_by_job": guidelines,
        "global_guidelines": {"most_common_rejection_gaps": [], "top_red_flags": [],
                              "advice_for_recruiters": ["Chọn JD để xem lý do HM đã xác nhận. Không áp dụng tự động tiền lệ của JD khác."]},
        "recent_decisions": decisions[:50],
    }


def load_decision_summary(conn, current_user):
    """Never serve a shared export as an API cache."""
    return aggregate_decisions(fetch_all_manager_decisions(conn, current_user))


def save_summary_to_file(summary):
    """Readers see either the previous or the complete new JSON."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=DATA_DIR, suffix=".tmp", delete=False) as file:
            temp_path = Path(file.name)
            json.dump(summary, file, ensure_ascii=False, indent=2)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_path, SUMMARY_JSON_FILE)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
    return SUMMARY_JSON_FILE


def sync_and_save_decisions():
    """New connection after request commit. Serialize exporters across workers.

    READ COMMITTED fetch occurs after acquiring the lock, preventing a waiting
    exporter from overwriting newer data with an earlier transaction snapshot.
    """
    from src.core.database import workspace_connection
    with workspace_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(104, 13)")
        summary = aggregate_decisions(fetch_all_manager_decisions(conn, export=True))
        summary["meta"]["scope"] = "private_workspace_export"
        save_summary_to_file(summary)


def refresh_summary_after_commit():
    try:
        sync_and_save_decisions()
    except Exception:
        # Live suggestions remain fresh. Summary access retries the export.
        logger.exception("HM decision saved; private JSON export failed and will retry on summary access")


def get_guidelines_for_job(*, job_id, conn, current_user, exclude_application_id=None, decision_cache=None):
    require_job(conn, job_id, current_user)
    cache_key = (str(job_id), str(current_user["id"]), current_user["role"])
    if decision_cache is None:
        decisions = fetch_all_manager_decisions(conn, current_user, job_id=job_id)
    else:
        if cache_key not in decision_cache:
            decision_cache[cache_key] = fetch_all_manager_decisions(conn, current_user, job_id=job_id)
        decisions = decision_cache[cache_key]
    if exclude_application_id:
        decisions = [d for d in decisions if d["application_id"] != str(exclude_application_id)]
    summary = aggregate_decisions(decisions)
    guidelines = summary["guidelines_by_job"].get(str(job_id))
    if guidelines:
        # Read saved interpretations only. AI is never called on the request path.
        unresolved = [r for r in guidelines.get("confirmed_reasons", [])
                      if r.get("category") == "SKILL_GAP" and len(r.get("subject", "").split()) > 1]
        if unresolved:
            from src.services.hm_reason_background import job_skills, schedule_job, skills_version
            jd_key = ("hm-jd-skills", str(job_id))
            if decision_cache is not None and jd_key in decision_cache:
                skills = decision_cache[jd_key]
            else:
                skills = job_skills(conn, job_id)
                if decision_cache is not None:
                    decision_cache[jd_key] = skills
            known = {canonical_skill_name(s) for s in skills}
            version = skills_version(skills)
            needs_normalization = False
            for reason in unresolved:
                if canonical_skill_name(reason["subject"]) not in known:
                    saved = [n for n in reason.get("normalizations", []) if n["version"] == version]
                    reason["resolved_skills"] = list(dict.fromkeys(s for n in saved for s in n["skills"] if s in skills))
                    needs_normalization |= not saved
            if needs_normalization and skills:
                schedule_job(job_id)
    return {"matched_by": "job_id" if guidelines else "none", "guidelines": guidelines,
            "global_guidelines": summary["global_guidelines"], "meta": summary["meta"]}


def evaluate_candidate_against_hm_history(*, job_info, candidate_gaps=None):
    guidelines = job_info.get("guidelines") or {}
    raw_gaps = [_clean_gap_text(g) for g in (candidate_gaps or []) if isinstance(g, str) and _clean_gap_text(g)]
    canonical_gaps = {canonical_skill_name(g) for g in raw_gaps if canonical_skill_name(g)}

    matched = []
    for r in guidelines.get("confirmed_reasons", []):
        if r.get("category") in ("SKILL_GAP", "EXPERIENCE_GAP"):
            subjects = [r.get("subject", "").strip(), *r.get("resolved_skills", [])]
            for subject in subjects:
                c_subj = canonical_skill_name(subject)
                if c_subj and c_subj in canonical_gaps and subject not in matched:
                    matched.append(subject)
    rejected = guidelines.get("rejected_count", 0)
    message = (
        f"Cần xác minh các tiêu chí trùng tiền lệ HM: {', '.join(matched)}. Chưa kết luận ứng viên không đạt."
        if matched else "Chưa phát hiện tiêu chí trùng tiền lệ; điều này không có nghĩa ứng viên đã đạt yêu cầu."
        if rejected else "Chưa có tiền lệ HM phù hợp cho JD này."
    )
    return {"has_rejection_risk": bool(matched), "risk_level": "REVIEW" if matched else "UNKNOWN",
            "matched_risk_factors": matched, "score_risk": False,
            "rejection_count_for_job": rejected, "hr_warning_message": message,
            "top_rejection_reasons": guidelines.get("top_rejection_reasons", []),
            "screening_rules": guidelines.get("hr_screening_rules", []),
            "advice_summary": guidelines.get("advice_summary", "Cần HR xác minh theo JD hiện tại.")}
