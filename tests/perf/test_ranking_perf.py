"""NFR-001: ranking 200 fixture candidates takes <= 2 s at p95 over 30 serial runs."""

import platform
import statistics
import time

import pytest

from ytmcp.models import Video
from ytmcp.services.similarity import build_tfidf, cosine, video_terms

WORDS = ("python list loop function class data model neural network matrix vector sorting tree graph "
         "hash queue stack learning regression gradient probability calculus algebra").split()


def make_candidates(n: int) -> list[Video]:
    return [
        Video(id=f"perf{i:07d}", title=" ".join(WORDS[(i + j) % len(WORDS)] for j in range(6)),
              channel_id=f"ch{i % 17}", tags=tuple(WORDS[(i * 3 + j) % len(WORDS)] for j in range(5)),
              description=" ".join(WORDS[(i * 7 + j) % len(WORDS)] for j in range(30)),
              duration_seconds=300 + i)
        for i in range(n)
    ]


@pytest.mark.perf
def test_rank_200_candidates_p95_under_2_seconds(record_property):
    seed = make_candidates(1)[0]
    candidates = make_candidates(200)
    timings = []
    for _ in range(30):
        start = time.perf_counter()
        vectors = build_tfidf([video_terms(seed)] + [video_terms(c) for c in candidates])
        ranked = sorted(((cosine(vectors[0], v), c.id) for v, c in zip(vectors[1:], candidates)),
                        reverse=True)
        timings.append(time.perf_counter() - start)
    p95 = statistics.quantiles(timings, n=20)[18]
    record_property("p95_seconds", round(p95, 4))
    record_property("machine", platform.platform())
    assert len(ranked) == 200
    assert p95 <= 2.0
