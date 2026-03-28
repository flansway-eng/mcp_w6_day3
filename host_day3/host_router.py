import asyncio
import json
import os
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

DAY2_DIR = Path.home() / "mesLabos" / "semaine6" / "mcp_w6_day2"
DAY3_DIR = Path.home() / "mesLabos" / "semaine6" / "mcp_w6_day3"

MIN_CASH_AFTER_BUY = 2000  # garde-fou simple et déterministe (novice)

async def main():
    brave_key = (os.getenv("BRAVE_API_KEY") or "").strip()
    if not brave_key:
        raise RuntimeError("BRAVE_API_KEY manquant. Lance: uv run --env-file ../.env python host_router.py")

    accounts_params = StdioServerParameters(
        command="bash",
        args=["-lc", f"cd {DAY2_DIR} && uv run python mcp_server_accounts.py"],
        env={"MCP_LOG_LEVEL": "WARNING"},
    )

    market_params = StdioServerParameters(
        command="bash",
        args=["-lc", f"cd {DAY3_DIR} && uv run --env-file .env python market_server.py"],
        env={"MCP_LOG_LEVEL": "WARNING"},
    )

    brave_params = StdioServerParameters(
        command="npx",
        args=["-y", "@brave/brave-search-mcp-server", "--transport", "stdio"],
        env={"BRAVE_API_KEY": brave_key, "MCP_LOG_LEVEL": "WARNING"},
    )

    async with stdio_client(accounts_params) as (ar, aw), stdio_client(market_params) as (mr, mw), stdio_client(brave_params) as (br, bw):
        async with ClientSession(ar, aw) as accounts, ClientSession(mr, mw) as market, ClientSession(br, bw) as brave:
            await accounts.initialize()
            await market.initialize()
            await brave.initialize()

            print("HOST Router (Day3 + Brave). Commandes:")
            print("- news AAPL")
            print("- research <texte>")
            print("- price AAPL")
            print("- buy AAPL 4")
            print("- report")
            print("- decide AAPL 1   (reco + confirmation)")
            print("- exit")

            while True:
                raw = input("\nYOU> ")
                q = " ".join(raw.strip().split())
                if q.lower() == "exit":
                    break

                # NEWS
                if q.lower().startswith("news "):
                    sym = q.split(None, 1)[1].strip().upper()
                    r = await brave.call_tool("brave_web_search", {"query": f"{sym} stock news", "count": 5, "search_lang": "en"})
                    print("ASSISTANT: Résultats (Top 5)")
                    for c in r.content:
                        print(c.text[:2000])
                    continue

                # RESEARCH
                if q.lower().startswith("research "):
                    query = q.split(None, 1)[1].strip()
                    r = await brave.call_tool("brave_web_search", {"query": query, "count": 5, "search_lang": "en"})
                    print("ASSISTANT: Résultats (Top 5)")
                    for c in r.content:
                        print(c.text[:2000])
                    continue

                # PRICE
                if q.lower().startswith("price "):
                    sym = q.split(None, 1)[1].strip().upper()
                    r = await market.call_tool("get_share_price_tool", {"symbol": sym})
                    print("ASSISTANT:", r.content[0].text)
                    continue

                # BUY (prix marché)
                if q.lower().startswith("buy "):
                    parts = q.split()
                    if len(parts) != 3:
                        print("ASSISTANT: format attendu: buy <SYMBOL> <SHARES>")
                        continue

                    sym = parts[1].upper()
                    shares = int(parts[2])

                    pr = await market.call_tool("get_share_price_tool", {"symbol": sym})
                    txt = pr.content[0].text
                    print("Market price:", txt)
                    obj = json.loads(txt)
                    if not obj.get("ok"):
                        print("ASSISTANT: prix marché indisponible.")
                        continue

                    price = float(obj["price"])
                    br2 = await accounts.call_tool("buy_shares_at_price_tool", {"symbol": sym, "shares": shares, "price": price})
                    print("ASSISTANT:", br2.content[0].text)
                    continue

                # REPORT
                if q.lower() == "report":
                    rr = await accounts.read_resource("report://account/10")
                    for c in rr.contents:
                        print(c.text)
                    continue

                # DECIDE (reco + confirmation)
                if q.lower().startswith("decide "):
                    parts = q.split()
                    if len(parts) not in (2, 3):
                        print("ASSISTANT: format attendu: decide <SYMBOL> [SHARES]")
                        continue
                    sym = parts[1].upper()
                    shares = int(parts[2]) if len(parts) == 3 else 1

                    # 1) Price
                    pr = await market.call_tool("get_share_price_tool", {"symbol": sym})
                    pobj = json.loads(pr.content[0].text)
                    if not pobj.get("ok"):
                        print("ASSISTANT: impossible de récupérer le prix marché.")
                        continue
                    mkt_price = float(pobj["price"])
                    price_int = int(round(mkt_price))
                    cost = price_int * shares

                    # 2) Cash
                    cb = await accounts.call_tool("get_balance_tool", {})
                    cash = int(float(cb.content[0].text))

                    remaining = cash - cost

                    # 3) News
                    news = await brave.call_tool("brave_web_search", {"query": f"{sym} stock news", "count": 5, "search_lang": "en"})
                    news_items = [c.text for c in news.content][:5]

                    # 4) Decision rule (deterministic)
                    if cash >= cost and remaining >= MIN_CASH_AFTER_BUY:
                        decision = "BUY"
                        reason = f"Cash suffisant. Après achat, cash restant={remaining} ≥ {MIN_CASH_AFTER_BUY}."
                    elif cash < cost:
                        decision = "HOLD"
                        reason = f"Cash insuffisant. Cash={cash} < coût={cost}."
                    else:
                        decision = "HOLD"
                        reason = f"Achat possible mais cash restant trop bas ({remaining} < {MIN_CASH_AFTER_BUY})."

                    print("\n=== DECISION PACK ===")
                    print(f"Symbol: {sym}")
                    print(f"Market price: {mkt_price} (rounded={price_int}) | source={pobj.get('source')}")
                    print(f"Shares: {shares} | Cost: {cost}")
                    print(f"Cash now: {cash} | Cash after: {remaining}")
                    print(f"Decision: {decision}")
                    print(f"Reason: {reason}")
                    print("\nTop news (5):")
                    for item in news_items:
                        print(item)

                    if decision == "BUY":
                        ans = input("\nProceed with BUY? (y/n)> ").strip().lower()
                        if ans == "y":
                            br2 = await accounts.call_tool("buy_shares_at_price_tool", {"symbol": sym, "shares": shares, "price": mkt_price})
                            print("ASSISTANT:", br2.content[0].text)
                        else:
                            print("ASSISTANT: OK, no trade executed.")
                    continue

                print("ASSISTANT: commande inconnue. Exemples: news AAPL | decide AAPL 1 | price AAPL | buy AAPL 4 | report | exit")

if __name__ == "__main__":
    asyncio.run(main())
