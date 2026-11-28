"""Playlist proposal and confirmed creation (FR-005, FR-006, FR-007) - ADR-0003.

Two separate steps, so nothing is ever written without the user's say-so:

    propose(constraints)       ->  preview + proposal_id + digest + one-time confirmation code
    confirm(id, digest, code)  ->  creates a PRIVATE playlist, only if every check passes

Proposal state machine (SRS B.7):
    proposed  --confirm ok-->  creating  --all inserted-->  completed
    creating  --an insert failed-->  partial   (never auto-retried)
    proposed  --cancel-->  cancelled
    proposed  --15 minutes pass-->  expired

The selection rules themselves live in playlist_rules.py.
"""

from __future__ import annotations

import hmac
import secrets
import string
import time
from dataclasses import dataclass, field
from typing import Callable

from ytmcp.durations import format_duration
from ytmcp.errors import (
    ConfirmationError,
    NoFeasibleProposalError,
    WritesDisabledError,
    YTMCPError,
)
from ytmcp.models import UNTRUSTED_NOTE, Video
from ytmcp.providers.base import YouTubeProvider
from ytmcp.quota import QuotaLedger
from ytmcp.services.playlist_rules import (
    MAX_CANDIDATES,
    PlaylistConstraints,
    analyse_playlist,
    compute_digest,
    select_videos,
)
from ytmcp.validation import parse_video_id, sanitize_text

CODE_ALPHABET = string.ascii_uppercase + string.digits


@dataclass
class Proposal:
    proposal_id: str
    account_id: str
    constraints: PlaylistConstraints
    items: list[Video]
    digest: str
    confirmation_code: str
    expires_at: float
    state: str = "proposed"
    result: dict | None = field(default=None)

    @property
    def total_seconds(self) -> int:
        return sum(v.duration_seconds or 0 for v in self.items)


