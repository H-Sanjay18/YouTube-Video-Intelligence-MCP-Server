---
type: area
author: BT2024001
created: 2026-11-23
tags: [security, privacy]
requirements: [NFR-003, NFR-004, NFR-005, NFR-006, NFR-007, NFR-009, TQ-009]
---

# Security and privacy checklist

| Concern | Control to verify | Where |
|---------|------------------|-------|
| OAuth scopes (NFR-004) | read-only by default, write scope only with `--write` | `auth.py` |
| Token storage (NFR-003) | OS keyring; never in repo, cache or logs | `auth.py`, `.gitignore` |
| Secrets in repo | gitleaks secret scan on every PR | `.github/workflows/ci.yml` |
| Input validation (NFR-005) | JSON-schema bounds + validators before any provider call | `validation.py`, tools |
| Untrusted metadata (NFR-006) | sanitised, labelled, cannot grant confirmation | `models.py`, `services/playlist.py` |
| Personal data (NFR-007) | fixtures are synthetic; live tests assert only public data | `src/ytmcp/data/`, `tests/live/` |
| Error leakage (NFR-009) | typed errors, raw provider bodies never copied | `errors.py`, `providers/youtube_api.py` |
| AI tools | never paste tokens/secrets into an AI chat (SDLC policy) | team rule |

## Links

- [[youtube-oauth-testing-mode]]
- [[human-confirmation-pattern]]
