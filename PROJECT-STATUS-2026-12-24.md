# صبح‌نما پرو — گزارش وضعیت پروژه

**تاریخ:** ۲۴ دسامبر ۲۰۲۶  
**وضعیت:** ممیزی داده ادامه دارد؛ نسخهٔ آزمایشی اصلاح اعتبارسنجی دفتر سفارش را دریافت کرده است. این نسخه برای معامله تأیید نشده است.

## نسخه‌ها و محیط‌ها
- مخزن اصلی: https://github.com/seyedakbarali69-eng/sobhnama-live
- شاخهٔ اصلی: `main`
- baseline ثبت‌شدهٔ اصلی: `94e8425b5a54d192b0a55dcfe94b8bb26c160ec0`
- سرویس اصلی Render: `sobhnama-live`، شناسه `srv-dcl49vbncjis73ep5c70`
- شاخهٔ آزمایشی: `audit-test-2026-12-24`
- سرویس آزمایشی برنامه: `sobhnama-nobitex-audit-test`، شناسه `srv-dcm3qhhksfps73bvtjh0`
- URL آزمایشی: https://sobhnama-nobitex-audit-test.onrender.com/
- آخرین commit آزمایشی برنامه: `fbc2c96153486735c4c6fd4d4fadb0fb5467db9d`
- استقرار آزمایشی: `dep-dcm404on74is73ase5f0` — وضعیت `live`
- سرویس تشخیصی فقط‌خواندنی: `sobhnama-nobitex-probe`، شناسه `srv-dcm3rvnlk1mc73dut02g`

## تغییرات تأییدشده
1. مخزن و سرویس آزمایشی مستقل ایجاد شده‌اند؛ Auto Deploy خاموش است.
2. اسکریپت تشخیصی فقط‌خواندنی، چهار endpoint عمومی نوبیتکس را جداگانه بررسی می‌کند.
3. سورس داخلی ZIP فشرده به‌صورت داده متنی استخراج و بررسی شد؛ کد bundle اجرا نشد.
4. مشخص شد برنامه از قبل دفتر سفارش را از `/v3/orderbook/all` می‌گیرد. مسیرهای `c/USDTIRT` و `t/USDTIRT` به‌ترتیب کندل روزانه و معاملات اخیر هستند و با دفتر سفارش تفاوت دارند.
5. اعتبارسنجی آزمایشی تقویت شد: USDTIRT باید در دفتر سفارش موجود باشد؛ `lastUpdate` حداکثر ۵ دقیقه عمر داشته باشد؛ bids و asks غیرخالی باشند؛ قیمت و حجم سطوح مثبت باشند؛ و بهترین خرید از بهترین فروش بالاتر نباشد.
6. دو نمونهٔ متوالی با فاصلهٔ حدود ۶۳ ثانیه پس از اصلاح تأیید شد: نمونهٔ اول سن ۱٬۷۰۷ میلی‌ثانیه و نمونهٔ دوم سن ۱٬۵۵۰ میلی‌ثانیه داشت؛ در هر دو، ۲۴ سطح خرید و ۲۴ سطح فروش، بهترین خرید ۲٬۹۱۳٬۰۰۰ ریال و بهترین فروش ۲٬۹۱۴٬۲۴۰ ریال ثبت شد و collector هر دو بار `ok book` داد.
7. گزارش ممیزی تفصیلی در `NOBITEX-403-AUDIT-2026-12-24.md` به‌روزرسانی شده است.

## خطاها و ریسک‌های باز
- `GET /v3/orderbook/USDTIRT`: پاسخ 403.
- `GET /v2/trades/USDTIRT`: پاسخ 403.
- مسیر کندل روزانه `c/USDTIRT`: پاسخ 403.
- نمونهٔ موفق all-book فقط یک نمونهٔ پس از اصلاح است؛ پایداری چندبازه‌ای هنوز ثابت نشده است.
- تطبیق best bid/ask دفتر سفارش با فیلدهای bestBuy/bestSell آمار در چند نمونهٔ هم‌زمان هنوز آزمون نشده است.
- خطای مستقل Binance: زمان `closeTime` در ticker 24h به‌عنوان زمان قیمت استفاده شده؛ نباید آن را زمان آخرین معامله تلقی کرد.
- کیفیت تاریخچهٔ کندل‌ها، دادهٔ طلا/آب‌شده، هزینهٔ اجرا و عملکرد سیگنال‌ها هنوز تأیید نشده است.

## قدم بعدی
1. چند نمونهٔ دفتر USDTIRT با فاصلهٔ زمانی مناسب ثبت و سن، خالی‌نبودن، اسپرد و تطابق با market stats بررسی شود.
2. در صورت تکرار موفقیت، آزمون یکپارچهٔ داده و نمایش وضعیت نقص candle/trade بدون جایگزینی خاموش داده انجام شود.
3. سپس ایراد timestamp بایننس به‌صورت مستقل در شاخهٔ آزمایشی اصلاح شود.
4. بک‌تست و paper trading فقط پس از تأیید تازگی و کیفیت داده اجرا شوند.

## حفاظت از نسخهٔ اصلی
هیچ تغییری در `main` یا سرویس اصلی Render انجام نشده است. هیچ سفارش واقعی ثبت نشده است. هیچ کلید یا رمز محرمانه‌ای به مخزن افزوده نشده است.

**حکم فعلی:** نسخهٔ آزمایشی برای بررسی اعتبار دفتر USDTIRT مناسب است؛ سامانه هنوز برای صدور سیگنال معاملاتی قابل‌اتکا تأیید نشده است.


