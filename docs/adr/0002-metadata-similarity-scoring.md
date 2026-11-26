# ADR-0002: Metadata similarity with TF-IDF cosine and weighted bonuses

- **Status:** Accepted
- **Date:** 2026-11-26
- **Author:** BT2024072 · **Reviewer:** BT2024209
- **Requirements:** FR-001, FR-002, NFR-001
- **Brain notes:** [[tf-idf-cosine-similarity]], [[youtube-search-no-related-endpoint]]

## Context

The API has no related-videos/channels endpoint, so we must rank similarity ourselves from objective
metadata. The method must be explainable (each result needs an explanation), fast (200 candidates
≤ 2 s), and simple enough to defend in a viva.

## Decision

- **Candidates:** one `search.list` using the seed's 4 most frequent title/tag words (≤ 50 results);
  for channels, `search.list type=channel` (≤ 10) plus 10 sampled uploads per channel.
- **Text representation:** title words ×2, tag words ×2, first 60 description words; lower-cased,
  stopwords removed (`ytmcp/text.py`).
- **Video score:** `0.75 × cosine(TF-IDF) + 0.15 × same category + 0.10 × duration closeness`,
  where duration closeness = shorter / longer. Candidates sharing no words are dropped.
- **Channel score:** cosine of TF-IDF vectors built from channel description + sampled uploads.
- **Explanation:** top shared terms by contribution, plus "same category" / "similar length".
- Implemented in pure Python (`services/similarity.py`), no numpy/scikit-learn.

## Alternatives considered

| Option | Why not |
|--------|---------|
| Sentence embeddings (e.g. sentence-transformers) | Heavy dependency, model download, harder to explain, not needed for metadata |
| Jaccard overlap of tags | Ignores term rarity; fails when tags are missing |
| scikit-learn `TfidfVectorizer` | Works, but a 20-line implementation is easier to explain and has no dependency |

## Consequences

- + Deterministic, explainable, fast (perf test records p95).
- − No synonym handling; quality depends on creator metadata. Documented as a limit.
