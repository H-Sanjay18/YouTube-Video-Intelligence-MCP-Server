---
type: meeting
author: BT2024209
created: 2026-11-22
attendees: [BT2024192, BT2024072, BT2024001, BT2024209]
---

# Meeting: project kickoff

## Decisions
- Split the work into four near-equal parts by layer: BT2024192 foundation, provider port, quota, CI and releases; BT2024072 input parsing, similarity FR-001/002, design docs and CI validators; BT2024001 recommendations FR-003, analytics FR-004, OAuth, live API and the brain vault; BT2024209 playlists FR-005/006/007, the MCP server and end-to-end tests.
- Everyone works against the offline fixture provider, so nobody waits for a Google login or another member's feature.
- Every change goes through a PR with one non-author review. Review pairs: BT2024192→BT2024001, BT2024072→BT2024209, BT2024001→BT2024192, BT2024209→BT2024072. Merge with "Create a merge commit" so each member's commits stay visible.
- Follow the 9-day commit order (22–30 Nov) with release tags v0.1.0 (Stage 2), v0.2.0 (Stage 3) and v1.0.0 (Stage 4).
- Track progress in the shared Google Doc: orange = in progress, green = merged.

## Action items

| Who | What | Issue |
|-----|------|-------|
| BT2024192 | GitHub setup, project skeleton, CI, README, AGENTS.md, development plan | |
| BT2024072 | Add the SRS, brain-ingest skill, first two research notes | |
| BT2024001 | Set up the brain vault and templates, first two research notes | |
| BT2024209 | AI-session note, kickoff notes, human confirmation research note | |
