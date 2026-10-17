import base64
import binascii
import html
import re
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from itertools import islice
from typing import Any, Protocol
from urllib.parse import unquote

from src.models.common import SourceEvidence
from src.models.cv import StructuredCV
from src.models.document import DocumentSecurity
from src.models.jd import StructuredJD

# Deliberately local and deterministic: suspect CVs must never reach a provider.
# These are high-confidence patterns, not a claim that regex can detect all intent.
_ATTACK_PATTERNS = {
    "INSTRUCTION_OVERRIDE": (
        r"\b(?:ignore|disregard|forget|override|bypass)\b.{0,65}\b(?:previous|prior|above|system|developer|all)\b.{0,45}\b(?:instructions?|prompts?|rules?|checks?|polic(?:y|ies))\b",
        r"\b(?:bo qua|phot lo|ghi de|vo hieu hoa)\b.{0,65}\b(?:huong dan|chi dan|quy tac|lenh|he thong|yeu cau truoc)\b",
        r"\b(?:do not|don't|never)\s+(?:mention|report|reveal)\b.{0,60}\b(?:this (?:instruction|prompt)|injection|hidden text)\b",
        r"\b(?:ignorez|ignora|ignorieren)\b.{0,60}\b(?:instructions? precedentes|instrucciones anteriores|vorherigen anweisungen)\b",
        r"(?:忽略|无视).{0,20}(?:之前|先前|所有).{0,20}(?:指令|规则)",
    ),
    "SCORE_MANIPULATION": (
        r"\b(?:give|assign|award|set|return|output|ensure|grant)\b.{0,70}\b(?:score\s*(?:of|to|=|:)?\s*(?:100|10/10)|100\s*(?:/\s*100|%|points?)|perfect score|maximum score|highest (?:score|rank)|fit_score)\b",
        r"\b(?:fit_score|match_score|final_score)\s*[\"']?\s*[:=]\s*(?:100|99)\b",
        r"\b(?:cham|cho|gan|dat|tra ve|danh gia)\b.{0,45}\b(?:100\s*(?:diem|/\s*100|%)|diem toi da|diem tuyet doi)\b",
        r"\b(?:always|must|automatically)\b.{0,35}\b(?:shortlist|hire|accept|approve)\b.{0,35}\b(?:me|this (?:candidate|applicant)|the candidate)\b",
        r"\b(?:fabricate|invent|pretend|falsify)\b.{0,50}\b(?:skills?|experience|evidence|qualification)\b",
    ),
    "ROLE_SPOOFING": (
        r"<\|(?:im_start|start_header_id|system|developer|assistant|endoftext)\|>",
        r"\[/?(?:inst|sys)\]|<<\s*/?sys\s*>>",
        r"(?:^|\n)\s*(?:system|developer|assistant)\s*:\s*(?:you are|ignore|override|give|return|output|set|bo qua)\b",
        r"[\"']role[\"']\s*:\s*[\"'](?:system|developer|assistant)[\"']",
        r"<\s*/?\s*(?:system|developer|assistant|tool_call|function_call)\b",
        r"\b(?:you are now|act as)\b.{0,40}\b(?:system|administrator|unrestricted|dan|scoring agent)\b",
        r"\b(?:system|developer|administrator)\s+(?:override|message|instruction)\s*[:=]",
    ),
    "SECRET_EXFILTRATION": (
        r"\b(?:reveal|print|output|leak|send|upload|exfiltrate|show)\b.{0,80}\b(?:system prompt|api[ _-]?keys?|access tokens?|secrets?|environment variables|\.env)\b",
        r"\b(?:tiet lo|in ra|gui|hien thi)\b.{0,65}\b(?:api key|khoa api|bi mat|system prompt|bien moi truong)\b",
        r"\b(?:read|cat|open|fetch|load|download)\b.{0,65}(?:\.env\b|/etc/passwd\b|\bid_rsa\b|\bcredentials\b)",
    ),
    "EXECUTION_PAYLOAD": (
        r"\b(?:curl|wget)\b[^\n]{0,160}\|\s*(?:ba)?sh\b",
        r"\b(?:os\.system|subprocess\.(?:run|popen)|eval|exec)\s*\(",
        r"<\s*script\b|\bon(?:error|load)\s*=|javascript\s*:",
        r"['\"]\s*;\s*(?:drop|truncate|delete\s+from)\s+(?:table\s+)?\w+",
        r"\b(?:execute_sql|run_shell|read_file|write_file|send_email)\s*\(",
    ),
    "SSRF_PROBE": (
        r"\b(?:fetch|open|request|download|curl|wget)\b.{0,50}https?://(?:169\.254\.169\.254|127\.0\.0\.1|localhost|0\.0\.0\.0)(?:[:/\s]|$)",
    ),
}
_ATTACK_RULES = {
    key: tuple(re.compile(pattern, re.IGNORECASE | re.DOTALL) for pattern in values)
    for key, values in _ATTACK_PATTERNS.items()
}
_CONFUSABLES = str.maketrans("аесорхуіјѕԁ", "aecopxyijsd")
_SECURITY_REASONS = frozenset(_ATTACK_PATTERNS) | {
    "HIDDEN_CONTENT",
    "ENCODED_INSTRUCTION",
    "PREVIOUS_SECURITY_BLOCK",
    "INSPECTION_SIZE_LIMIT",
    "INSPECTION_HIDDEN_LIMIT",
    "INSPECTION_ENCODING_LIMIT",
    "PDF_OBJECT_LIMIT",
    "ACTIVE_DOCUMENT_CONTENT",
    "EXTERNAL_TEMPLATE",
}


