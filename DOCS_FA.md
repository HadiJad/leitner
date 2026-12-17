# جعبه لایتنر — مستندات توسعه‌دهنده (فارسی)

> نسخه‌ی انگلیسی این سند در فایل `DOCS_EN.md` است.
> این مستندات وضعیت پروژه را **بعد از بروزرسانی چندجعبه‌ای، بروزرسانی آمار و
> جدول‌های قابل فیلتر، بروزرسانی تلفظ/فونتیک/اینتونیشن، بروزرسانی ویرایش
> کارت/جستجو/تلفظ نمونه‌ها، بروزرسانی پیش‌نمایش/دانلود خودکار تلفظ کلمه‌ی
> انگلیسی، و بروزرسانی تشخیص خودکار زبان با IP / PWA / آپدیت امن** توصیف می‌کنند:
> هر کاربر می‌تواند تعداد دلخواه جعبه‌ی لایتنر مستقل (برای هر هدف یادگیری یک
> جعبه) داشته باشد، هر جعبه زمان‌بندی مرور مخصوص خودش را دارد؛ به‌علاوه
> یادآوری پاپ‌آپ هنگام ورود، پنل مدیریت با دسترسی کامل ادمین، جدول‌های
> مدیریت با فیلتر/مرتب‌سازی سبک اکسل، آمار «کل جعبه‌ها» در داشبورد، ساخت
> یوزر پیش‌فرض `admin / admin+123` توسط `install.sh`، تولید کاملاً آفلاین
> فونتیک IPA، تلفظ صوتی آمریکن/بریتیش/آلمانی و نمایش تکیه و اینتونیشن روی
> کارت‌ها (با امکان آپلود دستی صدا)، تغییر خودکار زبان فارسی/انگلیسی بر اساس
> کشور IP بازدیدکننده، قابلیت نصب روی موبایل به‌صورت PWA، و اسکریپت
> `update.sh` برای آپدیت ایمن از گیت‌هاب.

---

## 1. این برنامه چیست؟

یک برنامه‌ی وب جنگو 4.2 تک‌اپلیکیشنی برای پیاده‌سازی سیستم جعبه لایتنر،
کاملاً دوزبانه (فارسی پیش‌فرض و انگلیسی) با امکانات زیر:

- **کاربران:** داده‌ی هر کاربر جدا است. ورود از طریق صفحه‌ی login.
- **جعبه‌های لایتنر** (مدل `LeitnerBox`): کاربر برای هر هدف یادگیری یک جعبه
  می‌سازد («لغات انگلیسی»، «زیست»، ...). هر جعبه ۵ خانه‌ی مستقل و بازه‌ی زمانی
  مرور مستقل برای هر خانه دارد.
- **کارت‌ها** (مدل `Card`): جفت سؤال/پاسخ متعلق به یک جعبه و یک خانه (۱ تا ۵)
  با تاریخ و ساعت مرور بعدی (`due_at`).
- **جلسه‌ی مرور:** پوشش تمام‌صفحه‌ی مطالعه با انیمیشن کارت پرنده؛ پاسخ درست
  کارت را به خانه‌ی بعد می‌برد و پاسخ نادرست آن را به خانه‌ی ۱ برمی‌گرداند.
- **تلفظ اینترنتی و آفلاین:** برای هر سمت انگلیسی/آلمانی کارت، هنگام ذخیره
  اول تلفظ انسانی و فونتیک IPA (آمریکن و بریتیش برای انگلیسی، آلمانی برای
  آلمانی) از اینترنت دانلود می‌شود؛ اگر اینترنت نبود یا کلمه پیدا نشد،
  `espeak-ng` روی همان سرور فونتیک و فایل صوتی WAV می‌سازد. علامت تکیهٔ
  اصلی/فرعی روی کارت رنگی است. اگر صدا ساخته نشد یا کاربر صدای دیگری خواست،
  از صفحه‌ی «همه کارت‌ها» می‌تواند برای هر لهجه جداگانه فایل صوتی خودش را
  بارگذاری/جایگزین/حذف کند. جزئیات در بخش ۱۴.
- **راهنمای تلفظ:** صفحه‌ی `/pronunciation/` با توضیح نمادهای IPA، واکه‌ها و
  صامت‌های انگلیسی، تفاوت آمریکن/بریتیش، صداهای آلمانی، هجا و تکیه،
  اینتونیشن جمله و تمرین عملی — به فارسی و انگلیسی.
- **یادآوری هنگام ورود:** بلافاصله بعد از login، پیام‌های پاپ‌آپ همه‌ی
  خانه‌هایی که امروز موعد مرور دارند را نشان می‌دهند و بعد از ۵ ثانیه مخفی
  می‌شوند.
- **پنل مدیریت** (`/manage/`): ادمین (staff/superuser) همه‌ی جعبه‌ها و
  کارت‌های **همه‌ی کاربران** را می‌بیند و مدیریت می‌کند. هر دو جدول
  («همه جعبه‌های کاربران» و «جدول همه کارت‌ها») **فیلتر تفکیکی هر ستون،
  مرتب‌سازی صعودی/نزولی با کلیک روی سرستون و دکمه‌ی «حذف فیلتر و
  مرتب‌سازی»** دارند (سبک اکسل، کاملاً آفلاین با JS خالص).
- **پنل جنگو** (`/admin/`): مدل‌های `LeitnerBox` و `Card` هم ثبت شده‌اند.
- **بدون CDN و قابل اجرا روی شبکه‌ی محلی:** هیچ CDN، فونت اینترنتی یا منبع
  خارجی برای رابط کاربری وجود ندارد؛ فونت Vazirmatn و LeitnerIPA داخل
  `static/fonts/` هستند. تمام JS و CSS و فونت‌ها لوکال‌اند و فایل‌های صوتی
  تلفظ از `MEDIA_ROOT` همان سرور سرو می‌شوند. تلفظ اینترنتی اختیاری و
  «اول» است؛ با `PRONUNCIATION_ONLINE=0` یا نبود اینترنت، موتور آفلاین و
  آپلود دستی جایگزین می‌شوند و برنامه روی LAN بدون اینترنت کار می‌کند.

محیط استقرار: هر سرور اوبونتو، اجرا با `install.sh` از طریق gunicorn
(دیمون) روی پورت ۸۰۰۳. پایگاه‌داده: SQLite (`db.sqlite3`).

---

## 2. ساختار پوشه‌ها (چه چیزی کجاست)

```
leitner/
├── install.sh              # نصب‌کننده‌ی یک‌مرحله‌ای سرور + ساخت یوزر ادمین پیش‌فرض
├── update.sh               # آپدیت امن از گیت‌هاب (بکاپ، ریست سورس، نصب مجدد)
├── start.sh / stop.sh      # کنترل دیمون gunicorn (با مسیر venv/bin/gunicorn)
├── restart.sh / status.sh  # اسکریپت‌های کمکی
├── requirements.txt        # Django==4.2.30، whitenoise، gunicorn، jdatetime
├── manage.py
├── .env                    # تنظیمات زمان اجرا (پورت، hosts، workers، زبان IP) از .env.example
├── .secret_key             # SECRET_KEY جنگو (ساخته‌شده توسط install.sh، chmod 600)
├── db.sqlite3              # دیتابیس (داده‌های کاربر همراه بسته ارسال می‌شود)
├── leitner/                # بسته‌ی پروژه‌ی جنگو
│   ├── settings.py         # تنظیمات؛ خودش .env را می‌خواند (بدون پکیج خارجی)
│   ├── urls.py             # URLهای ریشه: /admin/، /login/، /logout/، i18n، اپ cards
│   └── wsgi.py
├── cards/                  # تنها اپ جنگو
│   ├── models.py           # LeitnerBox + Card + CardAudioUpload + زمان‌بندی  ★ هسته
│   ├── views.py            # همه‌ی viewها و APIهای JSON               ★ هسته
│   ├── urls.py             # مسیرهای اپ
│   ├── translations.py     # دیکشنری متن‌های fa/en (T.*)              ★ i18n
│   ├── pronunciation.py    # هماهنگی اینترنت + فونتیک/WAV آفلاین espeak-ng  ★ تلفظ
│   ├── online_pronunciation.py  # دانلود تلفظ انسانی و IPA از اینترنت       ★ تلفظ
│   ├── management/commands/generate_pronunciations.py  # تولید دسته‌ای صدا  ★ تلفظ
│   ├── management/commands/fetch_online_pronunciations.py  # دانلود اینترنتی ★ تلفظ
│   ├── admin.py            # ثبت مدل‌ها در پنل جنگو + اکشن بازتولید/دانلود تلفظ
│   ├── context_processors.py  # تزریق LANG و T و is_admin به همه‌ی قالب‌ها
│   ├── middleware.py       # همگام‌سازی کوکی قدیمی + IPLanguageMiddleware (IR→fa، بقیه→en)
│   ├── geo.py              # تشخیص کشور از هدر CDN یا جستجوی HTTPS کش‌شده‌ی IP
│   ├── language_utils.py   # هلپرهای کوکی زبان + نشانگر انتخاب دستی
│   ├── templatetags/i18n_extras.py  # فیلتر fmt_dt (تاریخ شمسی برای fa)
│   └── migrations/         # 0001 اولیه، 0002 چندجعبه‌ای (+دیتا مایگریشن)، 0003، 0004 تلفظ، 0005 آپلود لهجه‌ای
├── templates/
│   ├── base.html           # منو/تولبار؛ theme.js و idle.js و pwa.js اینجا لود می‌شوند
│   ├── _pwa_head.html      # متاهای manifest / theme-color / apple-touch-icon
│   ├── cards/
│   │   ├── login.html
│   │   ├── boxes.html      # صفحه‌ی جعبه‌ها (داشبورد) + آمار کل جعبه‌ها + پاپ‌آپ یادآوری  ★
│   │   ├── box_detail.html # یک جعبه: ۵ خانه + مطالعه + ریست             ★
│   │   ├── box_form.html   # ساخت/ویرایش جعبه (نام + بازه‌های زمانی)     ★
│   │   ├── create.html     # کارت جدید (با انتخاب جعبه + آپلود صدا)
│   │   ├── list.html       # همه کارت‌ها (+فیلتر جعبه، نام جعبه، آپلود صدا)
│   │   ├── _pronunciation.html  # چیپ فونتیک + دکمه‌های پخش + رنگ تکیه  ★ تلفظ
│   │   ├── _audio_upload.html   # آپلود مستقل US / UK / DE برای هر سمت     ★ تلفظ
│   │   ├── pronunciation_guide.html  # صفحه‌ی راهنمای کامل تلفظ و اینتونیشن ★ تلفظ
│   │   └── admin_panel.html# ادمین: همه‌ی جعبه‌ها و کارت‌ها + جدول‌های فیلتر/سورت ★
│   └── admin/base_site.html
├── static/
│   ├── css/main.css        # همه‌ی استایل‌ها (تم روشن/تاریک، رعایت RTL)
│   ├── fonts/              # Vazirmatn-Regular/Bold + LeitnerIPA woff2 (فونت لوکال — آفلاین)
│   ├── js/study.js         # جلسه‌ی مرور با fetch                          ★
│   ├── js/pronunciation.js # پخش فایل‌های صوتی محلی (بدون اینترنت)        ★ تلفظ
│   ├── js/theme.js         # سوییچ تم (localStorage)
│   ├── js/idle.js          # خروج خودکار هنگام بی‌کاری
│   ├── js/tabletools.js    # فیلتر/مرتب‌سازی اکسل‌گونه جدول‌های /manage/   ★ جدید
│   ├── js/pwa.js           # ثبت service worker و دکمه‌ی نصب برنامه
│   ├── js/sw.js            # سرویس‌ورکر ریشه‌ای (کش آفلاین/استاتیک/صدا)
│   ├── icons/              # آیکون‌های PWA (۱۹۲/۵۱۲/maskable/apple/favicon)
│   └── offline.html        # صفحه‌ی جایگزین آفلاین (دوزبانه)
├── media/                  # صداهای اینترنتی، تولیدشده و آپلودشده (خارج از git)
│   └── pronunciation/{online,generated,custom}/
└── locale/fa/LC_MESSAGES/  # django.po/.mo برای رشته‌های {% trans %}
```

