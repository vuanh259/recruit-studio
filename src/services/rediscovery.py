"""Explainable MVP matching against the new JD, never scores from a former job."""

import unicodedata

from src.services.evidence_validator import inspect_cv_security, require_safe_jd


def skill_set(value):
    if not isinstance(value, list):
        raise ValueError("Skills must be arrays of nonempty strings")
    names = []
    for item in value:
        if isinstance(item, str):
            name = item
        elif isinstance(item, dict):
            name = item.get("normalized_name") or item.get("name")
        else:
            name = None
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Skills must contain nonempty strings or objects with a name")
        names.append(name)
    return {" ".join(unicodedata.normalize("NFKC", item).casefold().split()) for item in names}


def match_skills(cv, jd):
    """80% required/20% preferred coverage; a single populated group gets 100%."""
    if not isinstance(cv, dict) or not isinstance(jd, dict):
        raise ValueError("Parsed CV and JD must be objects")
    security = inspect_cv_security(cv)
    if security.status == "INJECTION":
        return {
            "score": 0.0, "matched_skills": [], "missing_required_skills": [],
            "missing_preferred_skills": [], "scoring_version": "rediscovery-skill-coverage-v2-security",
            "security": security.model_dump(mode="json"), "match_tier": "INJECTION",
        }
    require_safe_jd(jd)
    skills = skill_set(cv.get("skills"))
    required = skill_set(jd.get("required_skills", []))
    preferred = skill_set(jd.get("preferred_skills", [])) - required
    if not required and not preferred:
        raise ValueError("JD has no skill criteria")
    required_weight = 0.8 if preferred else 1.0
    preferred_weight = 0.2 if required else 1.0
    score = 0.0
    if required:
        score += required_weight * len(skills & required) / len(required)
    if preferred:
        score += preferred_weight * len(skills & preferred) / len(preferred)
    return {
        "score": round(score * 100, 2),
        "matched_skills": sorted(skills & (required | preferred)),
        "missing_required_skills": sorted(required - skills),
        "missing_preferred_skills": sorted(preferred - skills),
        "scoring_version": "rediscovery-skill-coverage-v2-security",
    }
