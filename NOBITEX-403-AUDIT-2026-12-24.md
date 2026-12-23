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


## Verified direct probe after response-size correction
The dedicated probe service was redeployed from commit `0a8d4ccc9f8dd729269ed3a457169cf6b0008db7`; deployment `dep-dcm3t456e07s73c6tjpg` reached `live`.

Render startup log `SOBHNAMA_NOBITEX_PROBE` at `2026-12-23T21:35:46.553937Z` (2026-12-24 01:05:46 Iran time) shows:
- `GET /v3/orderbook/USDTIRT`: HTTP 403, HTML response, not JSON.
- `GET /v3/orderbook/all`: HTTP 200, JSON `status=ok`; USDTIRT was present, with 24 bid levels and 24 ask levels. Best bid `2913000` and best ask `2914040` (API values in Rials; equivalent to 291,300 and 291,404 Tomans). The USDTIRT `lastUpdate` was `1798061742961` ms, approximately 2026-12-23 21:35:42.961 UTC, around 1.5 seconds before the response was received at 21:35:44.477 UTC.
- `GET /market/stats?srcCurrency=usdt&dstCurrency=rls`: HTTP 200, JSON `status=ok`; market key `usdt-rls`; bestBuy `2913000`, bestSell `2914040`, latest `2913000`.
- `GET /v2/trades/USDTIRT`: HTTP 403, HTML response, not JSON.

The initial 20,000-byte read limit truncated the large all-market JSON and prevented JSON parsing. The test-only probe was changed to read up to 5,000,000 bytes; the subsequent run parsed the complete JSON successfully. This was a diagnostic harness correction only.

## Updated conclusion and remaining limits
The all-market order-book endpoint is a working alternative for obtaining a non-empty USDTIRT book in this Render test environment at the recorded sample. The direct single-market order-book endpoint and recent-trades endpoint remain 403. This does not explain the cause of those denials. A single successful snapshot does not establish continuous uptime, sustained freshness, historical reliability, or execution quality. No production app code has been changed and no trading signal is authorized by this test.

## Next step
Run repeated, spaced read-only samples from the test service and validate timestamp age, non-empty bid/ask levels, spread, and consistency between the all-market book and market stats. Then inspect the production collector's mapping and freshness logic before proposing a narrowly scoped test-branch app patch. Correct the separate Binance `closeTime` timestamp defect independently. Do not merge to main or deploy production without explicit approval.


## Second consecutive read-only sample
A second deploy of the probe service from the report-only commit reached live; the startup probe generated at `2026-12-23T21:36:50.634686Z`:
- Direct `/v3/orderbook/USDTIRT`: HTTP 403 (HTML, non-JSON).
- `/v3/orderbook/all`: HTTP 200, JSON status ok; USDTIRT present with 24 bids and 24 asks. `lastUpdate=1798061805961` ms (2026-12-23 21:36:45.961 UTC); response received at 21:36:48.097 UTC, about 2.1 seconds after book update. Best bid `2913000` Rials and best ask `2914040` Rials.
- Market stats: HTTP 200, status ok, `usdt-rls` key; bestBuy `2913000`, bestSell `2914040`, latest `2913000`.
- Trades `/v2/trades/USDTIRT`: HTTP 403 (HTML, non-JSON).

This is a second successful all-market USDTIRT snapshot with non-empty levels and a near-current book timestamp, and the best prices match the stats endpoint. It is still only two close-together startup samples, not a sustained reliability test. No claim is made about continuous availability or trade execution. The probe's response was re-run by redeploying the read-only service; no orders were placed and production remains untouched.

## Revised status
- All-market USDTIRT order book: verified twice in the test environment, non-empty and near-current at each sample.
- USDTIRT stats: verified twice and best bid/ask match the all-market order book.
- Direct USDTIRT order book and trades endpoint: persistent 403 in the observed samples.
- Production collector patch: not yet made.
- Binance ticker `closeTime` timestamp defect: still open and independent.
- Next: inspect compressed application payload and exact collectors/mappings; design a narrow test-branch patch to consume USDTIRT from the all-market response while preserving source timestamp and rejecting stale/empty levels. Then run spaced repeated tests before considering any production change.


## Source-code inspection and test-only validation patch
After decoding the ZIP payload as data (without importing or executing bundled code), the internal collector and server validators were inspected.

Findings:
- `collect.py` already configures `book` as `GET /v3/orderbook/all`. The `c/USDTIRT` 403 is from `/market/udf/history?symbol=USDTIRT...` (daily candles), while `t/USDTIRT` is from `/v2/trades/USDTIRT`. These are separate feeds, not the order-book endpoint.
- `server.py` previously validated the overall order-book payload using the presence/freshness of `BTCIRT.lastUpdate`. For other markets, including `USDTIRT`, it only required a numeric `lastUpdate` and numeric values in any present levels. Empty bid/ask arrays were accepted, and USDTIRT-specific timestamp age was not bounded.
- `build.py` uses per-market order-book levels to calculate spread/depth; its price field is sourced from Nobitex market stats. The response-receive timestamp and the per-market `lastUpdate` are distinct and must remain distinct.
- The existing 403s on USDTIRT candle/trade routes remain real independent limitations. No substitute source is silently used for those feeds.

A narrowly scoped test-only runtime patch was added to the launcher on branch `audit-test-2026-12-24`:
- Require both `BTCIRT` and `USDTIRT` entries in the all-book response.
- Require the USDTIRT `lastUpdate` to be numeric, not in the future beyond 60 seconds, and no more than 300,000 ms old relative to response receipt.
- Require non-empty bids and asks, positive numeric price/quantity for each level, and best bid not above best ask.
- Preserve monotonicity against the prior USDTIRT order-book timestamp.
- Emit a bounded diagnostic log with response receive time, exchange `lastUpdate`, age, bid/ask counts and best levels.

Test deployment:
- Branch: `audit-test-2026-12-24`
- Commit: `fbc2c96153486735c4c6fd4d4fadb0fb5467db9d`
- Test service: `sobhnama-nobitex-audit-test`
- Service ID: `srv-dcm3qhhksfps73bvtjh0`
- Deploy ID: `dep-dcm404on74is73ase5f0`
- Deploy status: `live`
- Test URL: https://sobhnama-nobitex-audit-test.onrender.com/

