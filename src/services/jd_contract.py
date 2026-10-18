"""Round-trip human-edited labels without discarding typed JD requirements."""
from __future__ import annotations

import re

from src.models.jd import (
    CertificationRequirement,
    EducationRequirement,
    ExperienceRequirement,
    LanguageRequirement,
    SkillRequirement,
    StructuredJD,
)
from src.services.text_normalizer import normalize_structured_jd, normalize_text

GROUP_MODELS = {
    "required_skills": SkillRequirement, "preferred_skills": SkillRequirement,
    "experience_requirements": ExperienceRequirement, "education_requirements": EducationRequirement,
    "certification_requirements": CertificationRequirement, "language_requirements": LanguageRequirement,
}
Requirement = SkillRequirement | ExperienceRequirement | EducationRequirement | CertificationRequirement | LanguageRequirement
_YEARS = re.compile(r"(\d+(?:[.,]\d+)?)(?:\s*[-–]\s*\d+(?:[.,]\d+)?)?\s*(?:năm|years?)", re.I)


def _experience_label(item: ExperienceRequirement) -> str:
    """Fall back to a verbatim source quote without inferring missing experience fields."""
    parts = [value for value in [*item.relevant_roles, *item.relevant_domains] if value.strip()]
    for value, suffix in ((item.minimum_years_total, ""), (item.minimum_years_relevant, " liên quan")):
        if value is not None:
            parts.insert(0, f"Tối thiểu {value:g} năm kinh nghiệm{suffix}")
    return " · ".join(parts) or next((quote.text for quote in item.evidence if quote.text.strip()), "")


def requirement_label(item: Requirement) -> str:
    """A readable, stable label; structured fields remain the scoring contract."""
    if isinstance(item, ExperienceRequirement):
        text = _experience_label(item)
    elif isinstance(item, EducationRequirement):
        text = " · ".join(filter(None, [item.minimum_level, *item.fields_of_study]))
    elif isinstance(item, LanguageRequirement):
        text = item.name + (f": {item.proficiency}" if item.proficiency else "")
    elif isinstance(item, SkillRequirement):
        parts = [item.name]
        if item.minimum_years is not None:
            parts.append(f"Tối thiểu {item.minimum_years:g} năm")
        if item.proficiency:
            parts.append(item.proficiency)
        if item.hard_required:
            parts.append("Điều kiện loại trực tiếp")
        text = " · ".join(parts)
    else:
        text = item.name
    return ("Ưu tiên: " if getattr(item, "required", True) is False else "") + text


def requirement_labels(jd: StructuredJD) -> dict[str, list[str]]:
    """Export legacy UI labels alongside the lossless structured snapshot."""
    jd = normalize_structured_jd(jd)
    return {key: [requirement_label(item) for item in getattr(jd, key)] for key in GROUP_MODELS}


def parse_experience(value: str) -> ExperienceRequirement:
    """Keep total and relevant bounds separate, including edited legacy labels."""
    parts = [part.strip() for part in value.split(" · ") if part.strip()]
    bounds = {}
    for part in parts:
        years = _YEARS.search(part)
        if years:
            key = "minimum_years_relevant" if re.search(r"liên quan|relevant", part, re.I) else "minimum_years_total"
            bounds[key] = max(bounds.get(key, 0), float(years[1].replace(",", ".")))
    context = [part for part in parts if not _YEARS.search(part)]
    if not context:
        remainder = _YEARS.sub("", value).strip()
        remainder = re.sub(r"^(?:(?:tối thiểu|at least|of|kinh nghiệm|experience|liên quan)\\s*)+", "", remainder, flags=re.I)
        context = [remainder.strip(" ·.:")] if remainder.strip(" ·.:") else []
    return ExperienceRequirement(**bounds,
        relevant_roles=[piece.strip() for part in context for piece in part.split(",") if piece.strip()])

def parse_requirement(group: str, value: str) -> Requirement:
    """Conservative adapter for older clients and labels edited by a human."""
    required = not bool(re.match(r"^(?:ưu tiên|preferred)\s*:", value, re.I))
    value = re.sub(r"^(?:ưu tiên|preferred)\s*:\s*", "", value, flags=re.I).strip()
    if group == "experience_requirements":
        return parse_experience(value).model_copy(update={"required": required})
    if group == "education_requirements":
        parts = [part.strip() for part in re.split(r"\s*·\s*", value)]
        fields = parts[1:]
        if not fields and (match := re.search(r"\b(?:of|in)\s+(.+)", value, re.I)):
            fields = [match[1].strip()]
        return EducationRequirement(minimum_level=parts[0], fields_of_study=fields, required=required)
    if group == "language_requirements":
        name, _, proficiency = value.partition(":")
        return LanguageRequirement(name=name.strip(), proficiency=proficiency.strip() or None, required=required)
    if group == "certification_requirements":
        return CertificationRequirement(name=value, required=required)
    return _parse_skill(value)


def _parse_skill(value: str) -> SkillRequirement:
    parts = [part.strip() for part in value.split(" · ")]
    years = next((_YEARS.search(part) for part in parts[1:] if _YEARS.search(part)), None)
    hard = "Điều kiện loại trực tiếp"
    return SkillRequirement(name=parts[0], minimum_years=float(years[1].replace(",", ".")) if years else None,
                            hard_required=any(part.casefold() == hard.casefold() for part in parts[1:]),
                            proficiency=next((part for part in parts[1:] if not _YEARS.search(part)
                                              and part.casefold() != hard.casefold()), None))


def _confirmed_group(group: str, labels: list[str], source: StructuredJD, *, legacy_names: bool = True) -> list[Requirement]:
    known = {}
    for item in getattr(source, group):
        known[normalize_text(requirement_label(item))] = item
        # Old forms displayed only the name; retain its qualifiers on round-trip.
        if legacy_names and hasattr(item, "name"):
            known.setdefault(normalize_text(item.name), item)
    return [known[normalize_text(label)].model_copy(deep=True) if normalize_text(label) in known
            else parse_requirement(group, label) for label in labels]


def apply_confirmed_criteria(jd: StructuredJD, confirmed: dict | None) -> StructuredJD:
    """Only confirmed labels survive; unchanged labels retain every typed field."""
    if not isinstance(confirmed, dict):
        return normalize_structured_jd(jd)
    snapshot = confirmed.get("structured_jd")
    source = StructuredJD.model_validate(snapshot) if snapshot else jd
    updates = {group: _confirmed_group(group, confirmed.get(group, []), source, legacy_names=not bool(snapshot))
               for group in GROUP_MODELS}
    updates.update(seniority_level=confirmed.get("seniority_level"),
                   behavioral_requirements=confirmed.get("behavioral_requirements", []))
    # Validate copied objects too; model_copy by itself does not validate updates.
    base = jd.model_dump()
    for key in ("job_title", "department", "summary", "employment_type", "location"):
        if not base[key]:
            base[key] = getattr(source, key)
    result = StructuredJD.model_validate({**base, **updates})
    return normalize_structured_jd(result)


def confirmed_criteria_view(data: dict) -> dict:
    """Repair the read-time UI contract without updating immutable saved snapshots."""
    normalized = apply_confirmed_criteria(StructuredJD(), data)
    return {**data, **requirement_labels(normalized), "structured_jd": normalized.model_dump(mode="json")}