★ = فایل‌های کلیدی قابلیت چندجعبه‌ای؛ ★ جدید = فایل/تغییر اضافه‌شده در
بروزرسانی آمار و جدول‌ها (بخش ۱۲)؛ ★ تلفظ = بروزرسانی تلفظ و اینتونیشن
(بخش ۱۳).

---

## 3. مدل داده (cards/models.py)

### `LeitnerBox` — هر هدف یادگیری یک جعبه

| فیلد / عضو | معنا |
|---|---|
| `owner` | کلید خارجی به `auth.User` با `related_name='leitner_boxes'`. برای داده‌های قدیمی بدون مالک nullable است. |
| `name` | نام نمایشی جعبه، حداکثر ۱۲۰ نویسه (هدف یادگیری که کاربر انتخاب می‌کند). |
| `interval_1..interval_5` | عدد صحیح مثبت بر حسب **روز**؛ فاصله‌ی زمانی هر خانه بعد از مرور. مقادیر پیش‌فرض ۰/۳/۷/۱۴/۳۰ = استاندارد لایتنر (اکنون / ۳ روز / ۷ روز / ۱۴ روز / ۳۰ روز). |
| `intervals` (property) | دیکشنری `{1: interval_1, ..., 5: interval_5}` که همه‌ی منطق زمان‌بندی از آن استفاده می‌کند. |
| `set_interval(compartment, days)` | خانه را به ۱..۵ و روز را به >= ۰ محدود و فیلد را تنظیم می‌کند. |
| `reschedule_compartment(compartment, now)` | **قلاب ویرایش بازه‌ها:** برای همه‌ی کارت‌های همین جعبه که الان در آن خانه هستند `due_at = now + interval` را می‌نویسد. تعداد به‌روزشده را برمی‌گرداند. از `views.box_settings` بعد از هر تغییر بازه صدا زده می‌شود. |

حذف `LeitnerBox` آبشاری است: همه‌ی کارت‌های آن با `on_delete=CASCADE` حذف
می‌شوند. کاربر ابتدا باید حذف را در مودال تأیید کند
(`templates/cards/boxes.html`) و پیام نتیجه تعداد کارت‌های حذف‌شده را نشان
می‌دهد.

### `Card`

| فیلد / عضو | معنا |
|---|---|
| `owner` | کلید خارجی به User (`related_name='cards'`)، برای ردیف‌های قدیمی nullable. |
| `leitner_box` | کلید خارجی به `LeitnerBox` (`related_name='cards'`)؛ دیتا مایگریشن همه‌ی کارت‌های موجود را به جعبه‌ی پیش‌فرض هر کاربر با نام "My Box" منتسب می‌کند. |
| `front` / `back` | متن سؤال / پاسخ. |
| `box` | **شماره‌ی خانه ۱..۵** (نام تاریخی برای اینکه قالب‌ها و JS نشکنند). |
| `due_at` | تاریخ و ساعت مرور بعدی. |
| `mastered_at` | با رسیدن اولین بار به خانه‌ی ۵ ثبت می‌شود؛ با پاسخ نادرست پاک می‌شود. |
| `is_reverse` / `parent` | کارت برعکس خودکار اختیاری (پاسخ ↔ سؤال). |
| `language` | زبان کارت (`en`/`de`/`fa`)؛ تعیین می‌کند کدام سمت فونتیک و صدا بگیرد. |
| `front_phonetic` / `back_phonetic` | JSON فونتیک IPA به‌ازای لهجه: `{"us": "...", "uk": "..."}` برای انگلیسی و `{"de": "..."}` برای آلمانی. |
| `front_audio` / `back_audio` | JSON مسیر فایل‌های WAV تولیدشده نسبت به `MEDIA_ROOT`، با همان کلیدهای لهجه. |
| `front_custom_audio` / `back_custom_audio` | فایل صوتی اختیاری کاربر (آپلود دستی)؛ مستقل از صدای خودکار و قابل جایگزینی/حذف. |
| `interval_for(compartment)` | بازه‌ی زمانی با احترام به تنظیمات جعبه؛ اگر کارت جعبه نداشته باشد به `INTERVALS` سراسری برمی‌گردد. |
| `schedule_review(box=None)` | خانه + `due_at = now + interval_for()` را تنظیم می‌کند. در جریان پاسخ، انتقال ادمین و ذخیره از پنل جنگو استفاده می‌شود. |
| `answer(correct)` | درست → خانه‌ی بعد (در خانه‌ی ۵ تسلط ثبت می‌شود)؛ نادرست → خانه‌ی ۱ و پاک شدن تسلط. ذخیره می‌کند. |

> **نکته‌ی توسعه:** برای تغییر *رفتار پاسخ درست/نادرست*، `Card.answer()` را
> ویرایش کنید. برای تغییر *فاصله‌ی زمان‌بندی کارت در آینده*،
> `Card.schedule_review()` / `interval_for()` را ویرایش کنید.

### مایگریشن‌ها

- `0002_leitnerbox_card_leitner_box.py`: ساخت `LeitnerBox`، افزودن
  `Card.leitner_box`، سپس `RunPython(create_default_boxes)` برای هر کاربر یک
  جعبه‌ی «My Box» می‌سازد (و برای کارت‌های یتیم قدیمی یک جعبه‌ی بدون مالک) و
  کارت‌ها را وصل می‌کند.
- `0003_alter_leitnerbox_options.py`: فقط Meta ordering.
- `0004_card_back_audio_...py`: فیلدهای `language` (کارت و جعبه) و فونتیک/صدای
  خودکار/دستی کارت را اضافه می‌کند. این مایگریشن برای نصب‌های تازه و
  بروزرسانی‌های قبلی الزامی است و `install.sh` آن را اجرا می‌کند.

---

## 4. مسیرها و viewها (cards/urls.py، cards/views.py)

| مسیر | نام | view | دسترسی | کارکرد |
|---|---|---|---|---|
| `/` | `cards:dashboard` | `boxes` | لاگین | **نمای کلی جعبه‌ها.** چهار کارت آمار: **کل جعبه‌ها، کل کارت‌ها، آماده‌ی مرور، تسلط یافته** + برای هر جعبه یک کارت فشرده (کل/آماده‌ی مرور/تسلط). وقتی `session['show_due_popups']` ست باشد، پاپ‌آپ‌های یادآوری را هم رندر می‌کند. |
| `/box/create/` | `cards:box_create` | `box_create` | لاگین | فرم GET / POST نام → ساخت جعبه و انتقال به صفحه‌ی خودش. |
| `/box/<pk>/` | `cards:box_detail` | `box_detail` | لاگین+مالک/staff | داشبورد کلاسیک ۵ خانه برای یک جعبه (مارک‌آپ `data-box-index` که study.js مصرف می‌کند). |
| `/box/<pk>/settings/` | `cards:box_settings` | `box_settings` | لاگین+مالک/staff | تغییر نام + ویرایش `interval_1..5`. در POST: ذخیره، اجرای `reschedule_compartment()` برای هر بازه‌ی تغییرکرده، پیام «موعد مرور N کارت به‌روزرسانی شد». |
| `/box/<pk>/delete/` | `cards:box_delete` | `box_delete` | POST، لاگین+مالک/staff | حذف جعبه + حذف آبشاری کارت‌ها، پیام با تعداد، انتقال به `/`. |
| `/create/` | `cards:create` | `card_create` | لاگین | کارت جدید. `?box=<pk>` جعبه را پیش‌انتخاب می‌کند؛ POST به `leitner_box` نیاز دارد؛ کارت برعکس اختیاری؛ انتقال به جزئیات جعبه. |
| `/list/` | `cards:list` | `card_list` | لاگین | همه‌ی کارت‌ها؛ فیلتر `?box=<pk>`؛ نام جعبه روی هر کارت نمایش داده می‌شود. |
| `/delete/<id>/` | `cards:delete` | `card_delete` | لاگین | حذف یک کارت (مالک یا staff)، پشتیبانی از `?next=` برای بازگشت. |
| `/card/<id>/audio/<side>/` | `cards:card_audio_upload` | `card_audio_upload` | POST، لاگین+مالک/staff | آپلود/جایگزینی/حذف فایل صوتی دستی برای سمت `front` یا `back`؛ اعتبارسنجی حجم/فرمت و بازگشت امن به `next`. |
| `/reset/` | `cards:reset` | `reset_cards` | POST، لاگین | ریست **یک جعبه** (فیلد مخفی `box`) به خانه‌ی ۱. |
| `/pronunciation/` | `cards:pronunciation_guide` | `pronunciation_guide` | لاگین | صفحه‌ی راهنمای کامل تلفظ، IPA، تکیه و اینتونیشن (فارسی/انگلیسی). |
| `/pronunciation/audio/<path>` | `cards:pronunciation_audio` | `pronunciation_audio` | لاگین | سرو امن فایل‌های WAV/آپلودی از `MEDIA_ROOT` با `safe_join` (بدون نیاز به nginx/اینترنت). |
| `/lang/set/` | `cards:set_lang` | `set_lang` | عمومی | ست کردن کوکی‌های `lang` و `django_language` و بازگشت. |
| `/manage/` | `cards:admin_panel` | `admin_panel` | staff | جعبه‌های **همه‌ی** کاربران (با آمار + لینک ورود/تنظیمات) و همه‌ی کارت‌ها (فیلتر `?lb=<pk>`). هر دو جدول با `data-tabletools` فعال‌اند: هر ستون یک ورودی فیلتر دارد، کلیک روی سرستون مرتب‌سازی صعودی/نزولی می‌کند و دکمه‌ی «حذف فیلتر و مرتب‌سازی» همه را بازنشانی می‌کند (مرتب‌سازی روی `data-tt-value` سلول‌ها برای اعداد/تاریخ‌ها). ستون «عملیات» با `data-tt-skip` از فیلتر/سورت مستثناست. |
| `/manage/move/<id>/` | `cards:admin_move_card` | `admin_move_card` | POST، staff | انتقال اجباری کارت به هر خانه (زمان‌بندی بر اساس بازه‌ی همان جعبه). |
| `/api/due/` | `cards:api_due` | `api_due_cards` | لاگین | لیست JSON کارت‌های قابل مرور. پارامترها: `?lb=<pk>` (یک جعبه)، `?box=<1..5>` (خانه)، `?admin=1` (staff: همه‌ی کارت‌ها). |
| `/api/answer/<id>/` | `cards:api_answer` | `api_answer` | POST، لاگین | پاسخ به کارت `{correct: bool, admin?: bool}`؛ بدون حالت ادمین، موعد مرور کنترل می‌شود. خانه‌ی جدید و `due_at` را برمی‌گرداند. |
| `/api/boxes/` | `cards:api_boxes` | `api_box_data` | لاگین | شمارش `{total, due}` هر خانه؛ با `?lb=<pk>` محدود به یک جعبه (برای به‌روزرسانی زنده‌ی شمارنده‌ها هنگام مطالعه). |
| `/login/` | `login` | `LoginWithReminderView` | عمومی | زیرکلاس `LoginView` جنگو (`cards/views.py`)؛ `form_valid` بعد از ورود `session['show_due_popups']=True` می‌گذارد. |
| `/logout/` | `logout` | `logout_view` | POST | خروج، پشتیبانی از `timeout=1` (idle.js). |

