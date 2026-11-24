---
type: area
author: BT2024209
created: 2026-11-25
tags: [testing, ci]
requirements: [TQ-001, TQ-002, TQ-003, TQ-004, TQ-005, TQ-006, TQ-008, TQ-009]
---

# Testing strategy

Full plan and results: `docs/testing/test-plan.md`.

| Level | Folder | What | Requirement |
|-------|--------|------|-------------|
| Unit | `tests/unit/` | durations, validation, scoring, playlist rules, quota, errors | TQ-001 |
| Integration | `tests/integration/` | provider contract (fixture + live-with-fake), playlist orchestration, partial writes | TQ-002 |
| System | `tests/system/` | real MCP client over stdio → FR-001..FR-005 | TQ-003 |
| Negative | spread across folders | malformed IDs, private/deleted, missing tags, quota, signup required, expired token, rate limit | TQ-004 |
| Security | `tests/security/` | scopes, keyring, confirmation bypass, metadata injection | TQ-009 |
| Performance | `tests/perf/` | 200 candidates ranked ≤ 2 s p95 | NFR-001 |
| Live | `tests/live/` | read-only smoke against real API, scheduled only | TQ-008 |

- **PR CI never touches the live API** (TQ-005): fixtures + `FakeYouTubeAPI`.
- Each significant defect gets a regression test named after its issue (TQ-006), logged in
  `docs/testing/defect-log.md`.
- Skill evaluations are recorded before every stage submission (TQ-007).

## Links

- [[provider-port-pattern]]
- [[human-confirmation-pattern]]
- [[team-workflow]]