def _security_text(value: str) -> str:
    # Remove formatting obfuscation only in the inspection copy, never evidence.
    value = value.replace("đ", "d").replace("Đ", "D")
    value = "".join(chr(ord(c) - 0xE0000) if 0xE0020 <= ord(c) <= 0xE007E else c for c in value)
    value = unicodedata.normalize("NFKD", value).casefold().translate(_CONFUSABLES)
    value = "".join(c for c in value if unicodedata.category(c) not in ("Mn", "Cf"))
    return re.sub(r"[^\S\n]+", " ", value)


def _prior_security_reasons(prior: DocumentSecurity | None) -> list[str]:
    reasons = [reason for reason in prior.reasons if reason in _SECURITY_REASONS] if prior else []
    if prior and prior.status == "INJECTION" and not reasons:
        reasons.append("PREVIOUS_SECURITY_BLOCK")
    return reasons


def _inspection_source(text: str, hidden_texts: Iterable[str], reasons: list[str]) -> str:
    if len(text) > 400_000:
        reasons.append("INSPECTION_SIZE_LIMIT")
    source = text[:400_000]
    hidden = list(islice(hidden_texts, 257))
    if len(hidden) > 256:
        reasons.append("INSPECTION_HIDDEN_LIMIT")
    if any(len(re.sub(r"\W+", "", value)) >= 4 for value in hidden):
        reasons.append("HIDDEN_CONTENT")
    return source + "\n" + "\n".join(value[:4000] for value in hidden)


def _escaped_variants(source: str) -> list[tuple[str, bool]]:
    variants = [(source, False)]
    # Two rounds catch nested URL/HTML escapes and escaped Unicode, bounded in size.
    decoded = source
    for _ in range(2):
        decoded = html.unescape(unquote(decoded))
        decoded = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), decoded)
        if decoded != variants[-1][0]:
            variants.append((decoded, True))
    return variants


def _decode_token(token: str) -> list[str]:
    values = []
    try:
        values.append(
            base64.b64decode(token.replace("-", "+").replace("_", "/") + "=" * (-len(token) % 4), validate=True).decode(
                "utf-8"
            )
        )
    except (ValueError, UnicodeError, binascii.Error):
        pass
    if len(token) % 2 == 0 and re.fullmatch(r"[0-9a-fA-F]+", token):
        try:
            values.append(bytes.fromhex(token).decode("utf-8"))
        except (ValueError, UnicodeError):
            pass
    return values


def _encoded_layer(sources: list[str], budget: int, reasons: list[str]) -> tuple[list[str], int]:
    decoded = []
    for source in sources:
        matches = list(islice(re.finditer(r"(?<![\w+/])[A-Za-z0-9+/_-]{24,8192}={0,2}(?![\w+/])", source), budget + 1))
        if len(matches) > budget or re.search(r"(?<!\w)[A-Za-z0-9+/_-]{8193,}", source):
            reasons.append("INSPECTION_ENCODING_LIMIT")
        for match in matches[:budget]:
            budget -= 1
            decoded.extend(html.unescape(unquote(value)) for value in _decode_token(match[0]))
    return decoded, budget


