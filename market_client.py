import asyncio
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp import ClientSession

async def main():
    server = StdioServerParameters(
        command="uv",
        args=["run", "--env-file", ".env", "python", "market_server.py"],
        env={"MCP_LOG_LEVEL": "WARNING"},
    )

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("\n=== TOOLS ===")
            for t in tools.tools:
                print("-", t.name)

            print("\n=== PRICE AAPL (x3) ===")
            for i in range(3):
                r = await session.call_tool("get_share_price_tool", {"symbol": "AAPL"})
                # r.content[0].text = JSON string
                txt = r.content[0].text if r.content else "{}"
                print("AAPL =", txt)

if __name__ == "__main__":
    asyncio.run(main())
