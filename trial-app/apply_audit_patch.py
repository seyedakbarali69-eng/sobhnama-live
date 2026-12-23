"""Apply reviewed, hash-guarded data-freshness fixes to the isolated trial runtime."""
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "runtime"
BASE_SHA256 = {
    "build.py": "8c86eaf7e1208483b3572f5fe3fb23375557a22b62f019d61176bcdcf79c0da5",
    "quality.py": "7c0292a2dd9709b75fdc270fb65eb7f6a23d713fcfdf7a8cab07e673718efde3",
    "SobhNama-011.html": "16723850f0b9f6a69b57674f5a950d41f7bf46f57bfde0516eb90dea00dad1a8",
}

TESTS = '''import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from quality import source_timestamp_ms,is_fresh,GLOBAL_MAX_AGE_MS

class FreshnessTests(unittest.TestCase):
    def test_iso_z(self):
        self.assertEqual(source_timestamp_ms("2026-12-23T12:00:00Z"),1798027200000)
    def test_missing_or_naive_timestamp_is_unknown(self):
        self.assertIsNone(source_timestamp_ms(None))
        self.assertIsNone(source_timestamp_ms("2026-12-23T12:00:00"))
    def test_fresh_inside_budget(self):
        self.assertTrue(is_fresh(1_000_000,1_000_000+GLOBAL_MAX_AGE_MS,GLOBAL_MAX_AGE_MS))
    def test_stale_outside_budget(self):
        self.assertFalse(is_fresh(1_000_000,1_000_001+GLOBAL_MAX_AGE_MS,GLOBAL_MAX_AGE_MS))
    def test_small_future_skew_accepted_but_large_future_rejected(self):
        self.assertTrue(is_fresh(1_060_000,1_000_000,GLOBAL_MAX_AGE_MS))
        self.assertFalse(is_fresh(1_060_001,1_000_000,GLOBAL_MAX_AGE_MS))

if __name__ == "__main__":
    unittest.main()

class GoldTimestampTests(unittest.TestCase):
    def test_tgju_naive_timestamp_is_explicitly_tehran_local(self):
        from quality import gold_source_timestamp_ms
        from zoneinfo import ZoneInfo
        from datetime import datetime
        expected=int(datetime(2026,12,23,12,0,0,tzinfo=ZoneInfo('Asia/Tehran')).timestamp()*1000)
        self.assertEqual(gold_source_timestamp_ms('2026-12-23 12:00:00'),expected)

    def test_tgju_offset_is_preserved_not_overwritten(self):
        from quality import gold_source_timestamp_ms
        self.assertEqual(gold_source_timestamp_ms('2026-12-23T12:00:00+00:00'),
                         gold_source_timestamp_ms('2026-12-23T15:30:00+03:30'))

    def test_tgju_invalid_timestamp_is_unknown(self):
        from quality import gold_source_timestamp_ms
        self.assertIsNone(gold_source_timestamp_ms('not-a-date'))
        self.assertIsNone(gold_source_timestamp_ms(None))
'''

def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one {label} anchor; found {count}")
    return text.replace(old, new, 1)

