# Leitner Box — Developer Documentation (English)

> The Persian version of this document is `DOCS_FA.md`.
> This document describes the project **after the multi-box update, the
> stats / filterable-tables update, the pronunciation update, the
> card-editing / search / guide-audio update, the live English-word
> pronunciation update, and the IP auto-language / PWA / safe-update
> update**: every user
> can own any number of independent Leitner boxes (one per learning goal),
> each box with its own review schedule, plus login reminders, a staff panel
> with full access, Excel-style per-column filtering/sorting on the admin
> tables, a "total boxes" dashboard stat, a default `admin / admin+123`
> account created by `install.sh`, fully offline IPA phonetics,
> US/UK/German pronunciation audio, visible stress/intonation marks, manual
> audio upload fallback, automatic Persian/English selection by visitor IP,
> an installable mobile PWA, and `update.sh` for safe one-command GitHub
> updates.

---

## 1. What this application is

A Django 4.2 single-app web application implementing the Leitner flashcard
system, fully bilingual (Persian `fa`, default / English `en`), with:

- **Users**: each user owns their own data. Authentication via a login page.
- **Leitner boxes** (`LeitnerBox` model): a user creates one box per learning
  goal ("English words", "Biology", ...). Each box has its own 5 compartments
  and its own per-compartment review intervals.
- **Cards** (`Card` model): question/answer pairs belonging to one box and one
  compartment (1..5) with a `due_at` timestamp.
- **Review sessions**: card-by-card study overlay in the browser with flying
  card animation; correct answers promote a card to the next compartment,
  wrong answers send it back to compartment 1.
- **Automatic offline pronunciation:** every English/German side of a card
  gets IPA phonetics (US + UK for English, DE for German) and a WAV audio file
  generated on the server with `espeak-ng` when the card is saved. Primary
  and secondary stress marks are coloured on the card. If audio cannot be
  generated, or the user prefers another voice, the "All Cards" page offers
  upload / replace / remove controls for a personal audio file.
- **Pronunciation guide:** `/pronunciation/` explains IPA symbols, English
  vowels and consonants, US/UK differences, German sounds, syllables, stress,
  sentence intonation and a practice routine — in Persian and English.
- **Login reminders**: right after sign-in, pop-up toasts list every box
  compartment whose review is due today, auto-hiding after 5 seconds.
- **Staff panel** (`/manage/`): staff/superusers see and manage **all** users'
  boxes and cards. Both tables ("All user boxes" and "All cards") have
  **per-column filters, ascending/descending sort on header click, and a
  "Clear filters & sorting" button** (Excel-style, plain offline JS).
- **Django admin** (`/admin/`): also exposes `LeitnerBox` and `Card`.
- **No CDN, LAN-ready:** no CDN, no web fonts, no external UI resources — the
  Vazirmatn and LeitnerIPA fonts ship in `static/fonts/`. All JS/CSS/fonts are
  local, and pronunciation audio is served from the server's `MEDIA_ROOT`.
  Online pronunciation is optional and tried first; with
  `PRONUNCIATION_ONLINE=0` or no internet, the local engine and manual upload
  take over, so the app runs on a LAN without internet.

Deployment target: any Ubuntu server, started by `install.sh` via gunicorn
(daemon) on port 8003 by default. Database: SQLite (`db.sqlite3`).

---

## 2. Repository layout (where to change what)

```
leitner/
├── install.sh              # one-shot server installer; default admin creation
├── update.sh               # safe GitHub updater (backups, reset source, reinstall)
├── start.sh / stop.sh      # gunicorn daemon control (uses venv/bin/gunicorn)
├── restart.sh / status.sh  # convenience wrappers
├── requirements.txt        # Django==4.2.30, whitenoise, gunicorn, jdatetime
├── manage.py
├── .env                    # runtime config (port, hosts, workers, geo/IP language); created from .env.example
├── .secret_key             # Django SECRET_KEY (created by install.sh, chmod 600)
├── db.sqlite3              # SQLite database (shipped with user's data)
├── leitner/                # Django project package
│   ├── settings.py         # settings; loads .env itself (no python-dotenv)
│   ├── urls.py             # root URLconf: /admin/, /login/, /logout/, i18n, cards app
│   └── wsgi.py
├── cards/                  # the ONLY Django app
│   ├── models.py           # LeitnerBox + Card + CardAudioUpload + scheduling  ★ core
│   ├── views.py            # all views and JSON APIs                    ★ core
│   ├── urls.py             # app routes
│   ├── translations.py     # fa/en UI strings dict (T.*)                ★ i18n
│   ├── pronunciation.py    # online-first + offline IPA/WAV coordinator  ★ pronunciation
│   ├── online_pronunciation.py  # internet IPA/audio downloader          ★ pronunciation
│   ├── management/commands/generate_pronunciations.py  # batch generator ★ pronunciation
│   ├── management/commands/fetch_online_pronunciations.py  # online batch ★ pronunciation
│   ├── admin.py            # admin registration + regenerate/download actions
│   ├── context_processors.py  # injects LANG, T, is_admin into every template
│   ├── middleware.py       # legacy cookie sync + IPLanguageMiddleware (IR->fa, others->en)
│   ├── geo.py              # CDN header / cached HTTPS IP-country lookup
│   ├── language_utils.py   # language cookie helpers + manual override marker
│   ├── templatetags/i18n_extras.py  # `fmt_dt` filter (Jalali date for fa)
│   └── migrations/         # 0001 initial, 0002 multi-box (+data migration),
│                          # 0003 LeitnerBox Meta ordering, 0004 pronunciation,
│                          # 0005 per-accent uploads (CardAudioUpload)
├── templates/
│   ├── base.html           # topbar/nav/toolbar; loads theme.js + idle.js + pwa.js
│   ├── _pwa_head.html      # manifest / theme-color / apple-touch-icon meta
│   ├── cards/
│   │   ├── login.html
│   │   ├── boxes.html      # box overview (dashboard) + total-boxes stat + reminders ★
│   │   ├── box_detail.html # one box: 5 compartments + study + reset     ★
│   │   ├── box_form.html   # create box / edit box (name + intervals)     ★
│   │   ├── create.html     # new card (box selector + optional audio upload)
│   │   ├── list.html       # all cards (+box filter, pronunciation, audio upload)
│   │   ├── _pronunciation.html  # IPA chips + play buttons + stress colours ★ pronunciation
│   │   ├── _audio_upload.html   # independent US / UK / DE upload controls ★ pronunciation
│   │   ├── pronunciation_guide.html  # full pronunciation & intonation guide ★ pronunciation
│   │   └── admin_panel.html# staff: all boxes + all cards + filterable/sortable tables ★
│   └── admin/base_site.html
├── static/
│   ├── css/main.css        # all styles (dark/light themes, RTL-aware)
│   ├── fonts/              # Vazirmatn-Regular/Bold + LeitnerIPA woff2 (local, offline)
│   ├── js/study.js         # study session overlay, fetch-based review    ★
│   ├── js/pronunciation.js # local audio playback (no internet)           ★ pronunciation
│   ├── js/theme.js         # dark/light toggle (localStorage)
│   ├── js/idle.js          # auto-logout on inactivity
│   ├── js/tabletools.js    # Excel-like filter/sort for /manage/ tables   ★ new
│   ├── js/pwa.js           # service-worker registration + install button
│   ├── js/sw.js            # root-scoped service worker (offline/static/audio caches)
│   ├── icons/              # PWA 192/512/maskable/apple/favicon PNGs
│   └── offline.html        # offline fallback page (bilingual)
├── media/                  # online + generated + uploaded audio (not in git)
│   └── pronunciation/{online,generated,custom}/
└── locale/fa/LC_MESSAGES/  # django.po/.mo for {% trans %} strings
```

