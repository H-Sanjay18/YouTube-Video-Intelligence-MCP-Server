"""Shared pytest fixtures. Everything here is offline (TQ-005)."""

from __future__ import annotations

import json

import pytest

from ytmcp.providers.fixture import DATA_DIR, FixtureProvider
from ytmcp.quota import QuotaLedger


@pytest.fixture
def provider() -> FixtureProvider:
    return FixtureProvider()


@pytest.fixture
def ledger() -> QuotaLedger:
    return QuotaLedger(daily_limit=10_000)


@pytest.fixture
def make_provider(tmp_path):
    """Build a FixtureProvider with a modified synthetic account, e.g. no likes or no channel."""

    def _make(fail_on: dict | None = None, **account_overrides) -> FixtureProvider:
        account = json.loads((DATA_DIR / "account.json").read_text(encoding="utf-8"))
        account.update(account_overrides)
        path = tmp_path / "account.json"
        path.write_text(json.dumps(account), encoding="utf-8")
        return FixtureProvider(account_path=path, fail_on=fail_on)

    return _make
