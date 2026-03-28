import asyncio
import os
from dotenv import load_dotenv

from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp import ClientSession

async def main():
    load_dotenv()

    api_key = (os.getenv("BRAVE_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError("BRAVE_API_KEY manquant dans .env")

    # Repo Brave: NPX + env BRAVE_API_KEY (transport stdio possible) :contentReference[oaicite:18]{index=18}
    server = StdioServerParameters(
        command="npx",
        args=["-y", "@brave/brave-search-mcp-server", "--transport", "stdio"],
        env={"BRAVE_API_KEY": api_key},
    )

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("\n=== TOOLS ===")
            for t in tools.tools:
                print("-", t.name)

            print("\n=== CALL brave_web_search ===")
            res = await session.call_tool(
                "brave_web_search",
                {
                    "query": "Amazon stock price news",
                    "search_lang": "en",
                    "count": 5
                },
            )
            # res.content est souvent une liste de TextContent
            for c in res.content:
                if getattr(c, "type", "") == "text":
                    print(c.text[:1200])

if __name__ == "__main__":
    asyncio.run(main())
