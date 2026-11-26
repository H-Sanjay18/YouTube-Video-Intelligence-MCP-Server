"""TQ-009 / NFR-003 / NFR-004: minimum scopes, keyring storage, fail-closed auth."""

import json

import pytest

pytest.importorskip("google.oauth2.credentials")

from google.auth.exceptions import RefreshError  # noqa: E402
from google.oauth2.credentials import Credentials  # noqa: E402

from ytmcp.auth import (  # noqa: E402
    READ_SCOPE,
    WRITE_SCOPE,
    TokenStore,
    has_required_scopes,
    load_credentials,
    scopes_for,
)
from ytmcp.errors import AuthRequiredError  # noqa: E402


class MemoryKeyring:
    """Stands in for the OS credential store."""

    def __init__(self):
        self.data = {}

    def get_password(self, service, user):
        return self.data.get((service, user))

    def set_password(self, service, user, value):
        self.data[(service, user)] = value

    def delete_password(self, service, user):
        del self.data[(service, user)]


def token(scopes, expiry="2999-01-01T00:00:00Z"):
    return json.dumps({"token": "fake-access", "refresh_token": "fake-refresh",
                       "client_id": "fake-client", "client_secret": "fake-secret",
                       "scopes": scopes, "expiry": expiry})


def store_with(value):
    store = TokenStore(MemoryKeyring())
    if value:
        store.save(value)
    return store


def test_minimum_scopes():
    assert scopes_for(enable_writes=False) == [READ_SCOPE]
    assert scopes_for(enable_writes=True) == [WRITE_SCOPE]
    assert has_required_scopes({WRITE_SCOPE}, enable_writes=False)
    assert not has_required_scopes({READ_SCOPE}, enable_writes=True)


def test_missing_token_fails_closed():
    with pytest.raises(AuthRequiredError):
        load_credentials(store_with(None), enable_writes=False, env={})


def test_read_only_token_cannot_be_used_for_writes():
    with pytest.raises(AuthRequiredError) as info:
        load_credentials(store_with(token([READ_SCOPE])), enable_writes=True, env={})
    assert "--write" in info.value.next_action


def test_valid_token_is_loaded():
    creds = load_credentials(store_with(token([READ_SCOPE])), enable_writes=False, env={})
    assert creds.valid


def test_expired_refresh_token_asks_for_reauthorisation(monkeypatch):
    def refuse(self, request):
        raise RefreshError("invalid_grant: Token has been expired or revoked.")

    monkeypatch.setattr(Credentials, "refresh", refuse)
    store = store_with(token([READ_SCOPE], expiry="2020-01-01T00:00:00Z"))
    with pytest.raises(AuthRequiredError) as info:
        load_credentials(store, enable_writes=False, env={})
    assert "7 days" in info.value.message
    assert "login" in info.value.next_action


def test_unreadable_token_fails_closed():
    with pytest.raises(AuthRequiredError):
        load_credentials(store_with("{not json"), enable_writes=False, env={})


def test_logout_deletes_token_and_is_idempotent():
    store = store_with(token([READ_SCOPE]))
    store.delete()
    store.delete()
    assert store.load() is None
