"""TQ-001: every playlist boundary rule (FR-005)."""

import pytest

from ytmcp.errors import InvalidInputError
from ytmcp.models import Video
from ytmcp.services.playlist_rules import (
    MAX_ITEMS,
    PlaylistConstraints,
    compute_digest,
    rejection_reason,
    select_videos,
    topic_matches,
)


def vid(n, seconds=600, language="en", title="python basics", tags=("python",)):
    return Video(id=f"vid{n:08d}", title=title, channel_id="c", channel_title="C", tags=tags,
                 duration_seconds=seconds, language=language)


C = PlaylistConstraints(topic="python", total_seconds=3600, max_video_seconds=1200, language="en")


def test_from_minutes_validates_and_converts():
    c = PlaylistConstraints.from_minutes("Python", 120, 20, "en-US")
    assert (c.total_seconds, c.max_video_seconds, c.language) == (7200, 1200, "en")
    for args in [("py", 0, 20), ("py", 601, 20), ("py", 60, 0), ("x", 60, 20), ("py", 60, 20, "??")]:
        with pytest.raises(InvalidInputError):
            PlaylistConstraints.from_minutes(*args)


@pytest.mark.parametrize("video, reason", [
    (vid(1, seconds=None), "unknown duration"),
    (vid(1, seconds=1201), "longer than the per-video limit"),
    (vid(1, language=None), "unknown language"),
    (vid(1, language="es"), "different language"),
    (vid(1, title="pasta recipe", tags=("cooking",)), "does not match the topic"),
    (vid(1, seconds=1200), None),  # exactly at the per-video limit is allowed
])
def test_rejection_reasons(video, reason):
    assert rejection_reason(video, C) == reason


def test_no_language_constraint_allows_unknown_language():
    c = PlaylistConstraints("python", 3600, 1200, language=None)
    assert rejection_reason(vid(1, language=None), c) is None


def test_topic_needs_half_the_words():
    video = vid(1, title="machine learning intro", tags=())
    assert topic_matches(video, "machine learning")
    assert topic_matches(video, "machine learning python")  # 2 of 3 words
    assert not topic_matches(vid(2, title="washing machine review", tags=()), "machine learning python")


def test_total_never_exceeds_budget_and_exact_fit_is_allowed():
    videos = [vid(i, seconds=900) for i in range(10)]  # 15 min each, budget 60 min
    selected, rejected = select_videos(videos, C)
    assert sum(v.duration_seconds for v in selected) == 3600  # exactly the budget
    assert len(selected) == 4
    assert rejected["does not fit the remaining time budget"] == 6


def test_greedy_skips_a_long_video_but_keeps_filling():
    videos = [vid(1, seconds=3000), vid(2, seconds=1200), vid(3, seconds=500)]
    c = PlaylistConstraints("python", 3600, 3600, "en")
    selected, _ = select_videos(videos, c)
    assert [v.id for v in selected] == ["vid00000001", "vid00000003"]  # 3000 + 500 <= 3600


def test_more_relevant_videos_are_chosen_first():
    weak = vid(1, title="intro", tags=("python",))
    strong = vid(2, title="python python course", tags=("python",))
    selected, _ = select_videos([weak, strong], C)
    assert selected[0].id == strong.id


def test_at_most_20_items():
    videos = [vid(i, seconds=60) for i in range(50)]
    c = PlaylistConstraints("python", 36000, 600, "en")
    assert len(select_videos(videos, c)[0]) == MAX_ITEMS


def test_digest_changes_when_anything_changes():
    base = compute_digest("acct", C, ["a", "b"])
    assert base == compute_digest("acct", C, ["a", "b"])
    assert base != compute_digest("acct", C, ["b", "a"])  # order matters
    assert base != compute_digest("other", C, ["a", "b"])
    assert base != compute_digest("acct", PlaylistConstraints("python", 3000, 1200, "en"), ["a", "b"])
