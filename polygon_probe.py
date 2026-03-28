import os, requests
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("POLYGON_API_KEY","").strip()
assert key, "POLYGON_API_KEY manquant"

def hit(path):
    url = "https://api.polygon.io" + path
    r = requests.get(url, params={"apiKey": key}, timeout=20)
    return r.status_code, r.text[:200]

tests = [
    ("/v1/marketstatus/now", "marketstatus"),
    ("/v2/aggs/ticker/AAPL/prev", "prev-day-bar"),
]

for path, name in tests:
    code, body = hit(path)
    print(f"{name}: HTTP {code} | {path} | body_head={body!r}")
