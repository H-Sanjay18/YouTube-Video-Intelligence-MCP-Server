"""TQ-002 / NFR-011: the fixture provider satisfies the provider contract."""

import pytest

from tests.contract import ALL_CHECKS
from ytmcp.errors import ChannelRequiredError, QuotaExceededError, RateLimitedError


@pytest.mark.parametrize("check", ALL_CHECKS, ids=lambda c: c.__name__)
def test_fixture_provider_contract(provider, check):
    check(provider)


def test_injected_quota_error_is_typed(make_provider):
    p = make_provider(fail_on={"search_videos": "quotaExceeded"})
    with pytest.raises(QuotaExceededError):
        p.search_videos("python")


def test_injected_rate_limit_is_typed(make_provider):
    p = make_provider(fail_on={"get_videos": "rateLimitExceeded"})
    with pytest.raises(RateLimitedError):
        p.get_video("pyAcadem001")


def test_account_without_channel_cannot_create_playlist(make_provider):
    p = make_provider(has_channel=False)
    with pytest.raises(ChannelRequiredError):
        p.create_playlist("x", "y")
