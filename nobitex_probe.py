#!/usr/bin/env python3
"""Read-only Nobitex public endpoint probe for the SobhNama test environment."""
import ast
import base64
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
                "server.py": [(82, 144)],
                "build.py": [(1, 132)],
            }.items():
                lines = bundle.read(filename).decode("utf-8").splitlines()
                for lo, hi in ranges:
                    print("SOBHNAMA_SOURCE " + json.dumps({"file": filename, "start_line": lo, "end_line": min(hi, len(lines)), "text": "\\n".join(f"{i+1}: {lines[i]}" for i in range(lo-1, min(hi, len(lines))))}, ensure_ascii=False), flush=True)
            # The live bundle contains a prebuilt HTML page rather than loose UI JS files.
            html = bundle.read("SobhNama-011.html").decode("utf-8", "replace")
            terms = ("errors", "reject", "نامزد", "فرصت", "خرید", "فروش", "زیرنظر", "امتیاز", "signal", "candidate", "watch")
            snippets = []
            seen = set()
            for term in terms:
                pos = 0
                while len(snippets) < 100:
                    pos = html.find(term, pos)
                    if pos < 0: break
                    lo, hi = max(0, pos-350), min(len(html), pos+650)
                    key = (lo, hi)
                    if key not in seen:
                        seen.add(key); snippets.append({"term": term, "offset": pos, "context": html[lo:hi]})
                    pos += len(term)
            tail_hits = []
            for term in terms + ("score", "status", "errors", "reject", "candidateState", "signalState"):
                pos = html.rfind(term)
                if pos >= 0:
                    tail_hits.append({"term": term, "offset": pos, "context": html[max(0,pos-500):min(len(html),pos+1200)]})
            print("SOBHNAMA_HTML_AUDIT " + json.dumps({"file": "SobhNama-011.html", "chars": len(html), "snippets": snippets[:12], "last_occurrences": tail_hits}, ensure_ascii=False), flush=True)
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
    return {"probe": "nobitex_public_api", "mode": "read_only", "generated_at_utc": utc_now(),
            "results": results,
            "warning": "HTTP success alone does not establish market-data freshness or tradability. Check lastUpdate/trade time and non-empty book levels."}

inspect_bundle()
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