First verified runtime sample after the patch, at `2026-12-23T21:42:06.680839Z`:
- Response received at `1798062126668` ms.
- USDTIRT `lastUpdate=1798062124961` ms; measured age 1,707 ms.
- 24 bid levels and 24 ask levels.
- Best bid `2,913,000` Rials; best ask `2,914,240` Rials.
- The validator accepted this sample and the collector logged `ok book`.
- The same run still logged `failed c/USDTIRT 403` and `failed t/USDTIRT 403`.

Limits:
- This confirms one successful post-patch sample only; sustained multi-interval freshness and reliability are not yet established.
- No order was placed. Production branch `main` and production Render service were not changed.
- Binance `closeTime` misuse remains a separate open defect.


### Second spaced sample after validation patch
A second accepted application sample was logged at `2026-12-23T21:43:09.523952Z`, about 63 seconds after the first:
- Response received at `1798062189511` ms.
- USDTIRT `lastUpdate=1798062187961` ms; measured age 1,550 ms.
- 24 bids and 24 asks.
- Best bid `2,913,000` Rials; best ask `2,914,240` Rials.
- Collector again logged `ok book`.

The two consecutive application samples support that the validation patch is being exercised on the normal 60-second order-book refresh cycle. They are still only two samples; this is not a long-duration availability test. The 403s on USDTIRT candles and trades were also reproduced during this test run.


## Further source audit: candle dependency and signal eligibility
The read-only probe extracted the runtime source from the compressed launcher without importing or executing the bundled application. The latest probe deployment is live on the isolated service (commit `9baae9bbe2f63e56ef1eeeed7876c368278d79c3`; deploy `dep-dcm3ve8u01pc73fr0g20`).

Confirmed from `build.py`:
- Each market is passed to `calc()` with its own candle and trade snapshots; missing snapshots are passed as `None`.
- A missing candle explicitly adds the error `کندل دریافت نشد`.
- Even when candles exist, the calculation requires 21 consecutive daily rows through yesterday. Otherwise it adds `۲۱ روز متوالی تا دیروز کامل نیست`.
- If that history is complete, the weekly return, 7-day and 20-day moving averages, and 7/20 volume ratio are calculated. The current rejection conditions include a non-positive weekly return or failure of close > MA7 > MA20, and a volume ratio below 1.
- The trade snapshot is optional in the visible calculation block: no trade snapshot yields an empty latest-trade object. Its receive timestamp is included in the reference timestamp only when a trade snapshot exists. This does not prove trades are irrelevant to every UI field or downstream rule; the remainder of `calc()` and candidate-state logic still needs inspection.

Confirmed from `server.py`:
- The market refresh scheduler rotates through daily candle and trade requests for tradable markets; these are separate from the 60-second all-market book and stats refreshes.
- The order-book validator previously checked freshness against BTCIRT and only numeric timestamps for other symbols. The test-only validation patch adds explicit USDTIRT freshness and non-empty bid/ask checks.

Latest direct probe sample from the live diagnostic service (`2026-12-23T21:40:41Z`–`21:40:46Z`):
- Single-market `/v3/orderbook/USDTIRT`: 403 HTML.
- All-market `/v3/orderbook/all`: 200 JSON; USDTIRT present, 24 bids/24 asks, `lastUpdate=1798062042961`; best bid 2,913,000 Rials and best ask 2,914,240 Rials.
- Market stats for `usdt-rls`: 200 JSON; bestBuy 2,913,000 and bestSell 2,914,240 Rials, matching the book.
- `/v2/trades/USDTIRT`: 403 HTML.

### Interpretation and open questions
The USDTIRT 403 on the candle route directly explains why this market cannot supply its required daily history in this collector. It does not mean the USDTIRT order book is unavailable. Since the calculation requires 21 consecutive daily candles for trend/volume metrics, a missing candle feed makes those metrics unavailable and should be surfaced as a data-quality block, not converted into a low score or a buy/sell signal. The project must decide whether USDTIRT is only an FX conversion/reference market and should be excluded from altcoin candidate ranking while retaining its independently validated book for conversion/spread display.

Still open:
- Inspect the remainder of `calc()` and the candidate-state/UI mapping to prove how `errors` and `reject` affect eligibility and ranking.
- Verify whether stats-only `latest` can be displayed as a quote without implying a source timestamp; retain it as timestamp-unknown.
- Run longer spaced sampling (at least 24–72 hours) before declaring sustained USDTIRT book freshness.
- Keep Binance `closeTime` misuse as a separate defect; do not mix it into this Nobitex finding.

No production branch, production Render service, trading account, or order was changed.


## Corrected source findings: calculation errors and bundle layout (2026-12-24)

The read-only extraction of `build.py` confirms that the prior interpretation of trades as wholly optional was incomplete and is corrected here:

- `calc()` appends `معامله زمان‌دار نداریم` when either the latest trade price or its trade timestamp is absent.
- It appends `زمان دفتر یا معامله خارج از بازه` when the book timestamp or (when present) trade timestamp is outside the configured 30-minute age window, with a 60-second future tolerance.
- Missing candles, price/candle scale mismatch, or failure to provide 21 consecutive daily rows through yesterday are also explicit errors.
- A complete candle history computes weekly return, MA7/MA20 and volume ratio; trend and volume-ratio failures are recorded separately in `reject`, while missing/incomplete inputs are recorded in `errors`.
- The visible calculation returns both `errors` and `reject`; the final UI mapping from these arrays to candidate/strong/watch/no-signal states has not yet been verified.

The extracted ZIP contains a prebuilt `SobhNama-011.html`, collector/server/build Python files, and snapshots. It does not contain the loose `template.html`, `ui.js`, `tools.js`, or `sync.js` files referenced by `build.py`. Therefore, the deployed launcher appears to rely on the prebuilt HTML; the extracted `build.py` cannot be assumed to rebuild the UI from the archive as currently packaged. This packaging mismatch needs explicit review before any future rebuild.

A read-only audit extension was committed to the test branch to inspect the prebuilt HTML for UI eligibility mapping:
- Probe commit: `ca06d8d1a030fc208123f3d12ea454c087ce887a`
- Render deploy: `dep-dcm45m2jnfac73eb214g`
- At the latest status query, this deploy was still `update_in_progress`; no HTML audit output has yet been confirmed.

No production branch or production Render service was changed. No orders were placed. These findings do not establish trading readiness or authorize a signal.


### Embedded HTML snapshot observed during read-only inspection

