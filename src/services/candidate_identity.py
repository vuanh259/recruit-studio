"""Resolve names from source text only; filenames are deliberately not inputs."""
import re
import unicodedata

UNKNOWN_NAME = "Chưa xác định tên"
_LABEL = re.compile(r"^(?:họ\s*(?:và\s*)?tên|ho\s*(?:va\s*)?ten|full\s*name|candidate\s*name|name)\s*(?:[:：|]\s*|$)", re.I)
_CONTACT = re.compile(r"\s*(?:[|;\t]|(?:e-?mail|phone|mobile|điện thoại|sđt|address|địa chỉ)\s*[:：]).*$", re.I)
_NON_NAME = re.compile(
    r"\b(?:resume|curriculum|vitae|profile|engineer|developer|manager|senior|junior|"
    r"intern|specialist|analyst|designer|director|consultant|scientist|architect|"
    r"accountant|marketing|sales|recruiter|officer|executive|technician|skills|experience|"
    r"education|university|company|corporation|limited|contact|references|"
    r"summary|objective|recruitment|cv|email|phone)\b|"
    r"kỹ sư|lập trình|kinh nghiệm|học vấn|kỹ năng|công ty|thông tin|hồ sơ|"
    r"ứng tuyển|chuyên viên|giám đốc|nhân viên|chưa xác định", re.I,
)


def clean_name(value: str) -> str | None:
    value = " ".join(unicodedata.normalize("NFC", value).split()).strip(" |;:")
    if not 2 <= len(value) <= 100 or _NON_NAME.search(value):
        return None
    if not all(c.isalpha() or c in " '-’." for c in value):
        return None
    if not any(c.isalpha() for c in value) or len(value.split()) > 8:
        return None
    return value


def resolve_candidate_name(text: str, proposed: str | None = None) -> str | None:
    """Prefer explicit labels; accept AI proposals only when present in the CV.

    Unlabelled header inference is deliberately conservative: one plausible name
    beside contact details, before work/education/reference sections.
    """
    text = unicodedata.normalize("NFC", text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if re.match(r"^(?:references?|người tham chiếu|người tham khảo)\b", line, re.I):
            lines = lines[:i]
            break
    names = []
    for i, line in enumerate(lines):
        if re.match(r"^(?:references?|người tham chiếu|người tham khảo)\b", line, re.I):
            break
        match = _LABEL.match(line)
        if match:
            value = line[match.end():].strip().lstrip("|").strip()
            if not value and i + 1 < len(lines):
                value = lines[i + 1]
            name = clean_name(_CONTACT.sub("", value))
            if name and name.casefold() not in [n.casefold() for n in names]:
                names.append(name)
    if names:
        return names[0] if len(names) == 1 else None
    if proposed:
        name = clean_name(proposed)
        source = " ".join(" ".join(lines).split())
        if name and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", source, re.I):
            return name
    candidates = []
    for i, line in enumerate(lines[:8]):
        if re.match(r"^(?:experience|education|references?|skills|kinh nghiệm|học vấn|kỹ năng)\b", line, re.I):
            break
        name = clean_name(line)
        nearby = " ".join(lines[max(0, i - 1):i + 3])
        if (name and 2 <= len(name.split()) <= 6
                and all(word[0].isupper() for word in name.split())
                and re.search(r"@|(?:phone|mobile|điện thoại|sđt)\s*:", nearby, re.I)):
            candidates.append(name)
    unique = list(dict.fromkeys(candidates))
    return unique[0] if len(unique) == 1 else None


def injection_candidate_name(text: str, fallback: str | None = None) -> str:
    """Unverified display label only; never use it for identity matching."""
    name = resolve_candidate_name(text) or clean_name((fallback or "").removesuffix(" (INJECTION)"))
    return f"{name or UNKNOWN_NAME} (INJECTION)"
