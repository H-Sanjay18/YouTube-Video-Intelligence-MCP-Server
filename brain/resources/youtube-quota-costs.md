---
type: distilled
author: BT2024192
created: 2026-11-23
tags: [youtube-api, quota]
requirements: [NFR-008, NFR-010, TQ-006, CON-002]
source: https://developers.google.com/youtube/v3/determine_quota_cost
---

# YouTube Data API quota costs

## Source

- "Quota calculator", developers.google.com/youtube/v3/determine_quota_cost (checked 2026-11-07).
- Course YouTube brief section 5 (10,000 units/day, no extra Cloud projects).

## Summary

| Method | Units | We use it for |
|--------|-------|---------------|
| `videos.list` | 1 | video details, liked videos (`myRating=like`) |
| `channels.list` | 1 | channel by ID/handle, uploads playlist, own channel |
| `playlistItems.list` | 1 | channel uploads, items of the user's playlists |
| `subscriptions.list` | 1 | user subscriptions |
| `playlists.list` | 1 | user playlists |
| `search.list` | **100** | candidate videos/channels |
| `playlists.insert` | 50 | create playlist |
| `playlistItems.insert` | 50 | add a video |

- Default quota: **10,000 units per day** per Google Cloud project, reset at midnight Pacific time.
- Cost is charged per request even if it fails; retries cost again.

## Implications

- `search.list` dominates: one similar-videos run ≈ 100–102 units, so ~95 runs/day max.
- Creating a 20-video playlist costs 50 + 20×50 = **1,050 units**.
- `quota.py` reserves the **worst case** before a workflow starts (reads × 3 for two retries,
  writes × 1) and rejects it with **zero API calls** if it does not fit (NFR-010, TQ-006).
  Recorded in ADR-0004.
- The ledger lives in memory per server process; the Cloud console remains the source of truth,
  so budgets are conservative.

## Limits

- We cannot see other usage of the shared project from inside the server.

## Links

- [[provider-port-pattern]]
- [[youtube-search-no-related-endpoint]]
