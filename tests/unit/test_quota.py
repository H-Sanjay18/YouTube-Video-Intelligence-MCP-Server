"""NFR-010 / TQ-006: quota reservation happens before any API call."""

import pytest

from ytmcp.errors import QuotaExceededError
from ytmcp.quota import MAX_RETRIES, QuotaLedger


def test_estimate_includes_read_retries_but_not_write_retries():
    assert QuotaLedger.estimate({"search.list": 1}) == 100 * (1 + MAX_RETRIES)
    assert QuotaLedger.estimate({"playlists.insert": 1, "playlistItems.insert": 2}) == 150


def test_unknown_method_blocks_execution():
    with pytest.raises(ValueError):
        QuotaLedger.estimate({"videos.delete": 1})


def test_workflow_over_budget_is_rejected_with_zero_api_calls(provider):
    ledger = QuotaLedger(daily_limit=200)  # less than one worst-case search (300)
    with pytest.raises(QuotaExceededError) as info:
        with ledger.reserve("search", {"search.list": 1}, provider):
            provider.search_videos("python")  # must never run
    assert provider.units_used == 0
    assert ledger.used == 0 and ledger.reserved == 0
    assert info.value.details["required"] == 300


def test_successful_workflow_records_actual_spend(provider, ledger):
    with ledger.reserve("search", {"search.list": 1, "videos.list": 1}, provider) as reserved:
        assert ledger.reserved == reserved
        provider.search_videos("python")
    assert ledger.reserved == 0
    assert ledger.used == 101  # search 100 + videos.list 1
    assert ledger.status()["recent"][-1]["spent"] == 101


def test_reservation_is_released_when_workflow_fails(provider, ledger):
    with pytest.raises(RuntimeError):
        with ledger.reserve("x", {"videos.list": 1}, provider):
            raise RuntimeError("boom")
    assert ledger.reserved == 0
