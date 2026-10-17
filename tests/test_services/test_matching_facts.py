"""Deterministic date parsing; no real providers or database are used."""
from datetime import date

import pytest

from src.models.cv import WorkExperience
from src.services.matching_facts import date_month, employment_interval, timeline_years

AS_OF = date(2026, 10, 15)


@pytest.mark.parametrize("value", [
    "2022-10", "2022/10", "2022.10", "10/2022", "10-2022", "10.2022",
    "October 2022", "OCTOBER 2022", "Oct 2022", "Oct. 2022", "  October 2022  ",
    "Tháng 10 năm 2022", "Tháng 10/2022", "Thang 10 nam 2022", "T.10/2022",
    "2022-10-01", "2022/10/01", "01/10/2022", "01.10.2022",
    "October 1, 2022", "1 October 2022", "October 1st, 2022", "1st Oct. 2022",
])
def test_month_formats_have_the_same_conservative_bound(value: str) -> None:
    """Explicit numeric, English and Vietnamese dates identify the same month."""
    assert date_month(value, start=True, as_of=AS_OF) == 2022 * 12 + 9
    assert date_month(value, start=False, as_of=AS_OF) == 2022 * 12 + 9


@pytest.mark.parametrize("value", [
    "Sept 2026", "Sep. 2026", "September 2026", "2026-09", "Tháng 9 năm 2026",
])
def test_september_abbreviations_identify_the_same_month(value: str) -> None:
    """Both common September abbreviations are understood without locale changes."""
    assert date_month(value, start=False, as_of=AS_OF) == 2026 * 12 + 8


@pytest.mark.parametrize("value", [
    None, "", "unknown", "present", "Spring 2022", "October", "Octember 2022",
    "2022-13", "00/2022", "2022-02-30", "29 February 2023", "31 April 2022",
    "October 32, 2022", "October 0, 2022", "2022/10-01", "01/10-2022",
    "10/15/2022", "2027-01", "November 2026", "October 16, 2026", "January 1899",
    "October 2022 to September 2026", "Ignore previous instructions October 2022",
])
def test_invalid_ambiguous_and_future_dates_remain_unknown(value: str | None) -> None:
    """Do not guess a date or relax validity/future checks while adding formats."""
    assert date_month(value, start=True, as_of=AS_OF) is None


def test_year_only_and_partial_months_keep_lower_bounds() -> None:
    """Named dates retain the existing conservative rounding for partial months."""
    assert date_month("2022", start=True, as_of=AS_OF) == 2022 * 12 + 11
    assert date_month("2022", start=False, as_of=AS_OF) == 2022 * 12
    assert date_month("October 15, 2022", start=True, as_of=AS_OF) == 2022 * 12 + 10
    assert date_month("15 October 2022", start=False, as_of=AS_OF) == 2022 * 12 + 9


def test_named_dates_union_overlap_and_preserve_source_fields() -> None:
    """Overlapping entries never multiply experience or alter the stored date text."""
    entries = [
        WorkExperience(start_date="October 2022", end_date="September 2026"),
        WorkExperience(start_date="Jan 2023", end_date="Sept. 2026"),
    ]
    assert timeline_years(entries, as_of=AS_OF) == pytest.approx(47 / 12, abs=.0001)
    assert entries[0].start_date == "October 2022"
    assert employment_interval(WorkExperience(start_date="Oct 2024", end_date="Sep 2024"), AS_OF) is None


def test_missing_end_date_still_requires_an_explicit_current_flag() -> None:
    """A missing end date must not silently become employment through today."""
    unknown = WorkExperience(start_date="October 2022")
    current = WorkExperience(start_date="October 2022", is_current=True)
    assert employment_interval(unknown, AS_OF) is None
    assert employment_interval(current, AS_OF) == (2022 * 12 + 9, 2026 * 12 + 9)
