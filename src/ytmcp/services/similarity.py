"""Similar videos (FR-001) and similar channels (FR-002) - see ADR-0002.

YouTube has no "related videos" endpoint, so we compute similarity ourselves:

    1. Turn each item's metadata into a bag of words (title and tags count double).
    2. Weight words with TF-IDF so rare, specific words matter more than common ones.
    3. Compare the seed with each candidate using cosine similarity.
    4. Videos only: blend in same-category and duration-closeness bonuses.

            score = 0.75 * text_cosine + 0.15 * same_category + 0.10 * duration_closeness
"""

from __future__ import annotations

import math
from collections import Counter

from ytmcp.errors import InsufficientMetadataError
from ytmcp.models import UNTRUSTED_NOTE, Channel, Video
from ytmcp.providers.base import YouTubeProvider
from ytmcp.text import tokenize
from ytmcp.validation import parse_channel_ref, parse_video_id, validate_int

WEIGHTS = {"text": 0.75, "category": 0.15, "duration": 0.10}
MAX_VIDEO_CANDIDATES = 50
MAX_CHANNEL_CANDIDATES = 10
CHANNEL_SAMPLE = 10  # uploads sampled per channel (bounded cost)

Vector = dict[str, float]


# ---- pure maths (unit-tested directly) ------------------------------------------------------
def build_tfidf(docs: list[list[str]]) -> list[Vector]:
    """TF-IDF vectors for a small corpus. idf = ln((1+N)/(1+df)) + 1 (smoothed)."""
    n_docs = len(docs)
    doc_freq: Counter[str] = Counter()
    for doc in docs:
        doc_freq.update(set(doc))
    vectors = []
    for doc in docs:
        counts = Counter(doc)
        length = len(doc) or 1
        vectors.append({
            term: (count / length) * (math.log((1 + n_docs) / (1 + doc_freq[term])) + 1)
            for term, count in counts.items()
        })
    return vectors


def cosine(a: Vector, b: Vector) -> float:
    dot = sum(a[t] * b[t] for t in a.keys() & b.keys())
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    return 0.0 if not norm_a or not norm_b else dot / (norm_a * norm_b)


def duration_closeness(a: int | None, b: int | None) -> float:
    """1.0 for equal lengths, towards 0 as they differ; 0 when either is unknown."""
    if not a or not b:
        return 0.0
    return min(a, b) / max(a, b)


def shared_terms(a: Vector, b: Vector, n: int = 5) -> list[str]:
    common = a.keys() & b.keys()
    return sorted(common, key=lambda t: (-(a[t] * b[t]), t))[:n]


def video_terms(video: Video) -> list[str]:
    title = tokenize(video.title)
    tags = tokenize(" ".join(video.tags))
    description = tokenize(video.description)[:60]
    return title * 2 + tags * 2 + description


def channel_terms(channel: Channel, uploads: list[Video]) -> list[str]:
    words = tokenize(channel.title) * 2 + tokenize(channel.description)
    for video in uploads:
        words += tokenize(video.title) + tokenize(" ".join(video.tags))
    return words


def search_query(terms: list[str], n: int = 4) -> str:
    return " ".join(term for term, _ in Counter(terms).most_common(n))


# ---- service --------------------------------------------------------------------------------
class SimilarityService:
    def __init__(self, provider: YouTubeProvider) -> None:
        self.provider = provider

    def similar_videos(self, video_ref: str, k: int = 10) -> dict:
        video_id = parse_video_id(video_ref)
        k = validate_int(k, "k", 1, 20)
        seed = self.provider.get_video(video_id)
        seed_terms = video_terms(seed)
        if not seed_terms:
            raise InsufficientMetadataError(f"Video {video_id} has no usable title, tags or description.")

        # Candidate generation: search with the seed's most frequent title/tag words.
        query = search_query(tokenize(seed.title) + tokenize(" ".join(seed.tags)))
        found = self.provider.search_videos(query or search_query(seed_terms),
                                            max_results=MAX_VIDEO_CANDIDATES)
        candidates = list({v.id: v for v in found if v.id != seed.id}.values())

        vectors = build_tfidf([seed_terms] + [video_terms(c) for c in candidates])
        seed_vec = vectors[0]
        results = []
        for cand, vec in zip(candidates, vectors[1:]):
            text = cosine(seed_vec, vec)
            same_cat = 1.0 if seed.category_id and cand.category_id == seed.category_id else 0.0
            dur = duration_closeness(seed.duration_seconds, cand.duration_seconds)
            score = WEIGHTS["text"] * text + WEIGHTS["category"] * same_cat + WEIGHTS["duration"] * dur
            if text <= 0:
                continue  # no shared words at all -> not similar
            reasons = [f"shared terms: {', '.join(shared_terms(seed_vec, vec))}"]
            if same_cat:
                reasons.append(f"same category ({seed.category_name})")
            if dur >= 0.8:
                reasons.append("similar length")
            results.append({"video": cand.to_dict(), "score": round(score, 4),
                            "explanation": "; ".join(reasons)})
        results.sort(key=lambda r: (-r["score"], r["video"]["id"]))
        results = results[:k]

        return {
            "seed": seed.to_dict(),
            "results": results,
            "method": "TF-IDF cosine (75%) + same category (15%) + duration closeness (10%)",
            "coverage": {"candidates_considered": len(candidates), "returned": len(results),
                         "requested": k},
            "untrusted_metadata_notice": UNTRUSTED_NOTE,
            "summary": f"Found {len(results)} videos similar to '{seed.to_dict()['title']}' "
                       f"from {len(candidates)} candidates.",
        }

    def similar_channels(self, channel_ref: str, k: int = 10) -> dict:
        kind, value = parse_channel_ref(channel_ref)
        k = validate_int(k, "k", 1, 20)
        seed = self.provider.get_channel(kind, value)
        seed_uploads = self.provider.list_channel_videos(seed.id, CHANNEL_SAMPLE)
        seed_terms = channel_terms(seed, seed_uploads)
        if not seed_terms:
            raise InsufficientMetadataError(f"Channel {seed.id} has no usable metadata.")

        found = self.provider.search_channels(search_query(seed_terms), MAX_CHANNEL_CANDIDATES + 1)
        candidates = [c for c in {c.id: c for c in found}.values() if c.id != seed.id]
        candidates = candidates[:MAX_CHANNEL_CANDIDATES]
        docs = [seed_terms] + [
            channel_terms(c, self.provider.list_channel_videos(c.id, CHANNEL_SAMPLE))
            for c in candidates
        ]
        vectors = build_tfidf(docs)
        results = []
        for cand, vec in zip(candidates, vectors[1:]):
            score = cosine(vectors[0], vec)
            if score <= 0:
                continue
            results.append({"channel": cand.to_dict(), "score": round(score, 4),
                            "explanation": f"shared terms: {', '.join(shared_terms(vectors[0], vec))}"})
        results.sort(key=lambda r: (-r["score"], r["channel"]["id"]))
        results = results[:k]

        coverage = {"candidates_considered": len(candidates), "returned": len(results),
                    "requested": k, "uploads_sampled_per_channel": CHANNEL_SAMPLE}
        if len(results) < k:
            coverage["note"] = "Fewer candidates than requested were available."
        return {
            "seed": seed.to_dict(),
            "results": results,
            "method": "TF-IDF cosine over channel description + sampled upload titles/tags",
            "coverage": coverage,
            "untrusted_metadata_notice": UNTRUSTED_NOTE,
            "summary": f"Found {len(results)} channels similar to '{seed.to_dict()['title']}'.",
        }
