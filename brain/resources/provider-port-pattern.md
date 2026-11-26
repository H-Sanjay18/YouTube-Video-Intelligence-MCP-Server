---
type: distilled
author: BT2024192
created: 2026-11-22
tags: [architecture, testing]
requirements: [SE-6, NFR-011, TQ-005]
source: https://alistair.cockburn.us/hexagonal-architecture/
---

# Provider port pattern (ports and adapters)

## Source

- Alistair Cockburn, "Hexagonal Architecture" (ports and adapters).
- SDLC brief SE-6: "Isolate external dependencies behind a provider interface".
- Course YouTube brief TQ-5: CI must use fixtures or mocks, not the live API.

## Summary

- Business logic depends on an **interface (port)**, not on a concrete external service.
- Each external system gets an **adapter** that implements the port. You can swap adapters
  (real API, fake, recorded fixtures) without touching business logic.
- Contract tests run the same checks against every adapter so they behave identically.

## Implications

- `providers/base.py` defines `YouTubeProvider` (the port). Services in `services/` only use it.
- `FixtureProvider` reads synthetic JSON → CI and development work offline, no quota used,
  no personal data (NFR-007, TQ-005).
- `LiveYouTubeProvider` wraps the official Data API v3 (CON-001).
- `tests/contract.py` runs the same checks on both (NFR-011). The live adapter is tested against
  `tests/fakes/fake_youtube_api.py`, which serves the same catalog in raw API JSON shape.
- Enables **independent team work**: everyone codes against fixtures from day 1. Recorded in ADR-0001.

## Limits

- A fixture can drift from the real API. Mitigation: the scheduled live workflow (TQ-008) and
  keeping the fake's JSON shape identical to documented API responses.

## Links

- [[mcp-protocol-basics]]
- [[youtube-quota-costs]] – providers charge the same unit costs.
- [[testing-strategy]]
