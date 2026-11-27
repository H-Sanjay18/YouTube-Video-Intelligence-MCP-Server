"""System-test harness (TQ-003): start the real server as a subprocess and talk to it
through the official MCP Python client over stdio, exactly like Claude Desktop would."""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any, Awaitable, Callable

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import AnyUrl


class McpCaller:
    def __init__(self, session: ClientSession) -> None:
        self.session = session

    async def raw(self, name: str, args: dict | None = None):
        return await self.session.call_tool(name, args or {})

    async def call(self, name: str, args: dict | None = None) -> dict[str, Any]:
        result = await self.raw(name, args)
        assert not result.isError, result.content
        return json.loads(result.content[0].text)  # NFR-013: everything is readable text

    async def read(self, uri: str) -> dict[str, Any]:
        result = await self.session.read_resource(AnyUrl(uri))
        return json.loads(result.contents[0].text)


def run_mcp(scenario: Callable[[McpCaller], Awaitable[Any]], env: dict | None = None) -> Any:
    params = StdioServerParameters(command=sys.executable, args=["-m", "ytmcp"],
                                   env={"YTMCP_PROVIDER": "fixture", **(env or {})})

    async def main() -> Any:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await scenario(McpCaller(session))

    return asyncio.run(main())


@pytest.fixture
def mcp_run():
    return run_mcp
