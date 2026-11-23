"""TQ-001: ISO-8601 duration parsing and formatting."""

import pytest

from ytmcp.durations import format_duration, parse_iso8601_duration


@pytest.mark.parametrize("value, expected", [
    ("PT15M10S", 910),
    ("PT1H2M3S", 3723),
    ("PT45S", 45),
    ("PT2H", 7200),
    ("P1DT1H", 90000),
    ("pt5m", 300),  # case-insensitive
])
def test_valid_durations(value, expected):
    assert parse_iso8601_duration(value) == expected


@pytest.mark.parametrize("value", [None, "", "P0D", "PT0S", "PT", "P", "P1DT", "15:00", "PT-5M", "abc"])
def test_unknown_or_malformed_durations_return_none(value):
    assert parse_iso8601_duration(value) is None


@pytest.mark.parametrize("seconds, text", [(None, "unknown"), (5, "0:05"), (125, "2:05"),
                                           (3723, "1:02:03")])
def test_format_duration(seconds, text):
    assert format_duration(seconds) == text
