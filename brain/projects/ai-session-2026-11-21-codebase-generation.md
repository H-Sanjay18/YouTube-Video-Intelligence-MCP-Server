---
type: ai-session
author: BT2024209
created: 2026-11-21
tool: Claude Code (Claude Opus)
requirements: [SE-002, SE-4]
---

# AI session: work split and reference codebase

## Goal

Give Claude Code the course brief, the SDLC workflow document and our final SRS, and ask it to
(1) split the work into four near-equal parts with minimal dependencies, (2) generate a simple,
explainable reference codebase that satisfies the SRS, and (3) write a day-by-day setup and commit
plan for each member. Each member then re-creates, reviews and commits their own part through PRs.

## What worked

- Layering (MCP adapter → pure services → provider port) maps cleanly onto four owners.
- The fixture provider means nobody waits for another person's code or for OAuth to work.
- Test suite (unit, integration, system over a real stdio MCP client, security, perf) passed
  locally before hand-over.

## What failed

- First fixture descriptions shared filler words ("synthetic", "offline") which dominated
  similarity scores; regenerated descriptions from titles and tags.
- A test used `"not-a-video"` as an invalid ID, but it is exactly 11 valid ID characters; replaced.
- The fake API stored created playlists in an attribute that shadowed its `playlists()` method.

## Human corrections

_To fill in by each member as they review their part: anything you changed, simplified or
rejected, and why._

## Verification

- `pytest`: all tests passed on Windows / Python 3.14 (offline fixtures).
- `ruff check`: clean. `scripts/check_skills.py` and `scripts/check_brain.py`: 0 problems.
- Each member re-runs `python scripts/local_check.py` on their own machine (SK-004) and a
  teammate reviews every PR.

## Links

- [[youtube-mcp-project]]
- [[team-workflow]]
