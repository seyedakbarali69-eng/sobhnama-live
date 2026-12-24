#!/usr/bin/env python3
"""Read-only adapter: browser JSON export -> SobhNama dashboard data contract."""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean
from typing import Any
from zoneinfo import ZoneInfo

INPUT_SCHEMA = "SobhNamaBrowserCollector/1.2"
OUTPUT_SCHEMA = "SobhNamaDashboardImport/1.0"
DAY_MS = 86_400_000
TEHRAN = ZoneInfo("Asia/Tehran")
SOURCE_KEYS = ("stats", "book", "world", "more", "world3", "world4", "world5", "gold", "events", "history", "tether")


def number(value: Any) -> float | None:
    try:
        if value is None or isinstance(value, bool):
            return None
        result = float(str(value).replace(",", ""))
        return result if math.isfinite(result) else None
    except (TypeError, ValueError, OverflowError):
        return None


def timestamp_ms(value: Any) -> int | None:
    n = number(value)
    if n is not None and n > 0:
        return int(n if n >= 100_000_000_000 else n * 1000)
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            return int(dt.timestamp() * 1000) if dt.tzinfo else None
        except ValueError:
            return None
    return None


def pair_name(key: str) -> str | None:
    match = re.fullmatch(r"([A-Za-z0-9_]+)-(rls|usdt)", str(key), re.I)
    if not match:
        return None
    base, quote = match.groups()
    return base.upper() + ("IRT" if quote.lower() == "rls" else "USDT")


def divisor(pair: str) -> float:
    return 10.0 if pair.endswith("IRT") else 1.0


def parse_levels(raw: Any, descending: bool) -> tuple[list[tuple[float, float]], str | None]:
    if not isinstance(raw, list) or not raw:
        return [], "empty"
    levels = []
    for item in raw:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            return [], "malformed"
        price, qty = number(item[0]), number(item[1])
        if price is None or qty is None or price <= 0 or qty <= 0:
            return [], "non_positive"
        levels.append((price, qty))
    prices = [x[0] for x in levels]
    if prices != sorted(prices, reverse=descending):
        return levels, "unsorted"
    return levels, None


def normalize_book(event: dict[str, Any], pair: str, exported_at: int) -> dict[str, Any]:
    p = event.get("payload") or {}
    div = divisor(pair)
    bids, bid_error = parse_levels(p.get("bids"), True)
    asks, ask_error = parse_levels(p.get("asks"), False)
    source_at = timestamp_ms(p.get("lastUpdate") or event.get("sourceTime"))
    received_at = timestamp_ms(event.get("receivedAt"))
    errors = [x for x in (bid_error, ask_error) if x]
    if not source_at or not received_at:
        errors.append("missing_timestamp")
    if source_at and received_at and source_at > received_at + 60_000:
        errors.append("source_after_receive")
    if source_at and source_at > exported_at + 60_000:
        errors.append("future_source")
    bid = max((x[0] for x in bids), default=None)
    ask = min((x[0] for x in asks), default=None)
    if bid is not None and ask is not None and bid >= ask:
        errors.append("crossed")
    if bid is None or ask is None:
        mid = spread = depth = None
    else:
        bid, ask = bid / div, ask / div
        mid = (bid + ask) / 2
        spread = (ask - bid) * 100 / mid
        bid_depth = sum((price / div) * qty for price, qty in bids if price / div >= mid * .995)
        ask_depth = sum((price / div) * qty for price, qty in asks if price / div <= mid * 1.005)
        depth = min(bid_depth, ask_depth)
    return {"sourceTime": source_at, "receivedAt": received_at, "bid": bid, "ask": ask,
            "mid": mid, "spread": spread, "depth": depth, "valid": not errors,
            "bidLevels": len(bids), "askLevels": len(asks), "errors": errors}


