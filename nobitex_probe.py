#!/usr/bin/env python3
"""Read-only Nobitex public endpoint probe for the SobhNama test environment."""
import json
import os
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://apiv2.nobitex.ir"
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "SobhNamaPro-Nobitex-Diagnostic/1.0 (read-only)",
}
TARGETS = [
    ("orderbook_usdtirt", BASE + "/v3/orderbook/USDTIRT"),
    ("orderbook_all", BASE + "/v3/orderbook/all"),
    ("market_stats_usdtirt", BASE + "/market/stats?srcCurrency=usdt&dstCurrency=rls"),
    ("trades_usdtirt", BASE + "/v2/trades/USDTIRT"),
]

def utc_now():
    return datetime.now(timezone.utc).isoformat()

def summarize(name, status, headers, body, request_at, received_at, error=None):
    item = {
        "name": name,
        "request_at_utc": request_at,
        "received_at_utc": received_at,
        "http_status": status,
        "date_header": headers.get("Date") if headers else None,
        "content_type": headers.get("Content-Type") if headers else None,
        "body_excerpt": body[:400] if body else "",
        "json_valid": False,
    }
    if error:
        item["transport_error"] = error[:300]
    try:
        data = json.loads(body) if body else None
        item["json_valid"] = isinstance(data, dict)
        if isinstance(data, dict):
            item["api_status"] = data.get("status")
            if name == "orderbook_usdtirt":
                item["lastUpdate"] = data.get("lastUpdate")
                item["lastTradePrice"] = data.get("lastTradePrice")
                item["bids_count"] = len(data.get("bids") or [])
                item["asks_count"] = len(data.get("asks") or [])
                item["best_bid"] = (data.get("bids") or [None])[0]
                item["best_ask"] = (data.get("asks") or [None])[0]
            elif name == "orderbook_all":
                market = data.get("USDTIRT") or {}
                item["usdtirt_present"] = bool(market)
                item["lastUpdate"] = market.get("lastUpdate")
                item["bids_count"] = len(market.get("bids") or [])
                item["asks_count"] = len(market.get("asks") or [])
                item["best_bid"] = (market.get("bids") or [None])[0]
                item["best_ask"] = (market.get("asks") or [None])[0]
            elif name == "market_stats_usdtirt":
                stats = data.get("stats") or {}
                item["market_keys"] = list(stats.keys())[:10]
                market = stats.get("usdt-rls") or stats.get("usdt-irt") or {}
                item["bestBuy"] = market.get("bestBuy")
                item["bestSell"] = market.get("bestSell")
                item["latest"] = market.get("latest")
                item["volumeDst"] = market.get("volumeDst")
            elif name == "trades_usdtirt":
                trades = data.get("trades") or []
                item["trades_count"] = len(trades)
                item["latest_trade"] = trades[0] if trades else None
    except (ValueError, TypeError):
        pass
    return item

def probe():
    results = []
    for name, url in TARGETS:
        request_at = utc_now()
        status, response_headers, body, error = None, {}, "", None
        try:
            req = Request(url, headers=HEADERS, method="GET")
            with urlopen(req, timeout=18) as response:
                status = response.status
                response_headers = dict(response.headers.items())
                body = response.read(5_000_000).decode("utf-8", "replace")
        except HTTPError as exc:
            status = exc.code
            response_headers = dict(exc.headers.items()) if exc.headers else {}
            body = exc.read(2000).decode("utf-8", "replace")
        except (URLError, TimeoutError, OSError) as exc:
            error = f"{type(exc).__name__}: {exc}"
        received_at = utc_now()
        results.append(summarize(name, status, response_headers, body, request_at, received_at, error))
        time.sleep(0.5)
    return {
        "probe": "nobitex_public_api",
        "mode": "read_only",
        "generated_at_utc": utc_now(),
        "results": results,
        "warning": "HTTP success alone does not establish market-data freshness or tradability. Check lastUpdate/trade time and non-empty book levels.",
    }

RESULT = probe()
print("SOBHNAMA_NOBITEX_PROBE " + json.dumps(RESULT, ensure_ascii=False), flush=True)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        payload = json.dumps(RESULT, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
    def log_message(self, *_args):
        pass

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "10000"))), Handler).serve_forever()