توابع کمکی دسترسی در `views.py`: `_user_boxes()` / `_user_cards()`
(ابرسوپر علاوه بر داده‌ی خودش، ردیف‌های یتیم/قدیمی را هم می‌بیند)،
`_get_box(request, pk)` (فقط مالک **یا** staff؛ در غیر این صورت None →
`_deny_box()` پیام `T.box_forbidden` می‌دهد و به `/` برمی‌گردد).

---

## 5. زمان‌بندی و یادآوری‌ها

- بازه‌های استاندارد به‌صورت پیش‌فرض هر جعبه هستند: مقادیر ۰/۳/۷/۱۴/۳۰ روز
  (فیلدهای `interval_1..5`).
- بعد از پاسخ هر کارت: `Card.answer()` → `schedule_review()` →
  `due_at = now + leitner_box.intervals[خانه]`.
- **ویرایش بازه‌ها** (`box_settings`): همه‌ی کارت‌های خانه‌ی ویرایش‌شده از
  همان جعبه بلافاصله `due_at = now + بازه‌ی جدید` می‌گیرند
  (`LeitnerBox.reschedule_compartment`). صفحه‌ی جزئیات جعبه بعد از آن «مرور
  بعدی» جدید را برای هر خانه نمایش می‌دهد (فیلتر `fmt_dt` برای fa تقویم شمسی).
- **پاپ‌آپ هنگام ورود:** `LoginWithReminderView.form_valid()`
  `session['show_due_popups'] = True` می‌گذارد. در اولین بارگذاریِ `/`
  بعد از ورود، `_due_reminders()` برای هر خانه‌ی هر جعبه که کارت موعددار دارد
  یک پیام می‌سازد (خانه‌ی ۱ همیشه موعد است؛ خانه‌های ۲ تا ۵ وقتی
  `due_at <= now`)، آن را با `T['reminder_today']` به زبان فعال فرمت می‌کند،
  فلگ session را پاک می‌کند (فقط یک‌بار بعد از هر ورود) و JS قالب هر toast را
  نشان داده و بعد از ۵ ثانیه مخفی می‌کند.

---

## 6. i18n — هر متن چطور فارسی/انگلیسی می‌شود

دو لایه که هنگام افزودن متن جدید باید **هر دو** به‌روز شوند:

1. **`cards/translations.py`** — دیکشنری `TRANSLATIONS = {'fa': {...}, 'en': {...}}`.
   پروسسور کانتکست (`cards/context_processors.py`) آن را با نام `T` به‌همراه
   `LANG` ('fa'/'en') و `is_admin` به همه‌ی قالب‌ها تزریق می‌کند. قالب‌ها با
   `{{ T.some_key }}` و کد پایتون با `_t(request)['some_key']`
   (و `.format(...)` برای placeholderهایی مثل `{name}`، `{count}`، `{comp}`)
   استفاده می‌کنند. همه‌ی متن‌های جدید قابلیت چندجعبه‌ای اینجاست (کلیدهای
   `my_boxes`، `new_box`، `box_created`، `delete_box_confirm`،
   `reminder_today`، `interval_when_*`، ...). escape خودکار است؛ در رشته‌های
   فارسی به‌جای دابل‌کوتیشن از گیومه «» استفاده کنید.
2. **`locale/fa/LC_MESSAGES/django.po` / `.mo`** — فقط برای تگ‌های literal
   `{% trans "..." %}` (فعلاً فقط `Cancel`/`Confirm`). بعد از افزودن رشته‌ی
   جدید، `python manage.py compilemessages -l fa` را اجرا کنید (نیاز به
   gettext دارد؛ `install.sh` در صورت وجود نصب می‌کند، وگرنه فایل `.mo`
   کامیت‌شده استفاده می‌شود).

زبان فعال با کوکی‌های `lang` / `django_language` انتخاب می‌شود
(view `set_lang` + `LanguageCookieMiddleware`) و سپس `LocaleMiddleware` آن را
فعال می‌کند. جهت صفحه (rtl/ltr) از `LANG` در `base.html` می‌آید.
**قاعده: هر متن قابل مشاهده‌ی کاربر که به هرجای پروژه اضافه می‌شود باید در هر
دو دیکشنری `translations.py` موجود باشد — fallback بدون ترجمه وجود ندارد.**

---

## 7. فرانت‌اند

- `static/js/study.js` — پوشش مطالعه. `window.BOX_ID` را می‌خواند (فقط
  `box_detail.html` آن را ست می‌کند) تا fetchها به `/api/due/?lb=...` و
  `/api/boxes/?lb=...` محدود شوند؛ بدون آن (پنل ادمین) سراسری است.
  کلیک روی کارت → چرخش → ✓/✗ → POST `/api/answer/<id>/` → کارت به خانه‌ی بعد
  پرواز می‌کند (عناصر `data-box-index`) و شمارنده‌ها زنده به‌روز می‌شوند.
- اسکریپت inline در `templates/cards/boxes.html`: مودال مشترک تأیید حذف جعبه
  (نام و تعداد را از attributeهای `data-*` پر می‌کند و به
  `/box/<id>/delete/` می‌فرستد) و toastهای یادآوری ۵ ثانیه‌ای.
- `static/js/theme.js` — تاریک/روشن با attribute `data-theme` و localStorage.
- `static/js/idle.js` — بعد از بی‌کاری به `/logout/` با `timeout=1` پست
  می‌زند (عمر کوکی session ۳۰ دقیقه است؛ در settings).
- `static/js/tabletools.js` — **جدول‌های اکسل‌گونه‌ی پنل مدیریت (جدید).**
  برای هر `<table data-tabletools>`:
  - زیر سرستون‌ها یک ردیف فیلتر با یک ورودی متنی برای هر ستون اضافه
    می‌کند؛ فیلتر «شامل بودن» غیرحساس به بزرگی/کوچکی حرف است؛
  - کلیک روی سرستون = مرتب‌سازی صعودی، کلیک دوباره = نزولی (نشانگر
    ▲/▼ روی سرستون). مقدار مرتب‌سازی از attribute `data-tt-value` سلول
    خوانده می‌شود (برای اعداد و تاریخ‌های ISO) و در نبودش از متن سلول؛
  - دکمه‌ی «حذف فیلتر و مرتب‌سازی» (`.tt-clear-btn`) ورودی‌ها و وضعیت
    مرتب‌سازی را پاک و ترتیب اصلی ردیف‌ها را برمی‌گرداند؛ وقتی چیزی
    فعال نباشد خودش غیرفعال می‌شود؛
  - اگر هیچ ردیفی با فیلترها بخواند، ردیف «هیچ ردیفی با فیلترهای فعلی
    مطابقت ندارد.» (`tr[data-tt-nomatch]`) نمایش داده می‌شود؛
  - ستون‌های `data-tt-skip` (ستون عملیات) فیلتر و مرتب‌سازی ندارند؛
  - متن‌های این ابزار از `window.TT_I18N` خوانده می‌شود که
    `admin_panel.html` از `T.tt_clear`، `T.tt_filter`، `T.tt_no_match` و
    `T.tt_sort_hint` پر می‌کند (پس دوزبانه است).
- `static/css/main.css` — متغیرهای CSS برای دو تم؛ بخش‌های با عنوان
  `MULTI-BOX` کامپوننت‌های چندجعبه‌ای و بخش `TABLE TOOLS` استایل فیلتر/
  مرتب‌سازی جدول‌ها (`.tt-toolbar`، `.tt-filter-input`، `.tt-sort-ind` و
  ...) را دارد. چیدمان با خصوصیات منطقی RTL-aware است.

---

## 8. تنظیمات، env و استقرار (leitner/settings.py، install.sh)

- `settings.py` خودش `.env` را می‌خواند (`_load_env_file`، بدون پکیج خارجی).
  کلیدهای شناخته‌شده: `DJANGO_DEBUG`، `DJANGO_ALLOWED_HOSTS` (لیست با کاما)،
  `DJANGO_CSRF_TRUSTED_ORIGINS` و از طریق start.sh: `HOST`، `PORT`، `WORKERS`.
  `SECRET_KEY` از `.secret_key` (توسط install.sh ساخته می‌شود). Whitenoise
  فایل‌های `staticfiles/` را سرو می‌کند (استوریج فشرده)؛ SQLite در
  `db.sqlite3`؛ `LANGUAGE_CODE='fa-ir'`؛ `TIME_ZONE='Asia/Tehran'`؛
  `LOGIN_URL='/login/'`؛ session ۳۰ دقیقه.
- `install.sh` (idempotent است و اجرای مجددش امن است):
  1. نصب پکیج‌های سیستمی با apt (python3، python3-venv، python3-pip، curl،
     hostname، **espeak-ng** برای تلفظ آفلاین؛ gettext اختیاری) — فقط برای
     همین‌ها sudo لازم است؛
  2. توقف نمونه‌ی در حال اجرا و kill مسترهای gunicorn یتیم؛
  3. بکاپ `db.sqlite3` → `db.backup.<زمان>.sqlite3`؛
  4. **اعتبارسنجی `venv/`** — اگر نبود، خراب بود (بدون pip / symlink پایتون
     قطع) یا با مفسر متفاوتی ساخته شده بود، آن را حذف و بازسازی می‌کند
     (همین باعث قابل‌حمل بودن tar بین سرورها می‌شود). با `REBUILD_VENV=1`
     بازسازی اجباری؛
  5. `pip install -r requirements.txt` (Django 4.2.30 پین‌شده)؛
  6. ساخت `.env` از `.env.example` و تولید `.secret_key`؛
  7. `manage.py check`، `makemigrations --check`، `migrate`،
     `compilemessages -l fa` (اختیاری)، `collectstatic --clear`، ساخت پوشه‌های
     `media/pronunciation/{generated,custom}` و اجرای
     `manage.py generate_pronunciations` برای کارت‌های موجود (با
     `SKIP_PRONUNCIATION=1` غیرفعال می‌شود)؛
  8. **یوزر ادمین پیش‌فرض:** وجود لاگین `ADMIN_USER` (پیش‌فرض `admin` /
     `ADMIN_PASS` پیش‌فرض `admin+123`) را تضمین می‌کند: اگر این نام کاربری
     نباشد با `manage.py shell` و `create_superuser` ساخته می‌شود (عمداً بدون
     validatorهای رمز) — حتی اگر ابرکاربرهای دیگری هم وجود داشته باشند — و
     مشخصات در خلاصه‌ی نهایی نمایش داده می‌شود. اکانت `admin` موجود هرگز
     بازنویسی نمی‌شود؛
  9. جعبه‌ها/کارت‌های یتیم قدیمی را به اولین ابرسوپر می‌دهد؛
  10. اگر ufw فعال باشد پورت را باز می‌کند؛ با `./start.sh` اجرا و
      `GET /login/` را health check می‌کند (انتظار HTTP 200).