The prebuilt `SobhNama-011.html` in the ZIP is approximately 2,481,581 characters and contains an embedded market dataset. In the embedded BTCIRT sample, the book timestamp is `1797862045932` ms (2026-12-21 14:07:25.932 UTC) and the trade timestamp is `1797861676969` ms (2026-12-21 14:01:16.969 UTC). The same embedded record already carries errors for incomplete 21-day history, out-of-window book/trade timestamps, old market snapshot, and old stats/book. These are historical embedded fallback values, not evidence of current live prices. The runtime server separately constructs a `/data` response from its snapshots; the HTML's embedded values must not be presented as current without confirming that the client has fetched and applied fresh `/data`.

The first HTML scan matched many occurrences inside the embedded JSON and did not isolate the UI's final status mapping. A narrower scan of the last occurrences was queued on the test probe:
- Commit: `4fa963ff9711a5834610caa7ba6700e24ad25fa7`
- Deploy: `dep-dcm4636tlv9c73b1v9q0`
- Latest status at report update: `build_in_progress`; no output from this deploy is yet confirmed.


### Fresh probe after activating the live diagnostic endpoint (2026-12-23 21:54 UTC)

The deployed isolated probe was requested through its public read-only root URL. This produced a new API sample:

- Direct `/v3/orderbook/USDTIRT`: HTTP 403, HTML response; request 21:54:43.165 UTC, received 21:54:43.747 UTC.
- `/v3/orderbook/all`: HTTP 200, valid JSON, USDTIRT present, 24 bid and 24 ask levels. `lastUpdate=1798062883961` ms = 2026-12-23 21:54:43.961 UTC; response received 21:54:46.220 UTC. Best bid 2,913,000 Rials; best ask 2,914,260 Rials.
- `/market/stats?srcCurrency=usdt&dstCurrency=rls`: HTTP 200; `bestBuy=2913000`, `bestSell=2914260`, `latest=2913000`, matching the all-book best prices. Stats response received 21:54:47.122 UTC; it has no independent source timestamp.
- `/v2/trades/USDTIRT`: HTTP 403, HTML response; request 21:54:47.622 UTC, received 21:54:47.795 UTC.

This confirms the endpoint split again for this sample only. It does not establish long-term stability, candle availability, or trade readiness. The latest probe deploy `dep-dcm4636tlv9c73b1v9q0` is confirmed `live` on the isolated service. The HTML status-mapping audit still has no confirmed extracted output in Render logs, so UI behavior with non-empty `errors` remains open. No production code or service was changed.


## تکمیل ممیزی رابط کاربری و نمونهٔ تازهٔ دفتر (2026-12-23 22:03 UTC)

### روش و تغییر تشخیصی
- فقط فایل HTML از payload فشرده به‌صورت دادهٔ متنی استخراج شد؛ کد bundle اجرا نشد.
- برای جلوگیری از بریده‌شدن لاگ، خروجی ممیزی به قطعه‌کدهای مرتبط با eligibility/watchlist محدود شد.
- commit ابزار تشخیصی: `cd28745631607100aaaa9ca83f1a4c9b95b8ab03`
- سرویس مستقل `sobhnama-nobitex-probe`، deploy: `dep-dcm49tmq1p3s73ed8920`، وضعیت: `live`.
- این تغییر فقط در `nobitex_probe.py` و شاخهٔ آزمایشی است؛ کد برنامهٔ اصلی یا نسخهٔ production تغییر نکرده است.

### منطق واقعی UI که از HTML استخراج شد
- تابع غربال: `pass(m) = !m.errors.length && !m.reject.length`.
- واجدان بررسی داده‌ای: `eligible = M.filter(m => !m.errors.length)`.
- فهرست عبورکرده‌ها: `watch = eligible.filter(pass)` و مرتب‌سازی بر اساس نسبت حجم آخرین روز به میانگین ۲۰ روز قبل، نزولی.
- در صفحهٔ نمای کلی، سه شمارنده جدا هستند: «فاقد شواهد کافی» برابر `M.length - eligible.length)، «ارزیابی شد، معیارها را نداشت» برابر `eligible.length - watch.length)، و «عبور از فیلتر تمرینی» برابر `watch.length`.
- فقط پنج عضو اول `watch` در بخش «رصد چندروزه در زمان ثبت» نمایش داده می‌شوند. اگر فهرست خالی باشد، UI پیام می‌دهد هیچ‌یک از بازارهای ارزیابی‌شده همهٔ معیارها را نداشته‌اند؛ اگر `eligible` هم خالی باشد، پیام کمبود اطلاعات می‌دهد.
- در ردیف بازار، وضعیت‌ها به‌ترتیب «عبور از غربال»، «داده ناکافی» یا «رد معیار» هستند. در جزئیات نیز وجود `errors` با «شواهد ناکافی» و وجود `reject` با «عبور نکرد» مشخص می‌شود.
- وجود نمودار/تاریخچه (`hist`) شاخص جداگانه است و به‌تنهایی به معنای عبور از غربال نیست.
- UI برای این غربال، سیگنال اجرایی خرید/فروش با ورود، حد ضرر یا اهداف تعریف نمی‌کند؛ خروجی آن فهرست بررسی آموزشی است.

### معیارهای صریح غربال در UI
- ۲۱ کندل روزانهٔ بسته و پیوسته تا روز قبل؛
- قیمت پایانی آخر بالاتر از MA7 و MA7 بالاتر از MA20؛ بازده هفتگی مثبت؛
- حجم روز آخر حداقل برابر میانگین ۲۰ روز قبل؛
- گردش ۲۴ساعته حداقل ۵ میلیارد تومان یا ۱۵٬۰۰۰ تتر؛
- اسپرد حداکثر ۰٫۴٪؛
- عمقِ سمت ضعیف‌تر در فاصلهٔ ۰٫۵٪ از قیمت میانی حداقل ۳۰ میلیون تومان یا ۱۰۰ تتر؛
- دفتر و معامله در زمان ساخت گزارش حداکثر ۳۰ دقیقه قدمت، با تلورانس ۶۰ ثانیه برای زمان آینده؛
- اختلاف قیمت معامله با نرخ آماری حداکثر ۵٪؛
- زمان دریافت آمار و دفتر حداکثر ۵ دقیقه. برداشت‌ها الزاماً هم‌زمان نیستند.
- خود UI این آستانه‌ها را «فرض تمرینی» می‌نامد، نه پیش‌بینی یا توصیه؛ عبور در دادهٔ آرشیوی وضعیت فعلی را ثابت نمی‌کند.

