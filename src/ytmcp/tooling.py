"""Shared plumbing for MCP tool modules.

`run_tool` gives every tool the same behaviour:
  * attaches a request_id to every result (FR-008)
  * converts typed errors into structured error results (never a stack trace)
  * logs to stderr only (stdout is reserved for the MCP stdio protocol)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable

from ytmcp.config import Settings
from ytmcp.errors import YTMCPError, error_result, new_request_id
from ytmcp.providers.base import YouTubeProvider
from ytmcp.quota import QuotaLedger

log = logging.getLogger("ytmcp")


@dataclass
class AppContext:
    """Objects shared by all tool modules for the lifetime of one server process."""

    provider: YouTubeProvider
    ledger: QuotaLedger
    settings: Settings


def run_tool(work: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    request_id = new_request_id()
    try:
        result = work()
    except YTMCPError as exc:
        log.warning("request_id=%s failed code=%s", request_id, exc.code)
        return error_result(exc, request_id)
    except Exception:  # noqa: BLE001 - last-resort guard, details go to stderr only
        log.exception("request_id=%s unexpected error", request_id)
        return error_result(YTMCPError("Unexpected internal error."), request_id)
    result.setdefault("status", "ok")
    result["request_id"] = request_id
    return result