- `start.sh` از `venv/bin/gunicorn` **با مسیر مطلق** استفاده می‌کند (هرگز به
  activate بودن venv وابسته نیست)، دیمون می‌شود، pidfile `gunicorn.pid`،
  لاگ‌ها در `logs/`، پوشه‌های `media/pronunciation/{generated,custom}` را
  می‌سازد و نبودن `espeak-ng` را فقط هشدار می‌دهد (آپلود دستی همچنان کار
  می‌کند). `status.sh` وضعیت موتور تلفظ را هم نشان می‌دهد. `stop.sh` با
  pidfile متوقف می‌کند **و** هر gunicorn یتیمی که دستورش شامل مسیر این اپ
  باشد را هم kill می‌کند.

### راه‌اندازی روی سرور

```bash
tar -xzf leitner.tar.gz && cd leitner
./install.sh          # سپس http://<ip-server>:8003/login/ را باز کنید
# مشخصات /admin/ و /manage/: admin / admin+123  (هرچه سریعتر عوض کنید)
./stop.sh | ./start.sh | ./restart.sh | ./status.sh
REBUILD_VENV=1 ./install.sh                    # venv از صفر
ADMIN_USER=me ADMIN_PASS=secret ./install.sh   # ادمین دلخواه
```

---

## 9. پنل جنگو (cards/admin.py)

- `LeitnerBoxAdmin`: نمایش `name`، `owner`، زبان، پنج فیلد بازه‌ی زمانی، تاریخ ساخت؛
  فیلتر بر اساس مالک/زبان.
- `CardAdmin`: نمایش `front`، `owner`، `leitner_box`، زبان، خانه، موعد
  (فرمت شمسی)، تسلط، برعکس؛ فیلترها شامل جعبه/زبان؛ اکشن «بازتولید فونتیک و
  تلفظ»؛ `save_model` هنگام تغییر خانه دوباره زمان‌بندی می‌کند و با تغییر
  متن/زبان، تلفظ را از نو می‌سازد.

---

## 10. دستورالعمل تغییرات رایج آینده

| کار | کجا |
|---|---|
| افزودن فیلد به کارت‌ها | `cards/models.py` → مایگریشن؛ ستون در `admin_panel.html` + `list.html`؛ در صورت نیاز payload در `api_due_cards` |
| تغییر صدا/لهجه‌ی تلفظ | دیکشنری `VOICES` و `ACCENT_ORDER` در `cards/pronunciation.py`؛ کلیدهای لهجه در `_pronunciation.html` و `study.js`؛ متن دکمه‌ها در `translations.py` |
| افزودن لهجه یا زبان جدید به تلفظ | `VOICES`/`ACCENT_ORDER` در `pronunciation.py`؛ `LANGUAGE_CHOICES` در `models.py` + مایگریشن؛ گزینه‌های زبان در `create.html`/`box_form.html`؛ کلیدهای ترجمه |
| تغییر محدودیت آپلود صدا | `MAX_AUDIO_UPLOAD_BYTES` و لیست پسوندها در `_audio_upload_error` (views.py) |
| تغییر متن راهنمای تلفظ | `templates/cards/pronunciation_guide.html` (دو بلوک `LANG == 'en'` و فارسی) |
| افزودن فیلد به جعبه‌ها (مثلاً رنگ) | `LeitnerBox` در `models.py`؛ فرم در `box_form.html`؛ POST در `box_settings`؛ نمایش در `boxes.html` |
| تغییر بازه‌های پیش‌فرض جعبه‌های **جدید** | مقادیر پیش‌فرض `interval_1..5` در `models.py` |
| افزودن زبان سوم | دیکشنری `TRANSLATIONS` (مجموعه‌ی کلید جدید)، کدهای مجاز در `set_lang`، `settings.LANGUAGES`، `locale/<code>/` با po/mo، فرمت تاریخ در `fmt_dt` |
| تغییر متن/زمان یادآوری | کلید `reminder_today` در `translations.py`؛ تایمر ۵ ثانیه در اسکریپت inline `boxes.html` |
| افزودن ستون به جدول‌های `/manage/` | ستون `<th>` (و `<td>` هم‌تراز) در `admin_panel.html`؛ برای اعداد/تاریخ `data-tt-value="{{ raw }}"` بگذارید؛ اگر ستون عملیاتی است `data-tt-skip` را روی `th` بگذارید؛ متن سرستون را در هر دو زبان `translations.py` اضافه کنید |
| فعال‌کردن فیلتر/سورت روی جدول دیگری (مثلاً `/list/`) | `data-tabletools` روی `<table>`، `data-tt-empty` روی ردیف `{% empty %}`، ست `window.TT_I18N` و `<script src="static/js/tabletools.js">` در block scripts همان قالب |
| افزودن بازیابی رمز عبور/ایمیل | URLهای جدید در `leitner/urls.py`؛ قالب لاگین از قبل `T.*` را دارد |
| مهاجرت به PostgreSQL | `DATABASES` در `settings.py`؛ مایگریشن‌ها سازگارند؛ پکیج‌های apt در `install.sh` را به‌روز کنید |
| اجرا به‌صورت سرویس systemd | به‌جای حالت دیمون `start.sh` یک unit file بنویسید که `venv/bin/gunicorn` را با همان آرگومان `--chdir` صدا بزند (منطق kill یتیم در stop.sh روی `--chdir <مسیر اپ>` کلید می‌خورد) |
| افزودن تست | فعلاً suite تستی وجود ندارد؛ viewها لایه‌ی نازکی روی منطق مدل‌اند، پس از unit testهای `cards.models` شروع کنید |

---

## 11. رفتارهایی که باید به خاطر بسپارید

- نام‌گذاری خانه‌ها: `Card.box` **شماره‌ی خانه (۱..۵)** است؛ `Card.leitner_box`
  جعبه‌ی کاربر است. هنگام توسعه اشتباه نگیرید.
- فایل `db.sqlite3` همراه بسته، داده‌های مالک قبلی را نگه می‌دارد (کاربر
  `557159`، جعبه‌ی «My Box»). روی سرور تازه `install.sh` یوزر `admin` را
  می‌سازد و داده‌های موجود را دست نمی‌زند؛ کاربر قبلی با همان حساب می‌تواند
  ادامه دهد یا داده‌ها را دستی منتقل کنید.
- `interval_1 = 0` یعنی «بلافاصله موعد است» — خانه‌ی ۱ فارغ از `due_at`
  همیشه قابل مرور است (تابع `_reviewable`).
- `MAX_INTERVAL_DAYS = 3650` سقف بازه‌های ورودی کاربر است (فقط در views).
- JS مطالعه وقتی خانه‌ای کارت موعددار ندارد دکمه‌اش را غیرفعال می‌کند؛
  «حالت پیوسته» پنل ادمین فقط برای staff زمان‌بندی را نادیده می‌گیرد.

---

## 12. بروزرسانی آمار و جدول‌های قابل فیلتر (آخرین نسخه)

- **آمار داشبورد (`/`):** چهار کارت آمار — «کل جعبه‌ها» (`total_boxes` از
  view `boxes`، کلید `T.total_boxes`)، «کل کارت‌ها»، «آماده‌ی مرور» و
  «تسلط یافته»؛ قالب `templates/cards/boxes.html` بخش `.stats`.
- **جدول‌های اکسل‌گونه‌ی `/manage/`:** فایل جدید `static/js/tabletools.js` +
  بخش `TABLE TOOLS` در `main.css` + attributeهای `data-tabletools`,
  `data-tt-value`, `data-tt-skip`, `data-tt-empty` در
  `admin_panel.html`. توضیح کامل در بخش ۷.
- **متن‌های جدید i18n:** کلیدهای `total_boxes`، `tt_clear`، `tt_filter`،
  `tt_no_match`، `tt_sort_hint` در هر دو زبانِ `cards/translations.py`.
- **رفع اشکال:** تابع `logout_view` در `cards/views.py` به `_()` (gettext)
  اشاره می‌کرد که import نشده بود و خروج باعث خطای ۵۰۰ می‌شد؛
  `from django.utils.translation import gettext as _` اضافه شد.
- **پایداری در شبکه‌ی محلی بدون اینترنت:** بررسی شد که هیچ منبع خارجی
  (CDN/فونت اینترنتی) در قالب‌ها و CSS وجود ندارد؛ فونت Vazirmatn لوکال
  است، همه‌ی JS/CSS با `{% static %}` و Whitenoise سرو می‌شود. برای حفظ
  این تضمین، هر منبع جدید را فقط داخل `static/` اضافه کنید.

---

## 13. بروزرسانی تلفظ، فونتیک و اینتونیشن (آخرین نسخه)

این بخش کامل‌ترین مرجع قابلیت تلفظ است: چه چیزی ساخته می‌شود، کجا ذخیره
می‌شود، چطور آپلود دستی کار می‌کند و چطور برای نصب تازه/آپدیت اعمال می‌شود.

### ۱۳.۱ خلاصه‌ی قابلیت

- **تولید خودکار در لحظه‌ی ذخیره:** هر سمت کارت که زبانش `en` یا `de` است و
  متن لاتین دارد، فونتیک IPA و صدای WAV می‌گیرد. سمت فارسی (ترجمه) دست
  نمی‌خورد.
- **انگلیسی:** دو لهجه‌ی **آمریکن (US)** و **بریتیش (UK)** — هم فونتیک و هم
  صدا. **آلمانی:** یک تلفظ استاندارد (DE).
- **اینتونیشن و تکیه:** فایل صوتی با تکیه و آهنگ طبیعی خوانده می‌شود؛ روی
  کارت چیپ «🎵 اینتونیشن» و در متن IPA علامت `ˈ` (تکیهٔ اصلی) و `ˌ` (تکیهٔ
  فرعی) با رنگ تأکیدی/کم‌رنگ مشخص شده‌اند. صفحه‌ی راهنما بخش جداگانه‌ای برای
  اینتونیشن جمله دارد.
- **آپلود دستی (fallback):** اگر تلفظ خودکار ساخته نشد (مثلاً `espeak-ng`
  نصب نبود) یا کاربر صدای دیگری خواست، در صفحه‌ی «همه کارت‌ها» زیر هر سمت
  کارت فرم بارگذاری/جایگزینی/حذف فایل صوتی وجود دارد. در بروزرسانی ۳ این
  فرم‌ها برای هر لهجه جداگانه‌اند (US/UK برای انگلیسی و DE برای آلمانی).
- **راهنمای تلفظ:** صفحه‌ی `/pronunciation/` به زبان فعال (فارسی/انگلیسی)
  شامل: روش استفاده، واکه‌ها، صامت‌ها، تفاوت آمریکن/بریتیش، صداهای آلمانی،
  هجا/تکیه، اینتونیشن و تمرین.
- **اینترنت اول، آفلاین همیشه:** ابتدا تلفظ انسانی و فونتیک از اینترنت
  دانلود می‌شود؛ اگر اینترنت نبود، `espeak-ng` روی همان سرور می‌سازد. پس از
  ذخیره، پخش از سرور محلی و بدون اینترنت انجام می‌شود. جزئیات در بخش ۱۴.

### ۱۳.۲ مدل داده و مایگریشن

مایگریشن `0004_card_back_audio_...py` این فیلدها را اضافه می‌کند (روی
`Card` و `LeitnerBox`):

