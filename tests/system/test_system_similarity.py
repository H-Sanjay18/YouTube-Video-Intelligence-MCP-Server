"""TQ-003: FR-001 and FR-002 end-to-end through the MCP stdio interface."""


def test_fr001_similar_videos_via_mcp(mcp_run):
    async def scenario(mcp):
        return await mcp.call("find_similar_videos",
                              {"video": "https://www.youtube.com/watch?v=pyAcadem002", "k": 5})

    result = mcp_run(scenario)
    assert result["status"] == "ok"
    assert 0 < len(result["results"]) <= 5
    assert result["results"][0]["video"]["id"] == "pyFastLn002"
    assert "score" in result["results"][0] and "explanation" in result["results"][0]


def test_fr002_similar_channels_via_mcp(mcp_run):
    async def scenario(mcp):
        return await mcp.call("find_similar_channels", {"channel": "@mlmadesimple", "k": 3})

    result = mcp_run(scenario)
    assert result["status"] == "ok"
    assert result["results"][0]["channel"]["id"] == "UCMathWithMaya0000000000"


def test_schema_bounds_reject_out_of_range_k(mcp_run):
    async def scenario(mcp):
        return await mcp.raw("find_similar_videos", {"video": "pyAcadem002", "k": 500})

    assert mcp_run(scenario).isError  # NFR-005: rejected by the JSON schema (k must be 1-20)


def test_quota_too_small_rejects_before_any_call(mcp_run):
    """TQ-006 through the full stack: daily quota 50 < worst case of a search workflow."""

    async def scenario(mcp):
        result = await mcp.call("find_similar_videos", {"video": "pyAcadem002", "k": 5})
        quota = await mcp.read("ytmcp://quota")
        return result, quota

    result, quota = mcp_run(scenario, env={"YTMCP_DAILY_QUOTA": "50"})
    assert result["error"]["code"] == "QUOTA_EXCEEDED"
    assert quota["used"] == 0