### تفسیر و ریسک‌های طراحی
- خطاهای داده (`errors`) مانع ورود به `eligible` هستند؛ رد معیار تحلیلی (`reject`) جداگانه مانع ورود به `watch` است. این تفکیک از نظر مفهومی درست است.
- همهٔ شروط غربال در حال حاضر به‌صورت AND اعمال می‌شوند. هنوز هیچ آزمون تاریخی/خارج از دوره‌ای ارائه نشده که نشان دهد این آستانه‌ها متعادل‌اند یا فرصت‌های واقعی را بیش از حد حذف می‌کنند؛ فعلاً نباید آن‌ها را بدون داده شل یا سخت‌تر کرد.
- باید نقش `USDTIRT` صریحاً از دارایی‌های نامزد جدا شود: تتر/ریال می‌تواند بازار مرجع تبدیل یا نمایش اسپرد باشد، نه «فرصت آلت‌کوین». از قطعه‌کد استخراج‌شده، حذف صریح `USDTIRT` از مجموعهٔ `M` یا از `watch` تأیید نشد.
- UI فعلی «فرصت خرید/فروش» یا «خروج» را به‌عنوان سیگنال کامل تولید نمی‌کند. توسعهٔ سیگنال اجرایی باید مرحله‌ای جداگانه، با شروط فعال‌شدن، ورود، حد ضرر، اهداف، ابطال و هزینه‌ها باشد.

### نمونهٔ مستقل جدید Nobitex
نمونه از endpoint عمومی پروب در `2026-12-23 22:02:55–22:03:03 UTC`، پس از تأیید live شدن deploy جدید:
- `/v3/orderbook/USDTIRT`: HTTP 403، پاسخ HTML؛
- `/v3/orderbook/all`: HTTP 200، JSON معتبر؛ بازار USDTIRT حاضر، ۲۴ bid و ۲۴ ask؛
- `lastUpdate=1798063375962` ms، یعنی `22:02:55.962 UTC`؛ پاسخ در `22:03:01.098 UTC` دریافت شد، سن حدود ۵٫۱ ثانیه؛
- بهترین bid برابر ۲٬۹۱۳٬۰۰۰ ریال و بهترین ask برابر ۲٬۹۱۴٬۰۴۰ ریال؛
- stats در HTTP 200، در `22:03:02.008 UTC` دریافت شد و bestBuy/bestSell با دفتر تجمیعی مطابقت داشت. برای خود stats زمان مستقل انتشار در پاسخ وجود ندارد؛
- `/v2/trades/USDTIRT`: HTTP 403، پاسخ HTML.
این فقط یک snapshot است؛ پایداری ۲۴ تا ۷۲ ساعته، کیفیت اجرای سفارش یا دسترسی به تاریخچهٔ کندل را ثابت نمی‌کند. مسیر کندل `c/USDTIRT` در نمونهٔ مستقل تازهٔ بالا فراخوانی نشد؛ 403 آن در لاگ‌های قبلی برنامه ثبت شده و باید جداگانه بازآزمایی شود.

### وضعیت نهایی این مرحله
- UI mapping مربوط به `errors` و `reject` از HTML استخراج و تأیید شد.
- نمونهٔ تازهٔ all-book و تطابق قیمت‌های آن با market stats تأیید شد.
- مستقیم orderbook و trades در نمونهٔ تازه همچنان 403 بودند.
- هیچ تغییری در `main` یا سرویس production، هیچ سفارش واقعی، و هیچ بک‌تست/سیگنال معاملاتی انجام نشد.


## تکمیل بررسی تحویل دادهٔ runtime از سرویس آزمایشی (2026-12-23 22:05–22:07 UTC)

### مشاهدهٔ بیرونی
- دریافت صفحهٔ اصلی `GET /` از سرویس `sobhnama-nobitex-audit-test` موفق بود. این فقط پاسخ HTML را ثابت می‌کند، نه تازگی دادهٔ زنده.
- درخواست مستقل `GET /data` از ابزار خواندن بیرونی HTTP 503 برگرداند.
- در لاگ برنامه، درخواست `GET /data` در `22:05:29.521 UTC` ثبت شد و traceback در مسیر نوشتن پاسخ پایان یافت: `server.py`، فراخوانی `self.wfile.write(body)` و سپس `ConnectionResetError: [Errno 104] Connection reset by peer`. لاگ‌های مشابه برای درخواست‌های صفحهٔ اصلی نیز دیده شدند.
- در بازهٔ بررسی‌شده، رویداد شکست/راه‌اندازی مجدد سرویس ثبت نشد؛ این به‌تنهایی دسترس‌پذیری کامل یا سلامت endpoint را ثابت نمی‌کند.

### کد مسیر پاسخ
- `publish()` مجموعه‌دادهٔ `b.dataset()` را به JSON تبدیل و با gzip سطح ۲ فشرده می‌کند و در `cache` نگه می‌دارد.
- `GET /` فایل HTML آمادهٔ `SobhNama-011.html` را برمی‌گرداند.
- `GET /data` همان cache فشرده را با `Content-Type: application/json`، `Content-Encoding: gzip` و `Content-Length` می‌فرستد؛ پاسخ با `Cache-Control: no-store` تنظیم شده است.
- اجرای fetch بیرونی نتوانست پاسخ کامل `/data` را دریافت کند و لاگ برنامه قطع اتصال هنگام نوشتن بدنه را نشان می‌دهد. شواهد حاضر با قطع‌شدن اتصال سمت کلاینت/واسطه سازگارند، اما علت نهایی 503 را اثبات نمی‌کنند. نباید آن را به 403 نوبیتکس یا خرابی parser بازار نسبت داد.
- تا زمان دریافت یک پاسخ کامل و بررسی header، طول بدنه، فشرده‌سازی و JSON، وضعیت runtime به‌روزرسانی داده در UI تأییدشده نیست. نمایش HTML اصلی یا محتوای embedded، تأیید دادهٔ زنده محسوب نمی‌شود.

### وضعیت ابزار تشخیصی
- افزودن محدودهٔ خطوط باقیماندهٔ `server.py` به اسکریپت فقط‌خواندنی در commit `403c61986c2ccaf5440d702d0094cedf163c2b87` انجام شد.
- deploy پروب `dep-dcm4bte1egvs73dr6dvg` به وضعیت `live` رسید. این deploy فقط سرویس تشخیصی را به‌روزرسانی کرد؛ کد برنامهٔ آزمایشی `fbc2c96153486735c4c6fd4d4fadb0fb5467db9d` تغییر نکرد.