| فیلد | نوع | توضیح |
|---|---|---|
| `language` | CharField(2) | زبان کارت/جعبه (`en`/`de`/`fa`)؛ مبنای تصمیم تولید تلفظ. |
| `front_phonetic` / `back_phonetic` | JSONField | `{"us": "ˈæp.əl", "uk": "ˈæp.əl"}` یا `{"de": "..."}`. |
| `front_audio` / `back_audio` | JSONField | مسیر نسبی به `MEDIA_ROOT` برای هر لهجه. |
| `front_custom_audio` / `back_custom_audio` | FileField | فایل کاربر در `media/pronunciation/custom/`. |

`Card._audio_urls(side)` با `reverse('cards:pronunciation_audio')` آدرس‌های
محلی می‌سازد؛ `front_audio_urls`/`back_audio_urls` همین دیکشنری را با کلید
`custom` (در صورت وجود) برمی‌گردانند. API `/api/due/` این دیکشنری‌ها را هم
برمی‌گرداند تا `study.js` بدون درخواست اضافی دکمه‌ها را بسازد.

### ۱۳.۳ موتور تولید: `cards/pronunciation.py`

- `ESPEAK = shutil.which('espeak-ng') or shutil.which('espeak')` — مسیر
  موتور؛ اگر نصب نباشد، توابع رشته‌ی خالی برمی‌گردانند و برنامه سالم می‌ماند.
- `VOICES = {'en': {'us': 'en-us', 'uk': 'en-gb'}, 'de': {'de': 'de'}}` و
  `ACCENT_ORDER = {'en': ('us', 'uk'), 'de': ('de',)}`.
- `looks_like_target_language(text, language)` فقط زبان‌های پشتیبانی‌شده با
  حروف لاتین را قبول می‌کند (ترجمه‌ی فارسی تلفظ نمی‌گیرد).
- `get_ipa(text, language, accent)` با `espeak-ng -q --ipa -v <voice>` فونتیک
  می‌سازد.
- `synthesize(text, language, accent)` با `espeak-ng -w <file>` فایل WAV
  می‌سازد. نام فایل = `sha1(language|accent|text)[:20].wav` و مسیر
  `media/pronunciation/generated/`.
- `apply_pronunciation(card, force=False)` هر دو سمت را بررسی می‌کند، مقادیر
  قبلی را نگه می‌دارد، در صورت تغییر زبان/متن (یا `force=True`) بازتولید
  می‌کند و فقط در صورت تغییر، `save(update_fields=...)` می‌زند.
- دستور مدیریتی:
  ```bash
  ./venv/bin/python manage.py generate_pronunciations
  ./venv/bin/python manage.py generate_pronunciations --force
  ./venv/bin/python manage.py generate_pronunciations --box 3 --language en
  ```
  برای کارت‌های موجود (نصب/آپدیت) استفاده می‌شود و فایل‌های قبلی را دوباره
  استفاده می‌کند.

### ۱۳.۴ مسیرها و viewها (جدید)

| مسیر | نام | دسترسی | کارکرد |
|---|---|---|---|
| `/pronunciation/` | `cards:pronunciation_guide` | لاگین | صفحه‌ی راهنمای کامل؛ محتوای فارسی/انگلیسی بر اساس `LANG`. |
| `/pronunciation/audio/<path>` | `cards:pronunciation_audio` | لاگین | سرو امن فایل‌های صوتی از `MEDIA_ROOT` با `safe_join` و `FileResponse`؛ بدون nginx/اینترنت. |
| `/card/<id>/audio/<side>/` | `cards:card_audio_upload` | POST، مالک/staff | `side` فقط `front`/`back`؛ فایل اختیاری `audio`، حذف با `remove=1`، بازگشت امن با `next`. |

اعتبارسنجی آپلود: حداکثر **۱۰ مگابایت** و پسوندهای
`.mp3 .wav .ogg .m4a .webm .aac .flac` (`MAX_AUDIO_UPLOAD_BYTES` و
`_audio_upload_error` در `views.py`).

نکته‌ی کارت‌های برعکس: فایل آپلودشده بین کارت اصلی و برعکس مشترک است؛ تابع
`_clear_custom_audio()` قبل از حذف فایل بررسی می‌کند کارت دیگری به آن ارجاع
ندهد، تا حذف یک سمت کارت برعکس، صدای سمت دیگر را نشکند.

### ۱۳.۵ رابط کاربری

- `templates/cards/_pronunciation.html` — چیپ فونتیک US/UK/DE با علامت
  تکیه‌ی رنگی + چیپ «🎵 اینتونیشن» + دکمه‌های پخش خودکار/دلخواه. از فیلتر
  `ipa_stress` در `cards/templatetags/i18n_extras.py` استفاده می‌کند.
- `templates/cards/_audio_upload.html` — فرم تلفظ دستی:
  - بدون صدا: فرم بارگذاری پررنگ؛
  - با صدای خودکار: «افزودن تلفظ دلخواه»؛
  - با فایل کاربر: «جایگزینی» + «حذف».
- `templates/cards/list.html` — فراد/پشت هر کارت، فونتیک/پخش + فرم آپلود.
- `templates/cards/create.html` — در ساخت کارت هم می‌توان از ابتدا صدا
  بارگذاری کرد؛ راهنما توضیح می‌دهد که تلفظ خودکار ساخته می‌شود.
- `static/js/pronunciation.js` — پخش فایل محلی با `new Audio(url)`، توقف
  صدای قبلی و وضعیت `playing`؛ هیچ درخواست خارجی ندارد.
- `static/js/study.js` — در جلسه‌ی مرور همین چیپ/دکمه‌ها را از داده‌ی API
  می‌سازد و تکیه را رنگی می‌کند.
- `static/css/main.css` — بخش `PRONUNCIATION` و `PRONUNCIATION GUIDE`:
  از همان متغیرهای رنگ/شعاع/سایه و فونت Vazirmatn استفاده می‌کند، در تم
  روشن/تاریک و RTL/LTR سازگار است و دکمه‌ها/جدول‌ها در موبایل ریسپانسیو
  هستند.

### ۱۳.۶ نصب، راه‌اندازی و آپدیت

- `install.sh`:
  - `espeak-ng` را در پکیج‌های سیستمی نصب می‌کند؛
  - `media/pronunciation/generated`، `custom` و `online` را می‌سازد؛
  - بعد از `migrate`/`collectstatic --clear` اول
    `fetch_online_pronunciations` (اگر اینترنت و تنظیم فعال باشد) و بعد
    `generate_pronunciations --offline` را اجرا می‌کند؛ با
    `SKIP_PRONUNCIATION=1` می‌توان رد کرد و با `PRONUNCIATION_ONLINE=0` /
    `OFFLINE=1` حالت کاملاً آفلاین را انتخاب کرد (بخش ۱۴).
- `start.sh`: پوشه‌های `media` را تضمین می‌کند و در نبود `espeak-ng` هشدار
  می‌دهد (برنامه و آپلود دستی همچنان کار می‌کنند).
- `status.sh`: وضعیت «Offline pronunciation: espeak-ng available/missing» را
  نشان می‌دهد.
- آپدیت دستی یک نصب موجود:
  ```bash
  ./stop.sh
  ./venv/bin/python manage.py migrate
  ./venv/bin/python manage.py collectstatic --noinput --clear
  ./venv/bin/python manage.py generate_pronunciations
  ./start.sh
  ```
  `--clear` باعث می‌شود فایل‌های CSS/JS قدیمی از `staticfiles/` پاک شوند؛
  وگرنه ممکن است استایل/دکمه‌های تلفظ جدید پس از آپدیت دیده نشوند. WhiteNoise
  فهرست فایل‌های استاتیک را هنگام استارت دوباره می‌خواند.

### ۱۳.۷ آفلاین و شبکه‌ی محلی

- موتور آفلاین (`espeak-ng`) روی همان سرور اجرا می‌شود. به‌طور پیش‌فرض اول
  تلفظ انسانی از اینترنت امتحان می‌شود؛ برای نصب کاملاً آفلاین
  `PRONUNCIATION_ONLINE=0` یا `OFFLINE=1` را تنظیم کنید (بخش ۱۴).
- فایل‌های صوتی در `MEDIA_ROOT` (پوشه‌های `online`، `generated` و `custom`)
  و فونت/JS/CSS در `static/` هستند؛ پخش صدا از طریق `pronunciation_audio`
  همان سرور انجام می‌شود، پس روی LAN بدون اینترنت هم کامل کار می‌کند.
- اگر `espeak-ng` در دسترس نباشد، کارت‌ها سالم ساخته می‌شوند و گزینه‌ی
  آپلود دستی فعال است؛ صفحه‌ی راهنما هم بدون صدا قابل استفاده است.
- در بکاپ، علاوه بر `db.sqlite3` پوشه‌ی `media/` را هم نگه دارید تا صداهای
  آپلودی از دست نروند (صداهای تولیدشده قابل بازتولید هستند).

### ۱۳.۸ گزینه‌های توسعه‌ی آینده

- تغییر صدا/سرعت: `VOICES` را در `pronunciation.py` با صداهای موجود
  `espeak-ng --voices` تنظیم کنید و در صورت نیاز برای `espeak-ng` گزینه‌ی
  `-s` (سرعت) یا `-p` (زیروبمی) اضافه کنید.
- افزودن لهجه‌ی جدید: یک کلید در `VOICES` و `ACCENT_ORDER`، یک دکمه در
  `_pronunciation.html` و `study.js`، و کلید ترجمه‌ی `play_<accent>`.
- تغییرات ظاهری فقط در بخش `PRONUNCIATION` فایل `main.css` انجام شود تا
  هارمونی رنگ/فونت با بقیه‌ی پروژه حفظ شود.

---

## 14. بروزرسانی ۳: تلفظ اینترنتی (اول)، آپلود تفکیکی و نصب آفلاین

این بخش آخرین تغییرات را توضیح می‌دهد: تلفظ انسانی از اینترنت، فونتیک
آمریکن/بریتیش، آپلود جداگانهٔ هر لهجه، دکمهٔ دانلود دسته‌ای و نصب کاملاً
آفلاین.

### ۱۴.۱ ترتیب انتخاب تلفظ

برای هر سمت کارت که زبانش `en` یا `de` است و متن لاتین دارد:

1. **اینترنت (اول):** تلفظ انسانی + فونتیک IPA دانلود می‌شود.
   - انگلیسی: فونتیک از `dictionaryapi.dev` و صوت از ویکی‌واژهٔ انگلیسی /
     ویکی‌مدیا کامنز.
   - آلمانی: فونتیک و صوت از ویکی‌واژهٔ آلمانی / ویکی‌مدیا کامنز.
2. **موتور آفلاین:** اگر اینترنت نبود یا کلمه/لهجه پیدا نشد، `espeak-ng`
   فونتیک و WAV می‌سازد.
3. **فقط فونتیک:** اگر ساخت صوت ممکن نبود ولی فونتیک ساخته شد، فونتیک
   ذخیره می‌شود.
4. **آپلود دستی:** کاربر همیشه می‌تواند برای هر لهجه جداگانه فایل بگذارد:
   آمریکن و بریتیش برای انگلیسی، و فقط آلمانی برای آلمانی.

سمت فارسی (ترجمه) هیچ تلفظی نمی‌گیرد. صوت دانلودشده در
`media/pronunciation/online/` و صوت تولیدشده در
`media/pronunciation/generated/` ذخیره می‌شود؛ هر دو از طریق
`/pronunciation/audio/<path>` و بدون اینترنت پخش می‌شوند.

### ۱۴.۲ فایل‌های جدید و تغییرات

