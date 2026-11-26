# Error catalogue (FR-008, NFR-009)

Author: BT2024192. Source of truth: `src/ytmcp/errors.py`.

Every error result looks like:

```json
{
  "status": "error",
  "request_id": "3f9c0a1b2c4d",
  "error": {"code": "QUOTA_EXCEEDED", "message": "...", "next_action": "...", "details": {}},
  "summary": "Error QUOTA_EXCEEDED: ... Next step: ..."
}
```

| Code | When | Next action shown to the user | YouTube reason(s) mapped |
|------|------|-------------------------------|--------------------------|
| `INVALID_INPUT` | malformed ID/URL/handle, bad dates, out-of-range numbers | Check the parameter format | – |
| `NOT_FOUND` | video/channel private, deleted or mistyped | Try a different video or channel | `videoNotFound`, `channelNotFound`, `playlistNotFound`, `forbidden`, HTTP 403/404 |
| `INSUFFICIENT_METADATA` | seed has no title/tags/description | Pick another seed or give a topic | – |
| `QUOTA_EXCEEDED` | worst-case cost exceeds remaining budget (checked **before** calls) or API says so | Smaller request or wait for reset | `quotaExceeded`, `dailyLimitExceeded` |
| `RATE_LIMITED` | too many requests | Wait a minute and retry | `rateLimitExceeded`, `userRateLimitExceeded`, HTTP 429 |
| `AUTH_REQUIRED` | no token, expired/revoked token, missing scope | Run `python -m ytmcp.auth login` | `authError`, `invalid_grant`, `insufficientPermissions`, HTTP 401, `RefreshError` |
| `CHANNEL_REQUIRED` | Google account has no YouTube channel | Create a channel, then retry | `youtubeSignupRequired` |
| `WRITES_DISABLED` | live mode without `YTMCP_ENABLE_WRITES=1` | Enable writes and `login --write` | – |
| `CONFIRMATION_REJECTED` | unknown/expired/cancelled proposal, wrong digest/code, other account | Make a fresh proposal and confirm it | – |
| `NO_FEASIBLE_PROPOSAL` | no candidate meets all constraints | Relax a constraint (details list rejection reasons) | – |
| `PROVIDER_ERROR` | network error, timeout, unexpected API error | Retry later | any other reason / HTTP 5xx |
| `INTERNAL_ERROR` | bug in our code (details only in server stderr log) | Report a defect with the request ID | – |

Raw provider response bodies are never copied into messages, so tokens cannot leak
(`test_error_messages_never_contain_raw_response_body`).
