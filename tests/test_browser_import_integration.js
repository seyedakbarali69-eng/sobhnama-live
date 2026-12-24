'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(__dirname + '/../browser-import-integration.js', 'utf8');

function harness() {
  const elements = new Map(), listeners = new Map(), storage = new Map();
  let applied = null;
  const makeEl = id => ({id,innerHTML:'',textContent:'',disabled:false,value:'',open:false,
    files:[],children:[],classList:{add(){},remove(){},toggle(){}},dataset:{},
    addEventListener(type,cb){listeners.set(id+':'+type,cb);},appendChild(x){this.children.push(x);},
    contentWindow:{frame:true}});
  const document={createElement(tag){return makeEl(tag);}};
  const main=makeEl('main');
  Object.defineProperty(main,'innerHTML',{set(v){this._html=v;if(v.includes('browserImportFrame')){
    elements.set('browserImportFrame',makeEl('browserImportFrame'));
    elements.set('browserImportStatus',makeEl('browserImportStatus'));
    elements.set('clearBrowserImport',makeEl('clearBrowserImport'));
  }},get(){return this._html||'';}});
  elements.set('main',main);elements.set('tabs',makeEl('tabs'));elements.set('dlg',makeEl('dlg'));
  function el(id){return elements.get(id)||null;}
  const base={made:Date.now(),src:{stats:{at:Date.now()-1000}},world:[{id:'bitcoin',p:100}],
    gold:{p:50,series:{'2026-12-23':50}},tether:{'2026-12-23':1},events:[{name:'GDP'}],
    markets:[{id:'BTCIRT',p:111,d:4,vol:999,buy:110,sell:112,spread:1.8,depth:50000000,
      at:Date.now()-50000,tp:109,stamp:Date.now()-40000,tt:Date.now()-39000,
      series:{'2026-12-23':100},vs:[10],errors:['معامله زمان‌دار نداریم','دفتر دوطرفه معتبر نیست',
      'زمان دفتر یا معامله خارج از بازه','۲۱ روز متوالی تا دیروز کامل نیست'],reject:['روند']}]};
  const context={console,Date,JSON,Math,Number,String,Array,Map,Object,Set,document,el,D:base,
    active:'home',charts:[],tabs:{home:[],world:[],spot:[],gold:[],lab:[],sources:[]},
    applyData(d){applied=d;},go(k){context.active=k;},toast(){},scrollY:0,scrollTo(){},setInterval(){},
    localStorage:{getItem(k){return storage.has(k)?storage.get(k):null;},
      setItem(k,v){storage.set(k,v);},removeItem(k){storage.delete(k);}},
    window:null,__listeners:listeners,__elements:elements,
    __getApplied(){return applied;},__getStorage(){return storage;}};
  context.window=context;context.location={origin:'https://test.local'};
  context.window.addEventListener=(type,cb)=>listeners.set('window:'+type,cb);
  context.globalThis=context;vm.createContext(context);
  vm.runInContext(source+'\n;globalThis.__go=go;globalThis.__tabs=tabs;',context);
  return context;
}
function payload(at) {return {schema:'SobhNamaDashboardImport/1.0',made:at,
  markets:[{id:'BTCIRT',p:200,buy:199,sell:201,spread:1,depth:90000000,
    at:at-500,bookReceivedAt:at-400,tp:200,stamp:at-300,tradeReceivedAt:at-250,errors:[]}],
  binanceSpot:[{market:'BTCUSDT',candles:[{close:100}]}]};}

// Fresh overlay changes only matching Nobi execution fields; unrelated app feeds and history persist.
{
 const h=harness(),out=h.__sobhMergeBrowserData(h.D,payload(Date.now())),m=out.data.markets[0];
 assert.equal(m.p,200);assert.equal(m.buy,199);assert.equal(m.sell,201);
 assert.equal(m.priceKind,'nobitex_timestamped_trade');assert.equal(m.d,4);assert.equal(m.vol,999);
 assert.deepEqual(Object.keys(m.series),['2026-12-23']);assert.deepEqual(m.vs,[10]);
 assert.deepEqual(m.reject,['روند']);assert.ok(m.errors.includes('۲۱ روز متوالی تا دیروز کامل نیست'));
 assert.equal(out.data.world[0].id,'bitcoin');assert.equal(out.data.gold.p,50);
 assert.equal(out.data.tether['2026-12-23'],1);assert.equal(out.data.events[0].name,'GDP');
 assert.equal(out.data.browserSpot[0].market,'BTCUSDT');
 assert.equal(out.summary.books,1);assert.equal(out.summary.trades,1);
}

// A stale export cannot overwrite the old server snapshot.
{
 const h=harness(),out=h.__sobhMergeBrowserData(h.D,payload(Date.now()-360000));
 assert.equal(out.data.markets[0].p,111);assert.equal(out.data.markets[0].buy,110);
 assert.equal(out.summary.books,0);assert.ok(out.data.browserImport.reason.includes('۵ دقیقه'));
}

// Origin and iframe source must both match before persistence and apply.
{
 const h=harness();h.__go('browserImport');
 const frame=h.__elements.get('browserImportFrame'),listener=h.__listeners.get('window:message'),p=payload(Date.now());
 assert.ok(frame&&listener);
 listener({origin:'https://evil.test',source:frame.contentWindow,data:{type:'SOBHNAMA_BROWSER_IMPORT_APPLY',payload:p}});
 assert.equal(h.__getStorage().size,0);
 listener({origin:'https://test.local',source:{},data:{type:'SOBHNAMA_BROWSER_IMPORT_APPLY',payload:p}});
 assert.equal(h.__getStorage().size,0);
 listener({origin:'https://test.local',source:frame.contentWindow,data:{type:'SOBHNAMA_BROWSER_IMPORT_APPLY',payload:p}});
 assert.equal(JSON.parse(h.__getStorage().get('sobhnama.browserDirectImport.v1')).schema,'SobhNamaDashboardImport/1.0');
 assert.equal(h.__getApplied().markets[0].p,200);assert.equal(h.__getApplied().world[0].id,'bitcoin');
}

// A fresh order book without a recent trade supplies only a midpoint and does not fabricate a trade.
{
 const h=harness(),p=payload(Date.now());delete p.markets[0].tp;delete p.markets[0].stamp;delete p.markets[0].tradeReceivedAt;
 const out=h.__sobhMergeBrowserData(h.D,p);
 assert.equal(out.data.markets[0].p,200);assert.equal(out.data.markets[0].priceKind,'nobitex_orderbook_mid');
 assert.equal(out.summary.books,1);assert.equal(out.summary.trades,0);
}

// Clear removes the local overlay and restores the original server dataset.
{
 const h=harness();h.__go('browserImport');const frame=h.__elements.get('browserImportFrame');
 h.__listeners.get('window:message')({origin:'https://test.local',source:frame.contentWindow,
   data:{type:'SOBHNAMA_BROWSER_IMPORT_APPLY',payload:payload(Date.now())}});
 h.__listeners.get('clearBrowserImport:click')();
 assert.equal(h.__getStorage().size,0);assert.equal(h.__getApplied().markets[0].p,111);
}
console.log('browser-import-integration: 23 assertions passed');
