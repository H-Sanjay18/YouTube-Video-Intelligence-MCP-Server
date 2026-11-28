"""Engagement analysis (FR-004): a descriptive report over accessible signals.

Important honesty rules from the SRS:
  * This is NOT watch time - only likes, subscriptions and playlist items.
  * The API does not say *when* a video was liked, so likes are excluded from
    trends; we never substitute the video's publication date (DATA-002).
  * Periods are half-open UTC intervals [start, end).
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from ytmcp.errors import InvalidInputError
from ytmcp.models import Video
from ytmcp.providers.base import YouTubeProvider

DURATION_BUCKETS = [  # (label, min seconds inclusive, max seconds exclusive)
    ("short (< 4 min)", 0, 240),
    ("medium (4-20 min)", 240, 1200),
    ("long (>= 20 min)", 1200, None),
]
TOP_N = 5


def parse_utc(value: str) -> datetime:
    """Accept '2026-01-31' or a full ISO timestamp; always return an aware UTC datetime."""
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise InvalidInputError(f"'{str(value)[:30]}' is not a date like 2026-01-31.") from exc
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(
        timezone.utc)


def duration_bucket(seconds: int | None) -> str:
    if seconds is None:
        return "unknown"
    for label, low, high in DURATION_BUCKETS:
        if seconds >= low and (high is None or seconds < high):
            return label
    return "unknown"


def _period(start: str | None, end: str | None, name: str) -> tuple[datetime, datetime] | None:
    if not start and not end:
        return None
    if not (start and end):
        raise InvalidInputError(f"{name} needs both a start and an end date.")
    begin, finish = parse_utc(start), parse_utc(end)
    if begin >= finish:
        raise InvalidInputError(f"{name} start must be before its end.")
    return begin, finish


class AnalyticsService:
    def __init__(self, provider: YouTubeProvider) -> None:
        self.provider = provider

    def analyze(self, use_likes: bool = True, use_subscriptions: bool = True,
                use_playlists: bool = True, period_a: tuple[str | None, str | None] = (None, None),
                period_b: tuple[str | None, str | None] = (None, None)) -> dict:
        pa = _period(*period_a, name="Period A")
        pb = _period(*period_b, name="Period B")
        if bool(pa) != bool(pb):
            raise InvalidInputError("Give both Period A and Period B to compare, or neither.")

        likes = self.provider.list_liked_videos() if use_likes else []
        subs = self.provider.list_subscriptions() if use_subscriptions else []
        entries = self.provider.list_playlist_entries() if use_playlists else []

        videos: list[Video] = likes + [e.video for e in entries]
        events = [("subscriptions", s.subscribed_at) for s in subs if s.subscribed_at]
        events += [("playlists", e.added_at) for e in entries if e.added_at]
        dated = [(source, parse_utc(ts)) for source, ts in events]

        top_channels = Counter(v.channel_title or v.channel_id for v in videos).most_common(TOP_N)
        top_categories = Counter(v.category_name for v in videos).most_common(TOP_N)
        durations = Counter(duration_bucket(v.duration_seconds) for v in videos)

        trends: dict[str, dict[str, int]] = {}
        for source, when in sorted(dated, key=lambda item: item[1]):
            month = when.strftime("%Y-%m")
            trends.setdefault(month, {}).setdefault(source, 0)
            trends[month][source] += 1

        comparison = None
        if pa and pb:
            def count(period: tuple[datetime, datetime]) -> dict[str, int]:
                counter = Counter(src for src, when in dated if period[0] <= when < period[1])
                return {"subscriptions": counter["subscriptions"], "playlists": counter["playlists"]}

            a, b = count(pa), count(pb)
            comparison = {
                "period_a": {"start": pa[0].isoformat(), "end": pa[1].isoformat(), "counts": a},
                "period_b": {"start": pb[0].isoformat(), "end": pb[1].isoformat(), "counts": b},
                "change_b_minus_a": {key: b[key] - a[key] for key in a},
                "interval": "half-open [start, end), UTC",
            }

        unavailable = []
        if likes:
            unavailable.append(f"{len(likes)} liked videos have no like date (API limitation); "
                               "they are excluded from trends and comparisons.")
        undated = sum(1 for s in subs if not s.subscribed_at) + sum(
            1 for e in entries if not e.added_at)
        if undated:
            unavailable.append(f"{undated} subscription/playlist events have no date.")

        return {
            "denominator": {"videos_analysed": len(videos), "liked_videos": len(likes),
                            "playlist_items": len(entries), "subscriptions": len(subs),
                            "dated_events": len(dated)},
            "top_channels": [{"channel": name, "count": n} for name, n in top_channels],
            "top_categories": [{"category": name, "count": n} for name, n in top_categories],
            "duration_distribution": dict(durations),
            "monthly_trends_utc": trends,
            "comparison": comparison,
            "unavailable_dates": unavailable,
            "note": "Descriptive analysis of likes, subscriptions and playlists - not watch time.",
            "summary": self._summary(len(videos), top_channels, top_categories, durations),
        }

    @staticmethod
    def _summary(n_videos: int, channels, categories, durations: Counter) -> str:
        if not n_videos:
            return "No liked or playlist videos are available to analyse."
        favourite = channels[0][0] if channels else "n/a"
        category = categories[0][0] if categories else "n/a"
        bucket = durations.most_common(1)[0][0] if durations else "n/a"
        return (f"Across {n_videos} videos, the top channel is {favourite}, the top category is "
                f"{category}, and most videos are {bucket}.")
