---
type: research
author: BT2024001
created: 2026-11-23
tags: [youtube-api, analytics]
requirements: [FR-003, FR-004, DATA-002]
source: https://developers.google.com/youtube/v3/docs/videos/list
---

# Which user signals the YouTube API exposes

## Source

YouTube Data API documentation, accessed 2026-11-23:
[videos.list](https://developers.google.com/youtube/v3/docs/videos/list),
[subscriptions](https://developers.google.com/youtube/v3/docs/subscriptions),
[playlistItems](https://developers.google.com/youtube/v3/docs/playlistItems).

## Summary

- Request liked videos with `videos.list(myRating=like)` for the signed-in account.
- A returned video's publication date tells us when it was published. The response does not date the like.
- Use `subscriptions.list(mine=true)` to find subscriptions. Each subscription's `snippet.publishedAt` dates that subscription.
- Discover owned playlists with `playlists.list(mine=true)`, then call `playlistItems.list(playlistId=...)` for each playlist. An item's `snippet.publishedAt` dates the addition.
- Watch history is unavailable as a signal for this project.

## Implications

- FR-003 recommendations are built from these three signals only, and every result lists which
  signals contributed. No signals → explicit `cold_start` response, never "inferred history".
- FR-004 trends and period comparisons use subscription and playlist-add dates only. Likes are
  counted in top channels/categories but **excluded from trends**, and the report says so
  (`unavailable_dates`). We never substitute publish dates (DATA-002).
- Periods are half-open UTC intervals `[start, end)` so a boundary event is counted once.

## Limits

- Liked list is capped (we read up to 50) – the report states the denominator.

## Links

- [[youtube-oauth-testing-mode]]
- [[tf-idf-cosine-similarity]]
