"""Live provider: the official YouTube Data API v3 (CON-001). Never used in CI (TQ-005).

* 10-second timeout per attempt; reads retried at most twice; writes never retried (NFR-008).
* API errors are mapped to typed errors without copying the raw body (NFR-009).
* Video metadata is cached for at most 24 hours (DATA-001).
* The google client is created lazily, so the server starts even when not logged in;
  tools then return AUTH_REQUIRED (fail closed, NFR-004).
"""

from __future__ import annotations

import json
import time
from typing import Any, Callable

from ytmcp.durations import parse_iso8601_duration
from ytmcp.errors import (
    AuthRequiredError,
    NotFoundError,
    ProviderError,
    YTMCPError,
    error_from_provider,
)
from ytmcp.models import Channel, PlaylistEntry, Subscription, Video
from ytmcp.providers.base import YouTubeProvider
from ytmcp.quota import MAX_RETRIES
from ytmcp.validation import normalize_language

CACHE_TTL_SECONDS = 24 * 3600
REQUEST_TIMEOUT_SECONDS = 10


def map_exception(exc: Exception) -> YTMCPError:
    """Turn googleapiclient / google-auth exceptions into typed errors."""
    if isinstance(exc, YTMCPError):
        return exc
    if type(exc).__name__ == "RefreshError":
        return AuthRequiredError("The YouTube authorisation expired or was revoked.")
    resp = getattr(exc, "resp", None)
    if resp is None:
        return ProviderError("Could not reach YouTube (network error or timeout).")
    status = int(getattr(resp, "status", 0) or 0)
    reason = None
    try:
        content = exc.content.decode() if isinstance(exc.content, bytes) else exc.content
        reason = json.loads(content)["error"]["errors"][0]["reason"]
    except Exception:  # noqa: BLE001 - malformed body: fall back to status code
        pass
    return error_from_provider(reason, status)


def video_from_api(item: dict) -> Video:
    snippet = item.get("snippet", {})
    details = item.get("contentDetails", {})
    return Video(
        id=item["id"],
        title=snippet.get("title", ""),
        channel_id=snippet.get("channelId", ""),
        channel_title=snippet.get("channelTitle", ""),
        description=snippet.get("description", ""),
        tags=tuple(snippet.get("tags", [])),
        category_id=snippet.get("categoryId"),
        duration_seconds=parse_iso8601_duration(details.get("duration")),
        language=normalize_language(snippet.get("defaultAudioLanguage")
                                    or snippet.get("defaultLanguage")),
        published_at=snippet.get("publishedAt"),
    )


def channel_from_api(item: dict) -> Channel:
    snippet = item.get("snippet", {})
    return Channel(id=item["id"], title=snippet.get("title", ""),
                   description=snippet.get("description", ""),
                   handle=snippet.get("customUrl"))


