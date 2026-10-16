"""Small deterministic helpers for dated and qualified candidate evidence."""
from __future__ import annotations

import re
from datetime import date

from src.models.cv import Certification, WorkExperience

_MONTHS = (
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
)
_MONTH_NUMBERS = {name: number for number, name in enumerate(_MONTHS, 1)}
_MONTH_NUMBERS.update({name[:3]: number for number, name in enumerate(_MONTHS, 1)})
_MONTH_NUMBERS["sept"] = 9
_NAMED_DATE_PATTERNS = (
    r"(?P<month>[a-z]+)\.?\s+(?:(?P<day>\d{1,2})(?:st|nd|rd|th)?,?\s+)?(?P<year>\d{4})",
    r"(?P<day>\d{1,2})(?:st|nd|rd|th)?\s+(?P<month>[a-z]+)\.?\s+(?P<year>\d{4})",
)
_SOURCE_DATE = (
    r"(?:\d{4}[-/.]\d{1,2}(?:[-/.]\d{1,2})?|(?:\d{1,2}[-/.])?\d{1,2}[-/.]\d{4}|"
    r"[A-Za-z]+\.?[ \t]+\d{4}|(?:tháng|thang)[ \t]+\d{1,2}[ \t]+(?:năm[ \t]+)?\d{4}|\d{4})"
)
_CURRENT_DATE = frozenset(("present", "current", "now", "hiện tại", "nay"))
_SOURCE_DATE_RANGE = re.compile(
    rf"(?<![\w/.-])(?P<start>{_SOURCE_DATE})[ \t]*(?:[-–—]|\bto\b|\bđến\b|\btới\b)[ \t]*"
    rf"(?P<end>{_SOURCE_DATE}|present|current|now|hiện tại|nay)(?![\w/.-])", re.IGNORECASE,
)


def _source_calendar_date(value: str) -> date | None:
    """Validate explicit calendar fields without rejecting future education/certificate dates."""
    parts = _date_parts(value.strip(), start=False)
    if parts is None or not 1900 <= parts[0] <= 2199:
        return None
    try:
        return date(*parts)
    except ValueError:
        return None


def source_date_ranges(text: str) -> list[tuple[int, int, str, str]]:
    """Locate valid, ordered date ranges; digit strings alone are not calendar evidence."""
    ranges = []
    for match in _SOURCE_DATE_RANGE.finditer(text):
        start, end = match["start"], match["end"]
        left = _source_calendar_date(start)
        right = date.today() if end.casefold() in _CURRENT_DATE else _source_calendar_date(end)
        if left is not None and right is not None and left <= right:
            ranges.append((match.start(), match.end(), start, end))
    return ranges


def _named_date_parts(value: str) -> tuple[int, int, int] | None:
    """Read explicit English month names without depending on the OS locale."""
    for pattern in _NAMED_DATE_PATTERNS:
        match = re.fullmatch(pattern, value, re.IGNORECASE)
        if match and (month := _MONTH_NUMBERS.get(match["month"].casefold())):
            return int(match["year"]), month, int(match["day"] or 1)
    match = re.fullmatch(
        r"(?:tháng|thang|t\.?)\s*(\d{1,2})(?:\s*(?:năm|nam)\s*|\s*[-/.]\s*|\s+)(\d{4})",
        value, re.IGNORECASE,
    )
    return (int(match[2]), int(match[1]), 1) if match else None


def _date_parts(value: str, *, start: bool) -> tuple[int, int, int] | None:
    """Parse bounded, whole date fields; full local numeric dates use day/month/year."""
    iso = re.fullmatch(r"(\d{4})([-/.])(\d{1,2})(?:\2(\d{1,2}))?", value)
    if iso:
        return int(iso[1]), int(iso[3]), int(iso[4] or 1)
    local = re.fullmatch(r"(?:(\d{1,2})([-/.]))?(\d{1,2})([-/.])(\d{4})", value)
    if local:
        if local[2] and local[2] != local[4]:
            return None
        return int(local[5]), int(local[3]), int(local[1] or 1)
    if re.fullmatch(r"\d{4}", value):
        return int(value), (12 if start else 1), 1
    return _named_date_parts(value)


