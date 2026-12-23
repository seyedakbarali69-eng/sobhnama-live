# Nobitex 403 audit — 2026-12-24

## Scope
Read-only audit on branch `audit-test-2026-12-24`. Production branch `main` and the production Render service were not modified.

## Confirmed from official Nobitex documentation
- Public order book endpoint: `GET https://apiv2.nobitex.ir/v3/orderbook/SYMBOL`.
- All-market endpoint: `GET https://apiv2.nobitex.ir/v3/orderbook/all`.
- The endpoint does not require an API token.
- Documented rate limit: 300 requests/minute.
- A successful response includes `status`, `lastUpdate`, `lastTradePrice`, `asks`, and `bids`.

Source: https://github.com/nobitex/docs-api/blob/master/source/includes/_market_data.md

## Findings from the SobhNama launcher
- The launcher configures the order-book URL as `BASE + 'v3/orderbook/all'`.
- It adds a User-Agent header to outbound JSON/calendar requests.
- The compressed application payload is extracted and patched at runtime; the repository root does not expose the internal collector as a normal source file.
- The launcher also contains a separate Binance timestamp issue: it uses the 24-hour ticker's `closeTime` as though it were the last-trade timestamp. This must be corrected separately and must not be confused with the Nobitex 403 investigation.

## Render evidence checked on 2026-12-24
Queried the production service logs for 2026-12-24 00:00–13:00 UTC:
- HTTP 403 request logs: none returned.
- `ok book` application logs: none returned.
- `nobitex` application logs: none returned.

No logs in this interval do **not** establish that the issue is fixed. Earlier audit evidence recorded 403 responses for Nobitex ticker/stat paths, while a separate order-book request had succeeded at least once. These are distinct endpoint paths and must be evaluated separately.

## Conclusion
The documented order-book route and authentication requirements are clear; a missing token is not a supported explanation for 403 on this public endpoint. The current evidence does not establish the cause of the historical 403 responses or prove present-day recovery.

## Next verification step
Run a controlled server-side probe from a separate Render test service, recording for each exact endpoint: UTC request time, DNS/TLS/connect result, HTTP status, response headers, a bounded response-body excerpt, receive time, and (for order-book JSON) `lastUpdate`. Test `/v3/orderbook/USDTIRT`, `/v3/orderbook/all`, and the exact ticker/stat routes separately. Do not substitute one endpoint's success for another's. Do not publish a trading signal from these diagnostics.

## Change control
No code change, commit, deployment, order, or production setting change was made in this audit.