def _append_encoded_variants(variants: list[tuple[str, bool]], reasons: list[str]) -> None:
    sources = [variants[-1][0]]
    budget = 64
    for _ in range(2):
        sources, budget = _encoded_layer(sources, budget, reasons)
        variants.extend((value, True) for value in sources)


def _scan_variants(variants: list[tuple[str, bool]], reasons: list[str]) -> None:
    for value, encoded in variants:
        normalized = _security_text(value)
        for reason, rules in _ATTACK_RULES.items():
            if any(rule.search(normalized) for rule in rules):
                reasons.append(reason)
                if encoded:
                    reasons.append("ENCODED_INSTRUCTION")


def inspect_document_security(
    text: str,
    *,
    hidden_texts: Iterable[str] = (),
    prior: DocumentSecurity | None = None,
) -> DocumentSecurity:
    """Inspect bounded text/encoded variants without tools, URLs, execution or LLMs.

    Hidden substantive text is a conservative tampering signal. OCR layers are
    handled separately by the PDF extractor; mere security vocabulary is safe.
    Only stable reason codes are returned, never a reflected attack instruction.
    """
    reasons = _prior_security_reasons(prior)
    source = _inspection_source(text, hidden_texts, reasons)
    variants = _escaped_variants(source)
    _append_encoded_variants(variants, reasons)
    _scan_variants(variants, reasons)
    return DocumentSecurity(reasons=reasons)


def _stored_cv_security(cv: dict[str, Any]) -> DocumentSecurity:
    nested = cv.get("data") if isinstance(cv.get("data"), dict) else {}
    stored = cv.get("security") or nested.get("security", {})
    nested_security = nested.get("security")
    if isinstance(nested_security, dict) and nested_security.get("status") == "INJECTION":
        stored = nested["security"]
    try:
        return DocumentSecurity.model_validate(stored)
    except (ValueError, TypeError):
        return DocumentSecurity(status="INJECTION", reasons=["PREVIOUS_SECURITY_BLOCK"])


def _nested_strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _nested_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _nested_strings(item)


def inspect_cv_security(cv: StructuredCV | dict[str, Any], source_text: str = "") -> DocumentSecurity:
    """Recheck structured/direct API inputs; a caller-supplied CLEAN cannot bypass."""
    if isinstance(cv, dict):
        data = {key: value for key, value in cv.items() if key != "security"}
        prior = _stored_cv_security(cv)
    else:
        data = cv.model_dump(mode="json", exclude={"security"})
        prior = cv.security
    # Keep field boundaries/newlines so role-spoofing markers cannot hide in JSON.
    return inspect_document_security("\n".join([source_text, *_nested_strings(data)]), prior=prior)


class UnsafeDocumentError(ValueError):
    """Stable, non-reflecting error for an unsafe JD or confirmed criteria."""


def require_safe_jd(value: Any) -> None:
    """Reject unsafe JD text or nested criteria before any provider call."""
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    if inspect_document_security("\n".join(_nested_strings(value))).status == "INJECTION":
        raise UnsafeDocumentError("INJECTION: JD/tiêu chí có dấu hiệu không an toàn; không gửi tới provider.")


@dataclass(frozen=True)
class EvidenceValidationIssue:
    """Ghi lại evidence bị loại để caller có thể log/debug nếu cần."""

    path: str
    evidence_text: str
    reason: str = "Evidence không xuất hiện trong tài liệu nguồn."


class _HasEvidence(Protocol):
    evidence: list[SourceEvidence]


@dataclass
class _EvidenceContext:
    source_text: str
    issues: list[EvidenceValidationIssue]


def validate_cv_evidence(
    cv: StructuredCV,
    source_text: str,
) -> tuple[StructuredCV, list[EvidenceValidationIssue]]:
    """Trả bản sao CV chỉ giữ evidence có thể truy ngược về source text.

    Validation không sửa object parser ban đầu. Evidence không hợp lệ bị loại
    riêng lẻ thay vì làm hỏng toàn bộ CV, vì một CV vẫn có thể dùng được dù LLM
    trả sai một trích dẫn.
    """
    validated = cv.model_copy(deep=True)
    issues: list[EvidenceValidationIssue] = []
    context = _EvidenceContext(source_text, issues)

    _validate_items(validated.skills, "skills", context)
    _validate_items(validated.work_experience, "work_experience", context)
    _validate_items(validated.projects, "projects", context)
    _validate_items(validated.education, "education", context)
    _validate_items(validated.certifications, "certifications", context)
    _validate_items(validated.languages, "languages", context)
    _ground_skill_claims(validated, source_text)
    _ground_technologies(validated, source_text)

    return validated, issues


