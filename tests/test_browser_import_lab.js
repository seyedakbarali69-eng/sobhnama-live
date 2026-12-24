// Node-only regression tests for the offline browser import lab.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const html = fs.readFileSync(__dirname + '/../browser-import-lab.html', 'utf8');
const match = html.match(/<script>([\\s\\S]*?)<\\/script>/);
assert.ok(match, 'inline import adapter script exists');

const elements = new Map();
const document = {
  getElementById(id) {
    if (!elements.has(id)) elements.set(id, {
      textContent: '', innerHTML: '', disabled: false, files: [],
      classList: { add() {}, remove() {} }, addEventListener() {}
    });
    return elements.get(id);
  }
};
const context = { document, console, Intl, Date, Map, Set, Object, Array, Math, Number, String, JSON, Error };
context.globalThis = context;
vm.runInNewContext(match[1] + '\\nglobalThis.__adaptForTest = adapt; globalThis.__showForTest = show;', context);

const exportedAt = 1_800_000_000_000;
const fixture = {
  schema: 'SobhNamaBrowserCollector/1.2',
  exportedAt,
  events: [
    { source: 'Nobitex', type: 'market_stats_all', market: 'ALL', sourceTime: null,
      receivedAt: exportedAt - 1000, payload: { markets: { 'btc-rls': {
        isClosed: false, latest: '1000000000', volumeDst: '100000000000',
        dayLow: '900000000', dayHigh: '1100000000', dayChange: '1.2'
      } } } },
    { source: 'Nobitex', type: 'orderbook', market: 'BTCIRT', sourceTime: exportedAt - 500,
      receivedAt: exportedAt - 400, payload: { lastUpdate: exportedAt - 500,
        bids: [['1000000000', '1'], ['999000000', '2']],
        asks: [['1001000000', '1'], ['1002000000', '2']] } },
    { source: 'Nobitex', type: 'trade', market: 'BTCIRT', sourceTime: exportedAt - 300,
      receivedAt: exportedAt - 200, payload: { price: '1000000000', volume: '0.01', type: 'buy' } },
    { source: 'Nobitex', type: 'trade', market: 'BTCIRT', sourceTime: exportedAt - 250,
      receivedAt: exportedAt - 150, payload: { price: '1000000000', volume: '0', type: 'buy' } },
    { source: 'Nobitex', type: 'candle_D', market: 'BTCIRT', sourceTime: exportedAt - 86400000,
      receivedAt: exportedAt - 100, closed: false,
      payload: { t: exportedAt / 1000 - 86400, o: 100, h: 110, l: 90, c: 105, v: 1 } },
    { source: 'Binance', type: 'daily_candle', market: 'BTCUSDT', sourceTime: exportedAt - 1,
      receivedAt: exportedAt - 1, closed: true,
      payload: { openTime: 1_799_913_600_000, closeTime: 1_799_999_999_999,
        open: 100, high: 110, low: 90, close: 105, volume: 10 } },
    { source: 'Binance', type: 'trade', market: 'BTCUSDT', sourceTime: exportedAt - 1,
      receivedAt: exportedAt, payload: { price: '105', volume: '0.1', m: 'buy' } }
  ]
};

const out = context.__adaptForTest(fixture);
assert.equal(out.schema, 'SobhNamaDashboardImport/1.0');
assert.equal(out.markets.length, 1);
assert.equal(out.markets[0].id, 'BTCIRT');
assert.equal(out.markets[0].p, 100_000_000);
assert.equal(out.markets[0].priceKind, 'nobitex_timestamped_trade');
assert.equal(out.markets[0].statsSourceTimeKnown, false);
assert.equal(Object.keys(out.markets[0].series).length, 0);
assert.equal(out.binanceSpot.length, 1);
assert.equal(out.binanceSpot[0].market, 'BTCUSDT');
assert.equal(out.browserSources.tradeValidation.zeroOrInvalidVolume.Nobitex, 1);
assert.ok(out.markets[0].errors.some(x => x.includes('۲۱ کندل')));
assert.throws(() => context.__adaptForTest({ ...fixture, schema: 'SobhNamaBrowserCollector/9.9' }), /schema/);
context.__showForTest(out);
assert.ok(elements.get('metrics').innerHTML.includes('بازارهای فعال نوبیتکس'));
assert.ok(elements.get('marketRows').innerHTML.includes('BTCIRT'));
console.log('browser-import-lab: 12 assertions passed');