## گزارش تکمیلی مرحلهٔ رابط کاربری (۲۴ دسامبر ۲۰۲۶)
- ابزار پروب فقط‌خواندنی در commit `cd28745631607100aaaa9ca83f1a4c9b95b8ab03` به‌روزرسانی شد تا قطعه‌کدهای UI را بدون خروجی حجیم ثبت کند.
- deploy سرویس پروب `dep-dcm49tmq1p3s73ed8920` با وضعیت `live` تأیید شد.
- از HTML آمادهٔ داشبورد تأیید شد: `pass = errors خالی و reject خالی)؛ `eligible) هر بازار بدون errors را می‌گیرد؛ `watch) فقط زیرمجموعهٔ eligible است که از همهٔ rejectها نیز عبور کرده باشد. نمای اصلی حداکثر پنج مورد اول را به‌عنوان «رصد چندروزه» نشان می‌دهد.
- وضعیت داده ناکافی و رد معیار در UI از هم جداست. تاریخچهٔ دارای حداقل دو نقطه صرفاً برای نمودار است و شرط کفایت داده برای غربال محسوب نمی‌شود.
- قواعد تمرینی فعلی شامل ۲۱ کندل بستهٔ پیوسته، ساختار MA صعودی، بازده ۷روزهٔ مثبت، نسبت حجم حداقل ۱، گردش ۲۴ساعتهٔ حداقلی، سقف اسپرد ۰٫۴٪، عمق حداقلی، حداکثر سن ۳۰ دقیقه برای دفتر/معامله، اختلاف حداکثر ۵٪ قیمت معامله با نرخ آماری، و حداکثر سن ۵ دقیقه برای دریافت آمار/دفتر است.
- این UI «سیگنال کامل خرید/فروش» نمی‌سازد؛ فهرست آموزشی عبور از غربال است. هیچ‌یک از این شروط با بک‌تست و آزمون خارج از دوره اعتبارسنجی نشده‌اند.
- نقش USDTIRT در فهرست نامزدها هنوز باید صریحاً از دارایی‌های قابل رتبه‌بندی جدا شود؛ حذف آن از `M/watch` در کد استخراج‌شده تأیید نشد.
- نمونهٔ جدید پروب در `2026-12-23 22:02:55–22:03:03 UTC`: direct book=403، all-book=200 با ۲۴ bid و ۲۴ ask، سن lastUpdate حدود ۵٫۱ ثانیه، و best bid/ask برابر با stats؛ trades=403. stats زمان مستقل منبع ندارد.
- خطاهای باز: 403 مستقیم book و trades، 403 کندل USDTIRT در لاگ قبلی (در نمونهٔ تازهٔ مستقل تکرار نشد)، پایداری بلندمدت all-book، ایراد مستقل `closeTime` بایننس، کیفیت دادهٔ آب‌شده، بک‌تست و paper trading.
- نسخهٔ برنامهٔ آزمایشی همچنان در commit `fbc2c96153486735c4c6fd4d4fadb0fb5467db9d` و deploy `dep-dcm404on74is73ase5f0` است؛ تغییر این مرحله فقط ابزار پروب و گزارش‌ها بوده است.
- `main` و سرویس اصلی Render دست‌نخورده‌اند؛ سفارشی ثبت نشده است.


## تکمیل وضعیت تحویل دادهٔ برنامهٔ آزمایشی (۲۴ دسامبر ۲۰۲۶)
- خواندن صفحهٔ اصلی `GET /` سرویس آزمایشی موفق بود؛ این به‌تنهایی تأیید دادهٔ زنده نیست.
- خواندن مستقیم `GET /data` از ابزار بیرونی HTTP 503 برگرداند. لاگ برنامه درخواست را ثبت کرده و `ConnectionResetError` را هنگام `wfile.write(body)` در مسیر پاسخ ثبت کرده است.
- در سورس استخراج‌شده، `publish()` JSON داده را gzip می‌کند؛ `/data` همان cache فشرده را با `Content-Encoding: gzip` و `Content-Length` می‌فرستد؛ ریشهٔ سایت HTML آماده را جداگانه سرو می‌کند.
- علت قطعی 503 هنوز تعیین نشده؛ احتمال قطع اتصال سمت کلاینت/واسطه با لاگ سازگار است، اما ثابت نشده است. این خطا را به نوبیتکس یا محاسبهٔ بازار نسبت نمی‌دهیم.
- وضعیت دریافت کامل و اعمال `/data` در UI تأیید نشده؛ محتوای HTML embedded ممکن است آرشیوی باشد و زنده تلقی نمی‌شود.
- آخرین commit ابزار پروب فقط‌خواندنی: `403c61986c2ccaf5440d702d0094cedf163c2b87`؛ deploy `dep-dcm4bte1egvs73dr6dvg` به وضعیت `live` رسیده است. این تغییر در اسکریپت پروب است؛ app آزمایشی در commit `fbc2c96153486735c4c6fd4d4fadb0fb5467db9d` باقی مانده.
- قدم بعدی: آزمون تحویل کامل gzip/JSON با کلاینت سازگار و ثبت status/header/size/parse؛ اگر کل بدنه برای آزمون بیرونی سنگین است، طراحی خلاصه‌گر تشخیصی محدود و فقط‌خواندنی در شاخهٔ آزمایشی. تا آن زمان دادهٔ زندهٔ اپ و سیگنال‌ها تأیید نمی‌شوند.
- main و سرویس production تغییر نکرده‌اند؛ معاملهٔ واقعی انجام نشده است.


## تأیید تحویل gzip/JSON و نتیجهٔ پروب (۲۴ دسامبر ۲۰۲۶)

- سرویس تشخیصی `sobhnama-nobitex-probe` با commit `aebfac7e6339d01b75012917aaf04ade49218eb0` و deploy `dep-dcm4diec6qcc739dgn1g` به وضعیت `live` رسید.
- درخواست داخلی فقط‌خواندنی به `GET /data` سرویس برنامهٔ آزمایشی در `2026-12-23T22:10:55.062944Z` پاسخ HTTP 200 داد؛ پاسخ در `22:10:55.124183Z` دریافت شد.
- headerها: `Content-Type: application/json`، `Content-Encoding: gzip`، `Content-Length: 144040` و `Cache-Control: no-store`.
- بازکردن gzip و parse کامل JSON موفق بود؛ اندازهٔ فشرده ۱۴۴٬۰۴۰ و بازشده ۵۳۲٬۰۸۵ بایت. زمان ساخت payload برابر `22:10:48.797Z` بود.
- payload شامل ۵۰۰ رکورد جهانی و ۵۰۳ بازار نوبیتکس بود؛ ۴۹۷ بازار دارای خطای داده و ۴۶۶ بازار دارای رد تحلیلی گزارش شدند. این دو شمارنده دسته‌های مستقل/لزوماً غیرهمپوشان نیستند؛ آن‌ها را با هم جمع نمی‌کنیم. انتقال موفق، سلامت داده یا آمادگی معامله را ثابت نمی‌کند.
- در همان اجرای پروب: direct orderbook USDTIRT برابر 403/HTML؛ direct trades برابر 403/HTML؛ all-orderbook برابر 200/JSON با ۲۴ سطح خرید و ۲۴ سطح فروش؛ market stats برابر 200/JSON. بهترین خرید و فروش دفتر تجمیعی و stats هر دو ۲٬۹۱۳٬۰۰۰ و ۲٬۹۱۳٬۹۲۰ ریال بودند. stats زمان مستقل انتشار در پاسخ نداشت.
- خطای بیرونی HTTP 503 قبلی هنوز علت قطعی ندارد؛ آزمون داخلی موفق نشان می‌دهد حداقل این کلاینت توانسته بدنهٔ کامل را دریافت کند، اما مسیر مرورگر/شبکهٔ بیرونی را تضمین نمی‌کند.
- خطاهای 403 مسیرهای مستقیم همچنان باز هستند؛ پایداری ۲۴ تا ۷۲ ساعتهٔ all-book هنوز اثبات نشده است. دادهٔ طلا و timestamp آن باید مستقل ارزیابی شود.
- **آخرین تغییر پروب:** `aebfac7e6339d01b75012917aaf04ade49218eb0`، deploy `dep-dcm4diec6qcc739dgn1g`، وضعیت live. نسخهٔ برنامهٔ آزمایشی همچنان در commit `fbc2c96153486735c4c6fd4d4fadb0fb5467db9d` است.
- **قدم بعدی:** تکرار نمونه‌گیری با فاصلهٔ زمانی روی all-book و آمار، سن واقعی lastUpdate، خالی‌نبودن سطوح، اسپرد و تطابق قیمت‌ها؛ سپس تکمیل علت‌یابی 403های candle/trades و بررسی خطای مستقل timestamp بایننس. هیچ تغییر فیلتر یا سیگنال پیش از اعتبارسنجی داده انجام نشود.
- `main` و production تغییر نکرده‌اند؛ سفارش واقعی ثبت نشده است.


## بازبینی نهایی مرز production (۲۴ دسامبر ۲۰۲۶)
- پس از به‌روزرسانی گزارش‌ها، شاخهٔ `main` دوباره از GitHub خوانده شد و همچنان روی `94e8425b5a54d192b0a55dcfe94b8bb26c160ec0` است.
- سرویس اصلی Render با شناسهٔ `srv-dcl49vbncjis73ep5c70` همچنان به شاخهٔ `main` متصل است؛ آخرین `updatedAt` مشاهده‌شده `2026-12-22T19:47:34.555Z` بود. در این مرحله هیچ deploy یا تنظیمی برای production اجرا نشد.
- تغییرات این مرحله فقط در شاخهٔ `audit-test-2026-12-24` و سرویس تشخیصی انجام شد. سرویس برنامهٔ آزمایشی نیز تغییر نکرد.


## تکرار آزمون زمان‌دار نوبیتکس پس از استقرار پروب (۲۴ دسامبر ۲۰۲۶)
- استقرار مجدد سرویس تشخیصی با deploy `dep-dcm4f22jnfac73ec33hg` و commit `f0fae145e267ab10cc50ea6f63e36e4e7ac23dbe` به وضعیت `live` رسید.
- خروجی تازهٔ پروب در `2026-12-23T22:13:54.672285Z` تولید شد.
- دفتر مستقیم USDTIRT: 403/HTML. معاملات مستقیم USDTIRT: 403/HTML.
- دفتر تجمیعی: 200/JSON؛ USDTIRT با ۲۴ سطح خرید و ۲۴ سطح فروش موجود بود. زمان `lastUpdate` برابر `22:13:50.961Z` و پاسخ در `22:13:52.825Z` دریافت شد؛ سن تقریبی ۱٫۸۶ ثانیه.
- بهترین خرید ۲٬۹۱۳٬۰۰۰ و بهترین فروش ۲٬۹۱۳٬۹۲۰ ریال بود. آمار بازار در پاسخ مستقل 200/JSON همین دو قیمت و آخرین مقدار ۲٬۹۱۳٬۰۰۰ ریال را نشان داد. اسپرد نمایشی بین بهترین سطوح حدود ۰٫۰۳۱۶٪ است؛ این عدد لغزش یا تضمین اجرای معامله نیست.
- مقدار سطح اول فروش در پاسخ دفتر ۱٫۳۳ بود؛ بدون آزمون واحد/عمق در اندازه سفارش هدف، کفایت نقدشوندگی تأیید نمی‌شود.
- در لاگ قابل مشاهدهٔ Render برای این استقرار، خط تازهٔ `SOBHNAMA_APP_DATA_AUDIT` دیده نشد؛ بنابراین این مرحله هیچ ادعای تازه‌ای دربارهٔ تازگی/خطاهای payload بازار برنامه ندارد.
- نتیجه: تکرار موفق یک نمونه از all-book و stats، اما نه آزمون پایداری ۲۴–۷۲ ساعته. مسیرهای مستقیم book/trades همچنان 403 هستند. هیچ سیگنال معاملاتی صادر نمی‌شود.
- **قدم بعدی:** تکرار نمونه‌گیری در چند نوبت با فاصله زمانی و ثبت دقیق `lastUpdate`، قیمت/مقدار bid-ask، تطابق stats و آزمون عمق با واحد روشن؛ هم‌زمان علت نبودن لاگ APP_DATA_AUDIT بررسی شود. پس از آن گزارش بایننس و کندل‌ها جداگانه بررسی شود.
- `main` و production تغییر نکرده‌اند؛ سفارش واقعی ثبت نشده است.


## نتیجهٔ پروب سوم و آشکارسازی ممیزی دادهٔ برنامه
- deploy اصلاح‌شدهٔ پروب `dep-dcm4fs6gekts738clpf0` در `2026-12-23T22:16:02Z` به `live` رسید. پاسخ ریشهٔ پروب اکنون خلاصهٔ امن `app_data_audit` را نیز برمی‌گرداند.
- درخواست برنامهٔ تست به `/data`: HTTP 200، gzip، JSON معتبر؛ درخواست `22:15:48.753Z` و دریافت `22:15:48.897Z`. اندازهٔ فشرده ۱۸۶٬۴۵۲ و بازشده ۶۲۸٬۲۱۶ بایت. زمان ساخت payload برابر `22:15:39.815Z`.
- ۵۰۰ دادهٔ جهانی، ۵۰۳ بازار، ۴۹۲ بازار دارای خطای داده و ۴۷۲ بازار دارای رد تحلیلی. شمارنده‌ها ممکن است همپوشانی داشته باشند. کیفیت پوشش فعلی برای سیگنال مناسب نیست.
- timestamp منابع در snapshot: stats `22:15:09Z`، book `22:15:25Z`، gold `22:14:48Z`، events `22:04:40Z`، history `22:04:59Z`، world `22:14:41Z`، Binance `22:15:17Z` و tether `22:05:07Z`.
- نکتهٔ مهم: `gold_at=2026-12-21T20:30:00Z` است؛ حدود ۴۹ ساعت قبل از snapshot. دادهٔ طلا در این نمونه زنده محسوب نمی‌شود. زمان‌های events/history/tether نیز حدود ۱۰ تا ۱۱ دقیقه قدیمی‌تر از snapshot هستند.
- در آزمون مستقل نوبیتکس: دفتر مستقیم 403/HTML؛ دفتر تجمیعی 200/JSON و USDTIRT با ۲۴ سطح در هر سمت. `lastUpdate=22:15:49.961Z` و دریافت پاسخ `22:15:54.295Z`. بهترین خرید ۲٬۹۱۳٬۰۰۰ و فروش ۲٬۹۱۴٬۲۷۰ ریال؛ stats همین قیمت‌ها را تأیید کرد. اسپرد نمایشی حدود ۰٫۰۴۳۶٪ است. معاملات مستقیم همچنان 403/HTML.
- نتیجه: دریافت payload و parse آن سالم است، اما دادهٔ بازار سالم/کامل نیست؛ timestamp طلا کهنه است و مسیر معاملات مستقیم در دسترس نیست. هیچ سیگنال صادر نمی‌شود.
- **قدم بعدی:** علت ۴۹۲ خطای بازار را با نمونه‌گیری چندنماد و تفکیک خطاهای منبع/نماد بررسی کن؛ freshness طلا و مسیر قیمت قابل معامله آب‌شده جداگانه ریشه‌یابی شود؛ سپس پایش چندنوبتی all-book و مقایسهٔ stats ادامه یابد.
- main و production تغییر نکرده‌اند؛ سفارش واقعی ثبت نشده است.


## دسته‌بندی خطاهای داده پس از پروب چهارم
- deploy پروب `dep-dcm4gsbtqb8s73eg1okg` در `22:17:50.936Z` به `live` رسید.
- دریافت `/data`: HTTP 200، gzip و JSON معتبر؛ payload در `22:17:35.699Z` ساخته شد و پاسخ در `22:17:42.292Z` دریافت شد.
- از ۵۰۳ ردیف بازار، ۴۹۰ ردیف خطای داده و ۴۷۴ ردیف رد تحلیلی داشتند (همپوشانی ممکن است).
- پرتکرارترین خطاها: «معامله زمان‌دار نداریم» ۴۹۰ ردیف؛ «کندل دریافت نشد» ۴۴۵؛ «گردش نامشخص یا صفر» ۱۹؛ «دفتر دوطرفه معتبر نیست» ۱۱؛ «قیمت معتبر نیست» ۷.
- پرتکرارترین ردهای تحلیلی: شکاف ۴۰۳، گردش ۳۸۸، عمق ۳۸۰، روند ۳۶، حجم نسبی ۲۴. این‌ها رد معیارند، نه خطای دریافت.
- این شواهد به مشکل فراگیر در دسترسی/تفسیر داده معاملات زمان‌دار و کندل‌ها اشاره می‌کند، اما هنوز معلوم نیست منشأ دقیق endpoint، پاسخ خالی، parser/schema، نگاشت نماد یا اعتبارسنجی timestamp باشد.
- timestamp منبع طلا در `gold_at` همچنان `2026-12-21T20:30:00Z` است؛ حدود ۴۹ ساعت قدیمی. زمان دریافت تازهٔ منبع را نباید با زمان قیمت طلا یکی دانست.
- آزمون نوبیتکس: دفتر مستقیم و معاملات مستقیم 403/HTML؛ دفتر تجمیعی 200/JSON، USDTIRT با ۲۴ سطح هر سمت؛ زمان lastUpdate حدود ۱٫۳۶ ثانیه قبل از دریافت پاسخ. آمار بازار با بهترین قیمت‌های دفتر تطبیق داشت. اسپرد top-of-book حدود ۰٫۰۴۳۶٪، بدون احتساب عمق و لغزش.
- **قدم بعدی:** بررسی کد جمع‌آوری معاملات/کندل‌ها و پاسخ خام چند نماد منتخب؛ تفکیک HTTP error، پاسخ خالی، خطای parse، نگاشت نماد و timestamp. فیلترها تا قبل از تشخیص علت و آزمون عملکرد تغییر نکنند.
- main/production بدون تغییر و سفارش واقعی ثبت نشده است؛ هیچ سیگنالی صادر نمی‌شود.


## بازبینی کد جمع‌آوری و نمونهٔ پنجم
- پروب با commit `83eb90ea0fdc7271d4852585d2d5799f136766a6` در deploy `dep-dcm4hk6q1p3s73ee48a0` به `live` رسید.
- کد نشان می‌دهد معاملات فقط در صورت پاسخ غیرخالی و وجود فیلد `time` پذیرفته می‌شوند. کندل نیز باید `s=ok`، close/time هم‌طول و سپس volume/close/time هم‌طول، timestampهای مرتب و یکتا، close مثبت و volume غیرمنفی داشته باشد.
- زمان‌بندی بازارها چرخشی است: حدود هر ۱۰ ثانیه یک درخواست؛ چهار پنجم نوبت‌ها ۱۲۰ بازار اول بر اساس گردش و یک پنجم پوشش گستردهٔ همهٔ نمادها را دنبال می‌کند. کندل ناموفق/مفقود برای آن نماد تا یک ساعت دوباره انتخاب نمی‌شود.
- بنابراین شمارنده‌های نقطه‌ای «فاقد معامله/کندل» ترکیبی از پوشش چرخشی و خطای واقعی منبع/اعتبارسنجی‌اند؛ نمی‌توان از آن‌ها نتیجه گرفت همهٔ نمادها مسدودند.
- مسیر معاملات برنامه `/v2/trades/{symbol}` و مسیر کندل `/market/udf/history` است. لاگ خطای عمومی فعلی فقط کد یا نوع استثنا را ثبت می‌کند، نه جزئیات پاسخ یا علت رد. برای ریشه‌یابی دقیق‌تر، ابزار تشخیصی محدود لازم است.
- در نمونهٔ پنجم، ۵۰۳ بازار؛ ۴۸۸ خطای داده و ۴۷۹ رد تحلیلی. پرتکرارترین خطا: معامله زمان‌دار نداریم ۴۸۸؛ کندل دریافت نشد ۴۳۸. شمارنده نسبت به نمونه قبلی اندکی تغییر کرده و با کش چرخشی سازگار است، اما اثبات بهبود نیست.
- دریافت `/data` با HTTP 200/gzip/JSON معتبر؛ payload زمان `22:19:18.304Z` و دریافت پاسخ `22:19:22.279Z`.
- زمان دریافت منبع طلا تازه بود، اما `gold_at=2026-12-21T20:30:00Z` ماند؛ قیمت زیرین حدود ۴۹ ساعت قدیمی است.
- آزمون مستقیم نوبیتکس: direct book/trades برای USDTIRT همچنان 403/HTML؛ all-book و stats هر دو 200 و بهترین قیمت‌ها منطبق. اسپرد نمایشی ۰٫۰۴۳۶٪.
- **قدم بعدی:** ثبت تشخیصی محدود و بدون بدنهٔ معاملات برای HTTP status، content type و نتیجهٔ اعتبارسنجی روی چند بازار نقدشوندهٔ IRT و USDT؛ تفکیک 403، پاسخ خالی، ناسازگاری ساختار و تأخیر صف. فیلترها فعلاً تغییر نکنند.
- main و production بدون تغییر؛ سفارش واقعی ثبت نشده و سیگنال صادر نمی‌شود.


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


## ممیزی خروجی JSON دریافت مستقیم مرورگر و نقطهٔ تحویل بعدی (۲۴ دسامبر ۲۰۲۶)

- کاربر فایل `sobhnama-browser-data-2026-12-24T09-11-00-951Z.json` را در همین پروژه بارگذاری کرد؛ اندازه 5,727,833 بایت، زمان خروجی `2026-12-24T09:11:00.877Z` و SHA-256 برابر `a4a5cc8117556855250b275686859acb48d0d847b3e7ffba8b31d4824f608023`.
- نسخهٔ نمایشی صفحه 1.3 بوده، اما فیلد schema در JSON برابر `SobhNamaBrowserCollector/1.2` است؛ adapter باید بر اساس ساختار واقعی و version field تصمیم بگیرد، نه عنوان UI.
- در فایل 8,065 رویداد وجود دارد: 5,970 trade، 1,485 daily_candle، 501 orderbook، 54 candle_1، 52 candle_D و 3 market_stats_all. منابع: Binance 7,184 و Nobitex 881.
- دفتر سفارش: 501 snapshot از 19 بازار؛ هر 501 مورد از کنترل ساختاری مثبت/مرتب/غیر-crossed عبور کرد. سن آخرین خلاصهٔ دفتر بین 0.718 و 16.876 ثانیه است؛ سه بازار LTCUSDT، NOTUSDT و ZILIRT بیش از 5 ثانیه سن داشتند.
- معاملات Binance: از 5,699 رکورد، بر اساس `market + payload کامل` تعداد 2,210 payload یکتا و 3,489 تکرار احتمالی وجود دارد. شناسهٔ اصلی معامله در payload نمونه نیست؛ حذف قطعی بر اساس امضای ناقص مجاز نیست.
- کندل‌های روزانهٔ Binance: BTCUSDT، ETHUSDT و LTCUSDT هرکدام 99 کندل یکتا و پیوسته دارند؛ هر کندل پنج بار تکرار شده و بر اساس `market + openTime` dedup می‌شود. بازده 7/14روزه به‌ترتیب BTC +6.88%/-6.67%، ETH +12.19%/+1.07% و LTC +4.96%/+17.83% است.
- کندل نوبیتکس در این فایل تاریخچهٔ بلندمدت نیست: 54 رکورد یک‌دقیقه‌ای فقط 45 زمان یکتا و 52 رکورد روزانه فقط 19 زمان یکتا دارند؛ همهٔ برچسب‌های روزانه به `2026-12-23T20:30:00Z` ختم می‌شوند.
- آخرین آمار 562 بازار دارد، ولی timestamp مستقل منبع ندارد؛ در 19 بازار مشترک با orderbook فقط 8 مورد در هر دو سمت دقیقاً منطبق بودند. stats و orderbook نباید جایگزین هم شوند.
- دو معاملهٔ Nobitex برای BTCUSDT حجم صفر دارند و در محاسبهٔ حجم/جریان نباید استفاده شوند. دادهٔ طلا/آب‌شده در فایل موجود نیست.
- قرارداد فنی و شرح کامل نتایج در [BROWSER-DATA-AUDIT-2026-12-24.md](BROWSER-DATA-AUDIT-2026-12-24.md) ثبت شده است. فایل خام JSON به مخزن عمومی افزوده نشد؛ SHA-256 آن برای شناسایی ثبت شده است.
- **مرحلهٔ تکمیل‌شده:** دریافت مستقیم مرورگر در نمونهٔ کاربر تأیید شد و فایل export ممیزی شد.
- **هدف بعدی:** ساخت adapter فقط در شاخهٔ آزمایشی برای خواندن قالب event و واردکردن دادهٔ مستقیم در ساختار داخلی موجود صبح‌نما؛ ابتدا dedup امن معاملات، اعتبارسنجی زمان‌ها/کندل‌ها و وضعیت مستقل هر منبع، سپس تطبیق خروجی با جداول. فعلاً امتیازدهی و سیگنال تغییر نکند.
- **ممنوع:** تغییر `main` یا production Render بدون اجازهٔ صریح؛ ثبت سفارش واقعی. هیچ بک‌تست یا سودآوری هنوز تأیید نشده است.


## تکمیل مرحلهٔ اول مبدل دادهٔ مستقیم مرورگر (۲۴ دسامبر ۲۰۲۶)

- مبدل مستقل `browser_data_adapter.py` در commit `c0463cfd32b390da5c59204643ad404182da98df` به شاخهٔ آزمایشی افزوده شد.
- آزمون‌های مبدل در `tests/test_browser_data_adapter.py` در commit `25c9d2853ed3970a9bf24b2db6793af866c34f48` افزوده شدند؛ ۶ آزمون محلی با موفقیت اجرا شدند: `py_compile` موفق و `unittest` نتیجهٔ 6/6 PASS.
- قرارداد و گزارش نتیجه در `BROWSER-DATA-ADAPTER-2026-12-24.md` در commit `d0be3fe62d7e08fdb532919b52993a1bc896ef4c` ثبت شد.
- مبدل فقط schema واقعی `SobhNamaBrowserCollector/1.2` را می‌پذیرد، زمان منبع/دریافت را تفکیک می‌کند، نرخ ریال/تومان را درست می‌کند، آمار بدون timestamp را قیمت زنده نمی‌گیرد و دفتر سفارش را مستقل اعتبارسنجی می‌کند.
- کندل‌های نوبیتکس فقط با `closed=true` و OHLCV معتبر وارد تاریخچه می‌شوند؛ برای محاسبات روند دست‌کم ۲۱ کندل پیوسته تا روز گذشته لازم است. کندل‌های بایننس جداگانه با `market+openTime` deduplicate می‌شوند و برای پرکردن تاریخچهٔ نوبیتکس استفاده نمی‌شوند.
- به‌دلیل نبود شناسهٔ اصلی معامله در export، تکرارهای مشکوک معامله فقط گزارش می‌شوند و به‌صورت قطعی حذف/تجمیع نمی‌شوند. معاملات با حجم صفر رد می‌شوند.
- اجرای مبدل روی export ثبت‌شدهٔ کاربر: ۴۸۹ ردیف بازار فعال؛ ۱۹ دفتر سفارش معتبر؛ ۱۲ بازار با معاملهٔ زمان‌دار؛ صفر بازار با حداقل ۲۱ کندل بستهٔ پیوستهٔ نوبیتکس؛ صفر بازار عبوری از غربال فعلی؛ ۳ جفت بایننس Spot جدا؛ هر ۳ جفت دارای ۹۹ کندل روزانهٔ بسته و پیوسته.
- خروجی بایننس صرفاً دادهٔ تحلیل Spot است و به‌علت نبود دفتر سفارش بایننس، برای اجرا/معامله آماده نیست. دادهٔ طلا و جهان در export نبود و جعل یا جایگزین نشد.
- فایل ورودی اصلی با SHA-256 ثبت‌شده در بخش ممیزی قبلی شناسایی می‌شود؛ JSON خام و preview به مخزن عمومی افزوده نشدند.
- **مرز تکمیل:** مبدل و آزمون‌های مستقل ساخته و در شاخهٔ آزمایشی ثبت شدند؛ هنوز فایل JSON از طریق رابط کاربری HTML صبح‌نما وارد/به جداول موجود متصل نمی‌شود. هیچ فیلتر، امتیازدهی یا سیگنال تغییری نکرده است.
- **قدم بعدی:** ساخت کنترل واردکردن فایل JSON در HTML آزمایشی، اعتبارسنجی و preview قبل از اعمال، سپس اعمال فقط داده‌های معتبر به ساختار داخلی بدون تخریب سایر فیدها. این گام باید با fixtureها و export واقعی آزموده و جداگانه ثبت شود.
- در این مرحله هیچ commit روی `main`، هیچ تغییر در سرویس Render اصلی یا آزمایشی، هیچ deploy و هیچ سفارش واقعی انجام نشده است.


## تکمیل آزمایشگاه پیش‌نمایش واردکردن JSON مرورگر (۲۴ دسامبر ۲۰۲۶)

- صفحهٔ مستقل `browser-import-lab.html` در commit `fb686d1fb82f43bc01f0042404a17656a26bb00d` به شاخهٔ آزمایشی افزوده شد.
- آزمون regression صفحه در `tests/test_browser_import_lab.js` با commit `923a1518c31ff17b8367d253ad2bb9b1bcf193b9` ثبت شد؛ ۱۲ assertion موفق.
- گزارش مرحله در `BROWSER-IMPORT-LAB-2026-12-24.md` در commit `187b453a59d66b51654f36044abc52680f10b72b` ثبت شد.
- صفحه فایل را محلی در مرورگر می‌خواند، schema را کنترل می‌کند، پیش‌نمایش ۱۰۰ ردیف اول نوبیتکس و جفت‌های بایننس را نمایش می‌دهد و JSON تبدیل‌شده را برای ذخیره در دستگاه تولید می‌کند. فایل خام به سرور ارسال نمی‌شود.
- کد JS صفحه روی export واقعی کاربر اجرا شد؛ تعداد ردیف‌ها و آمار بازار با مبدل Python برابر بود: ۴۸۹ بازار، ۱۹ دفتر سفارش معتبر، ۱۲ بازار با معاملهٔ زمان‌دار، صفر سابقهٔ ۲۱روزهٔ بستهٔ نوبیتکس، صفر ردیف مجاز برای غربال، و ۳ جفت بایننس با ۹۹ کندل بستهٔ پیوسته برای هر جفت.
- ۱۲ assertion روی fixture مصنوعی و parser HTML موفق شدند. اجرای تعاملی با Chrome/Android هنوز انجام نشده است؛ محیط محلی تست، دسترسی Playwright به مسیر `file://` را مسدود کرد؛ بنابراین دکمهٔ انتخاب فایل و ذخیرهٔ خروجی روی گوشی همچنان نیازمند آزمون کاربر است.
- **مرز تکمیل:** آزمایشگاه مستقل پیش‌نمایش ساخته و ثبت شد؛ هنوز داخل رابط اصلی صبح‌نما ادغام نشده و به جدول‌ها یا محاسبات اصلی چیزی اعمال نمی‌کند. هیچ آستانه، فیلتر یا منطق امتیازدهی تغییر نکرده است.
- **قدم بعدی:** ممیزی read-only نقاط اتصال `applyData` و مدل حالت داشبورد در bundle فعلی، سپس ادغام کنترل واردکردن در شاخهٔ تست با حفظ feedهای جهانی/طلا و امکان بازگشت. تا وقتی تست کامل نشده، نباید این صفحه را نسخهٔ نهایی صبح‌نما یا سامانهٔ سیگنال‌دهی معرفی کرد.
- در این مرحله هیچ تغییر یا deploy در `main`/Render انجام نشده و سفارشی ثبت نشده است.


