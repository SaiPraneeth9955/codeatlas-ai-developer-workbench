"""Exercise the MCP wire protocol over a real stdio subprocess."""

import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client


async def run():
    child = StdioServerParameters(command=sys.executable, args=["-m", "codeatlas.mcp_server"])
    async with stdio_client(child) as (reader, writer), ClientSession(reader, writer) as client:
        initial = await client.initialize()
        tools = await client.list_tools()
        assert "search_code" in {item.name for item in tools.tools}
        result = await client.call_tool(
            "search_code", {"repository": "parcel-ledger", "query": "quote_parcel"}
        )
        assert not result.isError, result
        item = result.content[0]
        assert isinstance(item, types.TextContent)
        payload = result.structuredContent or json.loads(item.text)
        assert payload["hits"][0]["path"] == "app/rules.py"
        rejected = await client.call_tool(
            "get_dependency_context", {"repository": "parcel-ledger", "path": "../../outside.py"}
        )
        assert rejected.isError
        print(
            f"MCP {initial.protocolVersion}: {len(tools.tools)} tools, search and scope denial verified"
        )


if __name__ == "__main__":
    asyncio.run(run())