class LiveYouTubeProvider(YouTubeProvider):
    def __init__(self, service_factory: Callable[[], Any], clock: Callable[[], float] = time.time):
        super().__init__()
        self._service_factory = service_factory
        self._service = None
        self._clock = clock
        self._video_cache: dict[str, tuple[float, Video]] = {}
        self._uploads_cache: dict[str, str] = {}
        self._account_id: str | None = None

    # ---- construction ------------------------------------------------------------------
    @classmethod
    def from_settings(cls, settings) -> "LiveYouTubeProvider":
        def factory():
            import httplib2
            from google_auth_httplib2 import AuthorizedHttp
            from googleapiclient.discovery import build

            from ytmcp.auth import TokenStore, load_credentials

            creds = load_credentials(TokenStore(), settings.enable_writes)
            http = AuthorizedHttp(creds, http=httplib2.Http(timeout=REQUEST_TIMEOUT_SECONDS))
            return build("youtube", "v3", http=http, cache_discovery=False)

        return cls(factory)

    @property
    def yt(self):
        if self._service is None:
            self._service = self._service_factory()
        return self._service

    def _execute(self, method: str, request_builder: Callable[[], Any]) -> dict:
        """Charge quota, run the request, map errors. Writes are never retried."""
        retries = 0 if method.endswith(".insert") else MAX_RETRIES
        try:
            request = request_builder()
            self._charge(method)
            return request.execute(num_retries=retries)
        except Exception as exc:  # noqa: BLE001
            raise map_exception(exc) from None

    # ---- public metadata ---------------------------------------------------------------
    def get_videos(self, video_ids: list[str]) -> list[Video]:
        now = self._clock()
        missing = [i for i in dict.fromkeys(video_ids)
                   if i not in self._video_cache or self._video_cache[i][0] < now]
        for start in range(0, len(missing), 50):
            chunk = missing[start:start + 50]
            data = self._execute("videos.list", lambda c=chunk: self.yt.videos().list(
                part="snippet,contentDetails", id=",".join(c), maxResults=50))
            for item in data.get("items", []):
                self._video_cache[item["id"]] = (now + CACHE_TTL_SECONDS, video_from_api(item))
        return [self._video_cache[i][1] for i in video_ids if i in self._video_cache]

    def search_videos(self, query: str, max_results: int = 25,
                      language: str | None = None) -> list[Video]:
        params = {"part": "id", "q": query, "type": "video", "safeSearch": "moderate",
                  "maxResults": min(50, max_results)}
        if language:
            params["relevanceLanguage"] = language
        data = self._execute("search.list", lambda: self.yt.search().list(**params))
        ids = [i["id"]["videoId"] for i in data.get("items", []) if "videoId" in i.get("id", {})]
        return self.get_videos(ids) if ids else []

    def get_channel(self, kind: str, value: str) -> Channel:
        key = {"id": value} if kind == "id" else {"forHandle": value}
        data = self._execute("channels.list", lambda: self.yt.channels().list(
            part="snippet,contentDetails", **key))
        items = data.get("items", [])
        if not items:
            raise NotFoundError(f"Channel {value} was not found.")
        uploads = items[0].get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
        if uploads:
            self._uploads_cache[items[0]["id"]] = uploads
        return channel_from_api(items[0])

    def search_channels(self, query: str, max_results: int = 10) -> list[Channel]:
        data = self._execute("search.list", lambda: self.yt.search().list(
            part="id", q=query, type="channel", maxResults=min(50, max_results)))
        ids = [i["id"]["channelId"] for i in data.get("items", []) if "channelId" in i.get("id", {})]
        if not ids:
            return []
        details = self._execute("channels.list", lambda: self.yt.channels().list(
            part="snippet,contentDetails", id=",".join(ids)))
        for item in details.get("items", []):
            uploads = item.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
            if uploads:
                self._uploads_cache[item["id"]] = uploads
        return [channel_from_api(i) for i in details.get("items", [])]

    def list_channel_videos(self, channel_id: str, max_results: int = 10) -> list[Video]:
        if channel_id not in self._uploads_cache:
            self.get_channel("id", channel_id)
        uploads = self._uploads_cache.get(channel_id)
        if not uploads:
            return []
        data = self._execute("playlistItems.list", lambda: self.yt.playlistItems().list(
            part="contentDetails", playlistId=uploads, maxResults=min(50, max_results)))
        ids = [i["contentDetails"]["videoId"] for i in data.get("items", [])]
        return self.get_videos(ids) if ids else []

    # ---- authorised account ------------------------------------------------------------
    def account_id(self) -> str:
        if self._account_id is None:
            data = self._execute("channels.list", lambda: self.yt.channels().list(
                part="id", mine=True))
            items = data.get("items", [])
            self._account_id = items[0]["id"] if items else "account-without-channel"
        return self._account_id

    def list_liked_videos(self, max_results: int = 50) -> list[Video]:
        data = self._execute("videos.list", lambda: self.yt.videos().list(
            part="snippet,contentDetails", myRating="like", maxResults=min(50, max_results)))
        return [video_from_api(i) for i in data.get("items", [])]

    def list_subscriptions(self, max_results: int = 50) -> list[Subscription]:
        data = self._execute("subscriptions.list", lambda: self.yt.subscriptions().list(
            part="snippet", mine=True, maxResults=min(50, max_results)))
        result = []
        for item in data.get("items", []):
            sn = item.get("snippet", {})
            channel = Channel(id=sn.get("resourceId", {}).get("channelId", ""),
                              title=sn.get("title", ""), description=sn.get("description", ""))
            result.append(Subscription(channel=channel, subscribed_at=sn.get("publishedAt")))
        return result

    def list_playlist_entries(self, max_results: int = 50) -> list[PlaylistEntry]:
        playlists = self._execute("playlists.list", lambda: self.yt.playlists().list(
            part="snippet", mine=True, maxResults=10)).get("items", [])
        raw_entries: list[tuple[str, str, str, str | None]] = []
        for pl in playlists:
            if len(raw_entries) >= max_results:
                break
            data = self._execute("playlistItems.list", lambda p=pl: self.yt.playlistItems().list(
                part="snippet,contentDetails", playlistId=p["id"], maxResults=50))
            for item in data.get("items", []):
                raw_entries.append((pl["id"], pl.get("snippet", {}).get("title", ""),
                                    item["contentDetails"]["videoId"],
                                    item.get("snippet", {}).get("publishedAt")))
        raw_entries = raw_entries[:max_results]
        videos = {v.id: v for v in self.get_videos([e[2] for e in raw_entries])} if raw_entries else {}
        return [PlaylistEntry(pid, title, videos[vid], added)
                for pid, title, vid, added in raw_entries if vid in videos]

    def create_playlist(self, title: str, description: str) -> str:
        body = {"snippet": {"title": title, "description": description},
                "status": {"privacyStatus": "private"}}
        data = self._execute("playlists.insert", lambda: self.yt.playlists().insert(
            part="snippet,status", body=body))
        return data["id"]

    def add_playlist_item(self, playlist_id: str, video_id: str) -> None:
        body = {"snippet": {"playlistId": playlist_id,
                            "resourceId": {"kind": "youtube#video", "videoId": video_id}}}
        self._execute("playlistItems.insert", lambda: self.yt.playlistItems().insert(
            part="snippet", body=body))