class PlaylistService:
    def __init__(self, provider: YouTubeProvider, ledger: QuotaLedger, *, ttl_seconds: int = 900,
                 writes_enabled: bool = True, clock: Callable[[], float] = time.time) -> None:
        self.provider = provider
        self.ledger = ledger
        self.ttl_seconds = ttl_seconds
        self.writes_enabled = writes_enabled
        self.clock = clock
        self.proposals: dict[str, Proposal] = {}

    # Step 1 -----------------------------------------------------------------------------
    def propose(self, constraints: PlaylistConstraints,
                candidate_video_ids: list[str] | None = None) -> dict:
        if candidate_video_ids:
            ids = list(dict.fromkeys(parse_video_id(v) for v in candidate_video_ids))[:MAX_CANDIDATES]
            candidates = self.provider.get_videos(ids)
        else:
            candidates = self.provider.search_videos(constraints.topic, max_results=50,
                                                     language=constraints.language)
        selected, rejected = select_videos(candidates, constraints)
        if not selected:
            raise NoFeasibleProposalError(
                "No candidate video satisfies all the constraints.",
                details={"candidates_considered": len(candidates), "rejected": dict(rejected),
                         "constraints": constraints.to_dict()},
            )

        account = self.provider.account_id()
        proposal = Proposal(
            proposal_id="prop-" + secrets.token_hex(4),
            account_id=account,
            constraints=constraints,
            items=selected,
            digest=compute_digest(account, constraints, [v.id for v in selected]),
            confirmation_code="".join(secrets.choice(CODE_ALPHABET) for _ in range(6)),
            expires_at=self.clock() + self.ttl_seconds,
        )
        self.proposals[proposal.proposal_id] = proposal
        unused = constraints.total_seconds - proposal.total_seconds
        return {
            "status": "proposed",
            "proposal_id": proposal.proposal_id,
            "digest": proposal.digest,
            "confirmation_code": proposal.confirmation_code,
            "expires_in_minutes": self.ttl_seconds // 60,
            "account_id": account,
            "privacy": "private",
            "constraints": constraints.to_dict(),
            "items": [{"position": n, "id": v.id, "title": sanitize_text(v.title, 150),
                       "channel": sanitize_text(v.channel_title, 80),
                       "duration": format_duration(v.duration_seconds), "language": v.language}
                      for n, v in enumerate(selected, start=1)],
            "total_duration": format_duration(proposal.total_seconds),
            "unused_budget": format_duration(unused),
            "candidates_considered": len(candidates),
            "rejected_candidates": dict(rejected),
            "untrusted_metadata_notice": UNTRUSTED_NOTE,
            "next_step": "Show this preview to the user. Call confirm_playlist ONLY if the user "
                         "types the confirmation code themselves. Nothing has been created yet.",
            "summary": f"Proposed {len(selected)} videos, total {format_duration(proposal.total_seconds)}"
                       f" of {format_duration(constraints.total_seconds)} "
                       f"(unused {format_duration(unused)}). Awaiting user confirmation.",
        }

    # Step 2 -----------------------------------------------------------------------------
    def confirm(self, proposal_id: str, digest: str, confirmation_code: str) -> dict:
        proposal = self.proposals.get(proposal_id)
        if proposal is None:
            raise ConfirmationError("Unknown proposal ID.")
        if proposal.state in {"completed", "partial"}:
            # Replay: return the stored outcome, perform NO new writes (NFR-002).
            return {**proposal.result, "replayed": True}
        if proposal.state != "proposed":
            raise ConfirmationError(f"Proposal is {proposal.state} and can no longer be confirmed.")
        if self.clock() > proposal.expires_at:
            proposal.state = "expired"
            raise ConfirmationError("Proposal has expired (15-minute limit).")
        if not hmac.compare_digest(str(digest), proposal.digest):
            raise ConfirmationError("Digest does not match the proposal the user saw.")
        if not hmac.compare_digest(str(confirmation_code).strip().upper(),
                                   proposal.confirmation_code):
            raise ConfirmationError("Confirmation code is wrong.")
        if self.provider.account_id() != proposal.account_id:
            raise ConfirmationError("Proposal belongs to a different account.")
        if not self.writes_enabled:
            raise WritesDisabledError("Playlist creation is disabled in this configuration.")

        calls = {"playlists.insert": 1, "playlistItems.insert": len(proposal.items)}
        with self.ledger.reserve("confirm_playlist", calls, self.provider):
            return self._create(proposal)

    def _create(self, proposal: Proposal) -> dict:
        c = proposal.constraints
        title = f"{sanitize_text(c.topic, 60).title()} - curated playlist"
        description = (f"Created by YouTube Intelligence MCP: {len(proposal.items)} videos, "
                       f"{format_duration(proposal.total_seconds)} total, "
                       f"max {c.max_video_seconds // 60} min each.")
        proposal.state = "creating"
        try:
            playlist_id = self.provider.create_playlist(title, description)
        except YTMCPError:
            proposal.state = "proposed"  # nothing was written; the user may retry
            raise

        inserted: list[str] = []
        for video in proposal.items:
            try:
                self.provider.add_playlist_item(playlist_id, video.id)
                inserted.append(video.id)
            except YTMCPError as exc:
                proposal.state = "partial"
                proposal.result = {
                    "status": "partial",
                    "playlist_id": playlist_id,
                    "inserted_video_ids": inserted,
                    "failed_video_id": video.id,
                    "error_code": exc.code,
                    "summary": f"Playlist {playlist_id} was created but only {len(inserted)} of "
                               f"{len(proposal.items)} videos were added ({exc.code}). The failed "
                               "write was NOT retried automatically; check the playlist on YouTube "
                               "before trying again.",
                }
                return proposal.result

        proposal.state = "completed"
        proposal.result = {
            "status": "created",
            "playlist_id": playlist_id,
            "url": f"https://www.youtube.com/playlist?list={playlist_id}",
            "privacy": "private",
            "inserted_video_ids": inserted,
            "analysis": analyse_playlist(proposal.items),
            "summary": f"Created private playlist '{title}' with {len(inserted)} videos "
                       f"({format_duration(proposal.total_seconds)}).",
        }
        return proposal.result

    def cancel(self, proposal_id: str) -> dict:
        proposal = self.proposals.get(proposal_id)
        if proposal is None:
            raise ConfirmationError("Unknown proposal ID.")
        if proposal.state == "proposed":
            proposal.state = "cancelled"
        return {"proposal_id": proposal_id, "state": proposal.state,
                "summary": f"Proposal {proposal_id} is {proposal.state}. No playlist was created."
                if proposal.state == "cancelled" else f"Proposal is already {proposal.state}."}
