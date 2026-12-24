#!/usr/bin/env python3
"""Read-only Nobitex public endpoint probe for the SobhNama test environment."""
import ast
import gzip
import base64
from collections import Counter
import io
import json
import os
import time
import zipfile
import zlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://apiv2.nobitex.ir"
HEADERS = {"Accept": "application/json", "User-Agent": "SobhNamaPro-Nobitex-Diagnostic/1.1 (read-only)"}
TARGETS = [
    ("orderbook_usdtirt", BASE + "/v3/orderbook/USDTIRT"),
    ("orderbook_all", BASE + "/v3/orderbook/all"),
    ("market_stats_usdtirt", BASE + "/market/stats?srcCurrency=usdt&dstCurrency=rls"),
    ("trades_usdtirt", BASE + "/v2/trades/USDTIRT"),
]
GITHUB_RAW = "https://raw.githubusercontent.com/seyedakbarali69-eng/sobhnama-live/audit-test-2026-12-24/app.py"

def utc_now():
    return datetime.now(timezone.utc).isoformat()

def inspect_bundle():
    """Decode selected source files as text only; never import or execute bundled code."""
    try:
        req = Request(GITHUB_RAW, headers={"User-Agent": "SobhNamaPro-Audit/1.0"})
        with urlopen(req, timeout=25) as response:
            source = response.read(5_000_000).decode("utf-8")
        tree = ast.parse(source)
        node = next(n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_PAYLOAD" for t in n.targets))
        archive = zlib.decompress(base64.b85decode(ast.literal_eval(node.value).encode("ascii")))
        with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
            print("SOBHNAMA_BUNDLE_FILES " + json.dumps(bundle.namelist(), ensure_ascii=False), flush=True)
            for filename, ranges in {
                "collect.py": [(1, 82)],
                "server.py": [(1, 81), (82, 144), (145, 196)],
                "build.py": [(1, 132)],
            }.items():
                lines = bundle.read(filename).decode("utf-8").splitlines()
                for lo, hi in ranges:
                    print("SOBHNAMA_SOURCE " + json.dumps({"file": filename, "start_line": lo, "end_line": min(hi, len(lines)), "text": "\\n".join(f"{i+1}: {lines[i]}" for i in range(lo-1, min(hi, len(lines))))}, ensure_ascii=False), flush=True)
            # The live bundle contains a prebuilt HTML page rather than loose UI JS files.
            html = bundle.read("SobhNama-011.html").decode("utf-8", "replace")
            needles = (
                "function pass", "const pass", "let pass", "var pass",
                "function listRows", "function showM", "function applyData",
                "function marketRow", "function sources", "function home",
                "function go(", "const tabs=", "el('tabs').innerHTML",
                "function listing(", "function statusLine",
                "eligible=M.filter", "watch=eligible.filter", "watch.map",
                "watch.length", "نامزد", "زیرنظر", "شواهد ناکافی"
            )
            audit = []
            seen = set()
            for term in needles:
                pos = html.rfind(term)
                if pos >= 0:
                    lo, hi = max(0, pos-900), min(len(html), pos+2400)
                    key = (lo, hi)
                    if key not in seen:
                        seen.add(key)
                        audit.append({"term": term, "offset": pos, "context": html[lo:hi]})
            print("SOBHNAMA_UI_RULE_AUDIT " + json.dumps({
                "file": "SobhNama-011.html",
                "chars": len(html),
                "matches": audit
            }, ensure_ascii=False), flush=True)
            # Inspect optional loose UI files if present.
            for filename in ("ui.js", "tools.js", "sync.js"):
                try:
                    lines = bundle.read(filename).decode("utf-8").splitlines()
                except KeyError:
                    continue
                hits = [i for i, line in enumerate(lines) if any(term in line.lower() for term in (
                    "candidate", "eligible", "reject", "errors", "signal", "strong", "watch",
                    "نامزد", "فرصت", "خطا", "خرید", "فروش", "امتیاز"
                ))]
                chosen = set()
                for i in hits:
                    for j in range(max(0, i-2), min(len(lines), i+3)):
                        chosen.add(j)
                ordered = sorted(chosen)
                chunks = []
                for i in ordered:
                    chunks.append(f"{i+1}: {lines[i]}")
                print("SOBHNAMA_UI_AUDIT " + json.dumps({"file": filename, "line_count": len(lines), "hit_count": len(hits), "snippets": chunks[:220]}, ensure_ascii=False), flush=True)
        print("SOBHNAMA_BUNDLE_INSPECTION " + json.dumps({"status": "ok", "mode": "read_only"}, ensure_ascii=False), flush=True)
    except Exception as exc:
        print("SOBHNAMA_BUNDLE_INSPECTION " + json.dumps({"status": "error", "error": f"{type(exc).__name__}: {exc}"[:500]}, ensure_ascii=False), flush=True)

def summarize(name, status, headers, body, request_at, received_at, error=None):
    item = {"name": name, "request_at_utc": request_at, "received_at_utc": received_at,
            "http_status": status, "date_header": headers.get("Date") if headers else None,
            "content_type": headers.get("Content-Type") if headers else None,
            "body_excerpt": body[:400] if body else "", "json_valid": False}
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
            elif name == "trades_usdtirt" or name.startswith("trades_"):
                trades = data.get("trades") or []
                item["trades_count"] = len(trades)
                item["latest_trade_time"] = (trades[0].get("time") if trades and isinstance(trades[0], dict) else None)
                item["trade_keys"] = sorted(trades[0].keys()) if trades and isinstance(trades[0], dict) else []
            elif name.startswith("candles_"):
                item["udf_status"] = data.get("s")
                item["close_count"] = len(data.get("c") or [])
                item["time_count"] = len(data.get("t") or [])
                item["volume_count"] = len(data.get("v") or [])
                item["last_candle_time"] = (data.get("t") or [None])[-1]
                item["udf_error"] = data.get("errmsg") or data.get("error")
    except (ValueError, TypeError):
        pass
    return item


def probe_app_data():
    """Fetch the test app's gzip JSON from this isolated service and validate it."""
    url = "https://sobhnama-nobitex-audit-test.onrender.com/data"
    requested = utc_now()
    item = {"url": url, "request_at_utc": requested, "mode": "read_only"}
    try:
        req = Request(url, headers={"Accept": "application/json", "Accept-Encoding": "gzip",
                                    "User-Agent": "SobhNamaPro-DataDelivery-Audit/1.0"})
        with urlopen(req, timeout=75) as response:
            item["http_status"] = response.status
            item["headers"] = {k: response.headers.get(k) for k in
                               ("Content-Type", "Content-Encoding", "Content-Length", "Date", "Cache-Control")}
            raw = response.read(30_000_001)
        item["received_at_utc"] = utc_now()
        item["compressed_bytes"] = len(raw)
        if len(raw) > 30_000_000:
            item["status"] = "compressed_body_over_30MB"
            return item
        if item["headers"].get("Content-Encoding", "").lower() == "gzip":
            decoded = gzip.decompress(raw)
        else:
            decoded = raw
        item["uncompressed_bytes"] = len(decoded)
        if len(decoded) > 80_000_000:
            item["status"] = "uncompressed_body_over_80MB"
            return item
        data = json.loads(decoded.decode("utf-8"))
        item["json_valid"] = isinstance(data, dict)
        if not isinstance(data, dict):
            item["status"] = "json_root_not_object"
            return item
        made = data.get("made")
        item["made_at_utc"] = datetime.fromtimestamp(made / 1000, timezone.utc).isoformat() if isinstance(made, (int, float)) else None
        item["top_level_keys"] = sorted(data.keys())
        item["world_count"] = len(data.get("world") or [])
        markets = data.get("markets") or []
        item["market_count"] = len(markets)
        item["error_market_count"] = sum(bool(m.get("errors")) for m in markets)
        item["reject_market_count"] = sum(bool(m.get("reject")) for m in markets)
        def reason_text(value):
            if isinstance(value, str):
                return value[:220]
            if isinstance(value, dict):
                return json.dumps(value, ensure_ascii=False, sort_keys=True)[:220]
            return str(value)[:220]
        error_reasons = Counter(reason_text(reason) for market in markets for reason in (market.get("errors") or []))
        reject_reasons = Counter(reason_text(reason) for market in markets for reason in (market.get("reject") or []))
        item["top_error_reasons"] = error_reasons.most_common(12)
        item["top_reject_reasons"] = reject_reasons.most_common(12)
        item["sample_error_markets"] = [
            {"symbol": market.get("symbol") or market.get("s") or market.get("id"),
             "errors": [reason_text(reason) for reason in (market.get("errors") or [])[:3]]}
            for market in markets if market.get("errors")
        ][:8]
        item["source_times"] = {
            k: {"at": v.get("at"), "url_host": (v.get("url", "").split("/")[2] if "://" in v.get("url", "") else None)}
            for k, v in (data.get("src") or {}).items()
        }
        gold = data.get("gold") or {}
        item["gold_at"] = gold.get("at")
        item["status"] = "ok"
    except HTTPError as exc:
        item.update({"http_status": exc.code, "received_at_utc": utc_now(),
                     "headers": {k: exc.headers.get(k) for k in ("Content-Type", "Content-Encoding", "Content-Length", "Date")} if exc.headers else {},
                     "body_excerpt": exc.read(1000).decode("utf-8", "replace")})
        item["status"] = "http_error"
    except Exception as exc:
        item.update({"received_at_utc": utc_now(), "status": "error",
                     "error": f"{type(exc).__name__}: {exc}"[:500]})
    return item


def probe():
    results = []
    now = int(time.time())
    sample_symbols = ("BTCIRT", "ETHIRT", "LTCIRT", "BTCUSDT", "ETHUSDT", "LTCUSDT")
    targets = list(TARGETS)
    for symbol in sample_symbols:
        targets.append((f"trades_{symbol}", BASE + "/v2/trades/" + symbol))
        targets.append((f"candles_{symbol}", BASE +
            f"/market/udf/history?symbol={symbol}&resolution=D&from={now - 112 * 86400}&to={now}"))
    for name, url in targets:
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
    return {"probe": "nobitex_public_api", "mode": "read_only", "generated_at_utc": utc_now(),
            "results": results,
            "warning": "HTTP success alone does not establish market-data freshness or tradability. Check lastUpdate/trade time and non-empty book levels."}

inspect_bundle()
APP_DATA_AUDIT = probe_app_data()
print("SOBHNAMA_APP_DATA_AUDIT " + json.dumps(APP_DATA_AUDIT, ensure_ascii=False), flush=True)
RESULT = probe()
print("SOBHNAMA_NOBITEX_PROBE " + json.dumps(RESULT, ensure_ascii=False), flush=True)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        payload = json.dumps({"app_data_audit": APP_DATA_AUDIT, **RESULT}, ensure_ascii=False).encode("utf-8")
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