### قدم بعدی
- مسیر تحویل `/data` باید در یک کلاینتی که gzip را درست پشتیبانی می‌کند با ثبت status، response headers، content-length، زمان دریافت و parse کامل JSON بررسی شود؛ اگر پاسخ کامل بزرگ یا باعث timeout است، یک مسیر تشخیصی فقط‌خواندنی و محدود برای خلاصهٔ وضعیت منابع/زمان‌ها در شاخهٔ آزمایشی طراحی شود. هیچ مسیر تشخیصی نباید دادهٔ آرشیوی را به‌جای دادهٔ جاری جا بزند.
- تا تأیید دریافت کامل `/data`، وضعیت دریافت و تحلیل زندهٔ اپلیکیشن همچنان «تأییدنشده» می‌ماند؛ سیگنال صادر نشود.


## Runtime gzip/JSON delivery and fresh endpoint probe (2026-12-23 22:10:55 UTC)

A read-only probe service deployment from commit `aebfac7e6339d01b75012917aaf04ade49218eb0` reached Render status `live` (deploy `dep-dcm4diec6qcc739dgn1g`). The probe requested the test application's `/data` endpoint from inside the probe service and explicitly decompressed and parsed the response.

### Application data endpoint
- Request: `GET https://sobhnama-nobitex-audit-test.onrender.com/data`
- Request time: `2026-12-23T22:10:55.062944Z`; response received: `2026-12-23T22:10:55.124183Z`.
- HTTP 200; `Content-Type: application/json`; `Content-Encoding: gzip`; `Content-Length: 144040`; `Cache-Control: no-store`.
- Gzip decompression succeeded; JSON parsed successfully.
- Compressed body: 144,040 bytes; decompressed JSON: 532,085 bytes.
- Payload `made_at_utc`: `2026-12-23T22:10:48.797Z`.
- Payload contained 500 world entries and 503 Nobitex market entries.
- The same payload reported 497 markets with data errors and 466 markets with analytical rejections. These are separate counters and should not be added as if mutually exclusive. A successful HTTP/gzip/JSON transfer does not mean the market dataset is complete or tradable.

### Direct Nobitex endpoint results from the same probe run
- `GET /v3/orderbook/USDTIRT`: HTTP 403, HTML, not JSON.
- `GET /v3/orderbook/all`: HTTP 200, valid JSON; USDTIRT present with 24 bids and 24 asks. Its `lastUpdate` was `1798063855961` ms; response received at `22:10:57.807965Z`. Best bid was 2,913,000 Rials and best ask 2,913,920 Rials.
- `GET /market/stats?srcCurrency=usdt&dstCurrency=rls`: HTTP 200, valid JSON; bestBuy 2,913,000 Rials and bestSell 2,913,920 Rials, matching the all-book best levels. The stats response itself does not provide an independent source publication timestamp.
- `GET /v2/trades/USDTIRT`: HTTP 403, HTML, not JSON.
- The application payload's source receipt timestamps identify stats, book, gold, events, history, world, Binance and tether feeds separately. These are fetch/receipt timestamps, not necessarily each feed's underlying market-event time. In particular, the payload's `gold_at` is a separate historical/source timestamp and must not be treated as the probe receive time.

### Interpretation
The earlier external HTTP 503 plus `ConnectionResetError` did not establish that the application could not serve its data. This internal client successfully received, decompressed and parsed the complete gzip response. The exact cause of the earlier external 503 remains unproven; the successful internal request does not prove every browser/network path works.

The new probe also reconfirmed the distinction between the all-market order book (working in this sample) and the direct USDTIRT book/trades routes (403). The all-book sample is one additional point, not a sustained uptime test. The 497 data-error count means the payload must not be treated as a clean 503-market dataset or used to authorize signals.

No production code or settings were changed, no orders were placed, and no trading signal was generated.


## Repeat probe after redeploy (2026-12-23 22:13:50–22:13:54 UTC)

A fresh manual redeploy of the read-only probe service reached Render status `live` (deploy `dep-dcm4f22jnfac73ec33hg`, commit `f0fae145e267ab10cc50ea6f63e36e4e7ac23dbe`). The probe root endpoint was fetched at 22:14 UTC and returned the new run summary.

- Probe generated: `2026-12-23T22:13:54.672285Z`.
- Direct `/v3/orderbook/USDTIRT`: HTTP 403, HTML; request `22:13:50.281273Z`, response `22:13:50.777733Z`.
- `/v3/orderbook/all`: HTTP 200, JSON valid; request `22:13:51.277877Z`, response `22:13:52.825003Z`. USDTIRT present; 24 bids and 24 asks. Its `lastUpdate=1798064030961` = `22:13:50.961Z`, approximately 1.86 seconds before response receipt. Best bid `2,913,000` Rial, quantity `444.47`; best ask `2,913,920` Rial, quantity `1.33`.
- `/market/stats?srcCurrency=usdt&dstCurrency=rls`: HTTP 200, valid JSON; request `22:13:53.332884Z`, response `22:13:53.497962Z`. bestBuy `2,913,000`, bestSell `2,913,920`, latest `2,913,000` Rial; the best levels again matched the all-book snapshot.
- Indicative top-of-book spread from those matched levels: `(2,913,920 - 2,913,000) / ((2,913,920 + 2,913,000)/2) * 100 ≈ 0.0316%`. This is a displayed top-level spread, not execution slippage or a guarantee of fill.
- Direct `/v2/trades/USDTIRT`: HTTP 403, HTML; request `22:13:53.998104Z`, response `22:13:54.172156Z`.

### Limits and interpretation
This is another short point-in-time sample, not continuous monitoring or a 24–72 hour stability result. Although the aggregate book contains 24 levels per side, the best ask quantity was only 1.33 in the API's quantity field; depth adequacy must be evaluated at the intended trade size and with verified units. The direct trades route remains unavailable, so an independent latest-trade timestamp is not verified by this probe. The app-data audit line was not emitted in the visible Render application logs for this redeploy; therefore no new market-payload freshness/error-count result is claimed from this run. The probe service's HTTP root summary confirms only the Nobitex direct endpoint results above.

No production change, live order, or trading signal was made.


## Third probe and exposed application-data audit (2026-12-23 22:15:39–22:15:56 UTC)

The follow-up probe deploy `dep-dcm4fs6gekts738clpf0` reached `live` at `2026-12-23T22:16:02.022Z`. Its root response now exposes the safe `app_data_audit` summary as well as the independent Nobitex endpoint tests.