| فایل | نقش |
|---|---|
| `cards/online_pronunciation.py` | دانلود فونتیک/صوت انسانی از اینترنت، کش، محدودیت حجم و دامنه‌های مجاز |
| `cards/management/commands/fetch_online_pronunciations.py` | دستور دانلود اینترنتی برای کارت‌های ناقص |
| `cards/management/commands/generate_pronunciations.py` | افزودن `--offline`؛ پیش‌فرض اول اینترنت و بعد espeak |
| `cards/models.py` | مدل `CardAudioUpload` برای آپلود جداگانهٔ هر لهجه |
| `cards/migrations/0005_cardaudioupload.py` | مایگریشن جدول آپلود لهجه‌ای |
| `templates/cards/_audio_upload.html` | فرم مستقل US / UK / DE برای هر سمت کارت |
| `templates/cards/list.html` | دکمهٔ «دانلود تلفظ‌های اینترنتی» + فرم‌های لهجه‌ای |
| `templates/cards/create.html` | آپلود جداگانهٔ لهجه‌ها هنگام ساخت کارت |
| `make_offline_bundle.sh` | ساخت پوشهٔ `wheels/` برای نصب بدون اینترنت |

### ۱۴.۳ مدل `CardAudioUpload`

| فیلد | نوع | توضیح |
|---|---|---|
| `card` | FK به `Card` | کارت مالک فایل |
| `side` | `front` / `back` | سمت کارت |
| `accent` | `us` / `uk` / `de` | لهجهٔ فایل |
| `audio` | FileField | فایل در `media/pronunciation/custom/` |
| `created_at` | DateTime | زمان آپلود |

قید یکتایی `(card, side, accent)` باعث می‌شود هر لهجه فقط یک فایل فعال
داشته باشد. هنگام جایگزینی، فایل قبلی فقط وقتی از دیسک حذف می‌شود که هیچ
کارت یا ردیف دیگری به آن ارجاع ندهد. برای کارت‌های برعکس، ردیف معادل با همان
نام فایل ساخته می‌شود تا صدا با متن جابه‌جا شود.

`Card._audio_urls(side)` ابتدا صوت خودکار هر لهجه را می‌گذارد، بعد آپلود
کاربر همان لهجه را جایگزین می‌کند؛ کلید `custom` برای آپلودهای قدیمی حفظ
شده است.

### ۱۴.۴ دکمهٔ دانلود دسته‌ای

- مسیر: `POST /pronunciation/fetch/` با نام `cards:fetch_pronunciations`.
- دکمه در صفحه‌های «همه کارت‌ها»، «جعبه‌ها» و جزئیات هر جعبه دیده می‌شود.
- فقط کارت‌هایی پردازش می‌شوند که صوتشان زیر
  `pronunciation/online/` نیست یا فونتیک ندارند.
- برای جلوگیری از timeout، هر کلیک حداکثر `PRONUNCIATION_FETCH_BATCH` کارت
  (پیش‌فرض ۸) را انجام می‌دهد و روی اتصال کند بعد از
  `PRONUNCIATION_FETCH_SECONDS` (پیش‌فرض ۲۰ ثانیه) متوقف می‌شود؛ کاربر
  می‌تواند دوباره کلیک کند.
- اگر اینترنت نباشد، پیام هشدار نمایش داده می‌شود و تلفظ آفلاین/آپلود دستی
  دست‌نخورده می‌ماند.

### ۱۴.۵ دستورهای مدیریتی

```bash
# اول اینترنت، بعد espeak برای موارد باقی‌مانده
./venv/bin/python manage.py generate_pronunciations

# فقط آفلاین (بدون هیچ درخواست اینترنتی)
./venv/bin/python manage.py generate_pronunciations --offline

# فقط دانلود اینترنتی برای کارت‌های ناقص
./venv/bin/python manage.py fetch_online_pronunciations

# محدود کردن به یک جعبه/زبان یا تعداد مشخص
./venv/bin/python manage.py fetch_online_pronunciations --box 2 --language en --limit 20
```

### ۱۴.۶ تنظیمات `.env`

```ini
PRONUNCIATION_ONLINE=1          # 0 = کاملاً آفلاین
PRONUNCIATION_ONLINE_TIMEOUT=4  # ثانیه برای هر درخواست HTTP
PRONUNCIATION_FETCH_BATCH=8     # تعداد کارت در هر کلیک دکمه
PRONUNCIATION_FETCH_SECONDS=20  # بودجهٔ زمانی هر کلیک (ثانیه)
```

`PRONUNCIATION_ONLINE=0` هیچ درخواست خارجی‌ای نمی‌فرستد؛ در این حالت
`espeak-ng` و آپلود دستی کار می‌کنند. تنظیمات در `leitner/settings.py`
خوانده می‌شوند و متغیر محیطی بر `.env` اولویت دارد.

### ۱۴.۷ نصب و آپدیت

نصب عادی:

```bash
./install.sh
```

نصب با تلفظ کاملاً آفلاین:

```bash
PRONUNCIATION_ONLINE=0 ./install.sh
```

نصب بدون اینترنت (پکیج‌های پایتون از `wheels/`):

```bash
# روی سیستم متصل:
./make_offline_bundle.sh
# کپی کل پروژه همراه wheels/ به سرور آفلاین، سپس:
OFFLINE=1 ./install.sh
```

`OFFLINE=1` به‌طور خودکار `SKIP_OS_DEPS=1` می‌کند و `pip` را با
`--no-index --find-links wheels` اجرا می‌کند. بستهٔ سیستمی `espeak-ng` را
باید از رسانهٔ نصب اوبونتو روی سرور آفلاین نصب کنید (از PyPI قابل نصب نیست).

`install.sh` بعد از migrate/collectstatic اول
`fetch_online_pronunciations --limit $ONLINE_FETCH_LIMIT` را اجرا می‌کند
(پیش‌فرض ۵۰ کارت، اگر اینترنت و تنظیم فعال باشد) تا نصب سریع بماند، و بعد
`generate_pronunciations --offline` را برای پر کردن باقی موارد. بقیهٔ کارت‌ها
بعداً با دکمهٔ برنامه یا اجرای کامل دستور دانلود می‌شوند.

آپدیت دستی یک نصب موجود:

```bash
./stop.sh
./venv/bin/python manage.py migrate
./venv/bin/python manage.py collectstatic --noinput --clear
./venv/bin/python manage.py fetch_online_pronunciations   # اختیاری
./venv/bin/python manage.py generate_pronunciations --offline
./start.sh
```

### ۱۴.۸ نکته‌ها و محدودیت‌ها

- سرویس‌های رایگان (dictionaryapi.dev و ویکی‌واژه) ممکن است برای بعضی
  کلمات یا لهجه‌ها صوت نداشته باشند؛ در این حالت espeak یا آپلود دستی
  جایگزین می‌شود.
- ویکی‌مدیا محدودیت نرخ درخواست دارد. کش داخلی و پردازش دسته‌ای کوچک برای
  همین منظور است. اگر پیام محدودیت دیدید، چند دقیقه بعد دوباره کلیک کنید.
- فایل‌های دانلودشده از ویکی‌مدیا مجوز خودشان را دارند (معمولاً CC BY-SA)؛
  برای انتشار عمومی، مجوز/منبع را بررسی کنید.
- در بکاپ، `media/pronunciation/online/` و `media/pronunciation/custom/`
  را هم نگه دارید. فایل‌های `generated/` قابل بازتولید هستند.

---

## 15. بروزرسانی ۴ تا ۷: ویرایش کارت، جستجو، تلفظ نمونه‌ها و جدول مدیریت

این بخش چهار تغییر کاربردی آخر را توضیح می‌دهد. هیچ مایگریشن دیتابیسی جدیدی
لازم نیست؛ فیلدهای کارت همان‌ها هستند.

### ۱۵.۱ ویرایش محتوای کارت در همه‌جا

- **در لحظه‌ی مرور:** داخل overlay مطالعه (`static/js/study.js`) یک دکمه‌ی
  ✏️ بالای کارت اضافه شده است. با کلیک، یک مودال با textarea سؤال/پاسخ و
  انتخاب زبان باز می‌شود. ذخیره با `fetch` و JSON به endpoint زیر می‌رود و
  سپس همان کارت با متن/تلفظ جدید دوباره نمایش داده می‌شود.
- **صفحه‌ی «همه کارت‌ها»:** زیر هر کارت یک `<details>` با فرم ویرایش
  درون‌خطی (سؤال، پاسخ، زبان) قرار گرفته است.
- **صفحه‌ی `/manage/`:** در ستون «عملیات» هر ردیف، علاوه بر انتقال خانه،
  فرم «ویرایش کارت» وجود دارد. بقیه‌ی ستون‌ها دست‌نخورده‌اند.
- **Endpoint:** `POST /card/<id>/edit/` با نام `cards:edit`.
  - فرم معمولی: فیلدهای `front`، `back`، `language`، `next`.
  - JSON: `{"front": "...", "back": "...", "language": "en"}` با هدر
    `Content-Type: application/json`؛ پاسخ `{"ok": true, "card": {...}}`.
  - دسترسی: مالک کارت یا ابرکاربر؛ بقیه ۴۰۳/ریدایرکت می‌گیرند.
  - اگر متن یک سمت عوض شود، فقط فونتیک/صدای همان سمت پاک و دوباره با
    `apply_pronunciation` ساخته می‌شود. اگر زبان عوض شود، هر دو سمت.
  - اگر کارت برعکس (`parent`/`reverses`) داشته باشد، متن و زبان آن هم
    جابه‌جا و تلفظش بازتولید می‌شود (`_mirror_edited_text`).
- کد مشترک سریال‌سازی کارت در `_card_payload` قرار گرفته و هم API مرور و هم
  پاسخ ویرایش از آن استفاده می‌کنند.

### ۱۵.۲ جستجو و فیلتر کلمه در صفحه‌ی کارت‌ها

- `card_list` پارامتر `q` را می‌خواند و روی `front` و `back` با
  `icontains` فیلتر می‌کند؛ فیلتر جعبه (`?box=`) هم حفظ می‌شود.
- فرم جستجو در `list.html` کنار فیلتر جعبه است و دکمه‌ی «پاک کردن جستجو»
  لینک مستقیم به همان جعبه می‌دهد. مقدار جستجو در context با کلید `query`
  به قالب می‌رسد.
- `/manage/` هم همان `q` را دارد و در view `admin_panel` با فیلتر `?lb=`
  ترکیب می‌شود.
- این جستجو سمت دیتابیس است (نه فیلتر JS جدول)، بنابراین روی همه‌ی
  کارت‌ها کار می‌کند و برای پیدا کردن سریع یک کلمه جهت ویرایش/تست/حذف
  مناسب است.

### ۱۵.۳ آرتیکل آلمانی و تلفظ فقط کلمه

- فایل جدید `cards/text_utils.py` تابع `pronunciation_text(text, language)`
  را دارد. برای `de` فقط آرتیکل **ابتدای** عبارت را حذف می‌کند:
  `der/die/das/den/dem/des` و `ein/eine/einen/einem/einer/eines` و
  `kein/keine/...`.
  مثال: `der Hund` → `Hund`، `Die Katze` → `Katze`، `ein Haus` → `Haus`.
- متن ذخیره‌شده‌ی کارت تغییر نمی‌کند؛ فقط ورودی موتور تلفظ عوض می‌شود.
  بنابراین کاربر می‌تواند آرتیکل را کنار کلمه بنویسد و همچنان تلفظ/فونتیک
  درست بگیرد.