★ = touched by the multi-box feature; ★ new = added by the stats/tabletools
update (see section 12); ★ pronunciation = pronunciation update (section 13).

---

## 3. Data model (cards/models.py)

### `LeitnerBox` — one box per learning goal

| Field / member | Meaning |
|---|---|
| `owner` | FK → `auth.User`, `related_name='leitner_boxes'`. Nullable for legacy orphan data. |
| `name` | Box display name, max 120 chars (user-defined goal name). |
| `interval_1..interval_5` | PositiveIntegerField, **days** each compartment waits after a review. Defaults 0/3/7/14/30 = standard Leitner (now / 3d / 7d / 14d / 30d). |
| `intervals` (property) | `{1: interval_1, ..., 5: interval_5}` dict used everywhere scheduling happens. |
| `set_interval(compartment, days)` | Clamps compartment to 1..5 and days to >= 0, sets the field. |
| `reschedule_compartment(compartment, now)` | **Interval editing hook**: sets `due_at = now + interval` for every card of this box currently in that compartment. Returns updated count. Called from `views.box_settings` after any interval change. |

Deleting a `LeitnerBox` cascades: all its `Card` rows are deleted by the DB
(`on_delete=CASCADE`). The user must confirm this in a modal first
(`templates/cards/boxes.html`), and the view reports the deleted card count.

### `Card`

| Field / member | Meaning |
|---|---|
| `owner` | FK → User (`related_name='cards'`), nullable for legacy rows. |
| `leitner_box` | FK → `LeitnerBox` (`related_name='cards'`), nullable for legacy rows; the data migration assigns every existing card to a per-user default box named "My Box". |
| `front` / `back` | Question / answer text. |
| `box` | **Compartment number 1..5** (historical name kept to avoid breaking templates/JS). |
| `due_at` | Next review datetime. |
| `mastered_at` | Set when a card reaches compartment 5 for the first time; cleared on a wrong answer. |
| `is_reverse` / `parent` | Optional auto-generated reversed card (answer↔question). |
| `language` | Card language (`en`/`de`/`fa`); decides which side receives phonetics/audio. |
| `front_phonetic` / `back_phonetic` | IPA JSON per accent: `{"us": "...", "uk": "..."}` for English, `{"de": "..."}` for German. |
| `front_audio` / `back_audio` | JSON of generated WAV paths relative to `MEDIA_ROOT`, keyed by accent. |
| `front_custom_audio` / `back_custom_audio` | Optional user-uploaded audio file; independent of the automatic audio and replaceable/removable. |
| `interval_for(compartment)` | Interval lookup honoring the box settings; falls back to module-level `INTERVALS` if the card has no box. |
| `schedule_review(box=None)` | Sets compartment + `due_at = now + interval_for()`. Used by answer flow, admin move, card admin save. |
| `answer(correct)` | Correct → next compartment (marks mastered at 5); wrong → compartment 1, mastery cleared. Saves. |

> **Extension note**: to change *what happens on correct/wrong*, edit
> `Card.answer()`. To change *how far in the future a card is scheduled*, edit
> `Card.schedule_review()` / `interval_for()`.

### Migrations

- `0002_leitnerbox_card_leitner_box.py`: creates `LeitnerBox`, adds
  `Card.leitner_box`, then `RunPython(create_default_boxes)` creates one
  "My Box" per user (incl. a single orphan box for legacy ownerless cards)
  and attaches all cards.
- `0003_alter_leitnerbox_options.py`: Meta ordering only.
- `0004_card_back_audio_...py`: adds `language` (card + box) and the automatic
  phonetic/audio and custom-audio fields. Required for fresh installs and
  upgrades; `install.sh` applies it.

---

## 4. URLs and views (cards/urls.py, cards/views.py)

