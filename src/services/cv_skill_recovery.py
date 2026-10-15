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
_GROUP_LABELS = frozenset(("tools", "tooling", "technologies", "frameworks", "libraries", "databases",
                           "languages", "platforms", "cong cu", "cong nghe", "co so du lieu"))


def _top_level_skill_items(value: str) -> list[str]:
    """Split list delimiters only outside balanced brackets; reject malformed or deep groups."""
    pairs = {"(": ")", "[": "]", "{": "}"}
    parts, stack, start = [], [], 0
    for index, char in enumerate(value):
        if char in pairs:
            stack.append(pairs[char])
            if len(stack) > 8:
                return []
        elif char in pairs.values():
            if not stack or stack.pop() != char:
                return []
        elif char in ",;|" and not stack:
            parts.append(value[start:index])
            start = index + 1
    return [] if stack else [part.strip() for part in [*parts, value[start:]] if part.strip()]


def _literal_skill_names(value: str, depth: int = 0) -> list[str]:
    """Expand explicitly named tools, not proficiency notes, wishes or inferred capabilities."""
    if depth > 8 or _NEGATION.search(normalize_term(value)):
        return []
    names = []
    for item in _top_level_skill_items(value):
        opening = re.search(r"[([{]", item)
        prefix = item[:opening.start()] if opening else item
        name = normalize_skill_name(prefix.strip(" \t*_•`").rstrip("."))
        key = canonical_term(normalize_skill_name(canonical_term(name)))
        if key in _KNOWN_NAMES:
            names.append(name)
        if opening and item[-1] in ")]}":
            if key in _KNOWN_NAMES | _GROUP_LABELS or not prefix.strip():
                names.extend(_literal_skill_names(item[opening.start() + 1:-1], depth + 1))
    return list(dict.fromkeys(names))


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
    names.extend(_literal_skill_names(body))
    return list(dict.fromkeys(names))


def explicit_skill_names(value: str) -> list[str]:
    """Return literal reviewed identities declared in an affirmative structured skill label."""
    return _declaration_names(value) if ":" in value else _literal_skill_names(value)


def _skill_declarations(cv: StructuredCV, source_text: str) -> list[tuple[list[str], list[SourceEvidence]]]:
    """Read only affirmative structured claims or labelled CV source lists, never a JD."""
    declarations: list[tuple[list[str], list[SourceEvidence]]] = []
    for skill in cv.skills:
        if skill.evidence_status != "rejected":
            names = explicit_skill_names(skill.name)
            if names:
                declarations.append((names, skill.evidence))
    for line in source_text.splitlines():
        names = _declaration_names(line)
        if names:
            declarations.append((names, [SourceEvidence(text=line.strip(), section="skills")]))
    return declarations


def _merge_recovered_skill(skill: CVSkill, name: str, evidence: list[SourceEvidence]) -> bool:
    """Repair a source-supported identity without altering its tenure or proficiency."""
    normalized = normalize_skill_name(name)
    changed = (normalize_skill_name(skill.name) != normalized or
               (skill.normalized_name is not None and normalize_skill_name(skill.normalized_name) != normalized))
    if changed:
        skill.name, skill.normalized_name = name, normalized
    quote_keys = {quote.model_dump_json() for quote in skill.evidence}
    for quote in evidence:
        key = quote.model_dump_json()
        if key not in quote_keys:
            skill.evidence.append(quote.model_copy(deep=True))
            quote_keys.add(key)
            changed = True
    if evidence and skill.evidence_status != "supported":
        skill.evidence_status = "supported"
        changed = True
    return changed


def recover_explicit_cv_skills(cv: StructuredCV, source_text: str = "") -> StructuredCV:
    """Recover literal CV claims and repair stored list fragments; preserve source and caller state."""
    if cv.security.status == "INJECTION":
        return cv
    declarations = _skill_declarations(cv, source_text)
    if not declarations:
        return cv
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
            changed = _merge_recovered_skill(existing, name, evidence) or changed
    if len(recovered.skills) > 512:
        raise ValueError("Expanded CV exceeds the skill count limit")
    return recovered if changed else cv
