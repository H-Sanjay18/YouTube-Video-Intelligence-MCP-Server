"""The provider *port*: the only way services may reach YouTube (SE-6, NFR-011, ADR-0001).

Two implementations exist:
  * FixtureProvider     - offline, reads synthetic JSON (used by CI and for development)
  * LiveYouTubeProvider - real YouTube Data API v3 (used for the demo / scheduled live tests)

Both are checked by the same contract tests (tests/contract.py).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ytmcp.errors import NotFoundError
from ytmcp.models import Channel, PlaylistEntry, Subscription, Video
from ytmcp.quota import UNIT_COSTS


class YouTubeProvider(ABC):
    def __init__(self) -> None:
        self.units_used = 0  # quota units actually spent by this provider instance

    def _charge(self, method: str, times: int = 1) -> None:
        self.units_used += UNIT_COSTS[method] * times

    # ---- public metadata ---------------------------------------------------------------
    @abstractmethod
    def get_videos(self, video_ids: list[str]) -> list[Video]:
        """Return the videos that exist and are public, in the requested order."""

    def get_video(self, video_id: str) -> Video:
        videos = self.get_videos([video_id])
        if not videos:
            raise NotFoundError(f"Video {video_id} was not found (it may be private or deleted).")
        return videos[0]

    @abstractmethod
    def search_videos(self, query: str, max_results: int = 25,
                      language: str | None = None) -> list[Video]:
        """Keyword search; returns full Video objects (with durations)."""

    @abstractmethod
    def get_channel(self, kind: str, value: str) -> Channel:
        """kind is 'id' or 'handle'. Raises NotFoundError if the channel does not exist."""

    @abstractmethod
    def search_channels(self, query: str, max_results: int = 10) -> list[Channel]:
        ...

    @abstractmethod
    def list_channel_videos(self, channel_id: str, max_results: int = 10) -> list[Video]:
        """A bounded sample of a channel's most recent uploads."""

    # ---- authorised account ------------------------------------------------------------
    @abstractmethod
    def account_id(self) -> str:
        ...

    @abstractmethod
    def list_liked_videos(self, max_results: int = 50) -> list[Video]:
        ...

    @abstractmethod
    def list_subscriptions(self, max_results: int = 50) -> list[Subscription]:
        ...

    @abstractmethod
    def list_playlist_entries(self, max_results: int = 50) -> list[PlaylistEntry]:
        ...

    @abstractmethod
    def create_playlist(self, title: str, description: str) -> str:
        """Create a PRIVATE playlist and return its ID."""

    @abstractmethod
    def add_playlist_item(self, playlist_id: str, video_id: str) -> None:
        ...