| Route | Name | View | Auth | Purpose |
|---|---|---|---|---|
| `/` | `cards:dashboard` | `boxes` | login | **Box overview.** Four stat cards: **total boxes, total cards, ready to review, mastered** + one compact card per box (total/due/mastered). Renders login reminder toasts when `session['show_due_popups']` is set. |
| `/box/create/` | `cards:box_create` | `box_create` | login | GET form / POST name → creates box, redirects to its detail. |
| `/box/<pk>/` | `cards:box_detail` | `box_detail` | login+owner/staff | The classic 5-compartment dashboard for one box (data-box-index markup consumed by study.js). |
| `/box/<pk>/settings/` | `cards:box_settings` | `box_settings` | login+owner/staff | Rename + edit `interval_1..5`. On POST: saves, calls `reschedule_compartment()` for each changed interval, reports "N cards rescheduled". |
| `/box/<pk>/delete/` | `cards:box_delete` | `box_delete` | POST, login+owner/staff | Deletes box + cascade cards, flash message with counts, redirect `/`. |
| `/create/` | `cards:create` | `card_create` | login | New card. `?box=<pk>` preselects the box; POST requires `leitner_box`; optional reverse card; redirects to the box detail. |
| `/list/` | `cards:list` | `card_list` | login | All cards; `?box=<pk>` filters; each card shows its box name. |
| `/delete/<id>/` | `cards:delete` | `card_delete` | login | Deletes one card (owner or staff), supports `?next=` return. |
| `/card/<id>/audio/<side>/` | `cards:card_audio_upload` | `card_audio_upload` | POST, login+owner/staff | Upload/replace/remove a custom audio file for `front` or `back`; validates size/type and returns safely via `next`. |
| `/reset/` | `cards:reset` | `reset_cards` | POST, login | Resets **one box** (hidden `box` field) to compartment 1. |
| `/pronunciation/` | `cards:pronunciation_guide` | `pronunciation_guide` | login | Full pronunciation guide (IPA, stress, intonation) in the active language. |
| `/pronunciation/audio/<path>` | `cards:pronunciation_audio` | `pronunciation_audio` | login | Serves generated/uploaded audio securely from `MEDIA_ROOT` with `safe_join` (no nginx/internet needed). |
| `/lang/set/` | `cards:set_lang` | `set_lang` | public | Sets `lang` + `django_language` cookies, redirects back. |
| `/manage/` | `cards:admin_panel` | `admin_panel` | staff | **All** users' boxes (with counts + open/settings links) and all cards (`?lb=<pk>` filter). Both tables carry `data-tabletools`: one filter input per column, header click = ascending/descending sort, "Clear filters & sorting" button resets everything. Sorting uses the cells' `data-tt-value` attribute (raw numbers / ISO datetimes) when present. The actions column is excluded via `data-tt-skip`. |
| `/manage/move/<id>/` | `cards:admin_move_card` | `admin_move_card` | POST, staff | Force-moves a card to any compartment (re-schedules by that box's interval). |
| `/api/due/` | `cards:api_due` | `api_due_cards` | login | JSON list of reviewable cards. Params: `?lb=<pk>` (one box), `?box=<1..5>` (compartment), `?admin=1` (staff: all cards). |
| `/api/answer/<id>/` | `cards:api_answer` | `api_answer` | POST, login | Answer a card `{correct: bool, admin?: bool}`; enforces due time unless staff mode. Returns new compartment + `due_at`. |
| `/api/boxes/` | `cards:api_boxes` | `api_box_data` | login | Per-compartment `{total, due}` counts; `?lb=<pk>` scopes to one box (used to live-update counts during a session). |
| `/login/` | `login` | `LoginWithReminderView` | public | Django `LoginView` subclass (`cards/views.py`); `form_valid` sets `session['show_due_popups']=True` after signing in. |
| `/logout/` | `logout` | `logout_view` | POST | Logs out, supports `timeout=1` (idle.js). |

Access helpers in `views.py`: `_user_boxes()` / `_user_cards()` (superusers
additionally see orphan/legacy rows), `_get_box(request, pk)` (owner **or**
staff; returns None otherwise → `_deny_box()` flashes `T.box_forbidden` and
redirects to `/`).

---

## 5. Scheduling & reminders

- Standard intervals live as per-box defaults: `LeitnerBox.DEFAULT` values
  0/3/7/14/30 days (fields `interval_1..5`).
- After every answered card, `Card.answer()` → `schedule_review()` →
  `due_at = now + leitner_box.intervals[compartment]`.
- **Interval editing** (`box_settings`): every card in the edited compartment
  of that box gets `due_at = now + new_interval` immediately
  (`LeitnerBox.reschedule_compartment`). The box detail page then displays the
  new "next review" date per compartment (`fmt_dt` filter → Jalali calendar
  for `fa`).
- **Login pop-ups**: `LoginWithReminderView.form_valid()` sets
  `session['show_due_popups'] = True`. On the next load of `/`
  (`boxes` view), `_due_reminders()` builds one toast per box compartment with
  due cards (compartment 1 always counts as due; 2–5 when `due_at <= now`),
  formats it with `T['reminder_today']` in the active language, clears the
  session flag (shown once per login) and the template JS reveals each toast
  then hides it after 5 seconds.

---

## 6. i18n — how every string becomes fa/en

Two layers, both mandatory to update when adding UI text:

1. **`cards/translations.py`** — dict `TRANSLATIONS = {'fa': {...}, 'en': {...}}`.
   The context processor (`cards/context_processors.py`) injects it as `T`
   into every template plus `LANG` ('fa'/'en') and `is_admin`. Templates use
   `{{ T.some_key }}`; Python code uses `_t(request)['some_key']` (also
   `.format(...)` for placeholders like `{name}`, `{count}`, `{comp}`).
   All new multi-box strings are here (keys: `my_boxes`, `new_box`,
   `box_created`, `delete_box_confirm`, `reminder_today`, `interval_when_*`,
   ...). HTML escaping is automatic — use «guillemets» in fa strings instead
   of double quotes where possible.
2. **`locale/fa/LC_MESSAGES/django.po` / `.mo`** — only for literal
   `{% trans "..." %}` tags (currently just `Cancel`/`Confirm`). After adding
   new literal strings run `python manage.py compilemessages -l fa`
   (requires gettext; `install.sh` installs it when present, otherwise the
   committed `.mo` is used).

The active language is chosen by the `lang` / `django_language` cookies
(`set_lang` view + `LanguageCookieMiddleware`), then `LocaleMiddleware`
activates it. Direction (rtl/ltr) comes from `LANG` in `base.html`.
**Rule: any user-visible text added anywhere must exist in both dictionaries
in `translations.py` — there is no untranslated fallback.**

---

## 7. Front-end

- `static/js/study.js` — study overlay. Reads `window.BOX_ID`
  (set only by `box_detail.html`) to scope fetches to `/api/due/?lb=...` and
  `/api/boxes/?lb=...`; without it (old admin panel) it fetches globally.
  Click card → flip → ✓/✗ → POST `/api/answer/<id>/` → card flies to the next
  compartment (`data-box-index` elements), counts update live.
- `templates/cards/boxes.html` inline JS: shared delete-box confirmation
  modal (fills box name/count from `data-*` attributes, submits to
  `/box/<id>/delete/`) and the 5-second reminder toasts.
- `static/js/theme.js` — dark/light via `data-theme` attribute + localStorage.
- `static/js/idle.js` — posts to `/logout/` with `timeout=1` after inactivity
  (session cookie age is 30 min, see settings).
- `static/js/tabletools.js` — **Excel-style admin tables (new).** Applied to
  every `<table data-tabletools>`:
  - inserts a filter row under the header with one text input per column;
    filtering is case-insensitive substring matching;
  - header click = ascending sort, second click = descending (▲/▼ indicator
    on the header). The sort key comes from the cell's `data-tt-value`
    attribute (raw numbers / ISO datetimes) when present, else cell text;
  - the "Clear filters & sorting" button (`.tt-clear-btn`) clears all inputs
    and sort state, restores the original row order, and disables itself
    while nothing is active;
  - when no row matches, a "No rows match the current filters." row
    (`tr[data-tt-nomatch]`) is shown;
  - columns marked `data-tt-skip` (the actions column) get no filter/sort;
  - all tool strings come from `window.TT_I18N`, filled by
    `admin_panel.html` from `T.tt_clear`, `T.tt_filter`, `T.tt_no_match`,
    `T.tt_sort_hint` — so they follow the active language.
- `static/css/main.css` — CSS custom properties for both themes; sections
  marked `MULTI-BOX` hold the multi-box components and the `TABLE TOOLS`
  section styles the table filters/sorting (`.tt-toolbar`,
  `.tt-filter-input`, `.tt-sort-ind`, ...). Layout is RTL-aware via
  logical properties (`inset-inline-end` etc.).

---

## 8. Settings, env, deployment (leitner/settings.py, install.sh)

- `settings.py` parses `.env` itself (`_load_env_file`, no third-party lib).
  Recognized keys: `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` (comma list),
  `DJANGO_CSRF_TRUSTED_ORIGINS`, and via start.sh: `HOST`, `PORT`, `WORKERS`.
  `SECRET_KEY` comes from `.secret_key` (auto-generated by install.sh).
  Whitenoise serves `staticfiles/` (compressed storage); SQLite at
  `db.sqlite3`; `LANGUAGE_CODE='fa-ir'`; `TIME_ZONE='Asia/Tehran'`;
  `LOGIN_URL='/login/'`; session 30 min.
- `install.sh` (idempotent, safe to re-run):
  1. installs OS packages via apt (python3, python3-venv, python3-pip, curl,
     hostname, **espeak-ng** for offline pronunciation; gettext optional) —
     requires sudo only for those;
  2. stops any running instance, kills orphan gunicorn masters;
  3. backs up `db.sqlite3` → `db.backup.<timestamp>.sqlite3`;
  4. **validates `venv/`** — rebuilds it when missing, broken (no pip /
     dangling python symlink) or built by a different interpreter (this is
     what makes the tarball portable between servers). `REBUILD_VENV=1`
     forces a rebuild;
  5. `pip install -r requirements.txt` (pinned Django 4.2.30);
  6. creates `.env` from `.env.example`, generates `.secret_key`;
  7. `manage.py check`, `makemigrations --check`, `migrate`,
     `compilemessages -l fa` (optional), `collectstatic --clear`, creates
     `media/pronunciation/{generated,custom}` and runs
     `manage.py generate_pronunciations` for existing cards (disable with
     `SKIP_PRONUNCIATION=1`);
  8. **default admin**: guarantees the `ADMIN_USER` login (default `admin` /
     `ADMIN_PASS` default `admin+123`): if the username is missing it is
     created via `manage.py shell` (`create_superuser`, bypasses password
     validators on purpose) — even when *other* superusers already exist —
     and the credentials are printed in the summary. An existing `admin`
     account is never overwritten;
  9. assigns legacy ownerless boxes/cards to the first superuser;
  10. opens `$PORT` in ufw if active; starts via `./start.sh`; health-checks
      `GET /login/` (expects HTTP 200).

- `start.sh` uses `venv/bin/gunicorn` **by absolute path** (never relies on
  an activated venv), daemonizes, pidfile `gunicorn.pid`, logs in `logs/`,
  ensures the `media/pronunciation/{generated,custom}` directories, and only
  warns when `espeak-ng` is missing (manual upload still works).
  `status.sh` also reports the pronunciation engine state.
  `stop.sh` terminates by pidfile **and** kills any orphan gunicorn whose
  command line contains this app directory.

### Operating the app on a server

```bash
tar -xzf leitner.tar.gz && cd leitner
./install.sh          # then open http://<server-ip>:8003/login/
# credentials for /admin/ and /manage/: admin / admin+123  (change ASAP)
./stop.sh | ./start.sh | ./restart.sh | ./status.sh
REBUILD_VENV=1 ./install.sh      # fresh venv
ADMIN_USER=me ADMIN_PASS=secret ./install.sh   # custom default admin
```

---

## 9. Django admin (cards/admin.py)

- `LeitnerBoxAdmin`: list `name`, `owner`, language, the five interval fields,
  created; filter by owner/language.
- `CardAdmin`: list `front`, `owner`, `leitner_box`, language, compartment,
  due (Jalali-formatted), mastered, reverse; filters incl. box/language;
  "regenerate phonetics and pronunciation audio" action; `save_model`
  re-schedules when the compartment changes and regenerates pronunciation
  when the text/language changes.

---

## 10. Recipes for common future changes

| Task | Where |
|---|---|
| Add a field to cards | `cards/models.py` → migration; add column to `admin_panel.html` + `list.html`; extend `api_due_cards` payload if needed by JS |
| Add a field to boxes (e.g. color) | `LeitnerBox` in `models.py`; form in `box_form.html`; POST handling in `box_settings`; display in `boxes.html` |
| Change default intervals for **new** boxes | defaults of `interval_1..5` in `models.py` **and** the data defaults used in `box_create` (currently inherited from field defaults) |
| Add a third language | `TRANSLATIONS` dict (new key set), `set_lang` allowed codes, `settings.LANGUAGES`, `locale/<code>/` .po/.mo, `fmt_dt` date formatting |
| Change reminder wording/timing | key `reminder_today` in `translations.py`; 5 s hide timer in `boxes.html` inline script |
| Add a column to `/manage/` tables | `<th>` (and matching `<td>`) in `admin_panel.html`; use `data-tt-value="{{ raw }}"` for numbers/dates; put `data-tt-skip` on the `th` of action-only columns; add the header text to both languages in `translations.py` |
| Enable filter/sort on another table (e.g. `/list/`) | `data-tabletools` on the `<table>`, `data-tt-empty` on the `{% empty %}` row, set `window.TT_I18N` and load `static/js/tabletools.js` in that template's scripts block |
| Add e-mail/password reset | new URLs in `leitner/urls.py`; login template already uses `T.*` keys |
| Switch to PostgreSQL | `DATABASES` in `settings.py`; migrations are compatible; update `install.sh` apt packages |
| Run as a systemd service | replace `start.sh` daemon mode with a unit file calling `venv/bin/gunicorn` with the same `--chdir` argument (the orphan-kill logic in stop.sh keys on `--chdir <app dir>`) |
| Add tests | `python manage.py test` currently has no suite; the views are thin wrappers around the model logic, so start with `cards.models` unit tests |

---

## 11. Known behaviors worth remembering

- Compartment naming: `Card.box` **is the compartment (1..5)**;
  `Card.leitner_box` is the user's box. Don't confuse them when extending.
- The shipped `db.sqlite3` keeps the previous owner's data (user `557159`,
  box "My Box"). On a fresh server `install.sh` creates `admin` and leaves
  existing data untouched; the old user can keep using their account, or the
  data can be reassigned manually.
