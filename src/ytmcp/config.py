"""Runtime settings, read from environment variables (never from committed files)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class Settings:
    provider: str = "fixture"  # "fixture" (offline, default) or "live" (real YouTube API)
    daily_quota: int = 10_000  # YouTube default project quota (units per day)
    enable_writes: bool = False  # live mode only: allow playlist creation (needs the write scope)
    proposal_ttl_seconds: int = 900  # FR-006: proposals expire after 15 minutes


def _flag(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if env is None else env
    provider = env.get("YTMCP_PROVIDER", "fixture").strip().lower()
    if provider not in {"fixture", "live"}:
        raise ValueError(f"YTMCP_PROVIDER must be 'fixture' or 'live', got {provider!r}")
    return Settings(
        provider=provider,
        daily_quota=int(env.get("YTMCP_DAILY_QUOTA", "10000")),
        enable_writes=_flag(env.get("YTMCP_ENABLE_WRITES")),
        proposal_ttl_seconds=int(env.get("YTMCP_PROPOSAL_TTL", "900")),
    )
