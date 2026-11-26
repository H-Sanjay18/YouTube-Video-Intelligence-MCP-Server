---
type: distilled
author: BT2024001
created: 2026-11-22
tags: [oauth, security]
requirements: [NFR-003, NFR-004, TQ-004, TQ-009]
source: https://developers.google.com/identity/protocols/oauth2/native-app
---

# YouTube OAuth: scopes and Testing mode

## Source

Sources checked on 2026-11-22.

- Google Identity, "OAuth 2.0 for Mobile & Desktop Apps" (installed-app flow, loopback redirect).
- YouTube Data API "Authorization" guide: scope list.
- Google Cloud docs on OAuth consent screen publishing status (Testing vs In production).

## Summary

- Desktop apps use the **installed-app flow**: open the browser, user consents, Google redirects to
  `http://localhost:<port>` with a code, the app exchanges it for an access token + refresh token.
- Scopes: `youtube.readonly` (read likes, subscriptions, playlists) and `youtube` (manage account –
  the scope this project uses for playlist writes).
- While the consent screen is in **Testing** mode, refresh tokens **expire after 7 days**;
  only listed test users can log in.
- Expired/revoked refresh tokens raise `RefreshError` (`invalid_grant`).
- A Google account **without a YouTube channel** gets `youtubeSignupRequired` when writing.

## Implications

- Default scope is **read-only**; the write scope is requested only with `login --write` and
  `YTMCP_ENABLE_WRITES=1` (NFR-004, ADR-0006).
- Tokens are stored in the **OS credential store via `keyring`**, never in files in the repo
  (NFR-003). `.gitignore` also blocks `client_secret*.json` and `token*.json`.
- Expiry is normal, not a crash: we fail closed with `AUTH_REQUIRED` and the next action
  "run `python -m ytmcp.auth login`" (SRS B.5).
- `youtubeSignupRequired` → `CHANNEL_REQUIRED` error (A-01).

## Limits

- The scheduled live CI job cannot use a keyring; it reads a token from a GitHub secret in an
  environment variable. That token belongs to a dedicated test account.

## Links

- [[para-second-brain-method]] explains where to keep OAuth reference material when refining the inbox.