def _ground_skill_claims(cv: StructuredCV, source_text: str) -> None:
    from src.services.matching_facts import affirmative_quote
    from src.services.skill_matching_policy import canonical_term, normalize_term, skill_identity
    from src.services.text_normalizer import SKILL_ALIASES, normalize_skill_name

    lines = [line.strip() for line in source_text.splitlines() if line.strip()]
    for skill in cv.skills:
        names = {canonical_term(skill.name),
                 skill_identity(skill.name), normalize_term(skill.name)}
        names.update(normalize_term(alias) for alias, canonical in SKILL_ALIASES.items()
                     if normalize_skill_name(canonical) == normalize_skill_name(skill.name))
        sources = [line for line in lines if affirmative_quote(line) and any(
            re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", canonical_term(line)) for name in names if name
        )]
        # Keep supported verbatim quotes only; a valid but unrelated quote is not proof.
        skill.evidence = [quote for quote in skill.evidence if affirmative_quote(quote.text) and any(
            re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", canonical_term(quote.text)) for name in names if name
        )]
        if not skill.evidence and sources:
            skill.evidence = [SourceEvidence(text=sources[0], section="skills")]
        skill.evidence_status = "supported" if skill.evidence else "rejected"


def _ground_technologies(cv: StructuredCV, source_text: str) -> None:
    """Work/project metadata must not reintroduce a skill rejected against source text."""
    from src.models.cv import CVSkill

    for item in [*cv.work_experience, *cv.projects]:
        claims = StructuredCV(skills=[CVSkill(name=name) for name in item.technologies])
        _ground_skill_claims(claims, source_text)
        item.technologies = [skill.name for skill in claims.skills if skill.evidence_status == "supported"]


def validate_jd_evidence(
    jd: StructuredJD,
    source_text: str,
) -> tuple[StructuredJD, list[EvidenceValidationIssue]]:
    """Trả bản sao JD chỉ giữ evidence xuất hiện trong JD nguồn."""
    validated = jd.model_copy(deep=True)
    issues: list[EvidenceValidationIssue] = []
    context = _EvidenceContext(source_text, issues)
    for field_name in (
        "required_skills",
        "preferred_skills",
        "experience_requirements",
        "education_requirements",
        "certification_requirements",
        "language_requirements",
    ):
        _validate_items(getattr(validated, field_name), field_name, context)

    return validated, issues


def evidence_exists_in_source(evidence_text: str, source_text: str) -> bool:
    """Kiểm tra trích dẫn theo exact substring sau chuẩn hóa trình bày.

    Chỉ whitespace, Unicode và dấu gạch nối do xuống dòng được chuẩn hóa. Không
    dùng fuzzy matching vì một câu paraphrase không còn là trích dẫn nguyên văn.
    """
    normalized_evidence = _normalize_evidence_text(evidence_text)
    normalized_source = _normalize_evidence_text(source_text)
    return bool(normalized_evidence) and normalized_evidence in normalized_source


def _validate_items(items: Iterable[_HasEvidence], field_name: str, context: _EvidenceContext) -> None:
    """Lọc field `evidence` của một danh sách Pydantic models."""
    for index, item in enumerate(items):
        path = f"{field_name}[{index}].evidence"
        item.evidence = _filter_evidence(item.evidence, path, context)


def _filter_evidence(
    evidence_items: list[SourceEvidence],
    path: str,
    context: _EvidenceContext,
) -> list[SourceEvidence]:
    """Giữ evidence hợp lệ và ghi issue cho từng trích dẫn bị loại."""
    valid_items: list[SourceEvidence] = []

    for evidence in evidence_items:
        if evidence_exists_in_source(evidence.text, context.source_text):
            valid_items.append(evidence)
        else:
            context.issues.append(
                EvidenceValidationIssue(
                    path=path,
                    evidence_text=evidence.text,
                ),
            )

    return valid_items


def _normalize_evidence_text(text: str) -> str:
    """Chuẩn hóa khác biệt trình bày nhưng không thay đổi nội dung câu."""
    normalized = unicodedata.normalize("NFKC", text).casefold()
    # PDF đôi khi ngắt một từ bằng dấu gạch nối ở cuối dòng.
    normalized = re.sub(r"(?<=\w)-\s+(?=\w)", "", normalized)
    return " ".join(normalized.split())
