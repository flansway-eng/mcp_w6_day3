import asyncio
import os
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

async def main():
    key = (os.getenv("BRAVE_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("BRAVE_API_KEY manquant (lance avec: uv run --env-file .env python brave_smoke.py)")

    params = StdioServerParameters(
        command="npx",
        args=["-y", "@brave/brave-search-mcp-server", "--transport", "stdio"],
        env={"BRAVE_API_KEY": key, "MCP_LOG_LEVEL": "WARNING"},
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("=== TOOLS ===")
            for t in tools.tools:
                print("-", t.name)

            print("\n=== SEARCH (AAPL news) ===")
            r = await session.call_tool("brave_web_search", {"query": "AAPL stock news", "count": 5})
            for c in r.content:
                print(c.text[:1200])

if __name__ == "__main__":
    asyncio.run(main())