### Application `/data` response
- Request: `22:15:48.753166Z`; received: `22:15:48.897385Z`; HTTP 200, JSON content, gzip encoding, `Cache-Control: no-store`.
- 186,452 compressed bytes; 628,216 decompressed bytes; JSON parse valid.
- Payload `made_at_utc=22:15:39.815Z`; response received about 9.08 seconds after payload generation.
- 500 world entries; 503 market entries; 492 markets with data errors; 472 markets with analytical rejects. These counts can overlap and must not be summed. This is not a clean or signal-ready market dataset.
- Source timestamps at the payload snapshot: stats `22:15:09.379Z`; book `22:15:25.945Z`; gold `22:14:48.645Z`; events `22:04:40.065Z`; history `22:04:59.894Z`; world/CoinPaprika `22:14:41.266Z`; Binance `22:15:17.874Z`; tether `22:05:07.171Z`.
- `gold_at=2026-12-21T20:30:00Z`, roughly 49 hours before this payload. The separate gold source timestamp is therefore stale relative to this snapshot; it must not be represented as a live gold quote. Events/history/tether source timestamps are also about 10–11 minutes old at snapshot time, while the listed stats/book/world/Binance timestamps are within about one minute.
- These are application source metadata timestamps. They do not independently prove exchange last-trade time or order-book freshness for every market.

### Independent Nobitex checks in the same probe
- Direct `/v3/orderbook/USDTIRT`: HTTP 403 / HTML.
- Aggregate `/v3/orderbook/all`: HTTP 200 / valid JSON; USDTIRT present with 24 bids and 24 asks. `lastUpdate=1798064149961` = `22:15:49.961Z`; response received `22:15:54.294911Z`, approximately 4.33 seconds after that update.
- Best bid `2,913,000` Rial (quantity `444.47`); best ask `2,914,270` Rial (quantity `1.33`).
- Market stats endpoint: HTTP 200 / valid JSON, received `22:15:55.666637Z`; bestBuy `2,913,000`, bestSell `2,914,270`, latest `2,913,000` Rial. Best prices agree with the aggregate book.
- Indicative top-of-book spread: approximately `0.0436%`. This is not depth-adjusted execution cost or slippage.
- Direct `/v2/trades/USDTIRT`: HTTP 403 / HTML. No independent recent-trade timestamp is available from this route.

### Conclusion
The probe transport and gzip/JSON handling now work and the app's source-age metadata is visible. However, market coverage quality remains poor (492/503 with data errors), gold data is around 49 hours old, direct orderbook/trades endpoints remain blocked with 403, and book ask size is small in the reported quantity units. Do not issue trading signals from this snapshot. No production changes or live orders were made.


## Fourth probe: categorized market-data errors (2026-12-23 22:17:35–22:17:47 UTC)

Deploy `dep-dcm4gsbtqb8s73eg1okg` reached `live` at `22:17:50.936Z`. The new endpoint returned the application audit summary with categorized error/reject reasons.

### Application payload
- `/data` request `22:17:42.209331Z`, received `22:17:42.291667Z`; HTTP 200, gzip JSON; 203,959 compressed bytes and 668,686 decompressed bytes; JSON valid.
- Payload generated `22:17:35.699Z`; response received about 6.59 seconds later.
- 500 world entries; 503 market rows; 490 rows with data errors; 474 rows with analytical rejects. These groups can overlap.
- Top error reasons by affected market rows: `معامله زمان‌دار نداریم` 490; `کندل دریافت نشد` 445; `گردش نامشخص یا صفر` 19; `دفتر دوطرفه معتبر نیست` 11; `قیمت معتبر نیست` 7.
- Top analytical reject labels: spread 403; turnover 388; depth 380; trend 36; relative volume 24. These are rejection categories, not data-fetch errors; categories may overlap.
- Samples include BTC, LTC, USDT, XRP and BCH with missing timestamped-trade evidence; several also show missing candles. This suggests a broad upstream data-availability/field-validation issue, but the exact cause (endpoint access, parser/schema, symbol mapping, or timestamp validation) is not yet isolated.
- Source timestamps: stats `22:17:15.838Z`; book `22:17:31.290Z`; gold `22:17:10.969Z`; world `22:14:41.266Z`; Binance `22:17:20.544Z`; events `22:04:40.065Z`; history `22:04:59.894Z`; tether `22:05:07.171Z`.
- `gold_at=2026-12-21T20:30:00Z`, still about 49 hours old. The gold source metadata `gold.at` was refreshed recently but the underlying gold quote timestamp `gold_at` remained old; distinguish fetch time from quote time.

### Nobitex endpoint sample
- Direct orderbook `/v3/orderbook/USDTIRT`: HTTP 403, HTML. Direct trades `/v2/trades/USDTIRT`: HTTP 403, HTML.
- Aggregate `/v3/orderbook/all`: HTTP 200, JSON; USDTIRT present, 24 bids/asks. `lastUpdate=22:17:43.961Z`; response received `22:17:45.322Z`, about 1.36 seconds later. Best bid 2,913,000 Rial (444.47 units); best ask 2,914,270 Rial (1.33 units).
- Stats endpoint HTTP 200, valid JSON; bestBuy 2,913,000, bestSell 2,914,270 and latest 2,913,000 Rial, matching the aggregate book.
- Indicative top spread remains about 0.0436%; not a measure of depth-adjusted execution cost.

### Interpretation and next diagnostic
The dominant blocker is now clearer: nearly all market rows lack accepted timestamped-trade evidence, and most also lack accepted candle data. Do not relax filters to hide these errors. Next inspect the exact data-collection code path and source responses for trades/candles, separately classify HTTP failures vs empty payloads vs parser/symbol/timestamp rejection, then test a small representative set of symbols. No signal is justified from this payload. No production change or live order.


## Collector source-path review and fifth snapshot (2026-12-23 22:19:18–22:19:27 UTC)

The probe deployment `dep-dcm4hk6q1p3s73ee48a0` reached `live` at `22:19:29.525Z`. The read-only source inspection confirms the following behavior in the bundled application:

