"""TQ-002: propose -> confirm -> create orchestration, including partial writes (FR-005..FR-007)."""

import pytest

from ytmcp.errors import (
    ChannelRequiredError,
    NoFeasibleProposalError,
    QuotaExceededError,
    error_from_provider,
)
from ytmcp.quota import QuotaLedger
from ytmcp.services.playlist import PlaylistService
from ytmcp.services.playlist_rules import PlaylistConstraints

TWO_HOURS_PYTHON = PlaylistConstraints.from_minutes("python", 120, 20, "en")


def confirm_ok(service, proposal):
    return service.confirm(proposal["proposal_id"], proposal["digest"], proposal["confirmation_code"])


def test_proposal_satisfies_all_constraints(provider, ledger):
    proposal = PlaylistService(provider, ledger).propose(TWO_HOURS_PYTHON)
    items = provider.get_videos([i["id"] for i in proposal["items"]])
    assert sum(v.duration_seconds for v in items) <= 120 * 60
    assert all(v.duration_seconds <= 20 * 60 for v in items)
    assert all(v.language == "en" for v in items)
    assert proposal["privacy"] == "private"
    assert provider.created_playlists == {}  # a proposal writes nothing


def test_confirmed_proposal_creates_private_playlist_with_analysis(provider, ledger):
    service = PlaylistService(provider, ledger)
    proposal = service.propose(TWO_HOURS_PYTHON)
    result = confirm_ok(service, proposal)
    assert result["status"] == "created"
    assert provider.created_playlists[result["playlist_id"]] == [i["id"] for i in proposal["items"]]
    assert result["analysis"]["videos"] == len(proposal["items"])


def test_candidates_from_similar_videos_are_used(provider, ledger):
    service = PlaylistService(provider, ledger)
    proposal = service.propose(PlaylistConstraints.from_minutes("python", 30, 20, "en"),
                               candidate_video_ids=["pyFastLn002", "dsaCodes002", "cookQuik001"])
    assert {i["id"] for i in proposal["items"]} <= {"pyFastLn002", "dsaCodes002"}


def test_no_feasible_proposal_lists_failed_constraints(provider, ledger):
    with pytest.raises(NoFeasibleProposalError) as info:
        PlaylistService(provider, ledger).propose(PlaylistConstraints.from_minutes("python", 3, 2, "en"))
    assert info.value.details["rejected"]


def test_partial_insert_failure_returns_partial_and_does_not_retry(provider, ledger, monkeypatch):
    service = PlaylistService(provider, ledger)
    proposal = service.propose(TWO_HOURS_PYTHON)
    original = provider.add_playlist_item
    attempts = []

    def flaky(playlist_id, video_id):
        attempts.append(video_id)
        if len(attempts) == 3:
            raise error_from_provider("backendError", 500)
        original(playlist_id, video_id)

    monkeypatch.setattr(provider, "add_playlist_item", flaky)
    result = confirm_ok(service, proposal)
    assert result["status"] == "partial"
    assert len(result["inserted_video_ids"]) == 2
    assert result["failed_video_id"] == proposal["items"][2]["id"]
    assert len(attempts) == 3  # stopped at the failure, no automatic retry

    replay = confirm_ok(service, proposal)  # confirming again must NOT write again
    assert replay["replayed"] is True and len(attempts) == 3


def test_account_without_channel(make_provider, ledger):
    p = make_provider(has_channel=False)
    service = PlaylistService(p, ledger)
    proposal = service.propose(TWO_HOURS_PYTHON)
    with pytest.raises(ChannelRequiredError):
        confirm_ok(service, proposal)
    assert service.proposals[proposal["proposal_id"]].state == "proposed"  # nothing written


def test_confirm_rejected_when_quota_cannot_cover_all_inserts(provider):
    ledger = QuotaLedger(daily_limit=100)
    service = PlaylistService(provider, QuotaLedger())
    proposal = service.propose(TWO_HOURS_PYTHON)
    service.ledger = ledger
    with pytest.raises(QuotaExceededError):
        confirm_ok(service, proposal)
    assert provider.created_playlists == {}
