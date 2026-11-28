"""TQ-001: FR-003 recommendations."""

import pytest

from ytmcp.errors import InvalidInputError
from ytmcp.services.recommend import RecommendationService

LIKED = {"pyAcadem002", "pyFastLn002", "mlSimple001", "mlSimple002", "mathMaya001", "dsaCodes005",
         "cookQuik001", "gameplay002"}
IN_PLAYLISTS = {"pyAcadem001", "pyAcadem003", "dsaCodes002", "mlSimple003", "mathMaya004", "mlSimple004"}


def test_recommendations_are_ranked_explained_and_new(provider):
    result = RecommendationService(provider).recommend(k=8)
    ids = [r["video"]["id"] for r in result["results"]]
    scores = [r["score"] for r in result["results"]]
    assert 0 < len(ids) <= 8
    assert not set(ids) & (LIKED | IN_PLAYLISTS)  # never recommend what the user already has
    assert scores == sorted(scores, reverse=True)
    assert all(r["contributing_signals"] for r in result["results"])
    assert result["coverage"] == {"liked_videos": 8, "subscriptions": 4, "playlist_items": 6}


def test_subscription_signal_is_named(provider):
    result = RecommendationService(provider).recommend(k=20)
    signals = " ".join(s for r in result["results"] for s in r["contributing_signals"])
    assert "subscribe" in signals


def test_cold_start_when_no_signals(make_provider):
    empty = make_provider(liked_video_ids=[], subscriptions=[], playlists=[])
    result = RecommendationService(empty).recommend(k=5)
    assert result["status"] == "cold_start"
    assert result["results"] == []
    assert "watch history" in result["summary"]


def test_sources_can_be_switched_off(provider):
    result = RecommendationService(provider).recommend(k=5, use_likes=False, use_playlists=False)
    assert result["coverage"]["liked_videos"] == 0
    assert result["coverage"]["playlist_items"] == 0
    assert result["results"]  # subscriptions alone still produce candidates


def test_k_is_bounded(provider):
    with pytest.raises(InvalidInputError):
        RecommendationService(provider).recommend(k=21)
