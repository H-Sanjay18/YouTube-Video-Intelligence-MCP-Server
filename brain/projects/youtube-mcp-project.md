---
type: project
author: BT2024192
created: 2026-11-22
tags: [hub]
---

# YouTube Video Intelligence MCP – project hub

Goal: an MCP server that lets an AI client find similar videos/channels, recommend and analyse from
the user's own signals, and build a constrained playlist that is created **only after explicit
confirmation** – using only objective metadata from the official YouTube Data API v3.

## Team and ownership

| Roll no | Part | Code | Skills | ADRs |
|---------|------|------|--------|------|
| BT2024192 | P1 Foundation, provider port, quota, CI/release | `config`, `text`, `errors`, `models`, `quota`, `tooling`, `providers/base+fixture`, fixture data | local-check | 0001, 0004 |
| BT2024072 | P2 Input parsing, similarity (FR-001/002), design docs, CI validators | `durations`, `validation`, `services/similarity`, `tools/similarity_tools`, `scripts/check_*` | brain-ingest | 0002, 0005 |
| BT2024001 | P3 Account data (FR-003/004), OAuth, live API, brain keeper | `services/recommend`, `services/analytics`, `tools/account_tools`, `auth`, `providers/youtube_api` | brain-refine | 0006 |
| BT2024209 | P4 Playlists (FR-005/006/007), MCP server, end-to-end tests | `services/playlist_rules`, `services/playlist`, `tools/playlist_tools`, `server`, system test harness | video-to-playlist, brain-query | 0003 |

## Stages

1. Requirements – SRS (done), brain set up, ≥ 10 research notes, AGENTS.md, repo + CI skeleton.
2. Design – `docs/architecture.md`, ADRs, brain-refine/brain-query, local-check v1.
3. Testing and CI – full suite in CI, video-to-playlist evaluated, defect log, stage reviews.
4. Review – live demo, skills run live, requirement walkthrough, release tag `v1.0.0`.

## Key notes

- Architecture: [[provider-port-pattern]], [[mcp-protocol-basics]]
- Algorithms: [[tf-idf-cosine-similarity]], [[greedy-playlist-filling]]
- API facts: [[youtube-quota-costs]], [[youtube-search-no-related-endpoint]], [[youtube-user-signals]]
- Safety: [[human-confirmation-pattern]], [[prompt-injection-tool-results]], [[youtube-oauth-testing-mode]]
- Process: [[team-workflow]], [[testing-strategy]], [[para-second-brain-method]]
