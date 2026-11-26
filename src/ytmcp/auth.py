"""OAuth for the live provider (NFR-003, NFR-004) - see ADR-0006.

* Tokens live in the OS credential store (keyring), never in the repo, cache or logs.
* Minimum scopes: read-only by default; the write scope only when writes are enabled.
* Testing-mode refresh tokens expire after 7 days: we fail closed with AUTH_REQUIRED
  and tell the user to run `python -m ytmcp.auth login` again.

CLI:
    python -m ytmcp.auth login [--write] [--client-secrets PATH]
    python -m ytmcp.auth status
    python -m ytmcp.auth logout          (DATA-001: disconnect deletes the local token)
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from ytmcp.errors import AuthRequiredError

KEYRING_SERVICE = "ytmcp"
KEYRING_USER = "youtube-oauth-token"
READ_SCOPE = "https://www.googleapis.com/auth/youtube.readonly"
WRITE_SCOPE = "https://www.googleapis.com/auth/youtube"  # needed for playlists.insert


def scopes_for(enable_writes: bool) -> list[str]:
    return [WRITE_SCOPE] if enable_writes else [READ_SCOPE]


def has_required_scopes(granted: set[str], enable_writes: bool) -> bool:
    if enable_writes:
        return WRITE_SCOPE in granted
    return READ_SCOPE in granted or WRITE_SCOPE in granted  # write scope also allows reads


class TokenStore:
    """Thin wrapper around keyring so tests can inject an in-memory backend."""

    def __init__(self, backend=None) -> None:
        if backend is None:
            import keyring as backend  # optional dependency, imported lazily
        self._backend = backend

    def load(self) -> str | None:
        return self._backend.get_password(KEYRING_SERVICE, KEYRING_USER)

    def save(self, token_json: str) -> None:
        self._backend.set_password(KEYRING_SERVICE, KEYRING_USER, token_json)

    def delete(self) -> None:
        try:
            self._backend.delete_password(KEYRING_SERVICE, KEYRING_USER)
        except Exception:  # noqa: BLE001 - nothing stored is fine
            pass


def load_credentials(store: TokenStore, enable_writes: bool, env=None):
    """Return valid google Credentials or raise AuthRequiredError (fail closed)."""
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    env = os.environ if env is None else env
    raw = env.get("YTMCP_TOKEN_JSON") or store.load()  # env var only for the scheduled CI job
    if not raw:
        raise AuthRequiredError("No saved YouTube authorisation was found.")
    try:
        info = json.loads(raw)
        creds = Credentials.from_authorized_user_info(info)
    except (ValueError, KeyError) as exc:
        raise AuthRequiredError("The saved YouTube authorisation is unreadable.") from exc

    granted = set(creds.scopes or info.get("scopes") or [])
    if not has_required_scopes(granted, enable_writes):
        raise AuthRequiredError(
            "The saved authorisation does not include the scope this action needs.",
            next_action="Run `python -m ytmcp.auth login --write` to grant playlist access."
            if enable_writes else None,
        )
    if not creds.valid:
        if not creds.refresh_token:
            raise AuthRequiredError("The saved YouTube authorisation has expired.")
        try:
            creds.refresh(Request())
        except RefreshError as exc:
            raise AuthRequiredError(
                "The YouTube authorisation expired or was revoked "
                "(Testing-mode refresh tokens last 7 days)."
            ) from exc
        if not env.get("YTMCP_TOKEN_JSON"):
            store.save(creds.to_json())
    return creds


def login(client_secrets: str, enable_writes: bool, store: TokenStore) -> None:
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(client_secrets, scopes=scopes_for(enable_writes))
    creds = flow.run_local_server(port=0, open_browser=True)
    store.save(creds.to_json())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m ytmcp.auth")
    sub = parser.add_subparsers(dest="command", required=True)
    p_login = sub.add_parser("login", help="authorise this app with your Google account")
    p_login.add_argument("--write", action="store_true", help="also allow playlist creation")
    p_login.add_argument("--client-secrets",
                         default=os.environ.get("YTMCP_CLIENT_SECRETS", "client_secret.json"))
    sub.add_parser("status", help="show whether a token is stored (never prints it)")
    sub.add_parser("logout", help="delete the stored token")
    args = parser.parse_args(argv)

    store = TokenStore()
    if args.command == "login":
        login(args.client_secrets, args.write, store)
        print("Authorised. Token saved in the OS credential store.")
    elif args.command == "status":
        raw = store.load()
        scopes = json.loads(raw).get("scopes", []) if raw else []
        print(f"Token stored: {'yes' if raw else 'no'}; scopes: {scopes}")
    else:
        store.delete()
        print("Local token deleted. (Remote playlists are not affected.)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
