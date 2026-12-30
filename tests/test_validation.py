from datetime import datetime

import pytest

from minxionghydrocast.validation import normalization
from minxionghydrocast.validation.normalization import (
    normalize_datetime,
    normalize_rainfall_mm,
    normalize_water_level,
)
from minxionghydrocast.validation.quality import validate_records


def test_normalize_datetime_uses_production_year_and_taipei_timezone():
    assert (
        normalize_datetime("07-05 09:20", production_time="2026-07-05 09:37")
        == "2026-07-05T09:20:00+08:00"
    )


@pytest.mark.parametrize(
    ("value", "production_time", "expected"),
    [
        ("12-31 23:50", "2027-01-01 00:05", "2026-12-31T23:50:00+08:00"),
        ("01-01 00:00", "2027-01-01 00:05", "2027-01-01T00:00:00+08:00"),
        ("01-01 00:00", "2026-12-31T16:05:00+00:00", "2027-01-01T00:00:00+08:00"),
        ("12-31 23:50", "2026-12-31 23:55", "2026-12-31T23:50:00+08:00"),
        ("01-01 00:00", "2026-12-31 23:59", "2027-01-01T00:00:00+08:00"),
        ("12-31 23:50:30", "2027-01-01 00:05", "2026-12-31T23:50:30+08:00"),
        ("02-29 23:50", "2028-03-01 00:05", "2028-02-29T23:50:00+08:00"),
        ("02-29 10:00", "2027-03-01 00:05", ""),
        ("02-29 10:00", "2028-02-29 10:05", "2028-02-29T10:00:00+08:00"),
        ("01-01 12:00", "2026-12-31 13:00", "2026-01-01T12:00:00+08:00"),
        ("07-05 09:20", "2025/07/05 09:37", "2025-07-05T09:20:00+08:00"),
    ],
)
def test_normalize_datetime_across_new_year(value, production_time, expected):
    assert normalize_datetime(value, production_time=production_time) == expected


def test_normalize_datetime_across_new_year_without_production_time(monkeypatch):
    class NewYear(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2027, 1, 1, 0, 5, tzinfo=tz)

    monkeypatch.setattr(normalization, "datetime", NewYear)

    assert normalize_datetime("12-31 23:50") == "2026-12-31T23:50:00+08:00"


def test_normalize_numeric_fields():
    assert normalize_rainfall_mm("12.5") == "12.5"
    assert normalize_water_level("3 公分") == ("3", "cm")
    assert normalize_water_level("--") == ("", "")


def test_validate_records_rejects_demo_in_production_mode():
    report = validate_records(
        [{"資料模式": "demo", "name": "sample"}],
        required_fields={"資料模式", "name"},
        allow_demo=False,
    )

    assert not report.ok
    assert report.errors == ["row 1: demo record cannot be used as production data"]


def test_validate_records_checks_required_non_empty_fields():
    report = validate_records(
        [{"資料模式": "live", "name": ""}],
        required_fields={"資料模式", "name"},
        required_non_empty={"name"},
        allow_demo=False,
    )

    assert not report.ok
    assert report.errors == ["row 1: empty name"]
