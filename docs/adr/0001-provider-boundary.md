# ADR-0001: Isolate YouTube behind a provider port with a fixture implementation

- **Status:** Accepted
- **Date:** 2026-11-26
- **Author:** BT2024192 · **Reviewer:** BT2024001
- **Requirements:** SE-6, NFR-011, TQ-002, TQ-005, CON-001
- **Brain notes:** [[provider-port-pattern]], [[youtube-quota-costs]]

## Context

Four people must build features in parallel within nine days. The real YouTube API needs OAuth,
costs quota (10,000 units/day, search = 100 units), and returns personal data. CI must not call it
(TQ-005), and the SRS requires a replaceable provider tested by shared contract tests (NFR-011).

## Decision

- Define one abstract class `YouTubeProvider` (`src/ytmcp/providers/base.py`). Services receive a
  provider object and never import Google libraries.
- Ship two implementations:
  - `FixtureProvider` – reads synthetic `catalog.json` and `account.json`, charges the same quota
    units, can inject YouTube error reasons (`fail_on`). Default for development, tests and demo.
  - `LiveYouTubeProvider` – official Data API v3 via `google-api-python-client`.
- `tests/contract.py` holds checks run against both; the live one is exercised with an in-memory
  fake of the API client so it is also tested offline.
- Select with `YTMCP_PROVIDER=fixture|live` (default `fixture`).

## Alternatives considered

| Option | Why not |
|--------|---------|
| Call the Google client directly from services | Untestable offline; every developer needs OAuth and quota |
| Record/replay HTTP (VCR cassettes) | Cassettes contain real responses → personal-data risk (NFR-007); harder to explain |
| Mock per test with `unittest.mock` | Mocks drift from reality; no shared contract |

## Consequences

- + Everyone can start on day 1 with fixtures; CI is fast and free.
- + Error paths (quotaExceeded, youtubeSignupRequired, …) are easy to test.
- − Fixture behaviour can drift from the live API → mitigated by the weekly live workflow (TQ-008).
