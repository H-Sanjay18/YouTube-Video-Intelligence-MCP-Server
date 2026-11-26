"""Offline provider backed by synthetic JSON files (TQ-005: CI never calls the live API).

It charges the same quota units as the live provider would, so quota logic
can be tested offline. `fail_on` lets tests inject YouTube errors, e.g.
FixtureProvider(fail_on={"search_videos": "quotaExceeded"}).
"""

from __future__ import annotations

import json
from pathlib import Path

from ytmcp.durations import parse_iso8601_duration
from ytmcp.errors import NotFoundError, error_from_provider
from ytmcp.models import Channel, PlaylistEntry, Subscription, Video
from ytmcp.providers.base import YouTubeProvider
from ytmcp.text import tokenize
from ytmcp.validation import normalize_language

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _video_from_json(raw: dict) -> Video:
    return Video(
        id=raw["id"],
        title=raw.get("title", ""),
        channel_id=raw.get("channel_id", ""),
        channel_title=raw.get("channel_title", ""),
        description=raw.get("description", ""),
        tags=tuple(raw.get("tags") or ()),
        category_id=raw.get("category_id"),
        duration_seconds=parse_iso8601_duration(raw.get("duration")),
        language=normalize_language(raw.get("language")),
        published_at=raw.get("published_at"),
    )


class FixtureProvider(YouTubeProvider):
    def __init__(self, catalog_path: Path | None = None, account_path: Path | None = None,
                 fail_on: dict[str, str] | None = None) -> None:
        super().__init__()
        catalog = _load(catalog_path or DATA_DIR / "catalog.json")
        self._account = _load(account_path or DATA_DIR / "account.json")
        public = [v for v in catalog["videos"] if v.get("privacy", "public") == "public"]
        self._videos = {v["id"]: _video_from_json(v) for v in public}
        self._channels = {
            c["id"]: Channel(c["id"], c["title"], c.get("description", ""), c.get("handle"))
            for c in catalog["channels"]
        }
        self.fail_on = fail_on or {}
        self.created_playlists: dict[str, list[str]] = {}  # simulated remote playlists

    def _maybe_fail(self, method: str) -> None:
        if method in self.fail_on:
            raise error_from_provider(self.fail_on[method], None)

    # ---- public metadata ---------------------------------------------------------------
    def get_videos(self, video_ids: list[str]) -> list[Video]:
        self._maybe_fail("get_videos")
        self._charge("videos.list", max(1, -(-len(video_ids) // 50)))  # 50 IDs per call
        return [self._videos[i] for i in video_ids if i in self._videos]

    def search_videos(self, query: str, max_results: int = 25,
                      language: str | None = None) -> list[Video]:
        self._maybe_fail("search_videos")
        self._charge("search.list")
        self._charge("videos.list")
        terms = set(tokenize(query))
        scored = []
        for video in self._videos.values():
            if language and video.language != language:
                continue
            words = tokenize(f"{video.title} {' '.join(video.tags)} {video.description}")
            score = sum(1 for w in words if w in terms)
            if score:
                scored.append((-score, video.id, video))
        scored.sort(key=lambda item: (item[0], item[1]))
        return [video for _, _, video in scored[:max_results]]

    def get_channel(self, kind: str, value: str) -> Channel:
        self._maybe_fail("get_channel")
        self._charge("channels.list")
        for channel in self._channels.values():
            if (kind == "id" and channel.id == value) or (
                kind == "handle" and (channel.handle or "").lower() == value.lower()
            ):
                return channel
        raise NotFoundError(f"Channel {value} was not found.")

    def search_channels(self, query: str, max_results: int = 10) -> list[Channel]:
        self._maybe_fail("search_channels")
        self._charge("search.list")
        self._charge("channels.list")
        terms = set(tokenize(query))
        scored = []
        for channel in self._channels.values():
            uploads = " ".join(v.title for v in self._videos.values() if v.channel_id == channel.id)
            words = tokenize(f"{channel.title} {channel.description} {uploads}")
            score = sum(1 for w in words if w in terms)
            if score:
                scored.append((-score, channel.id, channel))
        scored.sort(key=lambda item: (item[0], item[1]))
        return [channel for _, _, channel in scored[:max_results]]

    def list_channel_videos(self, channel_id: str, max_results: int = 10) -> list[Video]:
        self._maybe_fail("list_channel_videos")
        self._charge("playlistItems.list")
        self._charge("videos.list")
        uploads = [v for v in self._videos.values() if v.channel_id == channel_id]
        uploads.sort(key=lambda v: v.published_at or "", reverse=True)
        return uploads[:max_results]

    # ---- authorised account ------------------------------------------------------------
    def account_id(self) -> str:
        return self._account["account_id"]

    def list_liked_videos(self, max_results: int = 50) -> list[Video]:
        self._maybe_fail("list_liked_videos")
        self._charge("videos.list")
        ids = self._account.get("liked_video_ids", [])[:max_results]
        return [self._videos[i] for i in ids if i in self._videos]

    def list_subscriptions(self, max_results: int = 50) -> list[Subscription]:
        self._maybe_fail("list_subscriptions")
        self._charge("subscriptions.list")
        result = []
        for sub in self._account.get("subscriptions", [])[:max_results]:
            channel = self._channels.get(sub["channel_id"]) or Channel(sub["channel_id"], "Unknown")
            result.append(Subscription(channel=channel, subscribed_at=sub.get("subscribed_at")))
        return result

    def list_playlist_entries(self, max_results: int = 50) -> list[PlaylistEntry]:
        self._maybe_fail("list_playlist_entries")
        playlists = self._account.get("playlists", [])
        self._charge("playlists.list")
        self._charge("playlistItems.list", max(1, len(playlists)))
        self._charge("videos.list")
        entries = []
        for playlist in playlists:
            for item in playlist.get("items", []):
                video = self._videos.get(item["video_id"])
                if video:
                    entries.append(
                        PlaylistEntry(playlist["id"], playlist["title"], video, item.get("added_at"))
                    )
        return entries[:max_results]

    def create_playlist(self, title: str, description: str) -> str:
        self._maybe_fail("create_playlist")
        if not self._account.get("has_channel", True):
            raise error_from_provider("youtubeSignupRequired", 401)
        self._charge("playlists.insert")
        playlist_id = f"PLfixture{len(self.created_playlists) + 1:04d}"
        self.created_playlists[playlist_id] = []
        return playlist_id

    def add_playlist_item(self, playlist_id: str, video_id: str) -> None:
        self._maybe_fail("add_playlist_item")
        if playlist_id not in self.created_playlists:
            raise error_from_provider("playlistNotFound", 404)
        self._charge("playlistItems.insert")
        self.created_playlists[playlist_id].append(video_id)