- `interval_1 = 0` means "due immediately" — compartment 1 is always
  reviewable regardless of `due_at` (see `_reviewable`).
- `MAX_INTERVAL_DAYS = 3650` caps user-entered intervals (views only).
- Study JS disables buttons when a compartment has 0 due cards; the admin
  panel's "continuous mode" bypasses scheduling for staff only.

---

## 12. Stats & filterable-tables update (latest version)

- **Dashboard stats (`/`):** four stat cards — "Total boxes"
  (`total_boxes` from the `boxes` view, key `T.total_boxes`), "Total
  cards", "Ready to review" and "Mastered"; see `.stats` in
  `templates/cards/boxes.html`.
- **Excel-style `/manage/` tables:** new file `static/js/tabletools.js` +
  `TABLE TOOLS` section in `main.css` + `data-tabletools`,
  `data-tt-value`, `data-tt-skip`, `data-tt-empty` attributes in
  `admin_panel.html`. Full behavior in section 7.
- **New i18n strings:** keys `total_boxes`, `tt_clear`, `tt_filter`,
  `tt_no_match`, `tt_sort_hint` in both languages of
  `cards/translations.py`.
- **Bug fix:** `logout_view` in `cards/views.py` referenced `_()` (gettext)
  that was never imported, so POST `/logout/` raised a 500; the import
  `from django.utils.translation import gettext as _` was added.
- **Offline / LAN stability:** verified that templates and CSS reference no
  external resource (no CDN, no web fonts); the Vazirmatn font is local and
  all JS/CSS is served via `{% static %}` + Whitenoise. To keep this
  guarantee, only ever add assets inside `static/`.

---

## 13. Pronunciation, phonetics & intonation update (latest version)

This section is the complete reference for the pronunciation feature: what
is generated, where it is stored, how manual upload works, and how it is
applied to fresh installs and updates.

### 13.1 Feature summary

- **Automatic generation on save:** every card side whose language is `en`
  or `de` and whose text contains Latin letters receives an IPA
  transcription and a WAV audio file. The Persian (translation) side is left
  untouched.
- **English:** two accents, **American (US)** and **British (UK)** — both
  phonetics and audio. **German:** one standard pronunciation (DE).
- **Intonation and stress:** the audio is spoken with natural stress and
  intonation; each card shows an "🎵 Intonation" chip and the IPA text
  highlights `ˈ` (primary stress) and `ˌ` (secondary stress) in accent/light
  colours. The guide page has a dedicated section on sentence intonation.
- **Manual upload (fallback):** if automatic audio was not created (for
  example `espeak-ng` is not installed) or the user prefers another voice,
  the **All Cards** page offers upload/replace/remove controls under each
  card side. Update 3 makes these controls independent per accent (US/UK for
  English, DE for German).
- **Pronunciation guide:** `/pronunciation/` in the active language
  (Persian/English) covers: how to use the cards, vowels, consonants,
  American vs British differences, German sounds, syllables/stress,
  intonation and practice.
- **Internet first, offline always:** human recordings and IPA are downloaded
  from the internet first; if it is unavailable, `espeak-ng` generates them
  on the same server. After saving, playback is served locally and works
  without internet. See section 14 for details.

### 13.2 Data model and migration

Migration `0004_card_back_audio_...py` adds these fields (on `Card` and
`LeitnerBox`):

| Field | Type | Description |
|---|---|---|
| `language` | CharField(2) | Card/box language (`en`/`de`/`fa`); decides whether pronunciation is generated. |
| `front_phonetic` / `back_phonetic` | JSONField | `{"us": "ˈæp.əl", "uk": "ˈæp.əl"}` or `{"de": "..."}`. |
| `front_audio` / `back_audio` | JSONField | Path relative to `MEDIA_ROOT` for each accent. |
| `front_custom_audio` / `back_custom_audio` | FileField | The user's file in `media/pronunciation/custom/`. |

