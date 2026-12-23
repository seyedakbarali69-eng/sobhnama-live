# Nobitex 403 audit — 2026-12-24

## Scope and change control
Read-only investigation using a separate Render service, `sobhnama-nobitex-audit-test`, connected to branch `audit-test-2026-12-24`. The production branch `main` remains at `94e8425b5a54d192b0a55dcfe94b8bb26c160ec0`; no production settings or code were changed. No orders were placed.

## Official Nobitex API facts
- Public order book endpoint: `GET https://apiv2.nobitex.ir/v3/orderbook/SYMBOL`.
- All-market endpoint: `GET https://apiv2.nobitex.ir/v3/orderbook/all`.
- Public order book does not require an API token.
- Documentation lists a rate limit of 300 requests/minute.
- A successful response includes fields such as `status`, `lastUpdate`, `lastTradePrice`, `asks`, and `bids`.

Source: https://github.com/nobitex/docs-api/blob/master/source/includes/_market_data.md

## Launcher/code findings
- The launcher configures the order-book URL as `BASE + 'v3/orderbook/all'`.
- The compressed application payload is extracted and patched at runtime; internal collector files are not present as ordinary repository-root files.
- A separate Binance freshness defect exists: the 24-hour ticker's `closeTime` is treated as the timestamp for `lastPrice`. This is not a last-trade timestamp and must be corrected independently.

## Separate Render test service
- Service: `sobhnama-nobitex-audit-test`
- URL: https://sobhnama-nobitex-audit-test.onrender.com/
- Service ID: `srv-dcm3qhhksfps73bvtjh0`
- Branch: `audit-test-2026-12-24`
- Deploy ID: `dep-dcm3qhpksfps73bvtki0`
- Deploy status: `live`
- Auto-deploy: disabled.

The test service ran the existing collector code (no diagnostic code patch had yet been added). Render application logs around 2026-12-23 21:30–21:31 UTC (approximately 2026-12-24 01:00–01:01 Iran time) show:
- `ok book` twice, at 21:30:12 UTC and 21:31:16 UTC. This confirms that the application's all-order-book request succeeded in those runs, but does not yet prove the specific USDTIRT book has usable levels or a fresh `lastUpdate`.
- `failed c/USDTIRT 403` at 21:30:43 UTC.
- `failed t/USDTIRT 403` at 21:30:54 UTC.
- Other Nobitex paths succeeded in the same run: `c/BTCUSDT`, `c/ZECUSDT`, `c/ZECIRT`, `c/BTCIRT`, `c/ETHUSDT`, and `c/HOMEIRT`.
- `ok stats` was logged twice.
- The app also logged `ConnectionResetError: [Errno 104] Connection reset by peer` while writing the HTTP response. This appears as a client-connection/write issue in the server trace and is not evidence by itself of a market-data HTTP 500.

These are application log labels; they do not include response headers or body excerpts. The order-book success and USDT ticker/stat 403 are distinct results and must not be conflated.

## Conclusion
The test service reproduced the Nobitex 403 on the exact USDTIRT `c/` and `t/` collector paths while the all-order-book collector path logged success. This narrows the issue: it is not a total inability of the Render service to reach Nobitex. It does **not** yet establish why the USDTIRT routes are denied, nor prove the USDTIRT order book itself is valid/fresh. The public order-book documentation also means that missing authentication is not a supported explanation for a 403 on that endpoint.

## Next technical step
Add a minimal, isolated diagnostic probe on the test branch only. It should call the exact URLs independently — `/v3/orderbook/USDTIRT`, `/v3/orderbook/all`, and the exact `c/USDTIRT` and `t/USDTIRT` routes used by the app — and record UTC request/receive times, HTTP status, response headers, a short redacted body excerpt, JSON parse result, and `lastUpdate` where present. Do not expose secrets or full sensitive response bodies. Do not change production. Do not issue trading signals from these diagnostics.

## Current status
- Separate test branch and Render service exist; test deployment is live.
- The 403 is reproduced on `c/USDTIRT` and `t/USDTIRT`.
- The all-order-book collector logs success, but USDTIRT book validity/freshness still needs explicit verification.
- No code fix has been committed yet.
- Production remains unchanged.


## Follow-up: isolated direct endpoint probe
A separate read-only diagnostic script was added as `nobitex_probe.py` on the test branch (commit `830a7c7d398c4f83e21f0007ec06b85db4903da6`). It independently requests:
- `GET /v3/orderbook/USDTIRT`
- `GET /v3/orderbook/all`
- `GET /market/stats?srcCurrency=usdt&dstCurrency=rls`
- `GET /v2/trades/USDTIRT`

The script records UTC request/receive times, HTTP status, selected response headers, bounded body excerpt, JSON validity, order-book levels and `lastUpdate`, or latest trade timestamp. It does not authenticate, submit orders, or modify account data.

A dedicated free Render service `sobhnama-nobitex-probe` was created in Ohio, connected to the test branch with auto-deploy disabled:
- Service ID: `srv-dcm3rvnlk1mc73dut02g`
- Deploy ID: `dep-dcm3rvvlk1mc73dut0vg`
- URL: https://sobhnama-nobitex-probe.onrender.com/

At the last status check, Render had checked out the correct test-branch commit, compiled the script, and uploaded the build, but the deploy still reported `build_in_progress`. No direct-probe result has been verified yet. Do not treat this as a completed test until deploy status is `live` and the JSON results are retrieved.
