"""TQ-002 / TQ-004 / NFR-008 / NFR-011: LiveYouTubeProvider against a fake API (no network)."""

import pytest

from tests.contract import ALL_CHECKS
from tests.fakes.fake_youtube_api import FakeHttpError, FakeYouTubeAPI
from ytmcp.errors import (
    AuthRequiredError,
    ChannelRequiredError,
    NotFoundError,
    ProviderError,
    QuotaExceededError,
    RateLimitedError,
)
from ytmcp.providers.youtube_api import CACHE_TTL_SECONDS, LiveYouTubeProvider, map_exception


def live(api=None, clock=None):
    api = api or FakeYouTubeAPI()
    kwargs = {"clock": clock} if clock else {}
    return LiveYouTubeProvider(lambda: api, **kwargs), api


@pytest.mark.parametrize("check", ALL_CHECKS, ids=lambda c: c.__name__)
def test_live_provider_contract(check):
    provider, _ = live()
    check(provider)


def test_reads_retry_twice_writes_never_retry():
    provider, api = live()
    provider.get_video("pyAcadem001")
    playlist_id = provider.create_playlist("t", "d")
    provider.add_playlist_item(playlist_id, "pyAcadem001")
    retries = dict(api.executed)
    assert retries[("videos", "list")] == 2
    assert retries[("playlists", "insert")] == 0
    assert retries[("playlistItems", "insert")] == 0


def test_metadata_cache_expires_after_24_hours():
    now = [1_000.0]
    provider, api = live(clock=lambda: now[0])
    provider.get_video("pyAcadem001")
    provider.get_video("pyAcadem001")
    assert api.calls("videos") == 1  # second read served from cache
    now[0] += CACHE_TTL_SECONDS + 1
    provider.get_video("pyAcadem001")
    assert api.calls("videos") == 2  # DATA-001: stale entry re-fetched


@pytest.mark.parametrize("key, error, expected", [
    (("search", "list"), FakeHttpError(403, "quotaExceeded"), QuotaExceededError),
    (("search", "list"), FakeHttpError(403, "rateLimitExceeded"), RateLimitedError),
    (("search", "list"), FakeHttpError(401, None), AuthRequiredError),  # expired token
    (("search", "list"), FakeHttpError(500, "backendError"), ProviderError),
])
def test_api_errors_are_mapped(key, error, expected):
    provider, _ = live(FakeYouTubeAPI(fail={key: error}))
    with pytest.raises(expected):
        provider.search_videos("python")


def test_account_without_channel_maps_to_channel_required():
    api = FakeYouTubeAPI(fail={("playlists", "insert"): FakeHttpError(401, "youtubeSignupRequired")})
    provider, _ = live(api)
    with pytest.raises(ChannelRequiredError):
        provider.create_playlist("t", "d")


def test_deleted_video_is_not_found():
    provider, _ = live()
    with pytest.raises(NotFoundError):
        provider.get_video("deletedVid1")


def test_error_messages_never_contain_raw_response_body():
    error = map_exception(FakeHttpError(401, "authError", extra="token ya29.SECRET leaked"))
    assert isinstance(error, AuthRequiredError)
    assert "ya29" not in error.message


def test_refresh_error_and_network_error_mapping():
    class RefreshError(Exception):
        pass

    assert isinstance(map_exception(RefreshError("expired")), AuthRequiredError)
    assert isinstance(map_exception(TimeoutError("slow")), ProviderError)


def test_not_logged_in_fails_closed_with_auth_required():
    def factory():
        raise AuthRequiredError("No saved YouTube authorisation was found.")

    provider = LiveYouTubeProvider(factory)
    with pytest.raises(AuthRequiredError):
        provider.get_video("pyAcadem001")
    assert provider.units_used == 0
