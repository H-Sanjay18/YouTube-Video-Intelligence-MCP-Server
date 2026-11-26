---
type: distilled
author: BT2024192
created: 2026-11-22
tags: [mcp, architecture]
requirements: [FR-009, SK-004]
source: https://modelcontextprotocol.io/specification
---

# MCP protocol basics

## Source

- Model Context Protocol specification and "What is MCP?" introduction (modelcontextprotocol.io).
- MCP Python SDK README (`mcp` package, FastMCP), github.com/modelcontextprotocol/python-sdk.

## Summary

- MCP connects an AI **host/client** (Claude Desktop, Claude Code, …) to **servers** that expose
  capabilities. Messages are JSON-RPC 2.0.
- A server offers three kinds of things: **tools** (functions the model may call, with a JSON
  schema for inputs), **resources** (read-only data addressed by URI) and **prompts**.
- Transports: **stdio** (client launches the server as a subprocess and talks over stdin/stdout)
  or streamable HTTP. With stdio, **stdout is reserved for protocol messages**; logs must go to stderr.
- Lifecycle: `initialize` handshake → `tools/list` → `tools/call` → result with `content`
  (text blocks) and optional `structuredContent`.
- The Python SDK's `FastMCP` turns a typed Python function into a tool and generates the JSON
  schema from type hints; `pydantic.Field(ge=..., le=...)` adds bounds.

## Implications

- We use **stdio + FastMCP** (ADR-0005): no web server, nothing exposed on the network, simplest
  for a single local user (SRS 2.4).
- Every tool returns a dict that always includes a plain-text `summary` → satisfies NFR-013.
- Schema bounds (`k` between 1 and 20, string max lengths) reject bad input before our code runs
  (NFR-005); our validators re-check as defence in depth.
- `scripts/local_check.py` and the system tests start the server exactly as a client would
  (TQ-003, SK-004).
- Logging is configured to stderr in `server.main()`.

## Limits

- Client support for newer features (e.g. elicitation, which could give a trusted confirmation UI)
  varies between hosts; we do not depend on it. See [[human-confirmation-pattern]].

## Links

- [[provider-port-pattern]] – what sits behind the MCP tools.
- [[youtube-mcp-project]]
