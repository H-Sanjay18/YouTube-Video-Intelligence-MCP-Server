# ADR-0005: Python MCP SDK (FastMCP) over stdio

- **Status:** Accepted
- **Date:** 2026-11-26
- **Author:** BT2024072 · **Reviewer:** BT2024192
- **Requirements:** FR-009, NFR-005, NFR-013, TQ-003 (resolves TBD-01)
- **Brain notes:** [[mcp-protocol-basics]]

## Context

We need an MCP server that AI clients (Claude Desktop / Claude Code) can launch locally, with
schema-validated tools and read-only resources. The SRS proposes Python 3.12 and local stdio.

## Decision

- Python ≥ 3.11 (CI pins 3.12), official SDK `mcp` (`>=1.9,<2`), `FastMCP` decorators.
- Transport: **stdio** only; the client starts `python -m ytmcp`. Logs go to stderr.
- Tools take typed parameters with `pydantic.Field` bounds (schema-level validation, NFR-005) and
  return a dict that always contains `status`, `request_id` and a text `summary` (NFR-013).
- Read-only resources: `ytmcp://capabilities`, `ytmcp://quota`.
- Pinned client for the demo: Claude Desktop (or Claude Code) with the config in `docs/user-guide.md`.

## Alternatives considered

| Option | Why not |
|--------|---------|
| Streamable HTTP transport | Opens a network port; needs auth; not required for one local user |
| TypeScript SDK | Team is more fluent in Python; Google client and tests simpler in Python |
| Low-level `mcp.server.Server` | More boilerplate; FastMCP generates schemas from type hints |

## Consequences

- + Minimal code; system tests use the same SDK's stdio client (TQ-003).
- − Remote/multi-user hosting is out of scope (SRS 1.4).