## پل انتقال دادهٔ مرورگر به داشبورد آزمایشی — پیاده‌سازی و آزمون محلی (۲۴ دسامبر ۲۰۲۶)

- قاعدهٔ آمار بازار اصلاح شد: نبود timestamp مستقل منبع در market/stats هشدار است، نه به‌تنهایی خطای حذف‌کننده. فقط زمان دریافت پاسخ آمار باید ≤۵ دقیقه باشد. فایل‌های `browser_data_adapter.py` و `tests/test_browser_data_adapter.py` در commitهای قبلی اصلاح شده‌اند؛ آزمون‌ها ۷/۷ PASS.
- آزمایشگاه مرورگر اکنون دکمهٔ تأیید اعمال به داشبورد آزمایشی دارد؛ فقط در حالت iframe ظاهر می‌شود و پیام same-origin می‌فرستد.
- فایل `browser-import-integration.js` پل سمت داشبورد را فراهم می‌کند: کنترل schema، اعتبارسنجی عمر فایل/دفتر/معامله، ادغام محدود با بازارهای متناظر نوبیتکس، جداسازی Binance Spot، نگهداری محلی، و پاک‌کردن overlay.
- ادغام از `applyData` اصلی با wrapper استفاده می‌کند و پیش از اعمال، دادهٔ داشبورد را clone می‌کند؛ فقط فیلدهای زمان‌دار کتاب/معامله و در صورت اعتبار ۲۱ کندل پیوسته، تاریخچهٔ بستهٔ نوبیتکس را به‌روزرسانی می‌کند. داده‌های global/world، طلا، tether، رویدادها، حجم/تغییر آمار و تاریخچهٔ موجود بدون تغییر می‌مانند.
- در صورت فقدان timestamp مستقل آمار، قیمت آمار به‌عنوان live quote استفاده نمی‌شود. قیمت زمان‌دار از آخرین معامله، یا در نبود آن از midpoint دفتر معتبر و تازه گرفته می‌شود.
- تاریخچهٔ نوبیتکس فقط وقتی ادغام می‌شود که حداقل ۲۱ روز متوالی، آخرین روز برابر دیروز به وقت تهران، حجم متناظر معتبر، متریک‌های ۷/۲۰روزه، و زمان دریافت کندل تازه باشند؛ تاریخچهٔ ناقص یا کندل ناتمام هیچ‌وقت جایگزین نمی‌شود.
- آزمون‌های محلی فعلی: Python adapter ۷/۷ PASS؛ HTML import lab ۱۲ assertion PASS؛ dashboard bridge ۲۹ assertion PASS؛ `node --check` برای فایل bridge و test و `py_compile` برای adapter موفق.
- اجرای دادهٔ واقعی export قبلی همچنان نشان می‌دهد ۴۸۹ بازار، ۱۹ دفتر معتبر، ۱۲ بازار با معاملهٔ زمان‌دار، صفر تاریخچهٔ ۲۱روزهٔ بستهٔ نوبیتکس، سه جفت Binance Spot مستقل با ۹۹ کندل بستهٔ پیوسته، و صفر بازار واجد شرایط غربال بر اساس تاریخچهٔ Nobi.
- **مرز فعلی:** کد ادغام به شاخهٔ تست افزوده شده/در حال ثبت و بررسی نهایی است؛ build و deploy روی test Render و آزمون تعاملی Chrome گوشی هنوز انجام نشده‌اند. تا تأیید deploy و آزمون کاربر، این مرحله را تکمیل‌شدهٔ عملیاتی نمی‌نامیم.
- **گام بعدی:** ثبت آخرین تغییرات پل و تست‌ها و این گزارش؛ سپس deploy فقط سرویس آزمایشی، بررسی build/route/صفحه، و یک آزمون دستی از کاربر با export تازه (≤۵ دقیقه). هیچ تغییری در main یا production انجام نمی‌شود.


