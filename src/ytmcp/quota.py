"""Quota guard (NFR-010, TQ-006).

Before a workflow touches the API we *reserve* its worst-case cost. If the
remaining daily budget is too small, the workflow is rejected with ZERO API calls.
After the workflow finishes, the reservation is released and the units the
provider actually spent are recorded.

Costs come from https://developers.google.com/youtube/v3/determine_quota_cost
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Iterator

from ytmcp.errors import QuotaExceededError

if TYPE_CHECKING:  # avoid a runtime import cycle
    from ytmcp.providers.base import YouTubeProvider

UNIT_COSTS: dict[str, int] = {
    "videos.list": 1,
    "channels.list": 1,
    "playlists.list": 1,
    "playlistItems.list": 1,
    "subscriptions.list": 1,
    "search.list": 100,
    "playlists.insert": 50,
    "playlistItems.insert": 50,
}

MAX_RETRIES = 2  # NFR-008: at most two retries for transient *read* failures


def is_write(method: str) -> bool:
    return method.endswith(".insert")


class QuotaLedger:
    def __init__(self, daily_limit: int = 10_000) -> None:
        self.daily_limit = daily_limit
        self.used = 0
        self.reserved = 0
        self.history: list[dict] = []

    @property
    def remaining(self) -> int:
        return self.daily_limit - self.used - self.reserved

    @staticmethod
    def estimate(calls: dict[str, int]) -> int:
        """Worst-case units: reads may be retried MAX_RETRIES times, writes never are."""
        unknown = set(calls) - set(UNIT_COSTS)
        if unknown:  # SRS: "unknown costs block execution"
            raise ValueError(f"Unknown API method(s) in quota estimate: {sorted(unknown)}")
        total = 0
        for method, count in calls.items():
            attempts = 1 if is_write(method) else 1 + MAX_RETRIES
            total += UNIT_COSTS[method] * count * attempts
        return total

    @contextmanager
    def reserve(self, workflow: str, calls: dict[str, int],
                provider: "YouTubeProvider") -> Iterator[int]:
        cost = self.estimate(calls)
        if cost > self.remaining:
            raise QuotaExceededError(
                f"'{workflow}' may need up to {cost} quota units but only {self.remaining} remain.",
                details={"workflow": workflow, "required": cost, "remaining": self.remaining},
            )
        self.reserved += cost
        start = provider.units_used
        try:
            yield cost
        finally:
            spent = provider.units_used - start
            self.reserved -= cost
            self.used += spent
            self.history.append({"workflow": workflow, "reserved": cost, "spent": spent})

    def status(self) -> dict:
        return {
            "daily_limit": self.daily_limit,
            "used": self.used,
            "reserved": self.reserved,
            "remaining": self.remaining,
            "resets": "Daily at midnight Pacific time (tracked per server process only).",
            "recent": self.history[-10:],
        }
