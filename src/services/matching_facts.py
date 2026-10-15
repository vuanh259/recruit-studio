"""Small deterministic helpers for dated and qualified candidate evidence."""
from __future__ import annotations

import re
from datetime import date

from src.models.cv import Certification, WorkExperience


def date_month(value: str | None, *, start: bool, as_of: date) -> int | None:
    """Parse numeric dates conservatively; year-only dates give a lower bound."""
    if not value:
        return None
    value = value.strip()
    iso = re.fullmatch(r"(\d{4})[-/](\d{1,2})(?:-(\d{2}))?", value)
    local = re.fullmatch(r"(\d{1,2})/(\d{4})", value)
    if iso:
        year, month, day = int(iso[1]), int(iso[2]), int(iso[3] or 1)
    elif local:
        year, month, day = int(local[2]), int(local[1]), 1
    elif re.fullmatch(r"\d{4}", value):
        year, month, day = int(value), (12 if start else 1), 1
    else:
        return None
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
