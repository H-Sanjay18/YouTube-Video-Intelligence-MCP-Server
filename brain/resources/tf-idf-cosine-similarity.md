---
type: distilled
author: BT2024072
created: 2026-11-22
tags: [similarity, algorithms]
requirements: [FR-001, FR-002, NFR-001]
source: https://nlp.stanford.edu/IR-book/html/htmledition/tf-idf-weighting-1.html
---

# TF-IDF and cosine similarity

## Source

- Manning, Raghavan, Schütze, *Introduction to Information Retrieval*, ch. 6 (tf-idf weighting,
  vector space model).
- scikit-learn docs, `TfidfVectorizer` (smoothed idf formula).

## Summary

- **TF (term frequency)**: how often a word appears in a document, divided by document length.
- **IDF (inverse document frequency)**: `ln((1 + N) / (1 + df)) + 1` – words found in many
  documents (like "python" in a Python catalog) get a low weight; rare, specific words get more.
- A document becomes a vector `{word: tf × idf}`.
- **Cosine similarity** = dot product / (length × length). 1 = same direction, 0 = nothing shared.
  It ignores document length, so a long description doesn't win just by being long.

## Implications

- FR-001: each video → words from title (×2), tags (×2) and first 60 description words.
  `score = 0.75·cosine + 0.15·same_category + 0.10·duration_closeness` (ADR-0002).
- FR-002: each channel → its description plus titles/tags of up to 10 recent uploads.
- Explanations come for free: the shared terms with the biggest contribution.
- Pure Python, no numpy/sklearn needed → simple to explain in the viva; 200 candidates rank in a
  few milliseconds (NFR-001, `tests/perf/test_ranking_perf.py`).

## Limits

- Bag of words: no synonyms ("ML" vs "machine learning") and no word order.
- Quality depends on creators' metadata; videos with no tags rely on title/description only.

## Links

- [[index]] lists the vault’s active notes and unsorted inbox entries.