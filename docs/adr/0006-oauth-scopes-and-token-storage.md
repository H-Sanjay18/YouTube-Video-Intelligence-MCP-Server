# ADR-0006: Minimum OAuth scopes, keyring token storage, explicit re-authorisation

- **Status:** Accepted
- **Date:** 2026-11-26
- **Author:** BT2024001 · **Planned reviewer:** BT2024192
- **Requirements:** NFR-003, NFR-004, NFR-009, FR-003, FR-004, TQ-004, TQ-009 (resolves TBD-03 scopes)
- **Brain notes:** [[youtube-oauth-testing-mode]], [[youtube-user-signals]]

## Context

FR-003/FR-004 read the user's likes, subscriptions and playlists; FR-006 writes playlists. Tokens
must not be stored in the repo or logs; only necessary scopes may be requested; Testing-mode
refresh tokens expire after 7 days.

## Decision

- Installed-app OAuth flow (`google-auth-oauthlib`, loopback redirect) via
  `python -m ytmcp.auth login [--write]`.
- Scopes: `youtube.readonly` by default. `youtube` (manage) only with `--write`, and the server only
  allows writes when `YTMCP_ENABLE_WRITES=1` **and** the token has that scope.
- Token JSON stored in the OS credential store with `keyring` (service `ytmcp`).
  `logout` deletes it (DATA-001). The scheduled CI job alone reads `YTMCP_TOKEN_JSON` from a secret.
- The Google client is built lazily: the server starts even when logged out; any account tool then
  returns `AUTH_REQUIRED` with "run `python -m ytmcp.auth login`" (fail closed).
- `RefreshError` / HTTP 401 → `AUTH_REQUIRED`; `youtubeSignupRequired` → `CHANNEL_REQUIRED`.
- Recommendations use a weighted term profile (likes ×3, playlist items ×2, subscription bonus);
  analytics excludes likes from trends because like dates are not available.

## Alternatives considered

| Option | Why not |
|--------|---------|
| Store `token.json` in the project folder | Easy to commit by mistake; violates NFR-003 |
| Always request the `youtube` scope | More access than read-only features need (NFR-004) |
| API key only | Cannot read personal signals or create playlists |

## Consequences

- + Least privilege; no secrets on disk in the repo; clear recovery path when tokens expire.
- − Users log in again every 7 days while the consent screen is in Testing mode.
