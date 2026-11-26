---
type: research
author: BT2024072
created: 2026-11-23
tags: [youtube-api]
requirements: [FR-001, FR-002, CON-001]
source: https://developers.google.com/youtube/v3/docs/search/list
---

# YouTube search.list and the missing "related videos" endpoint

## Source

- `search.list` reference, developers.google.com/youtube/v3/docs/search/list.
- YouTube Data API revision history: `relatedToVideoId` parameter deprecated (2023).
- Course YouTube brief, implementation note in section 2.

## Summary

- `search.list` returns only IDs and basic snippets; durations and tags need a follow-up
  `videos.list` call (batch up to 50 IDs per call).
- Useful parameters: `q`, `type=video|channel`, `maxResults` (≤ 50), `relevanceLanguage`,
  `safeSearch`.
- There is **no** related-videos or related-channels endpoint any more, and no watch history.
- `channels.list` accepts `forHandle=@name` to resolve handles; each channel has an
  `uploads` playlist in `contentDetails.relatedPlaylists`.

## Implications

- Candidate generation = one `search.list` with the seed's most frequent title/tag words, then
  re-rank with our own similarity ([[tf-idf-cosine-similarity]]).
- Channel similarity samples uploads through the uploads playlist (`playlistItems.list`, 1 unit),
  not through search (100 units).
- The fixture provider imitates keyword search so tests are realistic.

## Limits

- Search relevance is YouTube's own ranking; we only re-rank what it returns (max 50).

## Links

- [[youtube-quota-costs]]