- `collect.fetch()` stores a trade snapshot only when the response has a non-empty `trades` array and the first trade has a `time` field. For candles, it requires `s == "ok"`, a non-empty close array, and matching close/time lengths; the later validator additionally checks volume/close/time lengths, ordered unique timestamps, positive closes, and non-negative volumes.
- The market history scheduler selects one market endpoint at a time, about every 10 seconds. Four of five slots prioritize the first 120 markets sorted by 24-hour turnover; one of five slots rotates across the full market set for candle coverage. Candle retries are delayed for an hour after a failed/missing daily candle.
- This design intentionally does not refresh every one of 503 markets simultaneously. Consequently, the point-in-time missing-trade/candle counts reflect both collection coverage and actual endpoint/validation failures. The counts alone do not establish that every affected symbol endpoint is blocked.
- The collector uses Nobitex `/v2/trades/{symbol}` for trade history and `/market/udf/history?...resolution=D` for daily candles. Its generic failure log records only a code or exception class, not response body or detailed reason. This limits root-cause diagnosis.
- Separate direct probe requests to `/v2/trades/USDTIRT` still return HTTP 403/HTML. This is confirmed for that route/symbol only; the status of all other trade symbols is not established.
- The app uses `/v3/orderbook/all` for aggregate order books and `/market/stats` for stats. Those were successful in the recent probe.

### Fifth point-in-time app payload
- `/data` request `22:19:22.081791Z`, received `22:19:22.279125Z`; HTTP 200 gzip JSON, 217,095 compressed bytes / 699,205 decompressed; payload `made_at_utc=22:19:18.304Z`.
- 503 markets; 488 with data errors; 479 with analytical rejects.
- Error counts: no timestamped trade 488; candle not received 438; turnover unknown/zero 19; invalid two-sided book 12; invalid price 7.
- Reject labels: spread 411; turnover 388; depth 377; trend 41; relative volume 25.
- The counts changed slightly from the previous snapshot (490/445 to 488/438), consistent with a rotating, evolving cache; this does not yet prove recovery.
- Source retrieval timestamps: stats `22:18:19.894Z`; book `22:18:34.537Z`; gold fetch `22:18:53.385Z`; Binance `22:17:20.544Z`; world `22:14:41.266Z`; events `22:04:40.065Z`; history `22:04:59.894Z`; tether `22:05:07.171Z`.
- Despite recent gold fetch time, the underlying quote timestamp remains `gold_at=2026-12-21T20:30:00Z`, about 49 hours old. This is a stale quote, not a live gold price.

### Fifth direct Nobitex probe
- Direct orderbook USDTIRT: HTTP 403/HTML; direct trades USDTIRT: HTTP 403/HTML.
- Aggregate orderbook: HTTP 200/JSON; USDTIRT present, 24 bids and asks; `lastUpdate` around `22:19:23.961Z`, response received `22:19:25.370Z`. Best bid/ask 2,913,000 / 2,914,270 Rial, quantities 444.47 / 1.33.
- Stats HTTP 200/JSON; bestBuy/bestSell/latest matched those book values.
- Indicative top-of-book spread about 0.0436%; not execution cost or fill assurance.

### Next diagnostic
Do not loosen eligibility criteria yet. Add narrowly scoped diagnostics in the test branch to record per-symbol trade/candle HTTP status, content type, response validation outcome (without storing secrets or full trade bodies), then sample a small set of liquid pairs across both IRT and USDT quotes. This will distinguish access denial from empty results, schema mismatch, and incomplete scheduler coverage. No production change or order.


## Six-market trades and daily-candle probe (2026-12-24)

The isolated read-only probe was extended to test BTCIRT, ETHIRT, LTCIRT, BTCUSDT, ETHUSDT and LTCUSDT separately for `/v2/trades/{symbol}` and daily UDF candles. Commit `e93ba5b3465b304e672c66a20d0ec30800b5ca65`; Render deploy `dep-dcm4iboae00c73c422qg` reached `live` (finished 2026-12-23T22:21:27.340Z).

Probe output was generated at `2026-12-23T22:21:25.205521Z`. All six trade requests returned HTTP 200, JSON `status=ok`, and 20 trades each. Latest trade timestamps were:
- BTCIRT: 2026-12-23T22:21:06.668Z
- ETHIRT: 2026-12-23T22:21:03.984Z
- LTCIRT: 2026-12-23T22:20:50.167Z
- BTCUSDT: 2026-12-23T22:21:06.674Z
- ETHUSDT: 2026-12-23T22:21:03.409Z
- LTCUSDT: 2026-12-23T22:20:50.157Z

All six daily-candle requests returned HTTP 200 with UDF `s=ok`; each had 112 time, close and volume values, with equal array lengths. Last candle timestamp for each was `2026-12-23T20:30:00Z`. Equal lengths and successful status do not alone prove monotonicity, uniqueness, continuity, positive closes or nonnegative volumes; those still require validation against the full arrays.

The same probe rechecked USDTIRT:
- Direct `/v3/orderbook/USDTIRT`: HTTP 403, HTML, non-JSON.
- Direct `/v2/trades/USDTIRT`: HTTP 403, HTML, non-JSON.
- `/v3/orderbook/all`: HTTP 200 JSON; USDTIRT present with 24 bids and 24 asks. `lastUpdate=2026-12-23T22:21:05.961Z`; response received at `22:21:07.524789Z` (about 1.56 seconds after update). Best bid 2,913,000 Rial; best ask 2,913,970 Rial.
- Market stats: HTTP 200 JSON; bestBuy 2,913,000 Rial, bestSell 2,917,000 Rial, latest 2,913,000 Rial. Best bid matches the all-book, but best ask differs by 3,030 Rial. Therefore stats/book full top-of-book consistency did **not** pass in this sample. Stats response has no independent exchange timestamp in the returned fields.

The app-data audit in this run returned HTTP 200, gzip and valid JSON; payload was made at `2026-12-23T22:21:03.005Z`, received at `22:21:04.703Z`, with 500 world entries and 503 market entries. It reported 486 markets with data errors and 480 with analytical rejects; these counts may overlap. The most frequent errors were missing timestamped trades (486) and missing candles (430). These aggregate counters are not proof that all markets are blocked: the collector uses rotating market coverage, and the six explicitly probed symbols demonstrate successful trade/candle responses in this one run.

### Interpretation and limits
This sample rules out a blanket outage of Nobitex trades and daily-candle endpoints for the six tested symbols at the recorded time. It does not establish that all symbols work, that the app's rotating scheduler successfully ingests these responses, or that the data remain reliable over time. The USDTIRT direct trades/book 403 remains symbol/route-specific in the tested calls; the all-book route provides a usable USDTIRT book snapshot in this sample, but stats ask-price disagreement must be resolved before using stats and book interchangeably. No claim is made about the cause of the 403 responses.

