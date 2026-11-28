"""TQ-008: read-only smoke tests against the REAL YouTube API.

Run ONLY by .github/workflows/live-api.yml (scheduled, fixed budget). Never in PR CI.
Budget per run: a few videos.list/channels.list calls (well under 300 units, zero search calls).
Uses a public, long-lived video and channel - no personal data is asserted or logged.
"""

import os

import pytest

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("YTMCP_LIVE") != "1", reason="live API tests disabled"),
]

PUBLIC_VIDEO = "jNQXAC9IVRw"  # "Me at the zoo", the first YouTube video (public, stable)
PUBLIC_CHANNEL_HANDLE = "@YouTube"


@pytest.fixture(scope="module")
def live_provider():
    from ytmcp.config import load_settings
    from ytmcp.providers.youtube_api import LiveYouTubeProvider

    return LiveYouTubeProvider.from_settings(load_settings())


def test_live_get_video(live_provider):
    video = live_provider.get_video(PUBLIC_VIDEO)
    assert video.id == PUBLIC_VIDEO
    assert video.duration_seconds and video.duration_seconds > 0


def test_live_get_channel_by_handle(live_provider):
    channel = live_provider.get_channel("handle", PUBLIC_CHANNEL_HANDLE)
    assert channel.id.startswith("UC")


def test_live_budget_respected(live_provider):
    assert live_provider.units_used <= 300
