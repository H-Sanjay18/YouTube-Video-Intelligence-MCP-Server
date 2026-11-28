"""TQ-003: FR-005/FR-006 end-to-end, and the video-to-playlist skill flow, over MCP stdio."""

EXPECTED_TOOLS = {
    "get_video_details", "find_similar_videos", "find_similar_channels", "recommend_videos",
    "analyze_engagement", "propose_playlist", "confirm_playlist", "cancel_playlist_proposal",
}


def test_fr009_all_feature_groups_are_discoverable(mcp_run):
    async def scenario(mcp):
        listed = await mcp.session.list_tools()
        return {tool.name for tool in listed.tools}

    assert EXPECTED_TOOLS <= mcp_run(scenario)


def test_fr005_fr006_propose_then_confirm_via_mcp(mcp_run):
    async def scenario(mcp):
        proposal = await mcp.call("propose_playlist", {
            "topic": "python", "total_minutes": 120, "max_video_minutes": 20, "language": "en"})
        bad = await mcp.call("confirm_playlist", {"proposal_id": proposal["proposal_id"],
                                                  "digest": proposal["digest"],
                                                  "confirmation_code": "ZZ9999"})
        good = await mcp.call("confirm_playlist", {"proposal_id": proposal["proposal_id"],
                                                   "digest": proposal["digest"],
                                                   "confirmation_code": proposal["confirmation_code"]})
        return proposal, bad, good

    proposal, bad, good = mcp_run(scenario)
    assert proposal["status"] == "proposed" and proposal["items"]
    assert bad["error"]["code"] == "CONFIRMATION_REJECTED"
    assert good["status"] == "created" and good["privacy"] == "private"


def test_cancel_makes_zero_writes_via_mcp(mcp_run):
    async def scenario(mcp):
        proposal = await mcp.call("propose_playlist", {
            "topic": "linear algebra", "total_minutes": 30, "max_video_minutes": 20})
        cancelled = await mcp.call("cancel_playlist_proposal", {"proposal_id": proposal["proposal_id"]})
        after = await mcp.call("confirm_playlist", {"proposal_id": proposal["proposal_id"],
                                                    "digest": proposal["digest"],
                                                    "confirmation_code": proposal["confirmation_code"]})
        return cancelled, after

    cancelled, after = mcp_run(scenario)
    assert cancelled["state"] == "cancelled"
    assert after["error"]["code"] == "CONFIRMATION_REJECTED"


def test_video_to_playlist_skill_flow_via_mcp(mcp_run):
    """SK-005 order: summary -> similar videos -> proposal -> confirmation -> creation + analysis."""

    async def scenario(mcp):
        details = await mcp.call("get_video_details", {"video": "mlSimple003"})
        similar = await mcp.call("find_similar_videos", {"video": "mlSimple003", "k": 10})
        ids = [r["video"]["id"] for r in similar["results"]]
        proposal = await mcp.call("propose_playlist", {
            "topic": "neural networks machine learning", "total_minutes": 60,
            "max_video_minutes": 20, "language": "en", "candidate_video_ids": ids})
        created = await mcp.call("confirm_playlist", {
            "proposal_id": proposal["proposal_id"], "digest": proposal["digest"],
            "confirmation_code": proposal["confirmation_code"]})
        return details, ids, proposal, created

    details, ids, proposal, created = mcp_run(scenario)
    assert details["video"]["id"] == "mlSimple003"
    assert {i["id"] for i in proposal["items"]} <= set(ids)
    assert created["status"] == "created"
    assert created["analysis"]["videos"] == len(proposal["items"])
