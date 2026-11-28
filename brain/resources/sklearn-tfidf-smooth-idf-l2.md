---
type: research
author: BT2024072
created: 2026-11-29
tags: [tfidf, scikit-learn, ranking, normalization]
requirements: [FR-001, FR-002, NFR-001]
source: https://scikit-learn.org/stable/modules/feature_extraction.html#tfidf-term-weighting
---

# scikit-learn smooth IDF and L2 normalization

## Source

- scikit-learn 1.9.1, "Tf-idf term weighting", accessed 2026-11-29.
- [scikit-learn TF-IDF term weighting](https://scikit-learn.org/stable/modules/feature_extraction.html#tfidf-term-weighting)

## Summary

- Frequent corpus terms carry limited discriminatory information and can dominate raw count features.
- TF-IDF re-weights counts so rarer terms can contribute more while common terms receive lower weight.
- With `TfidfTransformer(norm='l2', use_idf=True, smooth_idf=True, sublinear_tf=False)`, the score is
  `tf-idf(t, d) = tf(t, d) * idf(t)`.
- Smooth inverse document frequency is `idf(t) = log((1 + n) / (1 + df(t))) + 1`, where `n` is
  the document count and `df(t)` is the number of documents containing term `t`.
- The resulting vector is Euclidean-L2-normalized: `v_norm = v / sqrt(v_1^2 + ... + v_n^2)`.
- This weighting originated as an information-retrieval ranking scheme and is also used in
  classification and clustering.

## Implications

- FR-001: a ranking implementation can use scikit-learn-compatible smooth IDF and L2 normalization
  for document vectors, but its pure-Python implementation must match this formula exactly.
- FR-002: channel descriptions and recent-upload aggregations can use the same vector treatment,
  provided document and term-frequency counting remain consistent across the corpus.
- NFR-001: the formulas are simple enough for an in-memory implementation, which can preserve
  explainability and avoid unnecessary runtime dependencies.
- The existing `[[tf-idf-cosine-similarity]]` note can be extended or cross-checked against these
  precise defaults rather than duplicating its broader overview.

## Limits

- The provided text does not cover corpus construction, tokenization, stop words, or update behavior
  for out-of-corpus terms.
- It does not specify benchmark results, memory cost, or the trade-offs of `sublinear_tf=True`.
- L2 normalization does not remove bag-of-words limitations such as word-order and synonym handling.

## Links

- [[tf-idf-cosine-similarity]]
- [[youtube-mcp-project]]
