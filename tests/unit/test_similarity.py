"""TQ-001: similarity scoring maths and the FR-001 / FR-002 service behaviour."""

import math

import pytest

from ytmcp.errors import InsufficientMetadataError, InvalidInputError, NotFoundError
from ytmcp.models import Video
from ytmcp.services.similarity import (
    SimilarityService,
    build_tfidf,
    cosine,
    duration_closeness,
    search_query,
    video_terms,
)


# ---- pure maths -----------------------------------------------------------------------------
def test_cosine_identical_and_orthogonal():
    assert cosine({"a": 1.0, "b": 2.0}, {"a": 1.0, "b": 2.0}) == pytest.approx(1.0)
    assert cosine({"a": 1.0}, {"b": 1.0}) == 0.0
    assert cosine({}, {"a": 1.0}) == 0.0


def test_tfidf_gives_rare_terms_more_weight():
    docs = [["python", "lists"], ["python", "loops"], ["python", "lists"]]
    vectors = build_tfidf(docs)
    assert vectors[1]["loops"] > vectors[1]["python"]  # 'loops' appears in 1 doc, 'python' in all
    assert math.isclose(vectors[0]["lists"], vectors[2]["lists"])


def test_duration_closeness():
    assert duration_closeness(600, 600) == 1.0
    assert duration_closeness(300, 600) == 0.5
    assert duration_closeness(None, 600) == 0.0


def test_title_and_tags_count_double():
    video = Video(id="aaaaaaaaaaa", title="Python", channel_id="c", tags=("loops",), description="x1")
    assert video_terms(video) == ["python", "python", "loops", "loops", "x1"]


def test_search_query_uses_most_common_terms():
    assert search_query(["a1", "b2", "a1", "c3", "a1", "b2"], 2) == "a1 b2"


# ---- FR-001 ---------------------------------------------------------------------------------
def test_similar_videos_ranked_distinct_and_exclude_seed(provider):
    result = SimilarityService(provider).similar_videos("pyAcadem002", k=5)
    ids = [r["video"]["id"] for r in result["results"]]
    scores = [r["score"] for r in result["results"]]
    assert 0 < len(ids) <= 5
    assert "pyAcadem002" not in ids
    assert len(ids) == len(set(ids))
    assert scores == sorted(scores, reverse=True)
    assert ids[0] == "pyFastLn002"  # the other list-comprehension video wins
    assert all(r["explanation"] for r in result["results"])


def test_similar_videos_accepts_urls(provider):
    result = SimilarityService(provider).similar_videos("https://youtu.be/mlSimple003", k=3)
    assert result["seed"]["id"] == "mlSimple003"


def test_seed_with_missing_tags_still_works(provider):
    """TQ-004 'missing tags': falls back to title/description."""
    result = SimilarityService(provider).similar_videos("pyFastLn005", k=5)
    assert result["seed"]["tags"] == []
    assert result["results"]


def test_similar_videos_errors(provider):
    service = SimilarityService(provider)
    with pytest.raises(InvalidInputError):
        service.similar_videos("not a video", k=5)
    with pytest.raises(InvalidInputError):
        service.similar_videos("pyAcadem002", k=0)
    with pytest.raises(NotFoundError):
        service.similar_videos("privVideo01", k=5)  # private video


def test_seed_without_any_metadata(provider, monkeypatch):
    empty = Video(id="emptyVideo1", title="", channel_id="c")
    monkeypatch.setattr(provider, "get_video", lambda _id: empty)
    with pytest.raises(InsufficientMetadataError):
        SimilarityService(provider).similar_videos("emptyVideo1", k=5)


# ---- FR-002 ---------------------------------------------------------------------------------
def test_similar_channels_by_handle(provider):
    result = SimilarityService(provider).similar_channels("@pythonacademy", k=3)
    ids = [r["channel"]["id"] for r in result["results"]]
    assert "UCPythonAcademy000000000" not in ids
    assert ids[0] == "UCLearnPythonFast0000000"
    assert len(ids) <= 3


def test_similar_channels_reports_coverage_when_few_candidates(provider):
    result = SimilarityService(provider).similar_channels("@lofibeatsstudio", k=20)
    assert result["coverage"]["returned"] < 20
    assert "note" in result["coverage"]


def test_unknown_channel(provider):
    with pytest.raises(NotFoundError):
        SimilarityService(provider).similar_channels("@doesnotexist", k=3)
