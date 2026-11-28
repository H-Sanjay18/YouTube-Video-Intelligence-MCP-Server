"""An in-memory imitation of the googleapiclient `youtube` service object.

It serves the SAME synthetic catalog as FixtureProvider, but in the raw YouTube
API JSON shape. This lets LiveYouTubeProvider's parsing, retries, caching and
error mapping be tested offline (TQ-002, TQ-004, NFR-011) with no network.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

from ytmcp.providers.fixture import DATA_DIR
from ytmcp.text import tokenize


class FakeHttpError(Exception):
    """Looks like googleapiclient.errors.HttpError (has .resp.status and .content)."""

    def __init__(self, status: int, reason: str | None, extra: str = "") -> None:
        super().__init__(f"HTTP {status}")
        self.resp = SimpleNamespace(status=status)
        body = {"error": {"code": status, "message": extra, "errors": [{"reason": reason}]}}
        self.content = json.dumps(body).encode()


class _Request:
    def __init__(self, api: "FakeYouTubeAPI", key: tuple[str, str], kwargs: dict) -> None:
        self.api, self.key, self.kwargs = api, key, kwargs

    def execute(self, num_retries: int = 0) -> dict:
        self.api.executed.append((self.key, num_retries))
        if self.key in self.api.fail:
            raise self.api.fail[self.key]
        resource, method = self.key
        return getattr(self.api, f"_{resource}_{method}")(**self.kwargs)


class _Resource:
    def __init__(self, api: "FakeYouTubeAPI", name: str) -> None:
        self.api, self.name = api, name

    def list(self, **kwargs) -> _Request:
        return _Request(self.api, (self.name, "list"), kwargs)

    def insert(self, **kwargs) -> _Request:
        return _Request(self.api, (self.name, "insert"), kwargs)


class FakeYouTubeAPI:
    def __init__(self, fail: dict[tuple[str, str], Exception] | None = None) -> None:
        catalog = json.loads((DATA_DIR / "catalog.json").read_text(encoding="utf-8"))
        self.account = json.loads((DATA_DIR / "account.json").read_text(encoding="utf-8"))
        self.videos_by_id = {v["id"]: v for v in catalog["videos"]
                             if v.get("privacy", "public") == "public"}
        self.channels_by_id = {c["id"]: c for c in catalog["channels"]}
        self.fail = fail or {}
        self.executed: list[tuple[tuple[str, str], int]] = []
        self.created: dict[str, list[str]] = {}

    # resource accessors, like service.videos(), service.search() ...
    def videos(self): return _Resource(self, "videos")  # noqa: E704
    def search(self): return _Resource(self, "search")  # noqa: E704
    def channels(self): return _Resource(self, "channels")  # noqa: E704
    def playlists(self): return _Resource(self, "playlists")  # noqa: E704
    def playlistItems(self): return _Resource(self, "playlistItems")  # noqa: E704, N802
    def subscriptions(self): return _Resource(self, "subscriptions")  # noqa: E704

    # ---- helpers -----------------------------------------------------------------------
    def calls(self, resource: str, method: str = "list") -> int:
        return sum(1 for key, _ in self.executed if key == (resource, method))

    @staticmethod
    def _video_item(v: dict) -> dict:
        return {"id": v["id"],
                "snippet": {"title": v["title"], "description": v["description"],
                            "channelId": v["channel_id"], "channelTitle": v["channel_title"],
                            "tags": v["tags"], "categoryId": v["category_id"],
                            "defaultAudioLanguage": v["language"], "publishedAt": v["published_at"]},
                "contentDetails": {"duration": v["duration"]}}

    @staticmethod
    def _channel_item(c: dict) -> dict:
        return {"id": c["id"],
                "snippet": {"title": c["title"], "description": c["description"], "customUrl": c["handle"]},
                "contentDetails": {"relatedPlaylists": {"uploads": "UU" + c["id"][2:]}}}

    def _match(self, text: str, q: str) -> int:
        terms = set(tokenize(q))
        return sum(1 for w in tokenize(text) if w in terms)

    # ---- endpoints ---------------------------------------------------------------------
    def _videos_list(self, part, id=None, myRating=None, maxResults=5):  # noqa: A002, N803
        if myRating == "like":
            ids = self.account["liked_video_ids"][:maxResults]
        else:
            ids = id.split(",")
        return {"items": [self._video_item(self.videos_by_id[i]) for i in ids if i in self.videos_by_id]}

    def _search_list(self, part, q, type, maxResults=5, **_):  # noqa: A002, N803
        if type == "video":
            scored = sorted(((-self._match(f"{v['title']} {' '.join(v['tags'])} {v['description']}", q), i)
                             for i, v in self.videos_by_id.items()))
            return {"items": [{"id": {"videoId": i}} for s, i in scored if s < 0][:maxResults]}
        scored = sorted(((-self._match(f"{c['title']} {c['description']}", q), i)
                         for i, c in self.channels_by_id.items()))
        return {"items": [{"id": {"channelId": i}} for s, i in scored if s < 0][:maxResults]}

    def _channels_list(self, part, id=None, forHandle=None, mine=None):  # noqa: A002, N803
        if mine:
            return {"items": [{"id": self.account["account_id"]}]}
        if forHandle:
            found = [c for c in self.channels_by_id.values() if c["handle"].lower() == forHandle.lower()]
        else:
            found = [self.channels_by_id[i] for i in id.split(",") if i in self.channels_by_id]
        return {"items": [self._channel_item(c) for c in found]}

    def _playlistItems_list(self, part, playlistId, maxResults=5):  # noqa: N802, N803
        if playlistId.startswith("UU"):
            channel_id = "UC" + playlistId[2:]
            uploads = sorted((v for v in self.videos_by_id.values() if v["channel_id"] == channel_id),
                             key=lambda v: v["published_at"], reverse=True)
            items = [{"contentDetails": {"videoId": v["id"]}, "snippet": {}} for v in uploads]
        else:
            playlist = next(p for p in self.account["playlists"] if p["id"] == playlistId)
            items = [{"contentDetails": {"videoId": i["video_id"]}, "snippet": {"publishedAt": i["added_at"]}}
                     for i in playlist["items"]]
        return {"items": items[:maxResults]}

    def _subscriptions_list(self, part, mine, maxResults=5):  # noqa: N803
        items = []
        for sub in self.account["subscriptions"][:maxResults]:
            c = self.channels_by_id[sub["channel_id"]]
            items.append({"snippet": {"resourceId": {"channelId": c["id"]}, "title": c["title"],
                                      "description": c["description"], "publishedAt": sub["subscribed_at"]}})
        return {"items": items}

    def _playlists_list(self, part, mine, maxResults=5):  # noqa: N803
        return {"items": [{"id": p["id"], "snippet": {"title": p["title"]}}
                          for p in self.account["playlists"][:maxResults]]}

    def _playlists_insert(self, part, body):
        assert body["status"]["privacyStatus"] == "private"
        playlist_id = f"PLlive{len(self.created) + 1:04d}"
        self.created[playlist_id] = []
        return {"id": playlist_id}

    def _playlistItems_insert(self, part, body):  # noqa: N802
        snippet = body["snippet"]
        self.created[snippet["playlistId"]].append(snippet["resourceId"]["videoId"])
        return {"id": "item"}
