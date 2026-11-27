"""MCP tools for FR-001 (similar videos) and FR-002 (similar channels)."""

from __future__ import annotations

from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ytmcp.services.similarity import MAX_CHANNEL_CANDIDATES, SimilarityService
from ytmcp.tooling import AppContext, run_tool

# Worst-case API calls per workflow (the quota guard multiplies reads by retries).
SIMILAR_VIDEOS_CALLS = {"videos.list": 2, "search.list": 1}
SIMILAR_CHANNELS_CALLS = {
    "channels.list": 2 + (MAX_CHANNEL_CANDIDATES + 1),  # seed + search details + uploads lookups
    "search.list": 1,
    "playlistItems.list": MAX_CHANNEL_CANDIDATES + 1,
    "videos.list": MAX_CHANNEL_CANDIDATES + 1,  # one batch of <=50 IDs per channel sample
}


def register_similarity_tools(mcp: FastMCP, ctx: AppContext) -> None:
    service = SimilarityService(ctx.provider)

    @mcp.tool()
    def find_similar_videos(
        video: Annotated[str, Field(description="Seed video URL or 11-character ID", max_length=200)],
        k: Annotated[int, Field(ge=1, le=20, description="How many results (1-20)")] = 10,
    ) -> dict:
        """FR-001: rank videos similar to a seed video using metadata only."""

        def work() -> dict:
            with ctx.ledger.reserve("find_similar_videos", SIMILAR_VIDEOS_CALLS, ctx.provider):
                return service.similar_videos(video, k)

        return run_tool(work)

    @mcp.tool()
    def find_similar_channels(
        channel: Annotated[str, Field(description="Channel ID (UC...), @handle or channel URL",
                                      max_length=200)],
        k: Annotated[int, Field(ge=1, le=20, description="How many results (1-20)")] = 10,
    ) -> dict:
        """FR-002: rank channels similar to a seed channel using metadata only."""

        def work() -> dict:
            with ctx.ledger.reserve("find_similar_channels", SIMILAR_CHANNELS_CALLS, ctx.provider):
                return service.similar_channels(channel, k)

        return run_tool(work)
