"""Recover explicitly listed skills, never infer a capability from related tools.

Grouped skill declarations can lose their heading in LLM structured output.
Only reviewed names in affirmative, labelled lists are recovered. Every quote
added from source_text is a verbatim CV line, not a JD or a generated sentence.
"""

from __future__ import annotations

import re

from src.models.common import SourceEvidence
from src.models.cv import CVSkill, StructuredCV
from src.services.skill_matching_policy import CAPABILITIES, TECHNOLOGIES, canonical_term, normalize_term
from src.services.text_normalizer import normalize_skill_name

_KNOWN_NAMES = frozenset(
    canonical_term(name)
    for registry in (CAPABILITIES, TECHNOLOGIES)
    for names in registry.values()
    for name in names
)
_LIST_HEADERS = frozenset((
    "skills", "technical skills", "technologies", "tech stack", "technology stack",
    "ky nang", "ky nang ky thuat", "cong nghe",
))
_HEADER_QUALIFIERS = frozenset(("full", "stack", "skills", "tools", "tooling", "platform"))
_NEGATION = re.compile(r"\b(?:no|not|without|lack|lacking|never|khong|chua)\b")


def _declaration_names(line: str) -> list[str]:
    """Accept explicit labels/lists; do not substring-match arbitrary prose."""
    if ":" not in line or _NEGATION.search(normalize_term(line)):
        return []
    header, body = line.split(":", 1)
    header = header.strip(" \t-*#_•")
    key = canonical_term(header)
    names: list[str] = []
    if key not in _LIST_HEADERS:
        # A named capability is itself explicitly claimed by its stack heading.
        capability = " ".join(word for word in normalize_term(header).split()
                              if word not in _HEADER_QUALIFIERS)
        capability = canonical_term(capability)
        if capability not in _KNOWN_NAMES:
            return []
        names.append(capability)
    for item in re.split(r"[,;|]", body):
        name = normalize_skill_name(item.strip(" \t*_.•"))
        if canonical_term(name) in _KNOWN_NAMES:
            names.append(name)
    return list(dict.fromkeys(names))


def recover_explicit_cv_skills(cv: StructuredCV, source_text: str = "") -> StructuredCV:
    """Return a changed copy only when labelled CV lists supply missing data.

    Structured skill labels are already claims in the CV contract. Expanding
    them keeps their existing evidence; it does not manufacture a source quote.
    Source recovery also repairs previously persisted parser snapshots, without
    reparsing the document or trusting the JD to invent missing candidate skills.
    """
    declarations: list[tuple[list[str], list[SourceEvidence]]] = []
    for skill in cv.skills:
        if skill.evidence_status != "rejected":
            declarations.append((_declaration_names(skill.name), skill.evidence))
    for line in source_text.splitlines():
        names = _declaration_names(line)
        if names:
            declarations.append((names, [SourceEvidence(text=line.strip(), section="skills")]))

    if not any(names for names, _ in declarations):
        return cv

    # Work on a copy so a request or persisted snapshot is never modified in place.
    recovered = cv.model_copy(deep=True)
    by_name = {canonical_term(skill.normalized_name or skill.name): skill for skill in recovered.skills}
    changed = False
    for names, evidence in declarations:
        for name in names:
            key = canonical_term(name)
            existing = by_name.get(key)
            if existing is None:
                existing = CVSkill(name=name, normalized_name=normalize_skill_name(name))
                recovered.skills.append(existing)
                by_name[key] = existing
                changed = True
            quote_keys = {quote.model_dump_json() for quote in existing.evidence}
            for quote in evidence:
                if quote.model_dump_json() not in quote_keys:
                    existing.evidence.append(quote.model_copy(deep=True))
                    quote_keys.add(quote.model_dump_json())
                    changed = True
            if evidence and existing.evidence_status != "supported":
                existing.evidence_status = "supported"
                changed = True
    return recovered if changed else cv