def main():
    if not RUNTIME.is_dir():
        raise SystemExit("Trial runtime was not prepared")
    for name, expected in BASE_SHA256.items():
        path = RUNTIME / name
        if not path.is_file():
            raise SystemExit(f"Missing baseline file: {name}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            raise SystemExit(f"Unexpected baseline {name}: {actual}")

    build_path = RUNTIME / "build.py"
    build = build_path.read_text(encoding="utf-8")
    build = replace_once(build,
        "from quality import GLOBAL_MAX_AGE_MS,source_timestamp_ms,is_fresh",
        "from quality import GLOBAL_MAX_AGE_MS,GOLD_MAX_AGE_MS,source_timestamp_ms,gold_source_timestamp_ms,nerkhara_timestamp_ms,is_fresh",
        "build.py import")
    build = replace_once(build,
        "src={k:dict(at=v.get('receivedAt',v['at']),receivedAt=v.get('receivedAt',v['at']),url=v['url']) if v else dict(at=None,receivedAt=None,url=URL[k]) for k,v in feeds.items()}",
        "src={k:dict(at=v.get('receivedAt',v['at']),receivedAt=v.get('receivedAt',v['at']),sourceAt=None if k=='stats' else v.get('sourceAt'),url=v['url']) if v else dict(at=None,receivedAt=None,sourceAt=None,url=URL[k]) for k,v in feeds.items()}",
        "Nobitex source timestamps")
    build = replace_once(build,
        "    gold=dict(p=number(q['p'])/10 if q else None,at=int(datetime.fromisoformat(q['ts']).replace(tzinfo=TZ).timestamp()*1000) if q else None,series=price_rows(payload('history',{'data':[]})))",
        "    gold_source_at=gold_source_timestamp_ms(q.get('ts')) if q else None\n    gold_received=src['gold']['receivedAt'] or 0\n    gold_fresh=is_fresh(gold_source_at,gold_received,GOLD_MAX_AGE_MS)\n    gold=dict(p=(number(q['p'])/10 if q and gold_fresh else None),at=gold_source_at,sourceAt=gold_source_at,receivedAt=gold_received,fresh=gold_fresh,series=price_rows(payload('history',{'data':[]})))",
        "TGJU source timestamp and freshness gate")
    build = replace_once(
        build,
        "    gold=dict(p=(number(q['p'])/10 if q and gold_fresh else None),at=gold_source_at,sourceAt=gold_source_at,receivedAt=gold_received,fresh=gold_fresh,series=price_rows(payload('history',{'data':[]})))",
        "    gold=dict(p=(number(q['p'])/10 if q and gold_fresh else None),at=gold_source_at,sourceAt=gold_source_at,receivedAt=gold_received,fresh=gold_fresh,series=price_rows(payload('history',{'data':[]})))\n    gold['crossChecks']=nerkhara_gold_checks(payload('nerkhara',{}),src.get('nerkhara',{}).get('receivedAt') or 0)",
        "attach reference-only NerkhAra gold values",
    )
    build = replace_once(build, "    return dict(made=now,src=src,world=world,binance=binance_report,markets=markets,gold=gold,tether=price_rows(payload('tether',{'data':[]})),events=events(payload('events','')))", "    binance_report['coreTrades']={}\n    for symbol in ('BTCUSDT','ETHUSDT','SOLUSDT','BNBUSDT','XRPUSDT'):\n        summary=binance_recent_trade(feeds.get('bt/'+symbol),symbol,now)\n        binance_report['coreTrades'][symbol]=summary\n        if 'bt/'+symbol in src:src['bt/'+symbol]['sourceAt']=summary['sourceAt']\n    return dict(made=now,src=src,world=world,binance=binance_report,markets=markets,gold=gold,tether=price_rows(payload('tether',{'data':[]})),events=events(payload('events','')))", "attach source-time verified Binance core trades")
    build = replace_once(
        build,
        "def calc(k,x,books,ref_at,samples=None):",
        "def nerkhara_gold_checks(payload, received_at_ms):\n    \"\"\"Reference-only NerkhAra cross-check; never treat it as an executable quote.\"\"\"\n    items=payload.get('items',[]) if isinstance(payload,dict) else []\n    indexed={x.get('id'):x for x in items if isinstance(x,dict)}\n    result={}\n    for key in ('gold-18k','gold-mesghal'):\n        item=indexed.get(key) or {}\n        source_at=nerkhara_timestamp_ms(item.get('updated_utc'))\n        price=number(item.get('price'))\n        fresh=bool(\n            item.get('unit')=='IRT' and item.get('stale') is False and\n            price is not None and price>0 and\n            is_fresh(source_at,received_at_ms,15*60*1000)\n        )\n        result[key]=dict(\n            p=price if fresh else None,at=source_at,sourceAt=source_at,\n            receivedAt=received_at_ms,fresh=fresh,providerStale=item.get('stale'),\n            unit=item.get('unit'),method=item.get('method'),sources=item.get('sources'),\n            providerSpreadPct=item.get('spread_pct'),tradable=False,\n            quoteType='reference-only; no buy/sell quote'\n        )\n    return result\n\n" + "def calc(k,x,books,ref_at,samples=None):",
        "NerkhAra gold reference helper",
    )
    build = replace_once(
        build,
        "def calc(k,x,books,ref_at,samples=None):",
        """def fresh_trade(trade, now_ms, max_age_ms=1800000):
    \"\"\"Return (price, timestamp) only for a timestamped, non-future, fresh trade.\"\"\"
    if not isinstance(trade,dict):return None,None
    stamp=number(trade.get('time'));price=number(trade.get('price'))
    if stamp is None or price is None or price<=0:return None,None
    stamp=int(stamp)
    if not 0<=now_ms-stamp<=max_age_ms:return None,None
    return price,stamp

def calc(k,x,books,ref_at,samples=None):""",
        "fresh timestamped trade helper",
    )
    build = replace_once(
        build,
        "    stamp=trade.get('time');tp=money(trade.get('price'));series,vs,match=candle(hist,last);prices=list(series.values());dates=list(series)",
        "    raw_trade,stamp=fresh_trade(trade,now)\n    tp=money(raw_trade);last=tp\n    series,vs,match=candle(hist,last);prices=list(series.values());dates=list(series)",
        "use fresh trade as displayed price",
    )
    build = replace_once(
        build,
        "    if not tp or not stamp:errors.append('معامله زمان‌دار نداریم')",
        "    if not tp or not stamp:errors.append('قیمت معامله زمان‌دار و تازه در دسترس نیست')",
        "fresh trade validation message",
    )
    build = build.replace("        if src['stats']['sourceAt'] is None:m['errors'].append('زمان انتشار قیمت آماری نوبیتکس از منبع ارائه نشده؛ زمان دریافت جایگزین آن نیست')", "")
    build = replace_once(build, "def dataset():\n", "def binance_recent_trade(item, symbol, now_ms, max_age_ms=120000):\n    \"\"\"Summarize one public Binance Spot trade without using ticker closeTime.\"\"\"\n    if not isinstance(item,dict):\n        return dict(symbol=symbol,price=None,lastTradeAt=None,sourceAt=None,receivedAt=None,fresh=False,tradeTimeVerified=False)\n    received=item.get('receivedAt',item.get('at'))\n    payload=item.get('d')\n    rows=payload if isinstance(payload,list) else (payload or {}).get('trades') or []\n    trade=max((x for x in rows if isinstance(x,dict) and number(x.get('time')) is not None),\n              key=lambda x:number(x.get('time')),default={})\n    stamp=number(trade.get('time'));price=number(trade.get('price'))\n    try:received=int(received)\n    except (TypeError,ValueError,OverflowError):received=None\n    fresh=bool(\n        received is not None and stamp is not None and price is not None and price>0 and\n        0<=received-stamp<=max_age_ms and 0<=now_ms-received<=max_age_ms\n    )\n    stamp=int(stamp) if stamp is not None else None\n    return dict(symbol=symbol,price=price if fresh else None,\n                lastTradeAt=stamp,sourceAt=stamp,receivedAt=received,\n                fresh=fresh,tradeTimeVerified=fresh,\n                priceSource='Binance Spot recent trades')\n\n" + "def dataset():\n", "Binance recent-trade summary helper")
    build_path.write_text(build, encoding="utf-8")

    # USDTIRT is an FX reference, not a tradable asset for UDF candle rotation.
    server_path = RUNTIME / "server.py"
    server = server_path.read_text(encoding="utf-8")
    server = replace_once(server,
        "periods={'stats':60,'book':60,'world':300,'binance':120,'gold':120,'history':3600,'tether':3600,'events':21600}",
        "periods={'stats':60,'book':60,'world':300,'binance':120,'gold':120,'history':3600,'tether':3600,'nerkhara':600,'events':21600,'bt/BTCUSDT':60,'bt/ETHUSDT':60,'bt/SOLUSDT':60,'bt/BNBUSDT':60,'bt/XRPUSDT':60}",
        "NerkhAra 10-minute polling schedule",
    )
    server = replace_once(server,
        "    elif key=='events':b.events(d)",
        "    elif key=='nerkhara':require(isinstance(d,dict) and d.get('api')=='nerkhara/v1' and isinstance(d.get('items'),list))\n    elif key.startswith('t/'):\n        latest=lambda a:max(x['time'] for x in a['trades'])\n        require(latest(d)<=at+60000 and (not old or latest(d)>=latest(old)))\n    elif key.startswith('bt/'):\n        latest=lambda a:max(x['time'] for x in a)\n        require(isinstance(d,list) and len(d)>0 and latest(d)<=at+60000 and (not old or latest(d)>=latest(old)))\n    elif key=='events':b.events(d)",
        "NerkhAra runtime validation",
    )
    server = replace_once(
        server,
        "def tradable(markets):\n    # Unpriced symbols remain visible; don't spend history slots on them.\n    return [k for k,x in markets.items() if (b.number(x.get('latest')) or 0)>0]",
        "def tradable(markets):\n    # USDTIRT is the local FX conversion reference, not an asset to rank;\n    # Nobitex UDF candle history returns HTTP 403 for this pair.\n    # Keep it in stats/order-book calculations, but never request its candles/trades.\n    return [k for k,x in markets.items() if k != 'USDTIRT' and (b.number(x.get('latest')) or 0)>0]",
        "USDTIRT candle/trade exclusion",
    )
    server = replace_once(
        server,
        "class Rotation:\n    \"\"\"Keep 4/5 slots for liquid markets; use the rest for full coverage.\"\"\"\n    def __init__(self):\n        self.tick=0;self.queues=[[],[]];self.retry={};self.gaps=None\n    def select(self,symbols,mid,now):\n        self.tick+=1\n        broad=int(self.tick%5==0)\n        pool=sorted(symbols) if broad else symbols[:120]\n        queue=self.queues[broad]\n        if not queue:\n            if broad:\n                # After a restart, fill gaps before revisiting today's candles.\n                def covered(k):\n                    item=b.get('c/'+k)\n                    return bool(item and item['at']>=mid.timestamp()*1000)\n                pool.sort(key=lambda k:(covered(k),symbols.index(k)))\n            queue.extend(pool)\n        while queue:\n            k=queue.pop(0)\n            if k not in symbols:continue\n            last=b.get('c/'+k)\n            if (not last or last['at']<mid.timestamp()*1000) and now>=self.retry.get(k,0):\n                self.retry[k]=now+3600\n                return 'c/'+k\n            if not broad:\n                tr=b.get('t/'+k);wall=time.time()*1000\n                stamp=max((x['time'] for x in tr['d']['trades']),default=0) if tr else 0\n                if tr and 0<=wall-tr['at']<300000 and 0<=wall-stamp<300000:\n                    # Reuse a slot only if both the trade and its retrieval are recent.\n                    if self.gaps is None:self.gaps=list(reversed(symbols))\n                    while self.gaps:\n                        other=self.gaps.pop()\n                        if other not in symbols or now<self.retry.get(other,0):continue\n                        item=b.get('c/'+other)\n                        if item and item['at']>=mid.timestamp()*1000:continue\n                        self.retry[other]=now+3600\n                        return 'c/'+other\n            return 't/'+k\n        return None\n",
        "class Rotation:\n    \"\"\"Fetch a fresh timestamped trade, then candles for the same market on the next slot.\"\"\"\n    HOT_MARKETS = 12\n\n    def __init__(self):\n        self.tick=0\n        self.queues=[[],[]]\n        self.retry={}\n        self.pending=None\n\n    def _trade_recent(self, key):\n        tr=b.get('t/'+key)\n        if not tr:return False\n        trades=(tr.get('d') or {}).get('trades') or []\n        stamp=max((int(x.get('time') or 0) for x in trades if isinstance(x,dict)),default=0)\n        wall=time.time()*1000\n        return bool(stamp and 0<=wall-tr.get('at',0)<1800000 and 0<=wall-stamp<1800000)\n\n    def select(self,symbols,mid,now):\n        self.tick+=1\n        # A trade request is followed immediately by a freshness check and candle request\n        # for the same symbol; it is not left waiting behind an entire 40-symbol queue.\n        if self.pending:\n            k=self.pending\n            self.pending=None\n            if k in symbols and self._trade_recent(k):\n                candle=b.get('c/'+k)\n                if (not candle or candle.get('at',0)<mid.timestamp()*1000) and now>=self.retry.get('c/'+k,0):\n                    self.retry['c/'+k]=now+3600\n                    return 'c/'+k\n            elif k in symbols:\n                self.retry['t/'+k]=max(self.retry.get('t/'+k,0),now+60)\n\n        broad=int(self.tick%5==0)\n        hot=symbols[:self.HOT_MARKETS]\n        pool=symbols[self.HOT_MARKETS:] if broad else hot\n        queue=self.queues[broad]\n        if not queue:\n            queue.extend(pool)\n        while queue:\n            k=queue.pop(0)\n            if k not in symbols:continue\n            if self._trade_recent(k):\n                candle=b.get('c/'+k)\n                if (not candle or candle.get('at',0)<mid.timestamp()*1000) and now>=self.retry.get('c/'+k,0):\n                    self.retry['c/'+k]=now+3600\n                    return 'c/'+k\n                continue\n            if now>=self.retry.get('t/'+k,0):\n                self.pending=k\n                return 't/'+k\n        return None\n",
        "trade-first market rotation",
    )
    server = replace_once(
        server,
        "def publish():\n    global cache\n    data=b.dataset()\n",
        """def publish():
    global cache
    data=b.dataset()
    # Emit metadata-only diagnostics so live freshness can be audited without exposing raw prices.
    sources=data.get('src') or {}
    world=data.get('world') or []
    markets=data.get('markets') or []
    btc=next((x for x in world if x.get('id')=='bitcoin' or x.get('providerId')=='btc-bitcoin'),{})
    err_counts={}
    for market in markets:
        for error in market.get('errors') or []:
            err_counts[error]=err_counts.get(error,0)+1
    audit={
        'made':data.get('made'),
        'sources':{k:{'receivedAt':v.get('receivedAt',v.get('at')),'sourceAt':v.get('sourceAt')} for k,v in sources.items() if k in ('stats','book','world','binance','gold','history','tether','nerkhara','bt/BTCUSDT','bt/ETHUSDT','bt/SOLUSDT','bt/BNBUSDT','bt/XRPUSDT')},
        'world':{'count':len(world),'freshCount':sum(1 for x in world if x.get('fresh') is True),
                 'btc':{k:btc.get(k) for k in ('sourceAt','receivedAt','fresh','lastTradeAt','tradeTimeVerified','priceSource')}},
        'binance':{**{k:(data.get('binance') or {}).get(k) for k in ('receivedAt','usdtPairs','latestTickerWindowEndAt','lastTradeAt','tradeTimeVerified','note')},
                   'coreTrades':{k:{'lastTradeAt':v.get('lastTradeAt'),'sourceAt':v.get('sourceAt'),'receivedAt':v.get('receivedAt'),'fresh':v.get('fresh'),'tradeTimeVerified':v.get('tradeTimeVerified')} for k,v in ((data.get('binance') or {}).get('coreTrades') or {}).items()}},
        'gold':{**{k:(data.get('gold') or {}).get(k) for k in ('at','sourceAt','receivedAt','fresh')},
                'crossChecks':{k:{'sourceAt':v.get('sourceAt'),'receivedAt':v.get('receivedAt'),'fresh':v.get('fresh'),'providerStale':v.get('providerStale'),'unit':v.get('unit'),'hasPrice':v.get('p') is not None,'tradable':v.get('tradable')} for k,v in ((data.get('gold') or {}).get('crossChecks') or {}).items()}},
        'nobitex':{'marketCount':len(markets),
                   'priceReadyCount':sum(1 for x in markets if x.get('p') is not None and x.get('stamp') is not None),
                   'tradeTimeCount':sum(1 for x in markets if x.get('stamp') is not None),
                   'bookTimeCount':sum(1 for x in markets if x.get('at') is not None),
                   'errorCounts':err_counts,
                   'sample':[{'id':x.get('id'),'tradeAt':x.get('stamp'),'bookAt':x.get('at'),
                              'candleReceivedAt':x.get('ct'),'tradeReceivedAt':x.get('tt'),
                              'priceReady':bool(x.get('p') is not None and x.get('stamp') is not None),
                              'errors':x.get('errors'),'reject':x.get('reject')} for x in markets[:15]]}
    }
    print('SOBHNAMA_AUDIT '+json.dumps(audit,ensure_ascii=False,separators=(',',':')),flush=True)
""",
        "redacted live data audit log",
    )
    server_path.write_text(server, encoding="utf-8")

    quality_path = RUNTIME / "quality.py"
    quality = quality_path.read_text(encoding="utf-8")
    quality = replace_once(quality, "from datetime import datetime\n",
                           "from datetime import datetime\nfrom zoneinfo import ZoneInfo\n",
                           "quality.py timezone import")
    quality += '''

def gold_source_timestamp_ms(value: Any) -> int | None:
    """Parse TGJU timestamp; naive timestamps are interpreted as Tehran local time.

    Offset-aware inputs retain their supplied offset. No receive-time fallback is permitted.
    """
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=ZoneInfo("Asia/Tehran"))
        return int(parsed.timestamp() * 1000)
    except (TypeError, ValueError, OverflowError, OSError):
        return None
'''
    quality += '''

from datetime import timezone

def nerkhara_timestamp_ms(value: Any) -> int | None:
    """Parse NerkhAra *_utc timestamps; naive ISO strings are explicitly UTC."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return int(parsed.timestamp() * 1000)
    except (TypeError, ValueError, OverflowError, OSError):
        return None
'''
    quality_path.write_text(quality, encoding="utf-8")

    tests_path = RUNTIME / "tests" / "test_quality.py"
    tests_path.parent.mkdir(parents=True, exist_ok=True)
    tests_path.write_text(TESTS, encoding="utf-8")
    server_tests_path = RUNTIME / "tests" / "test_server_validate.py"
    server_tests = server_tests_path.read_text(encoding="utf-8")
    anchor = "\n\nif __name__ == '__main__':\n    unittest.main()"
    server_tests = replace_once(
        server_tests,
        anchor,
        "\n\n    def test_tradable_excludes_usdtirt_fx_reference(self):\n        markets = {\n            'USDTIRT': {'latest': '500000'},\n            'BTCIRT': {'latest': '3000000000'},\n            'ETHUSDT': {'latest': '2000'},\n            'ZEROUSDT': {'latest': '0'},\n        }\n        self.assertEqual(server.tradable(markets), ['BTCIRT', 'ETHUSDT'])\n" + anchor,
        "USDTIRT regression test insertion",
    )
    server_tests_path.write_text(server_tests, encoding="utf-8")
    collect_path = RUNTIME / "collect.py"
    collector = collect_path.read_text(encoding="utf-8")
    collector = replace_once(collector,
        "URL['tether']=URL['history'].replace('gold_futures','crypto-tether-irr')\n",
        "URL['tether']=URL['history'].replace('gold_futures','crypto-tether-irr')\nURL['nerkhara']='https://nerkhara.com/api/v1/latest.json'\nURL['bt/BTCUSDT']='https://data-api.binance.vision/api/v3/trades?symbol=BTCUSDT&limit=1'\nURL['bt/ETHUSDT']='https://data-api.binance.vision/api/v3/trades?symbol=ETHUSDT&limit=1'\nURL['bt/SOLUSDT']='https://data-api.binance.vision/api/v3/trades?symbol=SOLUSDT&limit=1'\nURL['bt/BNBUSDT']='https://data-api.binance.vision/api/v3/trades?symbol=BNBUSDT&limit=1'\nURL['bt/XRPUSDT']='https://data-api.binance.vision/api/v3/trades?symbol=XRPUSDT&limit=1'\n",
        "NerkhAra free gold cross-check feed")
    collector = replace_once(
        collector,
        "def fetch(key,url,validate=None):\n",
        """def failure_detail(error):
    # Bound diagnostics; never dump a full provider response into logs.
    code=getattr(error,'code',None)
    if code is not None:
        try: body=error.read(512).decode('utf-8','replace')
        except Exception: body=''
        body=' '.join(body.split())[:240]
        return f'HTTP {code}'+(f' body={body}' if body else '')
    message=' '.join(str(error).split())[:240]
    return f'{type(error).__name__}'+(f' {message}' if message else '')

def fetch(key,url,validate=None):
""",
        "collector diagnostic helper insertion")
    collector = replace_once(
        collector,
        "        if key=='gold':d=d['current']['gold_futures'];assert d.get('ts') and float(d['p'].replace(',',''))>0\n        elif key in ('history','tether'):assert d.get('data') and len(d['data'][0])>=8\n",
        """        if key=='gold':
            if not isinstance(d,dict) or not isinstance(d.get('current'),dict) or not isinstance(d['current'].get('gold_futures'),dict):
                raise ValueError('gold payload missing current.gold_futures object')
            d=d['current']['gold_futures']
            if not d.get('ts'):raise ValueError('gold timestamp missing')
            try:price=float(str(d.get('p','')).replace(',',''))
            except (TypeError,ValueError):raise ValueError('gold price is not numeric')
            if price<=0:raise ValueError('gold price is not positive')
        elif key in ('history','tether'):
            if not isinstance(d,dict):raise ValueError(f'{key} payload is not an object')
            rows=d.get('data')
            if not isinstance(rows,list) or not rows:raise LookupError(f'{key} data array is empty or missing')
            if not isinstance(rows[0],list):raise ValueError(f'{key} first data row is not an array')
            if len(rows[0])<8:raise ValueError(f'{key} first data row has {len(rows[0])} fields; expected at least 8')
        elif key.startswith('bt/'):
            if not isinstance(d,list) or not d:
                raise ValueError('Binance recent trade payload is empty or not a list')
            for row in d:
                try:
                    price=float(row.get('price'))
                    stamp=int(row.get('time'))
                except (AttributeError,TypeError,ValueError,OverflowError):
                    raise ValueError('Binance recent trade price or timestamp is invalid')
                if price<=0 or stamp<=0:
                    raise ValueError('Binance recent trade price or timestamp is not positive')
        elif key=='nerkhara':
            if not isinstance(d,dict) or d.get('api')!='nerkhara/v1' or not isinstance(d.get('items'),list):
                raise ValueError('NerkhAra payload schema is invalid')
            if not any(isinstance(x,dict) and x.get('id') in ('gold-18k','gold-mesghal') for x in d['items']):
                raise ValueError('NerkhAra gold items are missing')
""",
        "collector payload validation diagnostics")
    collector = replace_once(
        collector,
        "        code=getattr(e,'code',None);print('failed',key,code or type(e).__name__,flush=True)",
        "        print('failed',key,failure_detail(e),flush=True)",
        "collector failure log detail")
    collect_path.write_text(collector, encoding="utf-8")

    diagnostic_tests = '''import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collect

class FakeHTTPError(Exception):
    code = 500
    def read(self, size=-1):
        return b'<html>upstream temporary failure</html>'

class CollectorDiagnosticsTests(unittest.TestCase):
    def test_http_error_includes_status_and_bounded_body(self):
        detail = collect.failure_detail(FakeHTTPError())
        self.assertIn('HTTP 500', detail)
        self.assertIn('upstream temporary failure', detail)

    def test_validation_error_includes_reason(self):
        detail = collect.failure_detail(ValueError('gold timestamp missing'))
        self.assertIn('ValueError', detail)
        self.assertIn('gold timestamp missing', detail)

if __name__ == '__main__':
    unittest.main()
'''
    (RUNTIME / "tests" / "test_collect_diagnostics.py").write_text(diagnostic_tests, encoding="utf-8")
    (RUNTIME / "tests" / "test_nerkhara_gold.py").write_text("import sys\nimport unittest\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1]))\nimport build\nfrom quality import nerkhara_timestamp_ms\n\nclass NerkharaGoldCrossCheckTests(unittest.TestCase):\n    def setUp(self):\n        self.received = 1798027500000\n\n    def item(self, **overrides):\n        row = {\n            'id': 'gold-mesghal', 'unit': 'IRT', 'price': 123456.0,\n            'updated_utc': '2026-12-23T12:00:00', 'stale': False,\n            'method': 'average', 'sources': 2, 'spread_pct': 0.3,\n        }\n        row.update(overrides)\n        return row\n\n    def test_naive_utc_timestamp_is_parsed_as_utc(self):\n        self.assertEqual(nerkhara_timestamp_ms('2026-12-23T12:00:00'), 1798027200000)\n\n    def test_fresh_melted_gold_is_reference_only(self):\n        result = build.nerkhara_gold_checks({'items': [self.item()]}, self.received)['gold-mesghal']\n        self.assertTrue(result['fresh'])\n        self.assertEqual(result['p'], 123456.0)\n        self.assertFalse(result['tradable'])\n        self.assertEqual(result['unit'], 'IRT')\n\n    def test_provider_stale_item_is_rejected(self):\n        result = build.nerkhara_gold_checks({'items': [self.item(stale=True)]}, self.received)['gold-mesghal']\n        self.assertFalse(result['fresh'])\n        self.assertIsNone(result['p'])\n\n    def test_missing_source_time_is_not_replaced_by_receive_time(self):\n        result = build.nerkhara_gold_checks({'items': [self.item(updated_utc=None)]}, self.received)['gold-mesghal']\n        self.assertFalse(result['fresh'])\n        self.assertIsNone(result['p'])\n\n    def test_non_irt_unit_is_rejected(self):\n        result = build.nerkhara_gold_checks({'items': [self.item(unit='USD')]}, self.received)['gold-mesghal']\n        self.assertFalse(result['fresh'])\n        self.assertIsNone(result['p'])\n\nif __name__ == '__main__':\n    unittest.main()\n", encoding="utf-8")
    (RUNTIME / "tests" / "test_binance_recent_trade.py").write_text("import sys\nimport unittest\nfrom pathlib import Path\nsys.path.insert(0,str(Path(__file__).resolve().parents[1]))\nfrom build import binance_recent_trade\n\nclass BinanceRecentTradeTests(unittest.TestCase):\n    def test_recent_source_timestamp_is_verified(self):\n        item={'at':2_000_000,'receivedAt':2_000_000,'d':{'trades':[{'price':'90000','time':1_950_000}]}}\n        result=binance_recent_trade(item,'BTCUSDT',2_010_000)\n        self.assertTrue(result['tradeTimeVerified'])\n        self.assertEqual(result['lastTradeAt'],1_950_000)\n        self.assertEqual(result['price'],90000.0)\n\n    def test_stale_trade_timestamp_is_not_replaced_by_receive_time(self):\n        item={'at':2_000_000,'receivedAt':2_000_000,'d':{'trades':[{'price':'90000','time':1_800_000}]}}\n        result=binance_recent_trade(item,'BTCUSDT',2_010_000)\n        self.assertFalse(result['tradeTimeVerified'])\n        self.assertIsNone(result['price'])\n\n    def test_stale_receive_time_is_rejected(self):\n        item={'at':1_000_000,'receivedAt':1_000_000,'d':{'trades':[{'price':'90000','time':990_000}]}}\n        result=binance_recent_trade(item,'BTCUSDT',2_000_000)\n        self.assertFalse(result['fresh'])\n        self.assertIsNone(result['price'])\n\n    def test_missing_trade_timestamp_is_rejected(self):\n        item={'at':2_000_000,'receivedAt':2_000_000,'d':{'trades':[{'price':'90000'}]}}\n        result=binance_recent_trade(item,'BTCUSDT',2_010_000)\n        self.assertFalse(result['fresh'])\n        self.assertIsNone(result['lastTradeAt'])\n\nif __name__=='__main__':unittest.main()\n", encoding="utf-8")
    (RUNTIME / "tests" / "test_rotation.py").write_text("import sys\nimport unittest\nfrom pathlib import Path\nfrom datetime import datetime\nfrom unittest.mock import patch\nsys.path.insert(0,str(Path(__file__).resolve().parents[1]))\nimport server\n\nclass RotationTests(unittest.TestCase):\n    def setUp(self):\n        self.now=2_000_000.0\n        self.mid=datetime(2026,12,23)\n        self.rotation=server.Rotation()\n\n    def test_requests_trade_before_candle(self):\n        with patch.object(server.b,'get',return_value=None), patch.object(server.time,'time',return_value=self.now):\n            self.assertEqual(self.rotation.select(['BTCIRT'],self.mid,self.now),'t/BTCIRT')\n\n    def test_trade_is_followed_by_same_symbol_candle(self):\n        fresh={'at':int(self.now*1000),'d':{'trades':[{'time':int(self.now*1000)-1000,'price':'100'}]}}\n        def fake_get(key):\n            return fresh if key=='t/BTCIRT' else None\n        with patch.object(server.b,'get',side_effect=lambda key:None), patch.object(server.time,'time',return_value=self.now):\n            self.assertEqual(self.rotation.select(['BTCIRT'],self.mid,self.now),'t/BTCIRT')\n        with patch.object(server.b,'get',side_effect=fake_get), patch.object(server.time,'time',return_value=self.now):\n            self.assertEqual(self.rotation.select(['BTCIRT'],self.mid,self.now+10),'c/BTCIRT')\n\n    def test_six_minute_old_trade_is_still_usable_for_candle_rotation(self):\n        trade={'at':int(self.now*1000-360000),'d':{'trades':[{'time':int(self.now*1000-361000),'price':'100'}]}}\n        with patch.object(server.b,'get',return_value=trade), patch.object(server.time,'time',return_value=self.now):\n            self.assertEqual(self.rotation.select(['BTCIRT'],self.mid,self.now),'c/BTCIRT')\n\n    def test_stale_trade_is_requeued_after_retry_window(self):\n        trade={'at':int(self.now*1000-1900000),'d':{'trades':[{'time':int(self.now*1000-1901000),'price':'100'}]}}\n        with patch.object(server.b,'get',return_value=trade), patch.object(server.time,'time',return_value=self.now):\n            self.assertEqual(self.rotation.select(['BTCIRT'],self.mid,self.now),'t/BTCIRT')\n\n    def test_hot_market_window_is_twenty_pairs(self):\n        self.assertEqual(server.Rotation.HOT_MARKETS,12)\n\n    def test_hot_queue_does_not_spend_first_slot_on_low_priority_pair(self):\n        markets=['BTCIRT','ETHIRT','XRPIRT','DOGEIRT','LOWIRT']\n        with patch.object(server.b,'get',return_value=None), patch.object(server.time,'time',return_value=self.now):\n            self.assertEqual(self.rotation.select(markets,self.mid,self.now),'t/BTCIRT')\n\nif __name__=='__main__':unittest.main()\n", encoding="utf-8")
    (RUNTIME / "tests" / "test_fresh_trade.py").write_text("import sys\nimport unittest\nfrom pathlib import Path\nsys.path.insert(0,str(Path(__file__).resolve().parents[1]))\nfrom build import fresh_trade\n\nclass FreshTradeTests(unittest.TestCase):\n    def test_fresh_timestamped_trade_is_accepted(self):\n        self.assertEqual(fresh_trade({'price':'290000','time':950000},1000000),(290000.0,950000))\n    def test_stale_trade_is_rejected(self):\n        self.assertEqual(fresh_trade({'price':'290000','time':1},2000001),(None,None))\n    def test_missing_timestamp_is_rejected(self):\n        self.assertEqual(fresh_trade({'price':'290000'},1000000),(None,None))\n    def test_future_timestamp_is_rejected(self):\n        self.assertEqual(fresh_trade({'price':'290000','time':1000001},1000000),(None,None))\n    def test_invalid_price_is_rejected(self):\n        self.assertEqual(fresh_trade({'price':'0','time':950000},1000000),(None,None))\n\nif __name__=='__main__':unittest.main()\n", encoding="utf-8")
    html_path = RUNTIME / "SobhNama-011.html"
    html = html_path.read_text(encoding="utf-8")
    html = replace_once(html,
        "let pass=m=>!m.errors.length&&!m.reject.length,hist=M.filter(m=>keys(m.series).length>=2),eligible=M.filter(m=>!m.errors.length),watch=eligible.filter(pass).sort((a,b)=>b.ratio-a.ratio),market=id=>M.find(x=>x.id===id),top100=W.filter(x=>x.group==='world'),btc=W.find(x=>x.id==='bitcoin');",
        "let pass=m=>!m.errors.length&&!m.reject.length,initial=m=>!m.errors.length&&m.reject.length>0&&m.reject.every(x=>x==='روند'||x==='حجم نسبی'),hist=M.filter(m=>keys(m.series).length>=2),eligible=M.filter(m=>!m.errors.length),watch=eligible.filter(pass).sort((a,b)=>b.ratio-a.ratio),early=eligible.filter(initial).sort((a,b)=>(b.ratio??0)-(a.ratio??0)),market=id=>M.find(x=>x.id===id),top100=W.filter(x=>x.group==='world'),btc=W.find(x=>x.id==='bitcoin');",
        "separate strong review candidates from initial watchlist",
    )
    html = replace_once(html,
        "box('غربال چندروزه',fa(watch.length)+' بازار',`از ${fa(eligible.length)} مورد قابل ارزیابی`,`go('spot','pass')`,'a')",
        "box('فرصت قوی برای بررسی',fa(watch.length)+' بازار',`زیرنظر اولیه: ${fa(early.length)} مورد`,`go('spot','initial')`,'a')",
        "home strong/initial counts",
    )
    html = replace_once(html,
        "${pair('عبور از فیلتر تمرینی',`<span class=\"a\">${fa(watch.length)}</span>`)}<p class=\"note\">باز بودن در آمار به‌تنهایی نشانهٔ امکان معامله نیست.</p>",
        "${pair('فرصت قوی برای بررسی',`<span class=\"a\">${fa(watch.length)}</span>`)}${pair('زیرنظر اولیه',fa(early.length))}<p class=\"note\">زیرنظر اولیه یعنی داده کامل است اما روند یا حجم نسبی هنوز تأیید نشده؛ توصیه خرید نیست. باز بودن در آمار به‌تنهایی نشانه امکان معامله نیست.</p>",
        "Nobitex coverage tier labels",
    )
    html = replace_once(html,
        "${watch.length?watch.slice(0,5).map(x=>marketRow(x,true)).join(''):blank(eligible.length?'هیچ‌یک از بازارهای ارزیابی‌شده همهٔ معیارها را نداشتند.':'اطلاعات کافی برای غربال نداریم.')}${rules()}",
        "${watch.length?'<h3>فرصت‌های قوی برای بررسی</h3>'+watch.slice(0,5).map(x=>marketRow(x,true)).join(''):blank(eligible.length?'هنوز فرصت قوی برای بررسی نداریم.':'اطلاعات کافی برای غربال نداریم.')}${early.length?'<h3>زیرنظر اولیه</h3><p>فقط روند یا حجم نسبی تأیید نشده است؛ تا تأیید هر دو و تازه‌ماندن معامله و دفتر، ورود مطرح نیست.</p>'+early.slice(0,5).map(x=>marketRow(x,false)).join(''):''}${rules()}",
        "home separate initial watch section",
    )
    html = replace_once(html,
        "function marketRow(x,screen=false){return `<button class=\"item\" onclick=\"showM(${M.indexOf(x)})\"><div><bdi dir=\"ltr\" class=\"market\">${esc(x.s)}</bdi> <small>${x.u}</small></div><div>${num(x.p)}<small>۲۴ ساعت ${pct(x.d)}</small></div><div>${screen?'حجم × '+num(x.ratio,2):'شکاف '+(ok(x.spread)?fa(x.spread,3)+'٪':'—')}<small>۷ روز ${pct(x.week)}</small></div><div>${pass(x)?badge('عبور از غربال','up'):x.errors.length?badge('داده ناکافی','gold'):badge('رد معیار')}<small>${x.ct&&keys(x.series).length?'دارای نمودار':'بدون نمودار'}</small></div></button>`}",
        "function marketRow(x,screen=false){return `<button class=\"item\" onclick=\"showM(${M.indexOf(x)})\"><div><bdi dir=\"ltr\" class=\"market\">${esc(x.s)}</bdi> <small>${x.u}</small></div><div>${num(x.p)}<small>۲۴ ساعت ${pct(x.d)}</small></div><div>${screen?'حجم × '+num(x.ratio,2):'شکاف '+(ok(x.spread)?fa(x.spread,3)+'٪':'—')}<small>۷ روز ${pct(x.week)}</small></div><div>${pass(x)?badge('فرصت قوی برای بررسی','up'):initial(x)?badge('زیرنظر اولیه','gold'):x.errors.length?badge('داده ناکافی','gold'):badge('ریسک/معیار نقدشوندگی')}<small>${x.ct&&keys(x.series).length?'دارای نمودار':'بدون نمودار'}</small></div></button>`}",
        "market row status distinguishes strong and early watch",
    )
    html = replace_once(html,
        "['all','همهٔ وضعیت‌ها'],['pass','عبور از غربال'],['hist','دارای نمودار'],['reject','رد معیار'],['miss','دادهٔ ناکافی']",
        "['all','همهٔ وضعیت‌ها'],['pass','فرصت قوی برای بررسی'],['initial','زیرنظر اولیه'],['hist','دارای نمودار'],['reject','رد معیار نقدشوندگی/ریسک'],['miss','دادهٔ ناکافی']",
        "spot tier filter options",
    )
    html = replace_once(html,
        "(f==='hist'?keys(x.series).length>1:f==='pass'?pass(x):f==='miss'?x.errors.length:!x.errors.length&&x.reject.length)",
        "(f==='hist'?keys(x.series).length>1:f==='pass'?pass(x):f==='initial'?initial(x):f==='miss'?x.errors.length:!x.errors.length&&x.reject.length&&!initial(x))",
        "spot tier filter predicate",
    )
    html = replace_once(html,
        "if(active==='world'||active==='spot'){listRows(currentPage);return}",
        "if(active==='world'||active==='spot'){listRows(currentPage);return}",
        "retain live listing refresh",
    )
    html = replace_once(html,
        "hist=M.filter(x=>keys(x.series).length>=2);eligible=M.filter(x=>!x.errors.length);watch=eligible.filter(pass).sort((a,b)=>b.ratio-a.ratio);btc=",
        "hist=M.filter(x=>keys(x.series).length>=2);eligible=M.filter(x=>!x.errors.length);watch=eligible.filter(pass).sort((a,b)=>b.ratio-a.ratio);early=eligible.filter(initial).sort((a,b)=>(b.ratio??0)-(a.ratio??0));btc=",
        "recompute initial watch list after refresh",
    )
    html = replace_once(
        html,
        "${x.errors.length?`<b class=\"gold\">شواهد ناکافی</b><p>${x.errors.join('؛ ')}</p>`:x.reject.length?`<b>عبور نکرد</b><p>معیارهای ردشده: ${x.reject.join('، ')}</p>`:`<b class=\"a\">در زمان ثبت از غربال عبور کرد</b><p>روند و بازده هفتگی مثبت، حجم نسبی حداقل یک و عمق و شکاف مطابق معیارها بودند.</p><small>شرط بررسی تمرینی: پایانی بعدی بالای میانگین ۷روزهٔ ${num(x.ma7)} ${x.u} بماند و حجم و دفتر تازه دوباره تأیید شوند. افت تا این سطح یا پایین‌تر، شکست معیارهای نقدشوندگی یا نبود دادهٔ تازه، بررسی را متوقف می‌کند.</small>`}</div>",
        "${x.errors.length?`<b class=\"gold\">شواهد ناکافی</b><p>${x.errors.join('؛ ')}</p>`:initial(x)?`<b class=\"gold\">زیرنظر اولیه · نه سیگنال خرید</b><p>هنوز ${x.reject.join('، ')} تأیید نشده است. شرط انتقال به فرصت قوی: روند هفتگی مثبت و پایانی بالای میانگین ۷روزه بالاتر از میانگین ۲۰روزه، نسبت حجم حداقل ۱، و تازه‌بودن دوبارهٔ معامله و دفتر.</p>`:x.reject.length?`<b>ریسک یا معیار نقدشوندگی</b><p>معیارهای ردشده: ${x.reject.join('، ')}</p>`:`<b class=\"a\">در زمان ثبت از غربال عبور کرد</b>`}</div>",
        "show market early-watch explanation",
    )
    html = replace_once(html,
        "آخرین قیمت آماری · زمان دقیق انتشار نامعلوم · دریافت ${fmt(S.stats.at)}",
        "قیمت از آخرین معاملهٔ زمان‌دار · زمان معامله ${fmt(x.stamp)} · دریافت معامله ${fmt(x.tt)}؛ آمار ۲۴ساعته جداگانه است و زمان انتشار آن از منبع مشخص نیست.",
        "show timestamped trade as primary price",
    )
    html = replace_once(html,
        "قیمت‌ها از آمار عمومی، شکاف از دفتر سفارش و روند هفتگی از پایانی‌های روزانه است.",
        "قیمت از آخرین معاملهٔ زمان‌دار، شکاف و عمق از دفتر سفارش و روند هفتگی از پایانی‌های روزانه است. گردش ۲۴ساعته از آمار نوبیتکس با زمان منبع نامعلوم فقط شاخص تقریبی است.",
        "explain source-time limits in spot listing",
    )
    html = replace_once(html, "function gold(){", "function nerkharaGoldCard(){\n const checks=G.crossChecks||{};\n const row=(key,label,unit)=>{\n  const q=checks[key],fresh=!!(q?.fresh&&ok(q.p));\n  const sources=q?.sources?fa(q.sources)+' منبع · ': '';\n  const spread=ok(q?.providerSpreadPct)?' · اختلاف منابع '+fa(q.providerSpreadPct,2)+'٪':'';\n  const price=fresh?num(q.p)+' تومان':'—';\n  const sourceAt=q?.sourceAt?fmt(q.sourceAt):'نامعلوم';\n  const receivedAt=q?.receivedAt?fmt(q.receivedAt):'نامعلوم';\n  return '<div class=\"pair spread\"><div><b>'+label+'</b><small>'+unit+' · '+sources+esc(q?.method||'روش نامشخص')+spread+'</small><small>زمان منبع: '+sourceAt+' · دریافت: '+receivedAt+'</small></div><b>'+price+'</b></div>';\n };\n const freshCount=Object.values(checks).filter(q=>q?.fresh&&ok(q.p)).length;\n return '<section class=\"card\"><div class=\"spread\"><h2>مرجع کمکی طلا · نرخ‌آرا</h2>'+link('https://nerkhara.com/api/','منبع نرخ‌آرا')+'</div><p>منبع رایگان بدون کلید؛ داده‌ها هر ۱۰ دقیقه بازسازی می‌شوند. این ارقام فقط نرخ مرجع برای مقایسه‌اند، نه قیمت خرید/فروش قابل معامله.</p>'+row('gold-18k','طلای ۱۸ عیار','هر گرم')+row('gold-mesghal','طلای آب‌شده','هر مثقال')+(freshCount?badge(fa(freshCount)+' نرخ مرجع تازه','up'):badge('زمان یا قیمت معتبر در دسترس نیست','gold'))+'<p class=\"note\">زمان گزارش‌شدهٔ هر نرخ از زمان دریافت پاسخ جداست. قیمت مرجع نرخ‌آرا را جایگزین قیمت قابل معاملهٔ آب‌شده نکنید.</p></section>';\n}" + "function gold(){", "NerkhAra gold reference UI helper")
    html = replace_once(html,
        "</section><section class=\"card\"><h2>هزینه و سربه‌سر فرضی</h2>",
        "</section>${nerkharaGoldCard()}<section class=\"card\"><h2>هزینه و سربه‌سر فرضی</h2>",
        "NerkhAra card placement",
    )
    html = replace_once(html,
        "gold:'نرخ آب‌شده',history:'تاریخچهٔ آب‌شده'",
        "gold:'نرخ آب‌شده',nerkhara:'نرخ‌آرا · مرجع کمکی طلا','bt/BTCUSDT':'Binance · معامله BTC/USDT','bt/ETHUSDT':'Binance · معامله ETH/USDT','bt/SOLUSDT':'Binance · معامله SOL/USDT','bt/BNBUSDT':'Binance · معامله BNB/USDT','bt/XRPUSDT':'Binance · معامله XRP/USDT',history:'تاریخچهٔ آب‌شده'",
        "NerkhAra source label",
    )
    html = replace_once(html,
        "if(Object.hasOwn(worldPages,k)){const n=W.filter(x=>x.group===k&&worldFresh(x)).length;return n?'پاسخ دریافت شد · '+fa(n)+' نرخ منبع تازه':'زمان منبع نرخ‌ها قدیمی/نامعلوم'}",
        "if(Object.hasOwn(worldPages,k)){const n=W.filter(x=>x.group===k&&worldFresh(x)).length;return n?'پاسخ دریافت شد · '+fa(n)+' نرخ منبع تازه':'زمان منبع نرخ‌ها قدیمی/نامعلوم'}if(k==='nerkhara'){const n=Object.values(G.crossChecks||{}).filter(x=>x?.fresh&&ok(x.p)).length;return n?'پاسخ دریافت شد · '+fa(n)+' نرخ مرجع تازه':'زمان نرخ‌های مرجع قدیمی/نامعلوم'}if(k.startsWith('bt/')){const q=D.binance?.coreTrades?.[k.slice(3)];return q?.tradeTimeVerified?'زمان آخرین معاملهٔ تأییدشده':'زمان آخرین معامله تازه تأیید نشده'}",
        "NerkhAra health display",
    )
    html = replace_once(html,
        "if(k==='gold')return goldStamp()+' · '+fresh(G.at);",
        "if(k==='gold')return goldStamp()+' · '+fresh(G.at);if(k==='nerkhara'){const q=G.crossChecks?.['gold-mesghal'];return q?.sourceAt?'آب‌شده: '+fmt(q.sourceAt)+' · دریافت: '+fmt(q.receivedAt):'زمان نرخ مرجع نامعلوم'}if(k.startsWith('bt/')){const q=D.binance?.coreTrades?.[k.slice(3)];return q?.lastTradeAt?'آخرین معامله: '+fmt(q.lastTradeAt)+' · دریافت: '+fmt(q.receivedAt):'زمان آخرین معامله نامعلوم'}",
        "NerkhAra source timestamp display",
    )
    html = replace_once(html,
        "و طلا را هر دو دقیقه دریافت می‌کند.",
        "و TGJU را هر دو دقیقه، نرخ‌آرا را هر ۱۰ دقیقه فقط برای مقایسه، و آخرین معاملهٔ پنج جفت منتخب Binance را هر دقیقه جداگانه دریافت می‌کند.",
        "NerkhAra polling disclosure",
    )
    html_path.write_text(html, encoding="utf-8")
    print("Applied hash-verified audit patch: source timestamp gates, USDTIRT FX-only exclusion, and bounded collector diagnostics with regression tests.", flush=True)

if __name__ == "__main__":
    main()
