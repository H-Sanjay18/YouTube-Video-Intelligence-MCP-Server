"""Personal recommendations (FR-003) - see ADR-0006.

YouTube gives us no watch history, only *signals*: liked videos, subscriptions
and playlist items. We turn them into a simple preference profile:

    term weight    = sum of signal weights of the videos that contain the word
                     (like = 3, playlist item = 2)
    channel weight = subscribed channels get a fixed bonus

Each candidate is scored by how much of the profile it matches, and every
result lists the signals that contributed - so recommendations are explainable.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from ytmcp.models import UNTRUSTED_NOTE, Video
from ytmcp.providers.base import YouTubeProvider
from ytmcp.text import tokenize
from ytmcp.validation import validate_int

SIGNAL_WEIGHTS = {"liked videos": 3.0, "playlists": 2.0}
TEXT_WEIGHT = 0.7
SUBSCRIPTION_WEIGHT = 0.3
PROFILE_TERMS = 15
TOP_SUBSCRIPTIONS = 3


def _video_words(video: Video) -> set[str]:
    return set(tokenize(f"{video.title} {' '.join(video.tags)}"))


class RecommendationService:
    def __init__(self, provider: YouTubeProvider) -> None:
        self.provider = provider

    def recommend(self, k: int = 10, use_likes: bool = True, use_subscriptions: bool = True,
                  use_playlists: bool = True) -> dict:
        k = validate_int(k, "k", 1, 20)
        likes = self.provider.list_liked_videos() if use_likes else []
        subs = self.provider.list_subscriptions() if use_subscriptions else []
        entries = self.provider.list_playlist_entries() if use_playlists else []
        coverage = {"liked_videos": len(likes), "subscriptions": len(subs),
                    "playlist_items": len(entries)}

        if not (likes or subs or entries):
            return {
                "status": "cold_start",
                "results": [],
                "coverage": coverage,
                "summary": "No liked videos, subscriptions or playlists are available, so there "
                           "is nothing to personalise from (we never assume watch history). "
                           "Give a topic or a seed video instead.",
            }

        # 1. Build the preference profile.
        term_weights: Counter[str] = Counter()
        term_sources: dict[str, set[str]] = defaultdict(set)
        for source, videos in (("liked videos", likes), ("playlists", [e.video for e in entries])):
            for video in videos:
                for word in _video_words(video):
                    term_weights[word] += SIGNAL_WEIGHTS[source]
                    term_sources[word].add(source)
        profile = dict(term_weights.most_common(PROFILE_TERMS))
        profile_total = sum(profile.values()) or 1.0
        subscribed = {s.channel.id: s.channel.title for s in subs}

        # 2. Gather candidates: a search with top profile words + recent uploads of subscriptions.
        candidates: list[Video] = []
        if profile:
            query = " ".join(list(profile)[:4])
            candidates += self.provider.search_videos(query, max_results=50)
        for channel_id in list(subscribed)[:TOP_SUBSCRIPTIONS]:
            candidates += self.provider.list_channel_videos(channel_id, 5)
        already_seen = {v.id for v in likes} | {e.video.id for e in entries}
        unique = {v.id: v for v in candidates if v.id not in already_seen}

        # 3. Score and explain.
        results = []
        for video in unique.values():
            matched = sorted(_video_words(video) & profile.keys(), key=lambda w: (-profile[w], w))
            text_score = min(1.0, sum(profile[w] for w in matched) / (profile_total * 0.5))
            sub_score = 1.0 if video.channel_id in subscribed else 0.0
            score = TEXT_WEIGHT * text_score + SUBSCRIPTION_WEIGHT * sub_score
            if score <= 0:
                continue
            signals = [f"matches '{w}' from your {' and '.join(sorted(term_sources[w]))}"
                       for w in matched[:3]]
            if sub_score:
                signals.append(f"from a channel you subscribe to ({subscribed[video.channel_id]})")
            results.append({"video": video.to_dict(), "score": round(score, 4),
                            "contributing_signals": signals})
        results.sort(key=lambda r: (-r["score"], r["video"]["id"]))
        results = results[:k]

        return {
            "results": results,
            "profile_terms": list(profile)[:10],
            "coverage": coverage,
            "method": "weighted term profile (likes x3, playlist items x2) + subscription bonus",
            "untrusted_metadata_notice": UNTRUSTED_NOTE,
            "summary": f"{len(results)} recommendations from {coverage['liked_videos']} likes, "
                       f"{coverage['subscriptions']} subscriptions and "
                       f"{coverage['playlist_items']} playlist items.",
        }
