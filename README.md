# YouTube Video Intelligence MCP Server

An [MCP](https://modelcontextprotocol.io) server that lets an AI assistant (Claude Desktop, Claude
Code, …) discover, analyse and curate YouTube videos using **objective metadata only**, and build a
playlist under strict constraints – created in your account **only after you confirm it**.

> *"Build a two-hour playlist on linear algebra, no video over 20 minutes."*

Software Engineering Lab project · BT2024192 · BT2024072 · BT2024001 · BT2024209

## Features

| Tool | Requirement | What it does |
|------|-------------|--------------|
| `find_similar_videos` | FR-001 | Ranks similar videos (TF-IDF cosine + category + duration), with explanations |
| `find_similar_channels` | FR-002 | Ranks similar channels from descriptions and sampled uploads |
| `recommend_videos` | FR-003 | Recommends from your likes, subscriptions and playlists, naming the signals used |
| `analyze_engagement` | FR-004 | Top channels/categories, duration mix, monthly trends, period comparison |
| `propose_playlist` | FR-005 | Builds a preview that fits total time, max length, language and topic |
| `confirm_playlist` | FR-006/007 | Creates the **private** playlist only with the proposal's digest + your code |
| `get_video_details` | – | Read-only metadata fetch (used for metadata-based summaries) |

Resources: `ytmcp://capabilities`, `ytmcp://quota`.

## Quick start (offline fixture mode, no Google account needed)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e ".[live,dev]"
python scripts/local_check.py       # build, tests, server start, one fetch → PASS
python -m ytmcp                     # start the MCP server on stdio
```

Connecting Claude Desktop / Claude Code and using a real YouTube account: see
[docs/user-guide.md](docs/user-guide.md).

## Repository map

```
src/ytmcp/
  server.py, tooling.py        MCP adapter: tools, resources, error wrapping
  tools/                       one module per feature group
  services/                    pure logic: similarity, recommend, analytics, playlist
  providers/                   YouTubeProvider port + fixture and live implementations
  quota.py, errors.py, validation.py, durations.py, models.py, text.py, auth.py
  data/                        synthetic fixture catalog and account (no real users)
tests/                         unit, integration, system (MCP stdio), security, perf, live
.claude/skills/                Agent Skills: local-check, brain-ingest, brain-refine, brain-query, video-to-playlist
brain/                         Obsidian second brain (PARA)
docs/                          architecture, ADRs, user guide, tool reference, testing, traceability
scripts/                       local_check.py, check_skills.py, check_brain.py
```

## Documentation

- Requirements: `docs/srs/` (SRS) · [traceability matrix](docs/traceability.csv)
- Design: [architecture](docs/architecture.md) · [ADRs](docs/adr/)
- Use: [user guide](docs/user-guide.md) · [tool reference](docs/tool-reference.md) · [errors](docs/error-catalogue.md)
- Process: [AGENTS.md](AGENTS.md) · [branching](docs/branching-strategy.md) · [development plan](docs/development-plan.md)
- Quality: [test plan](docs/testing/test-plan.md) · [skill evals](docs/testing/skill-evals.md) · [defects](docs/testing/defect-log.md)

## Compliance

Official YouTube Data API v3 only (no scraping). CI uses synthetic fixtures; live tests run weekly
with a fixed 300-unit budget. OAuth tokens live in your OS credential store, never in this repo.
