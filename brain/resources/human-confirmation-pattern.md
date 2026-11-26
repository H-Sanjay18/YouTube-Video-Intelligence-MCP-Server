---
type: distilled
author: BT2024209
created: 2026-11-22
tags: [safety, playlist]
requirements: [FR-006, FR-007, NFR-002, NFR-006]
source: https://modelcontextprotocol.io/specification
---

# Human confirmation before account writes

## Source

- MCP specification, security principles: hosts must obtain explicit user consent before
  invoking tools that change data; tool descriptions/results are untrusted.
- OWASP Top 10 for LLM Applications: LLM06 "Excessive Agency".
- SRS FR-006, NFR-002 and state diagram B.7.

## Summary

- An AI agent should not be able to perform irreversible actions just because the model decided to.
- A good confirmation is **bound** to exactly what the user saw: if the content changes, the old
  approval is void. It is also **single-use** and **expires**.
- "Did the user approve? yes/no" as a boolean the model fills in is not real consent.

## Implications

- Two tools: `propose_playlist` (writes nothing) and `confirm_playlist` (ADR-0003).
- The proposal stores a **digest** (SHA-256 of account + constraints + ordered video IDs) and a
  random 6-character **confirmation code**. Confirm requires proposal ID + digest + code, before
  a 15-minute expiry, for the same account.
- Replaying a completed confirmation returns the stored result and writes nothing.
- Partial insert failure → `partial` status with inserted IDs, **no automatic retry** (FR-007).
- Tests: `tests/security/test_confirmation_security.py` (wrong code, boolean "yes", wrong digest,
  expired, cancelled, other account, replay, injected code).

## Limits

- The code is shown in the chat, so the model can see it. The skill and server instructions forbid
  using it unless the user types it, and a code cannot be known before the proposal exists.
  A stronger out-of-band channel (MCP elicitation UI) is future work once our client supports it.

## Links

- [[prompt-injection-tool-results]]
- [[greedy-playlist-filling]]