### Next steps
1. Repeat spaced probes across the six symbols and compare endpoint status, last-trade age and candle-array integrity.
2. Inspect the all-book/stats ask mismatch over repeated snapshots; do not silently select one source or label the stats value as the book ask.
3. Compare direct probe success with the app's rotating collector logs and per-market snapshots to determine whether the large missing-trades/candles counters are mainly rotation timing, symbol-specific failures, parser/validation rejection, or scheduler ingestion.
4. Keep USDTIRT out of altcoin candidate ranking unless its role is explicitly separated as an FX/reference market. Keep the Binance `closeTime` defect, stale gold quote and strategy/backtest validation as independent open issues.

No production branch, production Render service, trading account or order was changed. No trading signal is authorized by this diagnostic sample.


## Second six-market probe sample (2026-12-24)

The follow-up probe deployment `dep-dcm4jc740ujc73ebtmj0` reached `live` (finished `2026-12-23T22:23:18.643911Z`). Startup probe generated at `2026-12-23T22:23:16.665536Z`.

All six tested markets again returned HTTP 200 JSON for recent trades (20 records each) and HTTP 200 UDF daily candles (`s=ok`, 112 time/close/volume entries each): BTCIRT, ETHIRT, LTCIRT, BTCUSDT, ETHUSDT and LTCUSDT. Latest trade times were within the few minutes preceding the probe. Last daily candle timestamp remained `2026-12-23T20:30:00Z`. Array lengths match, but full timestamp ordering/uniqueness, daily continuity and OHLCV numeric validity still need explicit checking.

USDTIRT recheck:
- Direct single-market order book: HTTP 403 HTML.
- Direct recent trades: HTTP 403 HTML.
- All-market order book: HTTP 200 JSON; 24 bids/24 asks; `lastUpdate=2026-12-23T22:23:00.961Z`, response received at `22:23:02.486572Z`, age about 1.53 seconds. Best bid 2,913,000 Rial; best ask 2,913,970 Rial.
- Market stats: HTTP 200 JSON; bestBuy 2,913,000 and bestSell 2,913,970 Rial. In this second sample both best prices matched the all-market book exactly. Stats still has no independent source timestamp in the response.

App `/data` was received at `22:22:59.924992Z`, HTTP 200, gzip and valid JSON; payload made at `22:22:57.096Z`, 245,560 compressed / 763,972 uncompressed bytes; 500 world entries and 503 markets. It reported 483 markets with data errors and 480 with analytical rejects (overlap possible); top errors: no timestamped trade 483, candle missing 422. This snapshot is better than earlier counters but remains a high missing-data rate; rotating scheduler coverage means these counts are not a clean per-market failure rate.

The gold source fetch timestamp was fresh in the audit, but `gold_at=1797885000000` corresponds to `2026-12-21T20:30:00Z`, approximately 49 hours before this sample. Thus the underlying gold quote remains stale and cannot be used as a live tradable price.

### Updated interpretation
The second spaced startup sample repeats successful trades and daily-candle responses for the six selected markets. It also repeats a fresh USDTIRT all-book snapshot, and this time stats bid/ask match the book exactly. This strengthens the evidence that Nobitex is not generally inaccessible from the probe environment. However, the two samples are close in time (about 2 minutes), not a 24–72 hour reliability test. The direct USDTIRT book/trades 403 persists. Crucially, success in the standalone probe has not yet been reconciled with the app collector's own rotating snapshots, which still report hundreds of missing trades/candles.

### Project readiness
This is progress in source diagnosis and independent endpoint verification, not proof that the app's complete live-data pipeline is reliable. No trading signal, backtest performance or production readiness is established. Open items remain: app ingestion/rotation reconciliation; wider symbol coverage and longer spaced monitoring; full candle integrity validation; USDTIRT exclusion from candidate ranking; Binance ticker `closeTime` timestamp correction; stale gold quote and tradable melted-gold pricing; strategy backtest and paper trading.

No production code/settings changed and no orders were placed.


## Collector reconciliation from Render logs (2026-12-24)

Read-only inspection of the test service logs and the source extracted from the deployed bundle clarifies the earlier gap between the independent probe and the app's aggregate missing-data counters.

### Confirmed collector ingestion
The test service logged successful `ok` snapshots for the following six symbols:
- BTCIRT: daily candle at 22:05:37Z and trades at 22:06:19Z.
- ETHUSDT: daily candle at 22:05:47Z and trades at 22:07:13Z.
- ETHIRT: daily candle at 22:06:09Z and trades at 22:08:59Z.
- BTCUSDT: daily candle at 22:04:43Z; no matching successful trade snapshot was found in the inspected log pages.
- LTCIRT: daily candle at 22:14:57Z; no matching successful trade snapshot was found in the inspected log pages.
- LTCUSDT: daily candle at 22:20:31Z; no matching successful trade snapshot was found in the inspected log pages.

These are successful collector fetch/validation events, not a proof of continuous freshness or 24–72 hour reliability. The independent probe had separately returned trades and daily candles for all six symbols, but that alone does not establish the app had ingested all six pairs.

### What the source and logs explain
- `server.py` selects at most one market history/trade request about every 10 seconds. Four of five rotation slots prioritize the top 120 markets by estimated turnover; one of five is broad coverage.
- The rotation prioritizes missing/outdated daily candles before trade snapshots. Therefore many markets can legitimately remain without one or both snapshots during a short observation window.
- `build.py` marks a market with missing candles or missing timestamped trades as a data error. Thus the large aggregate error count is partly a coverage-state count, not a clean count of failed HTTP requests.
- Collector logs explicitly show successful `ok c/` and `ok t/` operations for several selected markets. This rules out a blanket failure of the collector's Nobitex history path.
- The inspected failed logs show HTTP 403 for selected routes/symbols including `c/USDTIRT`, `t/USDTIRT`, `c/USDCIRT`, and `c/DAIIRT`. The app's generic fetch logger records status/type only, not response body or response headers, so the cause of these 403s remains unproven.
- The collector uses Python's default urllib request headers (Accept only); the separate probe uses a diagnostic User-Agent. Successful collector requests on BTC/ETH symbols show this header difference does not cause a blanket block, but route-specific effects are not ruled out.

### Revised diagnosis
The previous question “why does the app not ingest any of the six probe markets?” is too broad. It does ingest several of them; the evidence now points to a combination of rotating coverage (explaining many temporarily missing snapshots) and symbol/route-specific 403s (explaining some actual failures). Remaining work is to capture a fresh per-symbol matrix of collector snapshot presence, retrieval time, source trade time, candle integrity, and HTTP response metadata for the six markets, then repeat after a spaced interval. Do not alter the filters or scheduler until that measurement is complete.

No code or production configuration was changed in this step. The main branch and production Render service remain untouched; no orders were placed and no trading signal is authorized.
