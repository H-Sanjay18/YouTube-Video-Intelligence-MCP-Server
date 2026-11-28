"""MCP tools for FR-003 (recommendations) and FR-004 (engagement analysis)."""

from __future__ import annotations

from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ytmcp.services.analytics import AnalyticsService
from ytmcp.services.recommend import TOP_SUBSCRIPTIONS, RecommendationService
from ytmcp.tooling import AppContext, run_tool

SIGNAL_CALLS = {"videos.list": 3, "subscriptions.list": 1, "playlists.list": 1,
                "playlistItems.list": 10}
RECOMMEND_CALLS = {**SIGNAL_CALLS, "search.list": 1,
                   "channels.list": TOP_SUBSCRIPTIONS,
                   "playlistItems.list": SIGNAL_CALLS["playlistItems.list"] + TOP_SUBSCRIPTIONS,
                   "videos.list": SIGNAL_CALLS["videos.list"] + 1 + TOP_SUBSCRIPTIONS}

DateText = Annotated[str | None, Field(max_length=30, description="UTC date, e.g. 2026-01-31")]


def register_account_tools(mcp: FastMCP, ctx: AppContext) -> None:
    recommender = RecommendationService(ctx.provider)
    analytics = AnalyticsService(ctx.provider)

    @mcp.tool()
    def recommend_videos(
        k: Annotated[int, Field(ge=1, le=20, description="How many recommendations")] = 10,
        use_likes: bool = True,
        use_subscriptions: bool = True,
        use_playlists: bool = True,
    ) -> dict:
        """FR-003: recommend videos from the user's likes, subscriptions and playlists."""

        def work() -> dict:
            with ctx.ledger.reserve("recommend_videos", RECOMMEND_CALLS, ctx.provider):
                return recommender.recommend(k, use_likes, use_subscriptions, use_playlists)

        return run_tool(work)

    @mcp.tool()
    def analyze_engagement(
        use_likes: bool = True,
        use_subscriptions: bool = True,
        use_playlists: bool = True,
        period_a_start: DateText = None,
        period_a_end: DateText = None,
        period_b_start: DateText = None,
        period_b_end: DateText = None,
    ) -> dict:
        """FR-004: top channels/categories, duration mix, monthly trends and period comparison."""

        def work() -> dict:
            with ctx.ledger.reserve("analyze_engagement", SIGNAL_CALLS, ctx.provider):
                return analytics.analyze(use_likes, use_subscriptions, use_playlists,
                                         (period_a_start, period_a_end),
                                         (period_b_start, period_b_end))

        return run_tool(work)
