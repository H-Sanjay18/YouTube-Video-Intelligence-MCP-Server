"""Typed application errors (FR-008, NFR-009).

Every failure the AI client sees has: a stable `code`, a human `message`,
exactly one suggested `next_action`, and a `request_id`. Raw provider
responses are never copied into errors, so tokens cannot leak.
"""

from __future__ import annotations

import uuid
from typing import Any


class YTMCPError(Exception):
    code = "INTERNAL_ERROR"
    next_action = "Retry later; if it keeps failing, report a defect with the request ID."

    def __init__(self, message: str, *, next_action: str | None = None,
                 details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        if next_action:
            self.next_action = next_action
        self.details = details or {}


class InvalidInputError(YTMCPError):
    code = "INVALID_INPUT"
    next_action = "Check the parameter format (see docs/tool-reference.md) and try again."


class NotFoundError(YTMCPError):
    code = "NOT_FOUND"
    next_action = "The item may be private, deleted or mistyped; try a different video or channel."


class InsufficientMetadataError(YTMCPError):
    code = "INSUFFICIENT_METADATA"
    next_action = "Pick a seed with a title/description, or give a topic instead."


class QuotaExceededError(YTMCPError):
    code = "QUOTA_EXCEEDED"
    next_action = "Ask for fewer results, or wait for the daily quota reset (midnight Pacific time)."


class RateLimitedError(YTMCPError):
    code = "RATE_LIMITED"
    next_action = "Wait about a minute, then retry."


class AuthRequiredError(YTMCPError):
    code = "AUTH_REQUIRED"
    next_action = "Run `python -m ytmcp.auth login` to (re)authorise, then retry."


class ChannelRequiredError(YTMCPError):
    code = "CHANNEL_REQUIRED"
    next_action = "Create a YouTube channel for this Google account, then retry."


class WritesDisabledError(YTMCPError):
    code = "WRITES_DISABLED"
    next_action = "Set YTMCP_ENABLE_WRITES=1 and run `python -m ytmcp.auth login --write`."


class ConfirmationError(YTMCPError):
    code = "CONFIRMATION_REJECTED"
    next_action = "Create a fresh proposal and ask the user to confirm it with its code."


class NoFeasibleProposalError(YTMCPError):
    code = "NO_FEASIBLE_PROPOSAL"
    next_action = "Relax a constraint: longer total time, longer per-video limit, or another language."


class ProviderError(YTMCPError):
    code = "PROVIDER_ERROR"
    next_action = "YouTube returned an unexpected error; retry later."


# YouTube API error "reason" strings -> our error classes (TQ-004).
REASON_TO_ERROR: dict[str, type[YTMCPError]] = {
    "quotaExceeded": QuotaExceededError,
    "dailyLimitExceeded": QuotaExceededError,
    "rateLimitExceeded": RateLimitedError,
    "userRateLimitExceeded": RateLimitedError,
    "youtubeSignupRequired": ChannelRequiredError,
    "authError": AuthRequiredError,
    "invalid_grant": AuthRequiredError,
    "insufficientPermissions": AuthRequiredError,
    "videoNotFound": NotFoundError,
    "channelNotFound": NotFoundError,
    "playlistNotFound": NotFoundError,
    "forbidden": NotFoundError,
}


def error_from_provider(reason: str | None, status: int | None) -> YTMCPError:
    """Translate a YouTube API failure into a typed error. Never includes the raw body."""
    cls = REASON_TO_ERROR.get(reason or "")
    if cls is None:
        cls = {401: AuthRequiredError, 403: NotFoundError, 404: NotFoundError,
               429: RateLimitedError}.get(status or 0, ProviderError)
    return cls(f"YouTube API request failed (status={status}, reason={reason}).")


def new_request_id() -> str:
    return uuid.uuid4().hex[:12]


def error_result(exc: YTMCPError, request_id: str) -> dict[str, Any]:
    """Shape of every error returned through MCP (see docs/error-catalogue.md)."""
    return {
        "status": "error",
        "request_id": request_id,
        "error": {
            "code": exc.code,
            "message": exc.message,
            "next_action": exc.next_action,
            "details": exc.details,
        },
        "summary": f"Error {exc.code}: {exc.message} Next step: {exc.next_action}",
    }
