"""TQ-003: FR-003 and FR-004 end-to-end through the MCP stdio interface."""


def test_fr003_recommendations_via_mcp(mcp_run):
    async def scenario(mcp):
        return await mcp.call("recommend_videos", {"k": 5})

    result = mcp_run(scenario)
    assert result["status"] == "ok"
    assert 0 < len(result["results"]) <= 5
    assert all(r["contributing_signals"] for r in result["results"])


def test_fr004_engagement_analysis_with_comparison_via_mcp(mcp_run):
    async def scenario(mcp):
        return await mcp.call("analyze_engagement", {
            "period_a_start": "2025-01-01", "period_a_end": "2026-01-01",
            "period_b_start": "2026-01-01", "period_b_end": "2027-01-01"})

    result = mcp_run(scenario)
    assert result["status"] == "ok"
    assert result["comparison"]["change_b_minus_a"]["playlists"] == 6
    assert result["top_channels"]
    assert "not watch time" in result["note"]