def normalize_trade(event: dict[str, Any], pair: str, exported_at: int) -> dict[str, Any] | None:
    p = event.get("payload") or {}
    price, volume = number(p.get("price")), number(p.get("volume"))
    source_at = timestamp_ms(event.get("sourceTime") or p.get("time"))
    received_at = timestamp_ms(event.get("receivedAt"))
    if price is None or volume is None or price <= 0 or volume <= 0 or not source_at or not received_at:
        return None
    if source_at > received_at + 60_000 or source_at > exported_at + 60_000:
        return None
    side = p.get("type") if event.get("source") == "Nobitex" else p.get("m")
    return {"price": price / divisor(pair), "priceRaw": price, "volume": volume,
            "side": side if side in ("buy", "sell") else None, "sourceTime": source_at,
            "receivedAt": received_at, "eventId": event.get("id"), "exchangeTradeIdKnown": False}


def dedupe_nobitex_daily(events: list[dict[str, Any]], exported_at: int):
    grouped: dict[str, dict[int, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    not_closed = invalid = 0
    for e in events:
        if e.get("source") != "Nobitex" or e.get("type") != "candle_D":
            continue
        if e.get("closed") is not True:
            not_closed += 1
            continue
        pair, p = str(e.get("market") or "").upper(), e.get("payload") or {}
        ts, received = timestamp_ms(p.get("t")), timestamp_ms(e.get("receivedAt"))
        values = {k: number(p.get(k)) for k in ("o", "h", "l", "c", "v")}
        o, h, l, c, v = (values[k] for k in ("o", "h", "l", "c", "v"))
        if (not pair or not ts or not received or any(x is None for x in values.values()) or
            min(o or 0, h or 0, l or 0, c or 0) <= 0 or (v or 0) < 0 or h < max(o, c) or
            l > min(o, c) or ts + DAY_MS > exported_at + 60_000):
            invalid += 1
            continue
        grouped[pair][ts].append({"time": ts, "open": o, "high": h, "low": l,
                                  "close": c, "volume": v, "receivedAt": received})
    output, conflicts = {}, 0
    for pair, buckets in grouped.items():
        rows = []
        for ts, versions in buckets.items():
            signatures = {(x["open"], x["high"], x["low"], x["close"], x["volume"]) for x in versions}
            if len(signatures) != 1:
                conflicts += 1
                continue
            rows.append(max(versions, key=lambda x: x["receivedAt"]))
        output[pair] = sorted(rows, key=lambda x: x["time"])
    return output, {"closedUnique": sum(map(len, output.values())), "notClosedEvents": not_closed,
                    "invalidEvents": invalid, "conflictingTimestamps": conflicts}


def dedupe_binance_daily(events: list[dict[str, Any]], exported_at: int):
    grouped: dict[str, dict[int, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    not_closed = invalid = 0
    for e in events:
        if e.get("source") != "Binance" or e.get("type") != "daily_candle":
            continue
        if e.get("closed") is not True:
            not_closed += 1
            continue
        pair, p = str(e.get("market") or "").upper(), e.get("payload") or {}
        ot, ct = timestamp_ms(p.get("openTime")), timestamp_ms(p.get("closeTime"))
        received = timestamp_ms(e.get("receivedAt") or p.get("receivedAt"))
        vals = {k: number(p.get(k)) for k in ("open", "high", "low", "close", "volume")}
        o, h, l, c, v = (vals[k] for k in ("open", "high", "low", "close", "volume"))
        if (not pair or not ot or not ct or not received or any(x is None for x in vals.values()) or
            min(o or 0, h or 0, l or 0, c or 0) <= 0 or (v or 0) < 0 or h < max(o, c) or
            l > min(o, c) or ct - ot != DAY_MS - 1 or ct > exported_at + 60_000 or
            ot + DAY_MS > exported_at + 60_000 or ot % DAY_MS != 0):
            invalid += 1
            continue
        grouped[pair][ot].append({"openTime": ot, "closeTime": ct, "open": o, "high": h,
                                  "low": l, "close": c, "volume": v, "receivedAt": received})
    output, duplicates, conflicts = {}, 0, 0
    for pair, buckets in grouped.items():
        rows = []
        for ot, versions in buckets.items():
            duplicates += len(versions) - 1
            signatures = {(x["closeTime"], x["open"], x["high"], x["low"], x["close"], x["volume"]) for x in versions}
            if len(signatures) != 1:
                conflicts += 1
                continue
            rows.append(max(versions, key=lambda x: x["receivedAt"]))
        output[pair] = sorted(rows, key=lambda x: x["openTime"])
    return output, {"uniqueClosed": sum(map(len, output.values())), "duplicateDeliveriesRemovedByOpenTime": duplicates,
                    "notClosedEvents": not_closed, "invalidEvents": invalid, "conflictingOpenTimes": conflicts}


def returns(candles: list[dict[str, Any]]) -> dict[str, Any]:
    closes, volumes = [x["close"] for x in candles], [x["volume"] for x in candles]
    result = {"return7dPct": None, "return14dPct": None, "volume7dAvg": None,
              "volume20dAvg": None, "volume7dTo20dRatio": None, "continuousDaily": False}
    if len(candles) >= 8 and closes[-8] > 0:
        result["return7dPct"] = (closes[-1] / closes[-8] - 1) * 100
    if len(candles) >= 15 and closes[-15] > 0:
        result["return14dPct"] = (closes[-1] / closes[-15] - 1) * 100
    if len(candles) >= 20:
        result["volume7dAvg"], result["volume20dAvg"] = mean(volumes[-7:]), mean(volumes[-20:])
        if result["volume20dAvg"] > 0:
            result["volume7dTo20dRatio"] = result["volume7dAvg"] / result["volume20dAvg"]
    result["continuousDaily"] = len(candles) >= 2 and all(
        candles[i]["openTime"] - candles[i - 1]["openTime"] == DAY_MS for i in range(1, len(candles)))
    return result


def adapt(export: dict[str, Any], max_book_age_ms: int = 300_000,
          max_trade_age_ms: int = 1_800_000) -> dict[str, Any]:
    if not isinstance(export, dict) or export.get("schema") != INPUT_SCHEMA or not isinstance(export.get("events"), list):
        raise ValueError(f"فرمت ورودی باید {INPUT_SCHEMA} باشد")
    exported_at = timestamp_ms(export.get("exportedAt"))
    if not exported_at:
        raise ValueError("exportedAt معتبر نیست")
    events = export["events"]
    stats_events = [e for e in events if e.get("source") == "Nobitex" and e.get("type") == "market_stats_all"]
    stats_event = max(stats_events, key=lambda e: timestamp_ms(e.get("receivedAt")) or 0, default=None)
    stats = ((stats_event or {}).get("payload") or {}).get("markets") or {}
    stats_received = timestamp_ms((stats_event or {}).get("receivedAt"))

    book_events = [e for e in events if e.get("source") == "Nobitex" and e.get("type") == "orderbook"]
    books: dict[str, dict[str, Any]] = {}
    for e in book_events:
        pair = str(e.get("market") or "").upper()
        candidate = normalize_book(e, pair, exported_at) if pair else None
        if candidate and (pair not in books or
            (candidate["sourceTime"] or 0, candidate["receivedAt"] or 0) >
            (books[pair]["sourceTime"] or 0, books[pair]["receivedAt"] or 0)):
            books[pair] = candidate

    trade_events = [e for e in events if e.get("type") == "trade" and e.get("source") in ("Nobitex", "Binance")]
    latest_trades, trade_counts, zero_volume = {}, Counter(), Counter()
    for e in trade_events:
        src, pair = e.get("source"), str(e.get("market") or "").upper()
        trade_counts[src] += 1
        v = number((e.get("payload") or {}).get("volume"))
        if v is None or v <= 0:
            zero_volume[src] += 1
            continue
        t = normalize_trade(e, pair, exported_at)
        if t:
            key = (src, pair)
            old = latest_trades.get(key)
            if old is None or (t["sourceTime"], t["receivedAt"]) > (old["sourceTime"], old["receivedAt"]):
                latest_trades[key] = t

    nobitex_candles, nobitex_candle_diag = dedupe_nobitex_daily(events, exported_at)
    binance_candles, binance_candle_diag = dedupe_binance_daily(events, exported_at)
    market_rows, missing_book, missing_trade = [], 0, 0
    today = datetime.fromtimestamp(exported_at / 1000, TEHRAN).date()
    yesterday = (today - timedelta(days=1)).isoformat()

    for raw_key, stat in sorted(stats.items()):
        pair = pair_name(raw_key)
        if not pair or not isinstance(stat, dict) or stat.get("isClosed") is not False:
            continue
        div, book = (divisor(pair), books.get(pair))
        trade = latest_trades.get(("Nobitex", pair))
        errors = []
        reject, warnings = [], ["آمار ۲۴ساعته زمان مستقل منبع ندارد؛ فقط به‌عنوان معیار تجمیعی استفاده می‌شود و قیمت آن قیمت زمان‌دار نیست"]
        if not stats_received or exported_at - stats_received < -60_000 or exported_at - stats_received > 300_000:
            errors.append("پاسخ آمار ۲۴ساعته از نظر زمان دریافت قدیمی یا نامعتبر است")
        if not book or not book["valid"]:
            missing_book += 1
            errors.append("دفتر سفارش زمان‌دار و معتبر موجود نیست")
        elif exported_at - (book["sourceTime"] or 0) < -60_000 or exported_at - book["sourceTime"] > max_book_age_ms:
            errors.append("دفتر سفارش خارج از آستانهٔ تازگی است")
        if not trade:
            missing_trade += 1
            errors.append("معاملهٔ زمان‌دار معتبر موجود نیست")
        elif exported_at - trade["sourceTime"] < -60_000 or exported_at - trade["sourceTime"] > max_trade_age_ms:
            errors.append("آخرین معامله خارج از آستانهٔ تازگی است")

        candles = nobitex_candles.get(pair, [])
        series, volumes, times = {}, [], []
        for c in candles:
            day = datetime.fromtimestamp(c["time"] / 1000, TEHRAN).date().isoformat()
            series[day] = c["close"]
            volumes.append(c["volume"])
            times.append(c["time"])
        dates = list(series)
        history_ok = (len(candles) >= 21 and dates and dates[-1] == yesterday and
                      all(times[i] - times[i-1] == DAY_MS for i in range(1, len(times))))
        if not history_ok:
            errors.append("حداقل ۲۱ کندل روزانهٔ بسته و پیوسته تا روز گذشتهٔ نوبیتکس موجود نیست")
        week = ratio = ma7 = ma20 = None
        if history_ok:
            closes = list(series.values())
            week = (closes[-1] / closes[-8] - 1) * 100 if closes[-8] > 0 else None
            ma7, ma20 = mean(closes[-7:]), mean(closes[-20:])
            prior_vol = volumes[-21:-1]
            if all(x is not None and x >= 0 for x in volumes[-21:]) and mean(prior_vol) > 0:
                ratio = volumes[-1] / mean(prior_vol)
            else:
                errors.append("حجم کندل برای نسبت ۲۰روزه کافی نیست")
            if week is not None and not (closes[-1] > ma7 > ma20 and week > 0):
                reject.append("روند")
            if ratio is not None and ratio < 1:
                reject.append("حجم نسبی")

        stat_volume = number(stat.get("volumeDst"))
        turnover = stat_volume / div if stat_volume is not None and stat_volume > 0 else None
        if turnover is not None and turnover < (5e9 if pair.endswith("IRT") else 15_000):
            reject.append("گردش")
        if book and book["valid"]:
            spread, depth, buy, sell = book["spread"], book["depth"], book["bid"], book["ask"]
            if spread is not None and spread > 0.4:
                reject.append("شکاف")
            if depth is not None and depth < (30e6 if pair.endswith("IRT") else 100):
                reject.append("عمق")
        else:
            spread = depth = buy = sell = None
        price = trade["price"] if trade else (book["mid"] if book and book["valid"] else None)
        price_kind = "nobitex_timestamped_trade" if trade else ("nobitex_orderbook_mid" if price is not None else "unavailable")
        stat_latest = number(stat.get("latest"))
        stat_low, stat_high = number(stat.get("dayLow")), number(stat.get("dayHigh"))
        last_closed_receive = max((timestamp_ms(e.get("receivedAt")) or 0 for e in events
            if e.get("source") == "Nobitex" and e.get("type") == "candle_D" and
            str(e.get("market") or "").upper() == pair and e.get("closed") is True), default=0) or None
        market_rows.append({
            "id": pair, "s": pair[:-3] if pair.endswith("IRT") else pair[:-4],
            "u": "تومان" if pair.endswith("IRT") else "تتر", "p": price, "priceKind": price_kind,
            "statsLatestUnverifiedPrice": stat_latest / div if stat_latest and stat_latest > 0 else None,
            "statsSourceTimeKnown": False, "d": number(stat.get("dayChange")), "vol": turnover,
            "lo": stat_low / div if stat_low is not None else None,
            "hi": stat_high / div if stat_high is not None else None,
            "buy": buy, "sell": sell, "depth": depth, "spread": spread,
            "at": book["sourceTime"] if book else None,
            "bookReceivedAt": book["receivedAt"] if book else None,
            "tp": trade["price"] if trade else None, "stamp": trade["sourceTime"] if trade else None,
            "tradeReceivedAt": trade["receivedAt"] if trade else None,
            "week": week, "ratio": ratio, "ma7": ma7, "ma20": ma20,
            "errors": errors, "reject": reject, "warnings": warnings,
            "series": series, "vs": volumes, "ct": last_closed_receive,
            "tt": trade["receivedAt"] if trade else None, "cu": None, "tu": None,
        })

    binance_rows = []
    for pair in sorted(set(binance_candles) | {m for src, m in latest_trades if src == "Binance"}):
        candles = binance_candles.get(pair, [])
        metrics, trade = returns(candles), latest_trades.get(("Binance", pair))
        errors = []
        if len(candles) < 21 or not metrics["continuousDaily"]:
            errors.append("تاریخچهٔ ۲۱ کندل روزانهٔ بسته و پیوستهٔ بایننس کافی نیست")
        if not trade:
            errors.append("معاملهٔ زمان‌دار بایننس موجود نیست")
        elif exported_at - trade["sourceTime"] > max_trade_age_ms:
            errors.append("آخرین معاملهٔ بایننس خارج از آستانهٔ تازگی است")
        binance_rows.append({"symbol": pair, "market": pair, "unit": "USDT", "lastTrade": trade,
            "candles": candles, **metrics, "errors": errors,
            "tradeEventCount": sum(1 for e in trade_events if e.get("source") == "Binance" and e.get("market") == pair),
            "executionReady": False, "decisionUse": "analysis_only_no_binance_orderbook",
            "warning": "این دادهٔ Spot بایننس مستقل است؛ دفتر سفارش بایننس در خروجی نیست و به بازار نوبیتکس ادغام نشده است."})

    book_received = max((x["receivedAt"] or 0 for x in books.values()), default=None) or None
    src = {key: {"at": None, "url": None, "sourceTimeKnown": False} for key in SOURCE_KEYS}
    src["stats"] = {"at": stats_received, "url": "Nobitex market/stats via browser WebSocket", "sourceTimeKnown": False}
    src["book"] = {"at": book_received, "url": "Nobitex orderbook via browser WebSocket", "sourceTimeKnown": True}
    book_ages = [exported_at - x["sourceTime"] for x in books.values() if x["valid"] and x["sourceTime"]]
    trade_signatures = {}
    for e in trade_events:
        p = e.get("payload") or {}
        sig = (e.get("source"), e.get("market"), json.dumps(p, sort_keys=True, ensure_ascii=False, separators=(",", ":")))
        trade_signatures[sig] = trade_signatures.get(sig, 0) + 1
    trade_diag = {source: {"rawEvents": sum(1 for x in trade_events if x.get("source") == source),
        "uniquePayloadSignatures": sum(1 for key in trade_signatures if key[0] == source),
        "repeatedSignaturesPossiblyReplayed": sum(n - 1 for key, n in trade_signatures.items() if key[0] == source and n > 1),
        "warning": "شناسهٔ اصلی معامله در خروجی نیست؛ امضاهای تکراری حذف یا تجمیع نشده‌اند."}
        for source in ("Binance", "Nobitex") if any(x.get("source") == source for x in trade_events)}
    stats_age = exported_at - stats_received if stats_received else None
    return {
        "schema": OUTPUT_SCHEMA, "made": exported_at, "importedAt": None,
        "importMode": "browser_direct_public_data_only", "src": src, "world": [],
        "markets": market_rows, "gold": {"p": None, "at": None, "series": {}},
        "tether": {}, "events": [], "binanceSpot": binance_rows,
        "browserSources": {
            "exportSchema": export["schema"], "exportedAt": exported_at,
            "stats": {"receivedAt": stats_received, "sourceTimeKnown": False,
                      "marketCount": len(stats), "ageAtExportMs": stats_age},
            "orderbooks": {"rawEvents": len(book_events), "markets": len(books),
                "latestAgeMinMs": min(book_ages) if book_ages else None,
                "latestAgeMaxMs": max(book_ages) if book_ages else None,
                "staleOrInvalidMarkets": sum(not x["valid"] or exported_at - (x["sourceTime"] or 0) > max_book_age_ms for x in books.values())},
            "trades": trade_diag,
            "tradeValidation": {"rawEvents": len(trade_events), "zeroOrInvalidVolume": dict(zero_volume),
                                "rawCountBySource": dict(trade_counts), "latestValidPairs": len(latest_trades)},
            "candles": {"nobitexDaily": nobitex_candle_diag, "binanceDaily": binance_candle_diag},
            "limits": ["آمار بازار نوبیتکس زمان مستقل منبع ندارد و برای سیگنال تأیید نمی‌شود.",
                "کندل نوبیتکس فقط در صورت بسته‌بودن پذیرفته می‌شود؛ تاریخچهٔ ۲۱روزه در این خروجی موجود نیست.",
                "کندل و معاملات بایننس جدا از بازار نوبیتکس نگه داشته شده‌اند.",
                "شناسهٔ اصلی معامله در خروجی نیست؛ تکرارهای احتمالی حذف یا تجمیع نشده‌اند.",
                "دادهٔ جهانی و قیمت طلا/آب‌شده در این خروجی وجود ندارد."]}}


def summary(data: dict[str, Any]) -> dict[str, Any]:
    markets = data.get("markets", [])
    return {"schema": data.get("schema"), "markets": len(markets),
        "marketsWithValidBook": sum(m.get("buy") is not None and m.get("sell") is not None for m in markets),
        "marketsWithTimestampedTrade": sum(m.get("stamp") is not None for m in markets),
        "marketsWithClosedNobitexHistory": sum(len(m.get("series", {})) >= 21 for m in markets),
        "marketsEligibleForCurrentTrainingScreen": sum(not m.get("errors") for m in markets),
        "binanceSpotPairs": len(data.get("binanceSpot", [])),
        "binancePairsWith21ClosedCandles": sum(len(x.get("candles", [])) >= 21 and x.get("continuousDaily") for x in data.get("binanceSpot", [])),
        "statsSourceTimeKnown": data.get("browserSources", {}).get("stats", {}).get("sourceTimeKnown")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="فایل JSON خروجی مرورگر صبح‌نما")
    parser.add_argument("-o", "--output", type=Path, required=True, help="خروجی سازگار با ساختار دادهٔ داشبورد")
    args = parser.parse_args()
    try:
        with args.input.open("r", encoding="utf-8") as f:
            data = adapt(json.load(f))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_suffix(args.output.suffix + ".part")
        temporary.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
        temporary.replace(args.output)
        print(json.dumps({"output": str(args.output), **summary(data)}, ensure_ascii=False, indent=2))
        return 0
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"adapter error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
