"""Provider contract (NFR-011): every YouTubeProvider implementation must pass these checks.

Used by tests/integration/test_fixture_contract.py (FixtureProvider) and
tests/integration/test_live_provider.py (LiveYouTubeProvider + fake API).
Both are built from the same synthetic catalog, so the expected IDs are shared.
"""

from __future__ import annotations

import pytest

from ytmcp.errors import NotFoundError
from ytmcp.models import Channel, PlaylistEntry, Subscription, Video
from ytmcp.providers.base import YouTubeProvider

KNOWN_VIDEO = "pyAcadem002"
PRIVATE_VIDEO = "privVideo01"
KNOWN_CHANNEL = "UCPythonAcademy000000000"
KNOWN_HANDLE = "@pythonacademy"


def check_get_video(p: YouTubeProvider) -> None:
    video = p.get_video(KNOWN_VIDEO)
    assert isinstance(video, Video)
    assert video.id == KNOWN_VIDEO
    assert video.duration_seconds == 15 * 60 + 10
    assert video.language == "en"


def check_missing_and_private_videos(p: YouTubeProvider) -> None:
    with pytest.raises(NotFoundError):
        p.get_video("doesNotExst")
    with pytest.raises(NotFoundError):
        p.get_video(PRIVATE_VIDEO)


def check_get_videos_keeps_order(p: YouTubeProvider) -> None:
    ids = ["mlSimple001", "pyAcadem001", "doesNotExst"]
    assert [v.id for v in p.get_videos(ids)] == ["mlSimple001", "pyAcadem001"]


def check_search_videos(p: YouTubeProvider) -> None:
    results = p.search_videos("python list comprehension", max_results=5)
    assert 0 < len(results) <= 5
    assert all(isinstance(v, Video) for v in results)


def check_channels(p: YouTubeProvider) -> None:
    by_id = p.get_channel("id", KNOWN_CHANNEL)
    by_handle = p.get_channel("handle", KNOWN_HANDLE)
    assert isinstance(by_id, Channel) and by_id.id == by_handle.id == KNOWN_CHANNEL
    with pytest.raises(NotFoundError):
        p.get_channel("handle", "@nobodyhere")
    uploads = p.list_channel_videos(KNOWN_CHANNEL, 3)
    assert 0 < len(uploads) <= 3 and all(v.channel_id == KNOWN_CHANNEL for v in uploads)
    assert all(isinstance(c, Channel) for c in p.search_channels("python", 5))


def check_account_signals(p: YouTubeProvider) -> None:
    assert isinstance(p.account_id(), str) and p.account_id()
    likes = p.list_liked_videos()
    subs = p.list_subscriptions()
    entries = p.list_playlist_entries()
    assert likes and all(isinstance(v, Video) for v in likes)
    assert subs and all(isinstance(s, Subscription) for s in subs)
    assert entries and all(isinstance(e, PlaylistEntry) for e in entries)
    assert all(s.subscribed_at for s in subs)


def check_playlist_writes(p: YouTubeProvider) -> None:
    playlist_id = p.create_playlist("Contract test", "created by contract test")
    assert playlist_id
    p.add_playlist_item(playlist_id, KNOWN_VIDEO)


def check_quota_is_charged(p: YouTubeProvider) -> None:
    before = p.units_used
    p.search_videos("python", max_results=3)
    assert p.units_used - before >= 100  # search.list costs 100 units


ALL_CHECKS = [
    check_get_video, check_missing_and_private_videos, check_get_videos_keeps_order,
    check_search_videos, check_channels, check_account_signals, check_playlist_writes,
    check_quota_is_charged,
]
