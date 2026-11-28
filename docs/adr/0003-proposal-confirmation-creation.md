# ADR-0003: Separate playlist proposal from creation, bound by digest and one-time code

- **Status:** Accepted
- **Date:** 2026-11-28
- **Author:** BT2024209 · **Planned reviewer:** BT2024072
- **Requirements:** FR-005, FR-006, FR-007, NFR-002, NFR-006, TQ-009
- **Brain notes:** [[human-confirmation-pattern]], [[prompt-injection-tool-results]], [[greedy-playlist-filling]]

## Context

Creating a playlist writes to the user's account. The SRS requires creation only after explicit
confirmation bound to the exact proposal, account and an unexpired proposal ID; a model-supplied
boolean is not enough, and untrusted metadata must never grant approval. Partial failures must not
be blindly retried. TBD-05 (trusted confirmation adapter) needed resolving.

## Decision

- **Two tools.** `propose_playlist` selects videos (greedy fill, max 20 items, 200 candidates) and
  stores a `Proposal` in memory; it writes nothing. `confirm_playlist` is the only write path.
- **Binding.** Each proposal has `digest = sha256(account, constraints, ordered video IDs)[:16]` and a
  random 6-character `confirmation_code` (`secrets` module). Confirm must present proposal ID +
  digest + code, compared with `hmac.compare_digest`.
- **Checks before any write, in order:** proposal exists → not already completed (replay returns the
  stored result, zero writes) → not cancelled/expired (15 min) → digest matches → code matches →
  same account → writes enabled → quota for 1 + N inserts reserved.
- **Creation:** playlist is always `private`. Items are inserted in order; on the first failure the
  proposal becomes `partial` and the result lists inserted IDs and the failed ID. No automatic retry.
- **Trusted path (TBD-05):** the code is displayed in the preview and the user must type it; server
  instructions and the `video-to-playlist` skill forbid confirming otherwise.

## Alternatives considered

| Option | Why not |
|--------|---------|
| Single `create_playlist(confirm=True)` tool | A boolean the model fills in is not consent (SRS 3.1) |
| MCP elicitation (client asks user directly) | Stronger, but client support varies; planned as future work |
| Separate local CLI to approve | Needs a shared persistent store between processes; more moving parts |
| Persist proposals in SQLite | Not needed for a single-process local server; in-memory keeps it simple |

## Consequences

- + Unapproved, changed, expired, replayed or injected confirmations provably cause zero writes
  (`tests/security/test_confirmation_security.py`).
- − The model can see the code in chat; residual risk documented in [[human-confirmation-pattern]].
- − Proposals are lost when the server restarts (acceptable: they expire in 15 minutes anyway).