`Card._audio_urls(side)` builds local URLs with
`reverse('cards:pronunciation_audio')`; `front_audio_urls`/`back_audio_urls`
return the same dictionary with a `custom` key when present. The
`/api/due/` API returns these dictionaries too, so `study.js` can build the
buttons without extra requests.

### 13.3 Generation engine: `cards/pronunciation.py`

- `ESPEAK = shutil.which('espeak-ng') or shutil.which('espeak')` — engine
  path; if it is not installed the functions return an empty string and the
  application keeps working.
- `VOICES = {'en': {'us': 'en-us', 'uk': 'en-gb'}, 'de': {'de': 'de'}}` and
  `ACCENT_ORDER = {'en': ('us', 'uk'), 'de': ('de',)}`.
- `looks_like_target_language(text, language)` accepts only supported
  languages written with Latin letters (the Persian translation gets no
  pronunciation).
- `get_ipa(text, language, accent)` creates phonetics with
  `espeak-ng -q --ipa -v <voice>`.
- `synthesize(text, language, accent)` creates a WAV file with
  `espeak-ng -w <file>`. The filename is
  `sha1(language|accent|text)[:20].wav`, stored under
  `media/pronunciation/generated/`.
- `apply_pronunciation(card, force=False)` checks both sides, keeps existing
  values, regenerates when the text/language changes (or `force=True`), and
  only calls `save(update_fields=...)` when something changed.
- Management command:
  ```bash
  ./venv/bin/python manage.py generate_pronunciations
  ./venv/bin/python manage.py generate_pronunciations --force
  ./venv/bin/python manage.py generate_pronunciations --box 3 --language en
  ```
  It is used for existing cards (install/update) and reuses previous files.

### 13.4 URLs and views (new)

| URL | Name | Access | Purpose |
|---|---|---|---|
| `/pronunciation/` | `cards:pronunciation_guide` | login | Full guide page; Persian/English content based on `LANG`. |
| `/pronunciation/audio/<path>` | `cards:pronunciation_audio` | login | Securely serves audio from `MEDIA_ROOT` with `safe_join` and `FileResponse`; no nginx/internet needed. |
| `/card/<id>/audio/<side>/` | `cards:card_audio_upload` | POST, owner/staff | `side` is only `front`/`back`; optional `audio` file, removal with `remove=1`, safe redirect via `next`. |

Upload validation: at most **10 MB** and the extensions
`.mp3 .wav .ogg .m4a .webm .aac .flac` (`MAX_AUDIO_UPLOAD_BYTES` and
`_audio_upload_error` in `views.py`).

Reversed cards: the uploaded file is shared between the original and the
reversed card; `_clear_custom_audio()` checks that no other card references
the file before deleting it, so removing audio from one side of a reversed
card never breaks the other side.

### 13.5 User interface

- `templates/cards/_pronunciation.html` — US/UK/DE phonetic chips with
  coloured stress marks, an "🎵 Intonation" chip, and automatic/custom play
  buttons. It uses the `ipa_stress` filter from
  `cards/templatetags/i18n_extras.py`.
- `templates/cards/_audio_upload.html` — manual pronunciation form:
  - no audio: prominent upload form;
  - automatic audio only: "Add my own audio";
  - user file present: "Replace" + "Remove".
- `templates/cards/list.html` — front/back of every card, phonetics/playback
  plus upload form.
- `templates/cards/create.html` — audio can also be uploaded while creating
  a card; the hint explains that automatic pronunciation is generated.
- `static/js/pronunciation.js` — plays local files with `new Audio(url)`,
  stops the previous sound and toggles the `playing` state; it makes no
  external requests.
- `static/js/study.js` — builds the same chips/buttons during a study
  session from the API data and colours the stress marks.
- `static/css/main.css` — the `PRONUNCIATION` and `PRONUNCIATION GUIDE`
  sections reuse the project's colour/radius/shadow variables and the
  Vazirmatn font, work in light/dark themes and RTL/LTR, and keep buttons
  and tables responsive on mobile.

### 13.6 Installation, startup and update

- `install.sh`:
  - installs `espeak-ng` with the system packages;
  - creates `media/pronunciation/generated`, `custom` and `online`;
  - after `migrate`/`collectstatic --clear` runs
    `fetch_online_pronunciations` first (when the internet and the setting
    allow it), then `generate_pronunciations --offline`; skip both with
    `SKIP_PRONUNCIATION=1`, or use `PRONUNCIATION_ONLINE=0` / `OFFLINE=1` for
    a fully offline run (section 14).
- `start.sh`: ensures the `media` directories exist and warns when
  `espeak-ng` is missing (the app and manual upload still work).
- `status.sh`: reports "Offline pronunciation: espeak-ng available/missing".
- Updating an existing install manually:
  ```bash
  ./stop.sh
  ./venv/bin/python manage.py migrate
  ./venv/bin/python manage.py collectstatic --noinput --clear
  ./venv/bin/python manage.py generate_pronunciations
  ./start.sh
  ```
  `--clear` removes stale CSS/JS from `staticfiles/`; without it, the new
  pronunciation styles and buttons may not appear after an update.
  WhiteNoise rescans static files at startup.

### 13.7 Offline and local network

- The offline engine (`espeak-ng`) runs on the same server. By default the app
  first tries a human recording from the internet; for a strictly offline
  install set `PRONUNCIATION_ONLINE=0` or use `OFFLINE=1` (section 14).
- Audio files live in `MEDIA_ROOT` (`online`, `generated`, `custom`) and
  fonts/JS/CSS in `static/`; audio is played through the same server's
  `pronunciation_audio` view, so the feature works fully on a LAN without
  internet.
- If `espeak-ng` is unavailable, cards are still created normally and the
  manual upload option is active; the guide page is usable without audio.
- When backing up, keep the `media/` folder in addition to `db.sqlite3` so
  uploaded audio is not lost (generated audio can be regenerated).

### 13.8 Future development options

- Changing voice/speed: adjust `VOICES` in `pronunciation.py` using the
  voices listed by `espeak-ng --voices`, and add the `-s` (speed) or `-p`
  (pitch) option to `espeak-ng` if needed.
- Adding an accent: one key in `VOICES` and `ACCENT_ORDER`, one button in
  `_pronunciation.html` and `study.js`, and a `play_<accent>` translation
  key.
- Keep visual changes inside the `PRONUNCIATION` sections of `main.css` so
  the colour/font harmony with the rest of the project is preserved.

---

## 14. Update 3: online-first pronunciation, per-accent upload, offline install

This section describes the latest pronunciation update: human recordings from
the internet, US/UK phonetics, independent per-accent uploads, a batch
download button, and a fully offline installation path.

### 14.1 Pronunciation order

For every card side whose language is `en` or `de` and whose text contains
Latin letters:

1. **Internet first:** download a human recording and IPA transcription.
   - English: IPA from `dictionaryapi.dev`, audio from English Wiktionary /
     Wikimedia Commons.
   - German: IPA and audio from German Wiktionary / Wikimedia Commons.
2. **Offline engine:** if the internet is unavailable or the word/accent is
   missing, `espeak-ng` generates IPA and a WAV file.
3. **IPA only:** if audio synthesis is not possible, the IPA is still saved.
4. **Manual upload:** the user can always upload a separate file per accent:
   American and British for English, German for German.

The Persian (translation) side never receives a pronunciation. Online audio
is stored in `media/pronunciation/online/`; generated audio in
`media/pronunciation/generated/`. Both are served by
`/pronunciation/audio/<path>` and play without internet afterwards.

### 14.2 New files and changes

