# ADR-0004: Offline CI and worst-case quota reservation

- **Status:** Accepted
- **Date:** 2026-11-26
- **Author:** BT2024192 · **Reviewer:** BT2024072
- **Requirements:** TQ-005, TQ-006, TQ-008, NFR-008, NFR-010, CON-002
- **Brain notes:** [[youtube-quota-costs]], [[provider-port-pattern]]

## Context

We share one Google Cloud project with 10,000 units/day. A single search costs 100 units and a
20-item playlist costs 1,050. PR CI must never touch the live API, and a workflow that would exceed
the remaining budget must be rejected **before** any API call.

## Decision

- **PR CI** (`.github/workflows/ci.yml`): build, ruff, pytest with `YTMCP_PROVIDER=fixture`,
  gitleaks secret scan, `check_skills.py`, `check_brain.py`. Live tests are excluded by the pytest
  marker `live` (default `-m 'not live'`).
- **Live tests** (`live-api.yml`): weekly + manual, read-only, `YTMCP_DAILY_QUOTA=300`, zero search
  calls, token from a repository secret of a dedicated test account.
- **Quota ledger** (`src/ytmcp/quota.py`): each tool declares its worst-case calls; the ledger
  estimates `Σ cost × (1 + 2 retries)` for reads and `cost × 1` for writes, rejects with
  `QUOTA_EXCEEDED` if it exceeds `remaining`, otherwise reserves it, runs, then records what the
  provider actually spent. Unknown methods block execution.

## Alternatives considered

| Option | Why not |
|--------|---------|
| Live API in PR CI | Burns quota, flaky, needs secrets in PR context, personal data risk |
| Count quota after calls | Cannot satisfy "rejected before any API call" (TQ-006) |
| Persist the ledger in SQLite | Server is single-process; console is the source of truth anyway |

## Consequences

- + CI is deterministic and free; quota exhaustion is impossible to trigger accidentally.
- − Ledger resets when the server restarts; budgets are kept conservative.