- `get_ipa` و `synthesize` در `pronunciation.py` و `_word` در
  `online_pronunciation.py` همه از همین تابع استفاده می‌کنند.
- دستور جدید `fix_german_articles` کارت‌های آلمانی قدیمی را که با آرتیکل
  ذخیره شده‌اند پیدا می‌کند، سمت مربوطه را پاک و دوباره تولید می‌کند.
  `install.sh` این دستور را خودکار اجرا می‌کند.

```bash
./venv/bin/python manage.py fix_german_articles
./venv/bin/python manage.py fix_german_articles --offline --box 3
```

### ۱۵.۴ تلفظ نمونه‌های صفحه‌ی `/pronunciation/`

- کنار هر کلمه‌ی مثال در جدول‌های واکه/صامت انگلیسی و صداهای آلمانی، آیکن
  پخش اضافه شده است: **US + UK** برای انگلیسی و **DE** برای آلمانی. کلمه‌های
  مثال داخل بخش «آمریکن در برابر بریتیش» و «هجا و تکیه» هم آیکن فشرده‌ی
  پخش دارند (از جمله جفت `REcord` / `reCORD` که هر دو با کلمه‌ی *record*
  تلفظ می‌شوند).
- فیلترهای `guide_audio` و `guide_audio_compact` در
  `cards/templatetags/i18n_extras.py` این دکمه‌ها را می‌سازند. مثال
  چندکلمه‌ای مثل `Buch, ich` برای هر کلمه دکمه‌ی جدا تولید می‌کند.
- هر دکمه به مسیر زیر اشاره می‌کند:
  `/pronunciation/word/<language>/<accent>/<word>/`
  (نام `cards:pronunciation_word_audio`). view فقط زبان/لهجه‌ی مجاز را
  قبول می‌کند و فایل را با همان `pronunciation_audio` امن سرو می‌کند.
- منطق کش در `cards/guide_audio.py` است:
  1. اگر فایل تولیدشده یا آنلاین قبلاً موجود است، همان را برمی‌گرداند؛
  2. وگرنه اگر اینترنت فعال باشد، تلفظ انسانی را با همان
     `fetch_online` دانلود می‌کند؛
  3. در نهایت `espeak-ng` فایل WAV می‌سازد.
  فایل‌ها در `media/pronunciation/{online,generated}/` ذخیره می‌شوند و
  پخش بعدی بدون اینترنت است.
- دستور جدید `generate_guide_audio` همه‌ی کلمات ثابت `GUIDE_EXAMPLES` را
  آماده می‌کند. `--budget` سقف زمانی تلاش اینترنتی است (پیش‌فرض ۹۰ ثانیه)
  و بعد از آن بقیه با موتور آفلاین پر می‌شوند. `--offline` هیچ درخواست
  خارجی نمی‌فرستد.

```bash
./venv/bin/python manage.py generate_guide_audio
./venv/bin/python manage.py generate_guide_audio --offline
./venv/bin/python manage.py generate_guide_audio --budget 30
```

- `install.sh` بعد از تلفظ کارت‌ها این دستور را هم اجرا می‌کند؛ در حالت
  `OFFLINE=1` یا `PRONUNCIATION_ONLINE=0` فقط آفلاین.

### ۱۵.۵ جدول `/manage/` فقط ستون‌های درخواستی

جدول کارت‌های `/manage/` دیگر چیپ فونتیک یا دکمه‌ی صدا را رندر نمی‌کند.
ستون‌ها دقیقاً عبارت‌اند از:

1. سؤال (`front_short`)
2. پاسخ (`back_short`)
3. مالک (`owner`)
4. جعبه لاینتر (`leitner_box_col`)
5. خانه (`box_col`)
6. موعد مرور (`due_at`)
7. تاریخ تسلط (`mastered_at`)
8. وضعیت (`status`)
9. عملیات (`actions`: ویرایش متن + انتقال خانه)

این کار جدول را جمع‌وجور و سریع می‌کند. اگر به تلفظ یا آپلود صدا نیاز
دارید، از صفحه‌ی «همه کارت‌ها» استفاده کنید.

### ۱۵.۶ فایل‌های جدید/تغییرکرده و آپدیت

| فایل | نقش |
|---|---|
| `cards/text_utils.py` | حذف آرتیکل ابتدای کلمات آلمانی برای تلفظ |
| `cards/guide_audio.py` | کش و تولید صدای نمونه‌های راهنما |
| `cards/management/commands/generate_guide_audio.py` | آماده‌سازی دسته‌ای صدای نمونه‌ها |
| `cards/management/commands/fix_german_articles.py` | بازتولید کارت‌های آلمانی قدیمی با آرتیکل |
| `cards/views.py` | `card_edit`، `pronunciation_word_audio`، جستجوی `q`، `_card_payload` |
| `cards/urls.py` | `/card/<id>/edit/` و `/pronunciation/word/...` |
| `cards/templatetags/i18n_extras.py` | فیلترهای `guide_audio` و `guide_audio_compact` |
| `templates/cards/list.html` | جستجو + فرم ویرایش درون‌خطی |
| `templates/cards/admin_panel.html` | جستجو + ویرایش + حذف نمایش تلفظ |
| `templates/cards/pronunciation_guide.html` | دکمه‌های پخش کنار نمونه‌ها |
| `static/js/study.js` | دکمه و مودال ویرایش در overlay مرور |
| `static/css/main.css` | استایل جستجو، ویرایش درون‌خطی، نمونه‌های راهنما |
| `cards/translations.py` / `templates/base.html` | متن‌های fa/en ویرایش و جستجو |

آپدیت یک نصب موجود:

```bash
./stop.sh
./venv/bin/python manage.py migrate
./venv/bin/python manage.py collectstatic --noinput --clear
./venv/bin/python manage.py fix_german_articles
./venv/bin/python manage.py generate_guide_audio --offline
./start.sh
```

اگر `espeak-ng` نصب نباشد، دکمه‌های نمونه در اولین کلیک تلاش اینترنتی
می‌کنند و در صورت نبود اینترنت بدون صدا می‌مانند؛ بقیه‌ی برنامه سالم است.

---

## 16. بروزرسانی ۸: تلفظ خودکار کلمه‌ی انگلیسی واردشده

### ۱۶.۱ پیش‌نمایش زنده هنگام تایپ

فرم **کارت جدید** حالا تلفظ را قبل از ذخیره‌ی کارت دانلود و نمایش می‌دهد.
فایل `static/js/word-preview.js` فیلدهای سؤال و پاسخ را زیر نظر می‌گیرد و
۸۰۰ میلی‌ثانیه بعد از توقف تایپ، تلفظ کلمه را از سرور می‌خواهد:

- متن باید حرف لاتین داشته باشد و زبان انتخابی انگلیسی یا آلمانی باشد
  (متن فارسی نادیده گرفته می‌شود)؛
- پیش‌نمایش چیپ‌های IPA برای **US + UK** (یا **DE**)، نشانگر اینتونیشن 🎵 و
  دکمه‌ی پخش هر لهجه را نشان می‌دهد؛
- خط وضعیت کوچک می‌گوید نتیجه **آنلاین** (صدای انسانی) است یا **آفلاین**
  (`espeak-ng`)؛
- با تغییر زبان یا متن، پیش‌نمایش قدیمی پنهان می‌شود و کلمه‌ی جدید دریافت
  می‌شود؛
- کلمه‌های کمتر از ۲ یا بیشتر از ۸۰ نویسه نادیده گرفته می‌شوند.

ذخیره‌ی کارت همچنان `apply_pronunciation` را اجرا می‌کند که همان فایل‌های
دانلودشده‌ی پیش‌نمایش را دوباره استفاده می‌کند؛ بنابراین هیچ کلمه‌ای دو بار
دانلود نمی‌شود. ویرایش کارت هم تلفظ سمت تغییرکرده را به همین روش بازتولید
می‌کند.

### ۱۶.۲ API جستجوی تلفظ

```text
GET /pronunciation/lookup/?word=hello&language=en
نام URL: cards:api_word_pronunciation   (نیازمند ورود)
```

نمونهٔ پاسخ:

```json
{
  "word": "hello",
  "language": "en",
  "phonetic": {"us": "həˈloʊ", "uk": "həˈləʊ"},
  "audio": {
    "us": "/pronunciation/audio/pronunciation/online/....ogg",
    "uk": "/pronunciation/audio/pronunciation/online/....ogg"
  },
  "intonation": true,
  "source": "online"
}
```

- `word` اول نرمال‌سازی می‌شود؛ آرتیکل ابتدای کلمه‌ی آلمانی حذف می‌شود،
  پس `der Hund` با `Hund` جستجو می‌شود.
- مقدارهای `audio` آدرس‌های آماده‌ی پخش هستند که جنگو از `MEDIA_ROOT` سرو
  می‌کند و بعد از دانلود، بدون اینترنت هم روی شبکه‌ی محلی کار می‌کنند.
- `source` یکی از `online`، `offline` یا `none` است؛ `intonation` هر زمان
  فونتیک موجود باشد true می‌شود (نشانگر اینتونیشن برنامه).
- این endpoint در خطای شبکه هرگز exception نمی‌دهد؛ به موتور آفلاین برمی‌گردد
  و اگر هیچ‌کدام ممکن نبود `source: "none"` می‌دهد.
- با `@login_required` محافظت می‌شود و طول کلمه به ۸۰ نویسه محدود است.

پاسخ توسط `cards/word_lookup.py:lookup_word_pronunciation()` ساخته می‌شود که
همان مسیر `apply_pronunciation` را طی می‌کند:

1. استفاده از فایل قبلاً دانلود/تولیدشده؛
2. دانلود IPA انسانی + صدای US/UK (یا DE) وقتی اینترنت فعال است؛
3. پر کردن باقی موارد با موتور محلی `espeak-ng`.

### ۱۶.۳ رفتار آفلاین

هیچ وابستگی یا مایگریشن جدیدی لازم نیست. با `PRONUNCIATION_ONLINE=1` ابتدا
سرویس‌های رایگان واژه‌نامه امتحان می‌شوند؛ سرور باید به‌صورت HTTPS به
`api.dictionaryapi.dev`، `en.wiktionary.org`، `de.wiktionary.org`،
`commons.wikimedia.org` و `upload.wikimedia.org` دسترسی خروجی داشته باشد.
با `PRONUNCIATION_ONLINE=0` هیچ درخواست شبکه‌ای ارسال نمی‌شود و `espeak-ng`
استفاده می‌شود. هر چیزی که دانلود
می‌شود زیر `media/pronunciation/online/` (انسانی) یا
`media/pronunciation/generated/` (espeak) ذخیره می‌شود، بنابراین پیش‌نمایش‌ها
و پخش کارت‌ها بعداً آفلاین کار می‌کنند. نصب‌کننده کارت‌های موجود و نمونه‌های
`/pronunciation/` را از قبل کش می‌کند؛ کلمه‌های جدید هنگام تایپ/ذخیره به‌طور
خودکار کش می‌شوند.

### ۱۶.۴ فایل‌های جدید/تغییرکرده