| File | Purpose |
|---|---|
| `cards/online_pronunciation.py` | Downloads internet IPA/audio, with cache, size limit and host allow-list |
| `cards/management/commands/fetch_online_pronunciations.py` | Management command for cards that still lack an internet recording |
| `cards/management/commands/generate_pronunciations.py` | Adds `--offline`; internet first, then espeak |
| `cards/models.py` | `CardAudioUpload` model for independent per-accent uploads |
| `cards/migrations/0005_cardaudioupload.py` | Migration for the per-accent upload table |
| `templates/cards/_audio_upload.html` | Separate US / UK / DE forms per card side |
| `templates/cards/list.html` | “Download online pronunciations” button + accent forms |
| `templates/cards/create.html` | Per-accent upload inputs while creating a card |
| `make_offline_bundle.sh` | Builds `wheels/` for a no-internet installation |

### 14.3 `CardAudioUpload` model

| Field | Type | Description |
|---|---|---|
| `card` | FK to `Card` | Card that owns the file |
| `side` | `front` / `back` | Card side |
| `accent` | `us` / `uk` / `de` | Accent of the file |
| `audio` | FileField | File under `media/pronunciation/custom/` |
| `created_at` | DateTime | Upload time |

The `(card, side, accent)` unique constraint keeps one active file per accent.
When a file is replaced, the old one is deleted from disk only when no other
card or row references it. Reversed cards receive a mirrored row with the same
file name, so audio follows the text when a card is reversed.

`Card._audio_urls(side)` first adds the automatic audio for each accent, then
lets the user's upload for that accent override it; the legacy `custom` key is
kept for old uploads.

### 14.4 Batch download button

- URL: `POST /pronunciation/fetch/`, name `cards:fetch_pronunciations`.
- The button appears on **All Cards**, **Boxes** and box detail pages.
- Only cards whose audio is not under `pronunciation/online/` or whose
  phonetics are missing are processed.
- To avoid request timeouts, one click processes at most
  `PRONUNCIATION_FETCH_BATCH` cards (default 8) and stops after
  `PRONUNCIATION_FETCH_SECONDS` (default 20) on a slow connection. Click again
  for the rest.
- If the internet is unavailable, the user sees a warning and offline
  pronunciation / manual upload remain available.

### 14.5 Management commands

```bash
# Internet first, then espeak for whatever remains
./venv/bin/python manage.py generate_pronunciations

# Local engine only (no outbound requests)
./venv/bin/python manage.py generate_pronunciations --offline

# Download online recordings only, for incomplete cards
./venv/bin/python manage.py fetch_online_pronunciations

# Limit to one box/language or a maximum number of cards
./venv/bin/python manage.py fetch_online_pronunciations --box 2 --language en --limit 20
```

### 14.6 `.env` settings

```ini
PRONUNCIATION_ONLINE=1          # 0 = strictly offline
PRONUNCIATION_ONLINE_TIMEOUT=4  # seconds per HTTP request
PRONUNCIATION_FETCH_BATCH=8     # cards per click of the batch button
PRONUNCIATION_FETCH_SECONDS=20  # wall-clock budget per click
```

`PRONUNCIATION_ONLINE=0` sends no outbound requests; `espeak-ng` and manual
upload still work. The values are read in `leitner/settings.py`; real
environment variables take precedence over `.env`.

### 14.7 Installation and updates

Normal install:

```bash
./install.sh
```

Install with strictly offline pronunciation:

```bash
PRONUNCIATION_ONLINE=0 ./install.sh
```

Install without internet (Python packages from `wheels/`):

```bash
# On a connected machine:
./make_offline_bundle.sh
# Copy the whole project (including wheels/) to the offline server, then:
OFFLINE=1 ./install.sh
```

`OFFLINE=1` sets `SKIP_OS_DEPS=1` automatically and runs `pip` with
`--no-index --find-links wheels`. Install the `espeak-ng` OS package from the
Ubuntu installation media on the offline server; it cannot be installed from
PyPI.

After `migrate`/`collectstatic`, `install.sh` first runs
`fetch_online_pronunciations --limit $ONLINE_FETCH_LIMIT` (default 50, when the
internet and the setting allow it) to keep installation quick, then
`generate_pronunciations --offline` to fill the remaining gaps. The in-app
button or the full command can download the rest later.

Manual update of an existing installation:

```bash
./stop.sh
./venv/bin/python manage.py migrate
./venv/bin/python manage.py collectstatic --noinput --clear
./venv/bin/python manage.py fetch_online_pronunciations   # optional
./venv/bin/python manage.py generate_pronunciations --offline
./start.sh
```

### 14.8 Notes and limitations

- The free services (dictionaryapi.dev and Wiktionary) may not have audio for
  every word or every accent; espeak or a manual upload fills the gap.
- Wikimedia has API rate limits. The internal cache and small batch size exist
  for that reason. If you see a rate-limit message, wait a few minutes and
  click again.
- Downloaded Wikimedia files keep their own licence (usually CC BY-SA); check
  the source/licence before public redistribution.
- Back up `media/pronunciation/online/` and `media/pronunciation/custom/`.
  Files under `generated/` can be recreated.

---

## 15. Updates 4-7: card editing, word search, guide audio, compact manage table

This section documents the four latest user-facing changes. No new database
migration is required; the card fields stay the same.

### 15.1 Edit card content everywhere

- **During review:** the study overlay (`static/js/study.js`) now has a ✏️
  button above the card. It opens a modal with question/answer textareas and a
  language selector. Saving posts JSON to the endpoint below, then re-renders
  the same card with the new text and pronunciation.
- **All Cards:** each card has an inline `<details>` edit form (front, back,
  language).
- **`/manage/`:** every row's actions cell contains an "Edit card" form in
  addition to the move-to-compartment form. The other columns are unchanged.
- **Endpoint:** `POST /card/<id>/edit/`, URL name `cards:edit`.
  - Normal form: `front`, `back`, `language`, `next`.
  - JSON: `{"front": "...", "back": "...", "language": "en"}` with
    `Content-Type: application/json`; response `{"ok": true, "card": {...}}`.
  - Permission: card owner or superuser; everyone else gets 403/redirect.
  - If one side's text changed, only that side's phonetics/audio are cleared
    and regenerated with `apply_pronunciation`. A language change refreshes
    both sides.
  - If the card has a reversed twin (`parent`/`reverses`), its text and
    language are mirrored and its pronunciation regenerated
    (`_mirror_edited_text`).
- Card serialization is shared through `_card_payload` by the review API and
  the edit response.

### 15.2 Word search/filter on the cards page

- `card_list` reads a `q` parameter and filters both `front` and `back` with
  `icontains`; the `?box=` filter stays active at the same time.
- The search form sits next to the box filter in `list.html` and includes a
  "Clear search" link back to the same box. The value reaches the template as
  `query`.
- `/manage/` supports the same `q` and combines it with `?lb=` in
  `admin_panel`.
- Filtering happens in the database (not just the JS table filter), so it can
  find any card for editing, testing or deletion quickly.

### 15.3 German articles: pronounce only the word

- New file `cards/text_utils.py` with `pronunciation_text(text, language)`.
  For `de` it removes only a **leading** article:
  `der/die/das/den/dem/des`, `ein/eine/einen/einem/einer/eines` and
  `kein/keine/...`.
  Examples: `der Hund` → `Hund`, `Die Katze` → `Katze`, `ein Haus` → `Haus`.
- The stored card text is untouched; only the pronunciation engine's input
  changes. Users can keep the article next to the word and still get correct
  phonetics/audio.
