/* Test-only SobhNama browser import bridge. */
(() => {
  'use strict';
  const schema='SobhNamaDashboardImport/1.0';
  const storageKey='sobhnama.browserDirectImport.v1';
  const maxExportAge=300000, maxBookAge=300000, maxTradeAge=1800000;
  const now=()=>Date.now(), clone=x=>JSON.parse(JSON.stringify(x));
  const fresh=(t,max)=>Number.isFinite(t)&&t>0&&now()-t>=-60000&&now()-t<=max;
  let payload=null, base=null, result={books:0,trades:0,skipped:0};
  try { payload=JSON.parse(localStorage.getItem(storageKey)||'null'); } catch (_) { payload=null; }

  function merge(baseData, imported) {
    const out=clone(baseData), summary={books:0,trades:0,skipped:0};
    if(!imported||imported.schema!==schema||!Array.isArray(imported.markets)) return {data:out,summary};
    if(!fresh(imported.made,maxExportAge)) {
      summary.skipped=imported.markets.length;
      out.browserImport={applied:false,reason:'فایل بیش از ۵ دقیقه قدمت دارد؛ اعمال نشد.',exportedAt:imported.made};
      out.browserSpot=Array.isArray(imported.binanceSpot)?imported.binanceSpot:[];
      return {data:out,summary};
    }
    const byId=new Map(imported.markets.map(x=>[String(x.id||'').toUpperCase(),x]));
    for(const m of out.markets||[]) {
      const x=byId.get(String(m.id||'').toUpperCase());
      if(!x) continue;
      const book=fresh(x.at,maxBookAge)&&fresh(x.bookReceivedAt,maxBookAge)&&x.buy>0&&x.sell>=x.buy&&Number.isFinite(x.spread)&&Number.isFinite(x.depth);
      const trade=fresh(x.stamp,maxTradeAge)&&fresh(x.tradeReceivedAt,maxTradeAge)&&x.tp>0;
      if(!book&&!trade){summary.skipped++;continue;}
      if(book){m.buy=x.buy;m.sell=x.sell;m.spread=x.spread;m.depth=x.depth;m.at=x.at;m.bookReceivedAt=x.bookReceivedAt;summary.books++;}
      if(trade){m.tp=x.tp;m.stamp=x.stamp;m.tt=x.tradeReceivedAt;m.p=x.tp;m.priceKind='nobitex_timestamped_trade';summary.trades++;}
      else if(book){m.p=(x.buy+x.sell)/2;m.priceKind='nobitex_orderbook_mid';}
      const repaired=[];
      if(trade) repaired.push('معامله زمان‌دار نداریم');
      if(book) repaired.push('دفتر دوطرفه معتبر نیست');
      if(book&&trade) repaired.push('زمان دفتر یا معامله خارج از بازه');
      if(Array.isArray(m.errors)) m.errors=m.errors.filter(e=>!repaired.includes(e));

      // Accept Nobi daily history only when it is closed, numeric, volume-complete,
      // 21+ consecutive days through yesterday in Tehran, and has fresh receipt time.
      const days=Object.keys(x.series||{}).sort();
      const candleValues=days.map(day=>Number(x.series[day]));
      const candleVolumes=Array.isArray(x.vs)?x.vs.map(Number):[];
      const tehranParts=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tehran',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
      const tehranToday=tehranParts.filter(p=>p.type!=='literal').map(p=>p.value);
      const yesterday=new Date(Date.UTC(Number(tehranToday[0]),Number(tehranToday[1])-1,Number(tehranToday[2]))-86400000).toISOString().slice(0,10);
      const historyValid=days.length>=21&&days[days.length-1]===yesterday&&candleVolumes.length===days.length&&
        candleValues.every(v=>Number.isFinite(v)&&v>0)&&
        candleVolumes.every(v=>Number.isFinite(v)&&v>=0)&&
        days.every((day,i)=>i===0||Date.parse(day+'T00:00:00Z')-Date.parse(days[i-1]+'T00:00:00Z')===86400000)&&
        Number.isFinite(x.week)&&Number.isFinite(x.ratio)&&Number.isFinite(x.ma7)&&Number.isFinite(x.ma20)&&
        fresh(x.ct,48*60*60*1000);
      if(historyValid){
        m.series=x.series;m.vs=x.vs;m.week=x.week;m.ratio=x.ratio;m.ma7=x.ma7;m.ma20=x.ma20;m.ct=x.ct;
        if(Array.isArray(m.errors))m.errors=m.errors.filter(e=>!['کندل دریافت نشد','۲۱ روز متوالی تا دیروز کامل نیست','حجم کندل ناکافی','حداقل ۲۱ کندل روزانهٔ بسته و پیوسته تا روز گذشتهٔ نوبیتکس موجود نیست','حجم کندل برای نسبت ۲۰روزه کافی نیست'].includes(e));
        if(Array.isArray(m.reject))m.reject=m.reject.filter(e=>!['روند','حجم نسبی'].includes(e)).concat(Array.isArray(x.reject)?x.reject.filter(e=>['روند','حجم نسبی'].includes(e)):[]);
      }
      m.browserImport={importedAt:imported.made,priceKind:m.priceKind,bookSourceTime:book?x.at:null,tradeSourceTime:trade?x.stamp:null,closedDailyHistoryApplied:historyValid,statsSourceTimeKnown:false};
    }
    out.browserSpot=Array.isArray(imported.binanceSpot)?imported.binanceSpot:[];
    out.browserImport={applied:summary.books>0||summary.trades>0,exportedAt:imported.made,importedAt:now(),books:summary.books,trades:summary.trades,skipped:summary.skipped};
    return {data:out,summary};
  }
  window.__sobhMergeBrowserData=merge;
  const originalApply=applyData;
  applyData=function(d){base=d;if(!payload)return originalApply(d);const z=merge(d,payload);result=z.summary;return originalApply(z.data);};
  const originalGo=go;
  tabs.browserImport=['ورود دادهٔ مرورگر','M4 4h16v16H4z'];
  function statusText(){
    if(!payload)return 'هنوز فایل JSON وارد نشده است.';
    if(!fresh(payload.made,maxExportAge))return 'فایل قبلی منقضی شده و در قیمت‌های جاری استفاده نمی‌شود؛ خروجی تازه بگیر.';
    return 'فایل تازه · دفتر اعمال‌شده: '+result.books+' · معاملات اعمال‌شده: '+result.trades+' · موارد ردشده به‌علت تازگی: '+result.skipped;
  }
  function renderImport(){
    if(el('browserImportFrame')){if(el('browserImportStatus'))el('browserImportStatus').textContent=statusText();return;}
    el('main').innerHTML='<section class="card"><div class="spread"><h2>ورود مستقیم داده از گوشی</h2><span class="tag gold">نسخهٔ آزمایشی</span></div><p>فایل روی همین مرورگر خوانده می‌شود و به سرور ارسال نمی‌شود. فقط دفتر سفارش و معاملات زمان‌دار و تازه به ردیف‌های متناظر نوبیتکس می‌رسند. تاریخچهٔ قبلی، آمار گردش/تغییر، بازار جهانی، طلا و تقویم حفظ می‌شوند.</p><p id="browserImportStatus" class="note">'+statusText()+'</p><button class="flat" id="clearBrowserImport">پاک‌کردن دادهٔ واردشده از این دستگاه</button></section><section class="card" style="padding:0;overflow:hidden"><iframe id="browserImportFrame" title="ورود JSON مرورگر" src="/browser-import-lab.html?embedded=1" style="display:block;width:100%;height:78vh;min-height:720px;border:0;background:#f4f6f8"></iframe></section>';
    el('clearBrowserImport').addEventListener('click',()=>{
      payload=null;try{localStorage.removeItem(storageKey);}catch(_){}
      if(base)originalApply(base);result={books:0,trades:0,skipped:0};
      if(el('browserImportStatus'))el('browserImportStatus').textContent='دادهٔ محلی پاک شد؛ بقیهٔ منابع دست‌نخورده‌اند.';
      if(typeof toast==='function')toast('دادهٔ مستقیم مرورگر پاک شد.');
    });
  }
  go=function(k,filter='all'){
    if(k!=='browserImport')return originalGo(k,filter);
    if(el('dlg')?.open)el('dlg').close();
    active='browserImport';charts=[];
    Object.keys(tabs).forEach(t=>{const b=el('tab-'+t);if(b)b.classList.toggle('active',t===k);});
    renderImport();window.scrollTo(0,0);
  };
  const nav=el('tabs');
  if(nav&&!el('tab-browserImport')){
    const b=document.createElement('button');b.id='tab-browserImport';b.type='button';b.textContent='ورود داده';
    b.addEventListener('click',()=>go('browserImport'));nav.appendChild(b);
  }
  window.addEventListener('message',event=>{
    if(event.origin!==window.location.origin)return;
    const frame=el('browserImportFrame');if(!frame||event.source!==frame.contentWindow)return;
    const msg=event.data;if(!msg||msg.type!=='SOBHNAMA_BROWSER_IMPORT_APPLY'||!msg.payload)return;
    const p=msg.payload;
    if(p.schema!==schema||!Array.isArray(p.markets)||!Array.isArray(p.binanceSpot)){if(typeof toast==='function')toast('ساختار فایل معتبر نیست.');return;}
    if(!fresh(p.made,maxExportAge)){if(typeof toast==='function')toast('فایل قدیمی است؛ برای جلوگیری از نمایش قیمت کهنه اعمال نشد.');return;}
    payload=p;
    try{localStorage.setItem(storageKey,JSON.stringify(p));}catch(_){payload=null;if(typeof toast==='function')toast('فضای ذخیرهٔ گوشی کافی نیست؛ داده اعمال نشد.');return;}
    if(base)applyData(base);
    if(el('browserImportStatus'))el('browserImportStatus').textContent=statusText();
    if(typeof toast==='function')toast('دادهٔ تازه به ردیف‌های متناظر نوبیتکس اعمال شد.');
  });
  setInterval(()=>{
    if(payload&&now()-payload.made>maxExportAge&&base&&result.books+result.trades>0){
      result={books:0,trades:0,skipped:payload.markets.length};originalApply(base);
      if(el('browserImportStatus'))el('browserImportStatus').textContent=statusText();
    }
  },30000);
  if(typeof D!=='undefined'&&D&&Array.isArray(D.markets))applyData(D);
})();