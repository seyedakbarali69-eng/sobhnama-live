import unittest
from datetime import datetime, timedelta
from browser_data_adapter import adapt, TEHRAN


def ms(ts):
    return ts * 1000


class BrowserAdapterTests(unittest.TestCase):
    def make_export(self):
        exported = ms(1_800_000_000)
        events = [
            {"source": "Nobitex", "type": "market_stats_all", "market": "ALL", "sourceTime": None,
             "sourceTimeKnown": False, "receivedAt": exported - 1000,
             "payload": {"markets": {"btc-rls": {"isClosed": False, "latest": "1000000000", "volumeDst": "100000000000",
                 "dayLow": "900000000", "dayHigh": "1100000000", "dayChange": "1.2"}}}},
            {"source": "Nobitex", "type": "orderbook", "market": "BTCIRT", "sourceTime": exported - 500,
             "receivedAt": exported - 400, "payload": {"lastUpdate": exported - 500,
             "bids": [["1000000000", "1"], ["999000000", "2"]],
             "asks": [["1001000000", "1"], ["1002000000", "2"]]}},
            {"source": "Nobitex", "type": "trade", "market": "BTCIRT", "sourceTime": exported - 300,
             "receivedAt": exported - 200, "payload": {"price": "1000000000", "volume": "0.01", "type": "buy"}},
            {"source": "Nobitex", "type": "trade", "market": "BTCIRT", "sourceTime": exported - 250,
             "receivedAt": exported - 150, "payload": {"price": "1000000000", "volume": "0", "type": "buy"}},
            {"source": "Nobitex", "type": "candle_D", "market": "BTCIRT", "sourceTime": exported - 86400000,
             "receivedAt": exported - 100, "closed": False,
             "payload": {"t": (exported // 1000) - 86400, "o": 100, "h": 110, "l": 90, "c": 105, "v": 1}},
            {"source": "Binance", "type": "daily_candle", "market": "BTCUSDT", "sourceTime": exported - 1,
             "receivedAt": exported - 1, "closed": True,
             "payload": {"openTime": ms(1_799_913_600), "closeTime": ms(1_799_999_999),
             "open": 100, "high": 110, "low": 90, "close": 105, "volume": 10}},
            {"source": "Binance", "type": "trade", "market": "BTCUSDT", "sourceTime": exported - 1,
             "receivedAt": exported, "payload": {"price": "105", "volume": "0.1", "m": "buy"}},
        ]
        return {"schema": "SobhNamaBrowserCollector/1.2", "exportedAt": exported, "events": events}

    def test_market_rows_use_timed_book_and_trade_not_stats_latest(self):
        out = adapt(self.make_export())
        row = next(x for x in out["markets"] if x["id"] == "BTCIRT")
        self.assertAlmostEqual(row["p"], 100_000_000)
        self.assertEqual(row["priceKind"], "nobitex_timestamped_trade")
        self.assertAlmostEqual(row["buy"], 100_000_000)
        self.assertAlmostEqual(row["sell"], 100_100_000)
        self.assertEqual(row["stamp"], ms(1_800_000_000) - 300)
        self.assertFalse(row["statsSourceTimeKnown"])
        self.assertTrue(any("۲۱ کندل" in x for x in row["errors"]))
        self.assertIsNone(row["week"])

    def test_unclosed_nobitex_daily_candle_is_not_used(self):
        out = adapt(self.make_export())
        row = next(x for x in out["markets"] if x["id"] == "BTCIRT")
        self.assertEqual(row["series"], {})
        self.assertEqual(out["browserSources"]["candles"]["nobitexDaily"]["notClosedEvents"], 1)

    def test_binance_is_kept_separate(self):
        out = adapt(self.make_export())
        self.assertEqual(len(out["binanceSpot"]), 1)
        self.assertEqual(out["binanceSpot"][0]["symbol"], "BTCUSDT")
        self.assertEqual(out["binanceSpot"][0]["lastTrade"]["price"], 105)
        row = next(x for x in out["markets"] if x["id"] == "BTCIRT")
        self.assertEqual(row["series"], {})

    def test_zero_volume_trade_is_excluded(self):
        out = adapt(self.make_export())
        self.assertEqual(out["browserSources"]["tradeValidation"]["zeroOrInvalidVolume"]["Nobitex"], 1)
        row = next(x for x in out["markets"] if x["id"] == "BTCIRT")
        self.assertAlmostEqual(row["tp"], 100_000_000)

    def test_closed_nobitex_candles_compute_metrics_without_misusing_stats_price_time(self):
        data = self.make_export()
        exported = data["exportedAt"]
        today = datetime.fromtimestamp(exported / 1000, TEHRAN).date()
        candle_events = []
        for offset in range(21, 0, -1):
            day = today - timedelta(days=offset)
            start = int(datetime(day.year, day.month, day.day, tzinfo=TEHRAN).timestamp() * 1000)
            close = 100 + (21 - offset)
            candle_events.append({
                "source": "Nobitex", "type": "candle_D", "market": "BTCIRT",
                "sourceTime": start, "receivedAt": exported - 1000, "closed": True,
                "payload": {"t": start // 1000, "o": close - 1, "h": close + 1,
                            "l": close - 2, "c": close, "v": 30 if offset == 1 else 10}
            })
        data["events"].extend(candle_events)
        out = adapt(data)
        row = next(x for x in out["markets"] if x["id"] == "BTCIRT")
        self.assertEqual(len(row["series"]), 21)
        self.assertGreater(row["week"], 0)
        self.assertGreater(row["ratio"], 1)
        self.assertEqual(row["errors"], [])
        self.assertFalse(row["statsSourceTimeKnown"])
        self.assertTrue(any("زمان مستقل منبع ندارد" in x for x in row["warnings"]))

    def test_stale_stats_receive_time_blocks_market_eligibility(self):
        data = self.make_export()
        exported = data["exportedAt"]
        data["events"][0]["receivedAt"] = exported - 300_001
        out = adapt(data)
        row = next(x for x in out["markets"] if x["id"] == "BTCIRT")
        self.assertTrue(any("پاسخ آمار" in x for x in row["errors"]))

    def test_unsupported_schema_rejected(self):
        data = self.make_export()
        data["schema"] = "SobhNamaBrowserCollector/9.9"
        with self.assertRaises(ValueError):
            adapt(data)


if __name__ == "__main__":
    unittest.main()