def date_month(value: str | None, *, start: bool, as_of: date) -> int | None:
    """Read numeric/named dates conservatively; retain unknown and future-date guards."""
    if not value:
        return None
    parts = _date_parts(value.strip(), start=start)
    if parts is None:
        return None
    year, month, day = parts
    try:
        actual = date(year, month, day)
    except ValueError:
        return None
    if actual > as_of or year < 1900:
        return None
    return year * 12 + month - 1 + int(start and day > 1)


def timeline_years(entries: list[WorkExperience], *, as_of: date | None = None) -> float | None:
    """Union employment intervals; concurrent jobs do not multiply years."""
    as_of = as_of or date.today()
    intervals = []
    for item in entries:
        interval = employment_interval(item, as_of)
        if interval is not None:
            intervals.append(interval)
    if not intervals:
        return None
    months = 0
    left, right = sorted(intervals)[0]
    for start, end in sorted(intervals)[1:]:
        if start <= right:
            right = max(right, end)
        else:
            months += right - left
            left, right = start, end
    return round((months + right - left) / 12, 4)


def employment_interval(item: WorkExperience, as_of: date) -> tuple[int, int] | None:
    """Validated interval in whole months; open-ended means explicitly current only."""
    start = date_month(item.start_date, start=True, as_of=as_of)
    current = (item.end_date or "").strip().casefold() in {"present", "current", "now", "hiện tại", "nay"}
    end = (as_of.year * 12 + as_of.month - 1 if current or (item.is_current and not item.end_date)
           else date_month(item.end_date, start=False, as_of=as_of))
    return (start, end) if start is not None and end is not None and start <= end else None


def complete_timeline(entries: list[WorkExperience]) -> bool:
    """Partial or year-only dates give lower bounds, not a precise duration."""
    return bool(entries) and all(employment_interval(item, date.today()) is not None
        and not re.fullmatch(r"\d{4}", item.start_date or "")
        and not re.fullmatch(r"\d{4}", item.end_date or "") for item in entries)


def proficiency_rank(value: str | None) -> int | None:
    """Only explicit reviewed levels; no inference from a job title."""
    text = (value or "").casefold().strip()
    levels = ((4, ("expert", "chuyên gia")), (3, ("advanced", "proficient", "nâng cao", "thành thạo")),
              (2, ("intermediate", "trung cấp")), (1, ("beginner", "basic", "cơ bản", "familiar")))
    return next((rank for rank, names in levels if any(re.search(r"\b" + re.escape(name) + r"\b", text)
                                                      for name in names)), None)


def is_current_certificate(item: Certification, *, as_of: date | None = None) -> bool:
    """An explicitly expired certificate cannot prove a current requirement."""
    from src.services.text_normalizer import certificate_status_invalid

    if certificate_status_invalid(item.name):
        return False
    if not item.expiration_date:
        return True
    as_of = as_of or date.today()
    value = item.expiration_date.strip()
    try:
        if re.fullmatch(r"\d{4}", value):
            return int(value) >= as_of.year
        if re.fullmatch(r"\d{4}-\d{2}", value):
            return tuple(map(int, value.split("-"))) >= (as_of.year, as_of.month)
        return date.fromisoformat(value) >= as_of
    except ValueError:
        return False  # Unreadable expiry is not proof that the credential is current.


def affirmative_quote(text: str) -> bool:
    """Reject explicit denials; ambiguous prose remains for human verification."""
    return not bool(re.search(r"\b(?:no experience|no knowledge|do not know|don't know|never used|"
                              r"chưa biết|không biết|chưa có kinh nghiệm|không có kinh nghiệm)\b", text, re.I))
