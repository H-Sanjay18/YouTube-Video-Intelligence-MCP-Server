"""ISO-8601 duration parsing (TQ-001). YouTube returns durations like 'PT1H2M3S'."""

from __future__ import annotations

import re

_ISO_DURATION_RE = re.compile(
    r"^P(?:(?P<days>\d+)D)?"
    r"(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
)


def parse_iso8601_duration(value: str | None) -> int | None:
    """Return the duration in whole seconds, or None when unknown or malformed.

    'P0D' (what YouTube reports for live streams) is treated as unknown, because
    a zero-length video cannot be scheduled into a playlist.
    """
    if not value or not isinstance(value, str):
        return None
    value = value.strip().upper()
    match = _ISO_DURATION_RE.match(value)
    if not match or value in {"P", "PT"} or value.endswith("T"):
        return None
    parts = {name: int(num or 0) for name, num in match.groupdict().items()}
    total = parts["days"] * 86400 + parts["hours"] * 3600 + parts["minutes"] * 60 + parts["seconds"]
    return total or None


def format_duration(seconds: int | None) -> str:
    """3723 -> '1:02:03', 125 -> '2:05', None -> 'unknown'."""
    if seconds is None:
        return "unknown"
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"
