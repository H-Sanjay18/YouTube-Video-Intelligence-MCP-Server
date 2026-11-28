"""TQ-001: FR-004 engagement analysis."""

import pytest

from ytmcp.errors import InvalidInputError
from ytmcp.services.analytics import AnalyticsService, duration_bucket, parse_utc


def test_report_has_top_lists_distribution_and_denominator(provider):
    report = AnalyticsService(provider).analyze()
    assert len(report["top_channels"]) <= 5
    assert len(report["top_categories"]) <= 5
    assert report["denominator"]["videos_analysed"] == 8 + 6
    assert sum(report["duration_distribution"].values()) == 14
    assert report["top_categories"][0]["category"] == "Education"


def test_likes_are_excluded_from_trends_and_reported_as_undated(provider):
    report = AnalyticsService(provider).analyze()
    assert report["denominator"]["dated_events"] == 4 + 6  # subscriptions + playlist items only
    assert any("no like date" in note for note in report["unavailable_dates"])
    assert "2026-01" in report["monthly_trends_utc"]


def test_period_comparison_uses_half_open_utc_intervals(make_provider):
    p = make_provider(subscriptions=[
        {"channel_id": "UCPythonAcademy000000000", "subscribed_at": "2025-12-31T23:59:59Z"},
        {"channel_id": "UCMLMadeSimple0000000000", "subscribed_at": "2026-01-01T00:00:00Z"},
    ], playlists=[])
    report = AnalyticsService(p).analyze(period_a=("2025-01-01", "2026-01-01"),
                                         period_b=("2026-01-01", "2027-01-01"))
    cmp = report["comparison"]
    assert cmp["period_a"]["counts"]["subscriptions"] == 1
    assert cmp["period_b"]["counts"]["subscriptions"] == 1  # boundary instant belongs to B only
    assert cmp["change_b_minus_a"]["subscriptions"] == 0


@pytest.mark.parametrize("a, b", [
    (("2026-02-01", "2026-01-01"), ("2026-01-01", "2026-03-01")),  # start after end
    (("2026-01-01", None), (None, None)),  # half a period
    (("2026-01-01", "2026-02-01"), (None, None)),  # only one period
    (("yesterday", "2026-02-01"), ("2026-01-01", "2026-03-01")),  # not a date
])
def test_invalid_periods_rejected(provider, a, b):
    with pytest.raises(InvalidInputError):
        AnalyticsService(provider).analyze(period_a=a, period_b=b)


@pytest.mark.parametrize("seconds, bucket", [(None, "unknown"), (0, "short (< 4 min)"),
                                             (239, "short (< 4 min)"), (240, "medium (4-20 min)"),
                                             (1199, "medium (4-20 min)"), (1200, "long (>= 20 min)")])
def test_duration_buckets(seconds, bucket):
    assert duration_bucket(seconds) == bucket


def test_parse_utc_normalises_timezones():
    assert parse_utc("2026-01-01").isoformat() == "2026-01-01T00:00:00+00:00"
    assert parse_utc("2026-01-01T05:30:00+05:30").isoformat() == "2026-01-01T00:00:00+00:00"


def test_empty_account(make_provider):
    report = AnalyticsService(make_provider(liked_video_ids=[], subscriptions=[], playlists=[])).analyze()
    assert report["denominator"]["videos_analysed"] == 0
    assert "No liked" in report["summary"]