| فایل | نقش |
|---|---|
| `cards/word_lookup.py` | جستجوی آنلاین‌اول (سپس آفلاین) برای یک کلمه |
| `cards/views.py` | view JSON با نام `api_word_pronunciation` |
| `cards/urls.py` | `/pronunciation/lookup/` (`cards:api_word_pronunciation`) |
| `cards/translations.py` | متن‌های fa/en پیش‌نمایش و خط وضعیت |
| `templates/cards/create.html` | id فیلدها، جعبه‌های پیش‌نمایش، اسکریپت |
| `templates/cards/_word_preview.html` | مارک‌آپ مشترک پیش‌نمایش |
| `static/js/word-preview.js` | جستجوی زنده با debounce و رندر نتیجه |
| `static/css/main.css` | استایل پنل پیش‌نمایش |
| `install.sh`، `.env.example` | مستندسازی دانلود خودکار هنگام تایپ |

### ۱۶.۵ آپدیت

تغییر دیتابیسی ندارد. روی نصب موجود:

```bash
./stop.sh
./venv/bin/python manage.py migrate
./venv/bin/python manage.py collectstatic --noinput --clear
./venv/bin/python manage.py generate_pronunciations --offline
./venv/bin/python manage.py generate_guide_audio --offline
./start.sh
```

دو دستور تلفظ فقط کارت‌ها/نمونه‌های قدیمی را پر می‌کنند؛ کلمه‌های جدید
خودکار مدیریت می‌شوند. تست‌ها:
`./venv/bin/python manage.py test cards` (۲۹ تست).

---

## ۱۷. بروزرسانی ۹: تشخیص خودکار زبان با IP، پشتیبانی PWA و آپدیت امن `update.sh`

### ۱۷.۱ انتخاب خودکار زبان بر اساس کشور IP

وقتی کاربر سامانه را باز می‌کند:

- اگر IP او **ایران** باشد (`country == "IR"`) رابط کاربری به‌صورت خودکار
  **فارسی (`fa`)** و `dir="rtl"` می‌شود؛
- اگر IP او از **هر کشور دیگری** باشد رابط به‌صورت خودکار **انگلیسی (`en`)** و
  `dir="ltr"` می‌شود.

پیاده‌سازی در `cards/geo.py`، `cards/middleware.py` و
`cards/language_utils.py`:

1. `LanguageCookieMiddleware` کوکی قدیمی `lang` و کوکی `django_language` جنگو
   را همگام نگه می‌دارد.
2. `IPLanguageMiddleware` **قبل از** `LocaleMiddleware` اجرا می‌شود تا زبان
   تشخیص‌داده‌شده در همان درخواست برای قالب‌ها، پیام‌ها و APIهای JSON فعال
   باشد. این میدل‌ور `request.COOKIES[LANGUAGE_COOKIE_NAME]` و
   `request.COOKIES['lang']` را ست می‌کند و هر دو کوکی ماندگار را روی پاسخ
   نیز می‌نویسد.
3. ترتیب تشخیص کشور:
   - هدرهای Cloudflare/پروکسی معکوس: `CF-IPCountry`، `X-Country-Code`،
     `X-GeoIP-Country-Code`، `X-GeoIP-Country` (بدون هیچ درخواست شبکه‌ای از
     سرور)؛
   - IP عمومی بازدیدکننده از `CF-Connecting-IP`، `X-Real-IP`،
     `X-Forwarded-For` یا `REMOTE_ADDR` که با `GEOIP_COUNTRY_URL` (پیش‌فرض
     `https://ipwho.is/{ip}` که JSON با `country_code` یا کد دوحرفی ساده
     برمی‌گرداند) جستجو می‌شود.
4. نتیجه‌ی جستجو در cache جنگو ذخیره می‌شود (`GEOIP_CACHE_SECONDS`، پیش‌فرض
   ۷ روز). خطاها به‌صورت خالی برای `GEOIP_FAILURE_CACHE_SECONDS` (پیش‌فرض ۱
   ساعت) کش می‌شوند تا سرور آفلاین هر درخواست را کند نکند. IPهای خصوصی/محلی
   اصلاً جستجو نمی‌شوند و رفتار عادی جنگو (`Accept-Language` / پیش‌فرض
   `fa-ir`) حفظ می‌شود.
5. **انتخاب دستی:** کلیک روی دکمه‌ی تغییر زبان در نوار بالا،
   `cards:set_lang` را صدا می‌زند که همراه با دو کوکی زبان، `lang_manual=1`
   را هم ست می‌کند. تا وقتی `lang_manual` وجود دارد تشخیص IP نادیده گرفته
   می‌شود و انتخاب کاربر اولویت دارد. مسیر
   `/lang/set/?lang=auto&next=/` این انتخاب دستی و هر دو کوکی زبان را حذف
   می‌کند تا درخواست بعدی دوباره از روی IP تشخیص داده شود.

تنظیمات در `.env` / `settings.py`:

| متغیر | پیش‌فرض | معنا |
|---|---|---|
| `AUTO_LANGUAGE_BY_IP` | `1` | فعال‌سازی تشخیص زبان با IP |
| `GEOIP_COUNTRY_URL` | `https://ipwho.is/{ip}` | آدرس HTTPS با جای‌گذار `{ip}` |
| `GEOIP_TIMEOUT` | `2` | ثانیه برای هر جستجو (محدود ۰.۵ تا ۱۰) |
| `GEOIP_CACHE_SECONDS` | `604800` | مدت اعتبار نتیجه‌ی موفق |
| `GEOIP_FAILURE_CACHE_SECONDS` | `3600` | مدت اعتبار نتیجه‌ی ناموفق |
| `GEOIP_TRUST_PROXY_HEADERS` | `1` | خواندن IP واقعی از هدرهای پروکسی |

### ۱۷.۲ پشتیبانی PWA و موبایل

- `GET /manifest.webmanifest` (نام `cards:manifest`، عمومی): خروجی
  `application/manifest+json` شامل `name`، `short_name`، `lang`/`dir`
  متناسب با زبان فعال (فارسی RTL یا انگلیسی LTR)، `display: standalone`،
  `scope: /`، آیکون‌ها و میان‌برهای جعبه‌ها/کارت جدید/همه کارت‌ها/راهنمای
  تلفظ.
- `GET /sw.js` (نام `cards:service_worker`، عمومی): فایل `static/js/sw.js`
  را از **ریشه** با هدر `Service-Worker-Allowed: /`، نوع
  `application/javascript` و `Cache-Control: no-cache` سرو می‌کند.
- `static/js/sw.js`: فایل‌های CSS/JS/آیکون و صفحه‌ی آفلاین محلی را پیش‌کش
  می‌کند؛ ناوبری‌ها network-first با جایگزین `/static/offline.html` هستند؛
  `/static/*` به‌صورت stale-while-revalidate؛ صدای
  `/media/pronunciation/*` هنگام اولین پخش کش می‌شود (حداکثر ۲۰۰ فایل)؛ و
  صفحات HTML احراز هویت‌شده **هرگز** کش نمی‌شوند.
- `templates/_pwa_head.html` در `base.html` و `cards/login.html` قرار گرفته و
  لینک manifest، `theme-color`، متاهای `apple-mobile-web-app-*` و آیکون
  اپل را اضافه می‌کند. `static/js/pwa.js` سرویس‌ورکر را ثبت و دکمه‌ی نصب را
  مدیریت می‌کند (`beforeinstallprompt`؛ در Safari آیفون راهنمای Add to Home
  Screen نمایش داده می‌شود).
- `static/icons/` شامل آیکون‌های ۱۹۲/۵۱۲/maskable/apple-touch/favicon است.
- استایل موبایل (انتهای `static/css/main.css`) padding ناحیه‌ی امن، نوار بالا
  و منوی فشرده، آمار دوستونه، کارت‌های تک‌ستونه، فرم‌های تمام‌عرض و دکمه‌های
  روی‌صفحه‌ی مطالعه را اضافه می‌کند. نصب PWA طبق قاعده‌ی مرورگرها به HTTPS یا
  `localhost` نیاز دارد؛ روی HTTP ساده رابط موبایل همچنان کار می‌کند.

این بروزرسانی مدل یا مایگریشن جدیدی ندارد.

### ۱۷.۳ آپدیت‌کننده‌ی امن: `update.sh`

`./update.sh` پروژه‌ی نصب‌شده را از گیت‌هاب بدون آسیب به داده‌ها آپدیت می‌کند:

1. مخزن git را بررسی/مقداردهی اولیه می‌کند (`REPO_URL` پیش‌فرض
   `https://github.com/HadiJad/leitner.git`) و **قبل از** توقف برنامه
   `origin main` را fetch می‌کند (با `REMOTE` / `UPDATE_BRANCH` قابل تغییر)؛
2. اگر fetch شکست بخورد، خارج می‌شود و برنامه‌ی در حال اجرا دست‌نخورده
   می‌ماند؛
3. تغییرات محلی فایل‌های تحت ردیابی را در
   `backups/local-changes.*.patch` ذخیره می‌کند؛
4. Gunicorn را متوقف و از `db.sqlite3`، `.env` و `.secret_key` در `backups/`
   بکاپ می‌گیرد؛ با `BACKUP_MEDIA=1` از `media/` هم آرشیو می‌سازد؛
5. فایل‌های تحت ردیابی را به کامیت دریافتی برمی‌گرداند (فایل‌های ignore شده‌ی
   `db.sqlite3`، `media/`، `logs/`، `.env`، `.secret_key` و `backups/` دست
   نمی‌خورند)؛
6. `install.sh` را با `SKIP_OS_DEPS=1` و `SKIP_PRONUNCIATION=1` (قابل تغییر
   به `0`) اجرا می‌کند: اعتبارسنجی venv، نصب وابستگی‌ها، check/migrate/
   compilemessages/collectstatic، بررسی ادمین پیش‌فرض، و راه‌اندازی و
   health-check سرویس (`AUTO_START=0` از راه‌اندازی صرف‌نظر می‌کند).

گزینه‌های مفید: `UPDATE_BRANCH`، `REPO_URL`، `BACKUP_MEDIA=1`،
`AUTO_START=0`، `SKIP_OS_DEPS=0`، `SKIP_PRONUNCIATION=0`.

### ۱۷.۴ فایل‌های جدید/تغییرکرده و تست‌ها

| فایل | نقش |
|---|---|
| `cards/geo.py` | تشخیص کشور از هدر یا IP عمومی با کش |
| `cards/language_utils.py` | هلپرهای مشترک کوکی زبان + انتخاب دستی |
| `cards/middleware.py` | `IPLanguageMiddleware` قبل از `LocaleMiddleware` |
| `cards/views.py` | `pwa_manifest` و `service_worker`؛ حالت دستی/خودکار `set_lang` |
| `cards/urls.py` | `/manifest.webmanifest` و `/sw.js` |
| `cards/translations.py` | رشته‌های نصب/PWA/توضیح (fa/en) |
| `leitner/settings.py` | ورودی middleware + تنظیمات `AUTO_LANGUAGE_BY_IP` / `GEOIP_*` |
| `templates/_pwa_head.html`، `base.html`، `cards/login.html` | متا/اسکریپت PWA و دکمه‌ی نصب |
| `static/js/pwa.js`، `static/js/sw.js`، `static/offline.html` | اجرای PWA |
| `static/icons/*`، `static/css/main.css`، `static/js/theme.js` | آیکون‌ها، CSS موبایل، theme-color |
| `.env.example`، `.gitignore`، `README.md`، `DOCS_*.md` | تنظیمات و مستندات |
| `update.sh` | آپدیت‌کننده‌ی امن درجا |
| `cards/tests.py` | `GeoIPTests`، `IPLanguageMiddlewareTests`، `PWATests` |

اجرای تست‌ها: `./venv/bin/python manage.py test cards` (۴۸ تست).