- `get_ipa` and `synthesize` in `pronunciation.py`, and `_word` in
  `online_pronunciation.py`, all use the helper.
- New management command `fix_german_articles` finds old German cards stored
  with an article, clears the affected side and regenerates it. `install.sh`
  runs it automatically.

```bash
./venv/bin/python manage.py fix_german_articles
./venv/bin/python manage.py fix_german_articles --offline --box 3
```

### 15.4 Audio for guide examples on `/pronunciation/`

- Every example word in the English vowel/consonant tables and the German
  sounds table now has a play icon: **US + UK** for English and **DE** for
  German. The example words inside the American-vs-British and
  syllables/stress sections get compact speaker icons too (including the
  `REcord` / `reCORD` stress pair, both pronounced as *record*).
- The `guide_audio` and `guide_audio_compact` template filters in
  `cards/templatetags/i18n_extras.py` render those buttons. A multi-word
  example such as `Buch, ich` gets a separate button for each word.
- Each button points at:
  `/pronunciation/word/<language>/<accent>/<word>/`
  (URL name `cards:pronunciation_word_audio`). The view validates the
  language/accent and serves the file through the existing safe
  `pronunciation_audio` helper.
- Caching lives in `cards/guide_audio.py`:
  1. reuse an already generated/online file;
  2. otherwise, when online pronunciation is enabled, download the human
     recording with the same `fetch_online` logic;
  3. finally generate an offline WAV with `espeak-ng`.
  Files live under `media/pronunciation/{online,generated}/`, so later plays
  work without internet.
- New command `generate_guide_audio` prepares all words in `GUIDE_EXAMPLES`.
  `--budget` limits the online attempt (default 90 seconds); the rest is
  filled offline. `--offline` makes no external requests.

```bash
./venv/bin/python manage.py generate_guide_audio
./venv/bin/python manage.py generate_guide_audio --offline
./venv/bin/python manage.py generate_guide_audio --budget 30
```

- `install.sh` runs this after card pronunciation; with `OFFLINE=1` or
  `PRONUNCIATION_ONLINE=0` it runs offline only.

### 15.5 `/manage/` shows only the requested columns

The `/manage/` card table no longer renders phonetic chips or play buttons.
Its columns are exactly:

1. Question (`front_short`)
2. Answer (`back_short`)
3. Owner (`owner`)
4. Leitner box (`leitner_box_col`)
5. Compartment (`box_col`)
6. Due date (`due_at`)
7. Mastery date (`mastered_at`)
8. Status (`status`)
9. Actions (`actions`: edit text + move compartment)

This keeps the table compact and fast. Use All Cards when you need the
pronunciation or upload controls.

### 15.6 New/changed files and upgrade

| File | Purpose |
|---|---|
| `cards/text_utils.py` | Strips a leading German article for pronunciation |
| `cards/guide_audio.py` | Cache/generation for guide example audio |
| `cards/management/commands/generate_guide_audio.py` | Batch preparation of guide audio |
| `cards/management/commands/fix_german_articles.py` | Regenerate old German cards with articles |
| `cards/views.py` | `card_edit`, `pronunciation_word_audio`, `q` search, `_card_payload` |
| `cards/urls.py` | `/card/<id>/edit/` and `/pronunciation/word/...` |
| `cards/templatetags/i18n_extras.py` | `guide_audio` + `guide_audio_compact` filters |
| `templates/cards/list.html` | Search + inline edit form |
| `templates/cards/admin_panel.html` | Search + edit + pronunciation removed |
| `templates/cards/pronunciation_guide.html` | Play buttons next to examples |
| `static/js/study.js` | Edit button and modal in the review overlay |
| `static/css/main.css` | Search, inline edit and guide-example styles |
| `cards/translations.py` / `templates/base.html` | fa/en edit and search strings |

Upgrade an existing install:

```bash
./stop.sh
./venv/bin/python manage.py migrate
./venv/bin/python manage.py collectstatic --noinput --clear
./venv/bin/python manage.py fix_german_articles
./venv/bin/python manage.py generate_guide_audio --offline
./start.sh
```

If `espeak-ng` is missing, guide buttons try the internet on first click and
remain silent without a connection; the rest of the app is unaffected.

---

## 16. Update 8: automatic pronunciation for an entered English word

### 16.1 Live preview while typing

The **New card** form now downloads and shows pronunciation before the card is
saved. `static/js/word-preview.js` watches the question and answer fields and,
after an 800 ms pause, asks the server for the word's pronunciation:

- the field must contain Latin letters and the selected language must be
  English or German (Persian fields are ignored);
- the preview shows IPA chips for **US + UK** (or **DE**), the 🎵 intonation
  indicator and play buttons for each downloaded accent;
- a short status line tells whether the result came **online** (human
  recording) or **offline** (`espeak-ng`);
- changing the language or the text hides the stale preview and fetches the new
  word;
- words shorter than 2 characters or longer than 80 characters are skipped.

Saving the card still runs `apply_pronunciation`, which reuses the files the
preview already downloaded, so nothing is fetched twice. Editing a card
regenerates pronunciation for the changed side in the same way.

### 16.2 Lookup API

```text
GET /pronunciation/lookup/?word=hello&language=en
URL name: cards:api_word_pronunciation   (login required)
```

Example response:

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

- `word` is normalised first; a leading German article is removed, so
  `der Hund` is looked up as `Hund`.
- `audio` values are ready-to-play URLs served by Django from `MEDIA_ROOT`.
  They work on a LAN without internet once the file exists.
- `source` is `online`, `offline` or `none`; `intonation` is true whenever
  phonetics are available (the app's intonation indicator).
- The endpoint never raises on network errors: it simply falls back to the
  offline engine and returns `source: "none"` when neither works.
- It is protected by `@login_required` and capped at 80 characters.

The response is built by
`cards/word_lookup.py:lookup_word_pronunciation()`, which shares the same
pipeline as `apply_pronunciation`:

1. reuse an already downloaded/generated file;
2. download human IPA + US/UK (or DE) audio when online is enabled;
3. fill whatever is missing with the local `espeak-ng` engine.

### 16.3 Offline behaviour

No new dependency or migration is required. With `PRONUNCIATION_ONLINE=1` the
lookup tries the free dictionary projects first; the server needs outbound
HTTPS access to `api.dictionaryapi.dev`, `en.wiktionary.org`,
`de.wiktionary.org`, `commons.wikimedia.org` and `upload.wikimedia.org`. With
`PRONUNCIATION_ONLINE=0` it makes no network request at all and uses
`espeak-ng`. Everything it downloads is stored under
`media/pronunciation/online/` (human) or `media/pronunciation/generated/`
(espeak), so later previews and card playback work offline. The installer
pre-caches existing cards and the `/pronunciation/` guide examples; new words
are cached automatically when typed/saved.

### 16.4 New/changed files

| File | Purpose |
|---|---|
| `cards/word_lookup.py` | Online-first (then offline) lookup for one word |
| `cards/views.py` | `api_word_pronunciation` JSON view |
| `cards/urls.py` | `/pronunciation/lookup/` (`cards:api_word_pronunciation`) |
| `cards/translations.py` | fa/en strings for the preview and status line |
| `templates/cards/create.html` | Input ids, preview boxes, script include |
| `templates/cards/_word_preview.html` | Reusable preview markup |
| `static/js/word-preview.js` | Debounced live lookup and rendering |
| `static/css/main.css` | Preview panel styles |
| `install.sh`, `.env.example` | Document automatic download while typing |

### 16.5 Upgrade

No database change. On an existing install:

```bash
./stop.sh
./venv/bin/python manage.py migrate
./venv/bin/python manage.py collectstatic --noinput --clear
./venv/bin/python manage.py generate_pronunciations --offline
./venv/bin/python manage.py generate_guide_audio --offline
./start.sh
```

The first two pronunciation commands only fill older cards/guide examples; new
words are handled automatically. Tests: `./venv/bin/python manage.py test cards`
(29 tests).

---

## 17. Update 9: automatic language by IP, PWA and safe `update.sh`

### 17.1 Automatic language selection

When a visitor opens the application:

- an **Iranian IP** (`country == "IR"`) switches the UI to **Persian (`fa`)**
  and `dir="rtl"`;
- an IP from **any other country** switches the UI to **English (`en`)** and
  `dir="ltr"`.

Implementation (`cards/geo.py`, `cards/middleware.py`,
`cards/language_utils.py`):

1. `LanguageCookieMiddleware` keeps the legacy `lang` cookie and Django's
   `django_language` cookie in sync.
2. `IPLanguageMiddleware` runs **before** `LocaleMiddleware` so the language it
   writes is active for templates, messages and JSON APIs of the same request.
   It sets `request.COOKIES[LANGUAGE_COOKIE_NAME]` and `request.COOKIES['lang']`
   and also writes both persistent cookies on the response.
3. Country resolution order:
   - Cloudflare/reverse-proxy headers: `CF-IPCountry`, `X-Country-Code`,
     `X-GeoIP-Country-Code`, `X-GeoIP-Country` (no server network request);
   - the visitor's public IP from `CF-Connecting-IP`, `X-Real-IP`,
     `X-Forwarded-For` or `REMOTE_ADDR`, looked up via
     `GEOIP_COUNTRY_URL` (default `https://ipwho.is/{ip}`, returns JSON
     `country_code` or a bare two-letter code).
4. Lookups are cached with Django's cache backend (`GEOIP_CACHE_SECONDS`,
   default 7 days). Failures are cached as empty for
   `GEOIP_FAILURE_CACHE_SECONDS` (default 1 hour) so an offline server does not
   slow every request. Local/private IPs are never looked up and simply keep
   the normal Django negotiation (`Accept-Language` / default `fa-ir`).