## استقرار و آزمون زندهٔ رابط واردکردن داده در سرویس آزمایشی (۲۴ دسامبر ۲۰۲۶)

- آخرین commit شاخهٔ آزمایشی در این مرحله: `8af68f77230e34d4b14fabad635c20d35900d379`.
- پل واردکردن نهایی با تاریخچهٔ Nobi در commit `6540af3712142e596c53eb23161b19a17c6bf39f` ثبت شد؛ آزمون پل در commit `8af68f77230e34d4b14fabad635c20d35900d379` ثبت شد.
- گزارش‌های مبدل و آزمایشگاه به‌ترتیب در commitهای `05f205d45dde6ee749f99e4e88fae0d8cf389aa9` و `4074e9695028183e3bafbd6c94b786946a9f45c3` تکمیل شدند.
- استقرار آزمایشی Render: `dep-dcmih3v40ujc73b2m7bg`، وضعیت نهایی `live`، commit همان شاخهٔ آزمایشی. Build با فرمان `python -m py_compile app.py` موفق شد.
- لاگ راه‌اندازی Render هر دو پیام `SOBHNAMA_ROOT_HANDLER_PATCHED` و `SOBHNAMA_BROWSER_IMPORT_INTEGRATION_PATCHED` را ثبت کرد؛ بنابراین launcher مسیر HTML واردکننده و تزریق پل به صفحهٔ داشبورد را اجرا کرده است.
- بررسی HTTP صفحهٔ اصلی موفق بود؛ مسیر `/browser-import-lab.html?embedded=1` نیز HTML معتبر و عنوان آزمایشگاه را برگرداند.
- آزمون مرورگر زنده تب «ورود داده» را در navigation دید و کلیک کرد؛ iframe آزمایشگاه در همان origin باز شد. آزمون مرورگر فایل انتخاب نکرده است؛ بنابراین ظاهرشدن دکمهٔ «تأیید و اعمال» بعد از انتخاب فایل و preview هنوز به‌صورت تعاملی تأیید نشده. دکمه درون بخش preview است و قبل از تولید preview عمداً مخفی می‌ماند.
- آزمون‌های محلی: adapter برابر ۷/۷ PASS؛ import lab برابر ۱۲ assertion PASS؛ bridge برابر ۲۹ assertion PASS؛ `node --check` و `py_compile` موفق.
- تاریخچهٔ روزانهٔ Nobi در پل جدید فقط با ۲۱ یا بیشتر روز پیوسته تا دیروز به وقت تهران، حجم و متریک‌های کامل و زمان دریافت کندل معتبر ادغام می‌شود؛ کندل باز/ناقص یا تاریخچهٔ نامتصل به مدل داخلی راه پیدا نمی‌کند.
- **نیاز برای آزمون کاربر:** خروجی JSON قبلی کاربر قدیمی‌تر از آستانهٔ ۵ دقیقه است و نباید به‌عنوان دادهٔ تازه اعمال شود. برای آزمون دستی باید از collector مستقیم گوشی، JSON تازه صادر و در فاصلهٔ حداکثر ۵ دقیقه در همین داشبورد تست وارد شود.
- **مرز حفاظت:** `main` همچنان روی `94e8425b5a54d192b0a55dcfe94b8bb26c160ec0` است؛ سرویس اصلی Render دست‌نخورده است. فقط سرویس تست Render استقرار یافت؛ هیچ تغییری در حساب معامله یا سفارشی انجام نشده است.
- **مرحلهٔ فعلی:** deploy و بارگذاری رابط تست تأیید شده؛ اعمال واقعی payload در مرورگر کاربر و تطبیق نتیجهٔ جدول‌های زنده هنوز نیازمند آزمون دستی است. پس از تأیید آن، این نقطه به‌عنوان مرحلهٔ تکمیل‌شده حفظ می‌شود و کار بعدی روی تاریخچهٔ چندروزه و ارزیابی خارج از دوره خواهد بود.
