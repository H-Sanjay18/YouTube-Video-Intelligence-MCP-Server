# Test plan and CI results (Stage 3)

Author: BT2024192 (plan) · results updated by all members.

## 1. Scope and levels

| ID | Level | Location | Runs in |
|----|-------|----------|---------|
| TQ-001 | Unit: scoring, ISO-8601 durations, playlist boundary rules, quota, validation, errors | `tests/unit/` | PR CI |
| TQ-002 | Integration: provider contract (fixture + live-with-fake), OAuth mapping, playlist orchestration, partial writes | `tests/integration/` | PR CI |
| TQ-003 | System: real MCP stdio client → FR-001..FR-005 | `tests/system/` | PR CI |
| TQ-004 | Negative: malformed IDs, private/deleted, missing tags, quotaExceeded, youtubeSignupRequired, expired token, rate limit | across folders (see §3) | PR CI |
| TQ-006 | Quota rejected before any API call | `tests/unit/test_quota.py`, `tests/system/test_system_similarity.py` | PR CI |
| TQ-008 | Live read-only smoke, 300-unit budget | `tests/live/` | scheduled workflow |
| TQ-009 | Security: scopes, keyring, input validation, metadata injection, confirmation bypass | `tests/security/` | PR CI |
| NFR-001 | 200 candidates ≤ 2 s p95 (30 runs) | `tests/perf/` | PR CI |

## 2. How to run

```bash
pytest -q                          # everything offline (default excludes live)
pytest -q tests/system             # MCP end-to-end only
pytest -q -m perf -rP              # performance, prints p95
YTMCP_LIVE=1 YTMCP_PROVIDER=live pytest -m live tests/live   # live (needs login), budget 300 units
```

## 3. TQ-004 negative-case map

| Case | Test |
|------|------|
| malformed IDs / handles | `tests/unit/test_validation.py::test_malformed_video_refs_rejected`, `test_malformed_channel_refs_rejected` |
| private / deleted video | `tests/contract.py::check_missing_and_private_videos`, `tests/integration/test_live_provider.py::test_deleted_video_is_not_found` |
| missing tags | `tests/unit/test_similarity.py::test_seed_with_missing_tags_still_works` |
| quotaExceeded | `tests/integration/test_fixture_contract.py::test_injected_quota_error_is_typed`, `test_live_provider.py::test_api_errors_are_mapped` |
| youtubeSignupRequired | `tests/fixture_contract.py::test_account_without_channel_cannot_create_playlist`, `test_live_provider.py::test_account_without_channel_maps_to_channel_required` |
| expired tokens | `tests/security/test_oauth_and_secrets.py::test_expired_refresh_token_asks_for_reauthorisation`, `test_live_provider.py::test_api_errors_are_mapped[...401...]` |
| rate limiting | `tests/fixture_contract.py::test_injected_rate_limit_is_typed`, `test_live_provider.py::test_api_errors_are_mapped` |

## 4. CI pipeline (TQ-005)

`.github/workflows/ci.yml` on every PR: build → ruff → pytest (fixtures) → upload JUnit →
`check_skills.py` → `check_brain.py` → gitleaks over full history.

## 5. Results log

| Date | Commit / PR | Where | Result | Notes |
|------|-------------|-------|--------|-------|
| | | Local (`local-check`) | | _fill in OS, Python version, and local-check output_ |
| | | GitHub Actions ubuntu, Python 3.12 | | _fill in from the latest green CI run_ |

NFR-001 recorded machine: _fill in (CPU, RAM ≥ 8 GB, p95 from `pytest -m perf -rP`)_.