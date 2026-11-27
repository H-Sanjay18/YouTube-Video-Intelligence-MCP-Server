"""TQ-003 / FR-009: server start, resources and the read-only fetch used by local-check."""


def test_core_tool_is_discoverable(mcp_run):
    async def scenario(mcp):
        listed = await mcp.session.list_tools()
        return {tool.name for tool in listed.tools}

    assert "get_video_details" in mcp_run(scenario)


def test_capability_and_quota_resources(mcp_run):
    async def scenario(mcp):
        return await mcp.read("ytmcp://capabilities"), await mcp.read("ytmcp://quota")

    capabilities, quota = mcp_run(scenario)
    assert capabilities["provider"] == "fixture"
    assert "FR-001 similar videos" in capabilities["feature_groups"]
    assert quota["daily_limit"] == 10_000


def test_get_video_details_read_only_fetch(mcp_run):
    async def scenario(mcp):
        return await mcp.call("get_video_details", {"video": "https://youtu.be/pyAcadem002"})

    result = mcp_run(scenario)
    assert result["status"] == "ok"
    assert result["video"]["id"] == "pyAcadem002"
    assert "untrusted" in result["untrusted_metadata_notice"].lower()


def test_invalid_input_returns_typed_error(mcp_run):
    async def scenario(mcp):
        return await mcp.call("get_video_details", {"video": "not a video id!"})

    result = mcp_run(scenario)
    assert result["status"] == "error"
    assert result["error"]["code"] == "INVALID_INPUT"
    assert result["request_id"]


def test_schema_bounds_reject_overlong_input(mcp_run):
    async def scenario(mcp):
        return await mcp.raw("get_video_details", {"video": "x" * 500})

    assert mcp_run(scenario).isError  # rejected by the JSON schema before any provider call
