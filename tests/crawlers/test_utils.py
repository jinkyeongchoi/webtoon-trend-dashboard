from datetime import date

import pytest

from crawlers._utils import (
    iso_week_label,
    previous_iso_week,
    week_date_range,
)


def test_iso_week_label_basic():
    # 2026-05-04 (Mon) is start of W19 — but the just-completed week is W18
    d = date(2026, 5, 4)
    assert iso_week_label(d) == "2026-W19"


def test_iso_week_label_padding():
    # Week 5 should be "W05", not "W5"
    d = date(2026, 2, 2)  # Monday in W6
    assert iso_week_label(d) == "2026-W06"


def test_previous_iso_week():
    assert previous_iso_week("2026-W18") == "2026-W17"
    # Year boundary
    assert previous_iso_week("2026-W01") == "2025-W52"


def test_week_date_range():
    start, end = week_date_range("2026-W18")
    # ISO W18 of 2026 = 2026-04-27 (Mon) ~ 2026-05-03 (Sun)
    assert start == date(2026, 4, 27)
    assert end == date(2026, 5, 3)


def test_week_date_range_invalid_format():
    with pytest.raises(ValueError):
        week_date_range("2026-18")  # missing W
