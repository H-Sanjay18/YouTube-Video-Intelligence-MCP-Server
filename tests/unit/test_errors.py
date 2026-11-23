"""FR-008 / NFR-009 / TQ-004: typed errors and YouTube error-reason mapping."""

import pytest

from ytmcp.errors import (
    AuthRequiredError,
    ChannelRequiredError,
    InvalidInputError,
    NotFoundError,
    ProviderError,
    QuotaExceededError,
    RateLimitedError,
    error_from_provider,
    error_result,
    new_request_id,
)


@pytest.mark.parametrize("reason, status, expected", [
    ("quotaExceeded", 403, QuotaExceededError),
    ("rateLimitExceeded", 403, RateLimitedError),
    ("youtubeSignupRequired", 401, ChannelRequiredError),
    ("authError", 401, AuthRequiredError),
    ("videoNotFound", 404, NotFoundError),
    (None, 401, AuthRequiredError),  # expired token without a reason string
    (None, 429, RateLimitedError),
    (None, 500, ProviderError),
    ("somethingNew", None, ProviderError),
])
def test_provider_errors_are_mapped(reason, status, expected):
    assert isinstance(error_from_provider(reason, status), expected)


def test_every_error_has_code_and_one_next_action():
    for cls in (InvalidInputError, NotFoundError, QuotaExceededError, RateLimitedError,
                AuthRequiredError, ChannelRequiredError, ProviderError):
        err = cls("x")
        assert err.code.isupper() and err.next_action


def test_next_action_can_be_overridden():
    assert InvalidInputError("x", next_action="do y").next_action == "do y"


def test_error_result_shape():
    result = error_result(QuotaExceededError("too big", details={"required": 300}), "abc123")
    assert result["status"] == "error"
    assert result["request_id"] == "abc123"
    assert result["error"] == {"code": "QUOTA_EXCEEDED", "message": "too big",
                               "next_action": QuotaExceededError.next_action,
                               "details": {"required": 300}}
    assert "QUOTA_EXCEEDED" in result["summary"]  # NFR-013: readable as plain text


def test_request_ids_are_unique():
    assert len({new_request_id() for _ in range(100)}) == 100