5. **Manual override:** clicking the topbar language switch calls
   `cards:set_lang` which sets `lang_manual=1` together with both language
   cookies. While `lang_manual` exists, IP detection is skipped and the user's
   choice wins. `/lang/set/?lang=auto&next=/` deletes the override and both
   language cookies so the next request is detected from the IP again.

Settings in `.env` / `settings.py`:

| Variable | Default | Meaning |
|---|---|---|
| `AUTO_LANGUAGE_BY_IP` | `1` | Enable IP-based language selection |
| `GEOIP_COUNTRY_URL` | `https://ipwho.is/{ip}` | HTTPS lookup endpoint with `{ip}` placeholder |
| `GEOIP_TIMEOUT` | `2` | Seconds per lookup (clamped 0.5–10) |
| `GEOIP_CACHE_SECONDS` | `604800` | Successful lookup TTL |
| `GEOIP_FAILURE_CACHE_SECONDS` | `3600` | Failed lookup TTL |
| `GEOIP_TRUST_PROXY_HEADERS` | `1` | Read real IP from proxy headers |

### 17.2 PWA / mobile support

- `GET /manifest.webmanifest` (`cards:manifest`, public): returns
  `application/manifest+json` with `name`, `short_name`, localized
  `lang`/`dir` (Persian RTL or English LTR), `display: standalone`, `scope: /`,
  app icons and shortcuts for boxes/new card/all cards/pronunciation guide.
- `GET /sw.js` (`cards:service_worker`, public): serves
  `static/js/sw.js` from the **root** with `Service-Worker-Allowed: /`,
  `Content-Type: application/javascript` and `Cache-Control: no-cache`.
- `static/js/sw.js`: precaches local CSS/JS/icons/offline page; navigations are
  network-first with `/static/offline.html` fallback; `/static/*` is
  stale-while-revalidate; `/media/pronunciation/*` audio is cached on demand
  (trimmed to 200 entries); authenticated HTML is **never** cached.
- `templates/_pwa_head.html` is included by `base.html` and `cards/login.html`
  and adds the manifest link, `theme-color`, `apple-mobile-web-app-*` meta and
  apple touch icon. `static/js/pwa.js` registers the service worker and drives
  the install button (`beforeinstallprompt`; iOS Safari shows an
  Add-to-Home-Screen hint).
- `static/icons/` contains 192/512/maskable/apple-touch/favicon PNGs.
- Mobile CSS (end of `static/css/main.css`) adds safe-area padding, compact
  topbar/nav, 2-column stats, single-column cards, full-width forms and
  on-screen study-overlay buttons. Installability requires HTTPS or
  `localhost` (browser rule); plain HTTP still works as a responsive site.

No model or migration changes are needed for the language/PWA update.

### 17.3 Safe updater: `update.sh`

`./update.sh` updates an existing install from GitHub without harming data:

1. validates/initializes git (`REPO_URL` default
   `https://github.com/HadiJad/leitner.git`), fetches `origin main`
   (overridable with `REMOTE` / `UPDATE_BRANCH`) **before** stopping the app;
2. if the fetch fails, exits and leaves the running app untouched;
3. saves uncommitted tracked-file changes as `backups/local-changes.*.patch`;
4. stops Gunicorn, backs up `db.sqlite3`, `.env` and `.secret_key` into
   `backups/`; `BACKUP_MEDIA=1` additionally archives `media/`;
5. resets tracked files to the fetched commit (ignored `db.sqlite3`,
   `media/`, `logs/`, `.env`, `.secret_key`, `backups/` are untouched);
6. runs `install.sh` with `SKIP_OS_DEPS=1` and `SKIP_PRONUNCIATION=1` by
   default (override to `0` when needed), which validates the venv, installs
   requirements, runs checks/migrations/compilemessages/collectstatic, checks
   the default admin and restarts + health-checks the service
   (`AUTO_START=0` skips start).

Useful options: `UPDATE_BRANCH`, `REPO_URL`, `BACKUP_MEDIA=1`,
`AUTO_START=0`, `SKIP_OS_DEPS=0`, `SKIP_PRONUNCIATION=0`.

### 17.4 New/changed files and tests

| File | Purpose |
|---|---|
| `cards/geo.py` | Header/public-IP country resolution with caching |
| `cards/language_utils.py` | Shared language cookie helpers + manual override |
| `cards/middleware.py` | `IPLanguageMiddleware` before `LocaleMiddleware` |
| `cards/views.py` | `pwa_manifest`, `service_worker`; `set_lang` manual/auto modes |
| `cards/urls.py` | `/manifest.webmanifest`, `/sw.js` |
| `cards/translations.py` | Install/PWA/description strings (fa/en) |
| `leitner/settings.py` | Middleware entry + `AUTO_LANGUAGE_BY_IP` / `GEOIP_*` |
| `templates/_pwa_head.html`, `base.html`, `cards/login.html` | PWA meta/scripts/install button |
| `static/js/pwa.js`, `static/js/sw.js`, `static/offline.html` | PWA runtime |
| `static/icons/*`, `static/css/main.css`, `static/js/theme.js` | Icons, mobile CSS, theme-color |
| `.env.example`, `.gitignore`, `README.md`, `DOCS_*.md` | Config and documentation |
| `update.sh` | Safe in-place updater |
| `cards/tests.py` | `GeoIPTests`, `IPLanguageMiddlewareTests`, `PWATests` |

Run the suite with `./venv/bin/python manage.py test cards` (48 tests).
