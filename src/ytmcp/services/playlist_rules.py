"""Playlist constraint rules (FR-005) - pure functions, no I/O. See [[greedy-playlist-filling]].

    PlaylistConstraints  - validated topic / total time / per-video limit / language
    rejection_reason     - why one video breaks a constraint (or None)
    select_videos        - greedy fill: most relevant first, only if it still fits the budget
    compute_digest       - fingerprint of exactly what the user was shown (used by FR-006)
    analyse_playlist     - short summary shown after creation
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from dataclasses import dataclass

from ytmcp.durations import format_duration
from ytmcp.models import Video
from ytmcp.text import tokenize
from ytmcp.validation import validate_int, validate_language, validate_topic

MAX_ITEMS = 20  # SRS 4.5: at most 20 items per playlist
MAX_CANDIDATES = 200  # SRS 4.5: at most 200 candidates considered


@dataclass(frozen=True)
class PlaylistConstraints:
    topic: str
    total_seconds: int
    max_video_seconds: int
    language: str | None = None

    @classmethod
    def from_minutes(cls, topic: str, total_minutes: int, max_video_minutes: int,
                     language: str | None = None) -> "PlaylistConstraints":
        return cls(
            topic=validate_topic(topic),
            total_seconds=validate_int(total_minutes, "total_minutes", 1, 600) * 60,
            max_video_seconds=validate_int(max_video_minutes, "max_video_minutes", 1, 240) * 60,
            language=validate_language(language),
        )

    def to_dict(self) -> dict:
        return {"topic": self.topic, "total_minutes": self.total_seconds // 60,
                "max_video_minutes": self.max_video_seconds // 60, "language": self.language}


def topic_matches(video: Video, topic: str) -> bool:
    """Agreed metadata filter: at least half of the topic words appear in title/tags/description."""
    wanted = set(tokenize(topic))
    if not wanted:
        return True
    have = set(tokenize(f"{video.title} {' '.join(video.tags)} {video.description}"))
    return len(wanted & have) >= math.ceil(len(wanted) / 2)


def rejection_reason(video: Video, c: PlaylistConstraints) -> str | None:
    """Why a video cannot be used, or None if it satisfies every active constraint."""
    if video.duration_seconds is None:
        return "unknown duration"
    if video.duration_seconds > c.max_video_seconds:
        return "longer than the per-video limit"
    if c.language and video.language is None:
        return "unknown language"
    if c.language and video.language != c.language:
        return "different language"
    if not topic_matches(video, c.topic):
        return "does not match the topic"
    return None


def relevance(video: Video, topic: str) -> int:
    wanted = set(tokenize(topic))
    return 2 * len(wanted & set(tokenize(video.title))) + len(wanted & set(tokenize(" ".join(video.tags))))


def select_videos(candidates: list[Video], c: PlaylistConstraints) -> tuple[list[Video], Counter]:
    """Greedy fill: most relevant first, add a video only if it still fits the total budget."""
    rejected: Counter[str] = Counter()
    eligible: list[tuple[int, int, Video]] = []
    for order, video in enumerate(candidates):
        reason = rejection_reason(video, c)
        if reason:
            rejected[reason] += 1
        else:
            eligible.append((-relevance(video, c.topic), order, video))
    eligible.sort(key=lambda item: (item[0], item[1]))

    selected, total = [], 0
    for _, _, video in eligible:
        if len(selected) == MAX_ITEMS:
            break
        if total + video.duration_seconds <= c.total_seconds:
            selected.append(video)
            total += video.duration_seconds
        else:
            rejected["does not fit the remaining time budget"] += 1
    return selected, rejected


def compute_digest(account_id: str, constraints: PlaylistConstraints, video_ids: list[str]) -> str:
    """Fingerprint of exactly what the user saw. Changing any item changes the digest."""
    payload = json.dumps({"account": account_id, "constraints": constraints.to_dict(),
                          "items": video_ids}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def analyse_playlist(items: list[Video]) -> dict:
    """Short analysis shown after creation (video-to-playlist skill, step 5)."""
    durations = [v.duration_seconds or 0 for v in items]
    total = sum(durations)
    return {
        "videos": len(items),
        "total_duration": format_duration(total),
        "average_duration": format_duration(total // len(items)) if items else "0:00",
        "shortest": format_duration(min(durations)) if items else None,
        "longest": format_duration(max(durations)) if items else None,
        "channels": dict(Counter(v.channel_title for v in items).most_common()),
        "languages": dict(Counter(v.language or "unknown" for v in items)),
    }
