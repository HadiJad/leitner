# Leitner Box

A small multi-user Leitner-box flashcard application built with Django. Every
user owns any number of independent Leitner boxes (one per learning goal),
each with its own five compartments and its own review schedule. It stores
cards in SQLite, uses Django admin for accounts, and serves the application
with Gunicorn + WhiteNoise. The UI supports Persian and English (fa/en) with
RTL/LTR layouts — including every button, message and pop-up alert. English
and German cards get IPA phonetics and pronunciation audio: human recordings
are downloaded from free dictionary projects when the internet is available,
then the fully offline `espeak-ng` engine fills anything that is missing.
Every accent can also be uploaded manually (US and UK separately for English,
DE for German), so the app keeps working on a LAN without internet.

The interface language is also detected automatically from the visitor's IP
country: Iranian IPs get Persian (`fa`) and every other country gets English
(`en`); a manual switch in the topbar overrides this for that browser. The UI
is installable as a **PWA** on Android/iOS/desktop (web app manifest, icons,
root-scoped service worker, offline page and a mobile-friendly layout).
`update.sh` safely pulls the latest code from GitHub and re-runs the idempotent
installer while keeping `db.sqlite3`, `media/`, `.env` and `.secret_key`.

Developer documentation: see `DOCS_FA.md` (Persian) and `DOCS_EN.md`
(English) for a complete map of the codebase and how to extend it.

## Server requirements

- Ubuntu 22.04 or 24.04 LTS (other Debian-based systems should work)
- Python 3.10-3.12 recommended (`python3`, `python3-venv`, `python3-pip`)
- `curl` and GNU `gettext` (`msgfmt`)
- `espeak-ng` for free offline phonetics and pronunciation audio (installed
  automatically by `install.sh`; the app, online pronunciation and manual
  audio upload still work without it)
- About 512 MB RAM and 1 CPU
- TCP port `8003` open (or change `PORT` in `.env`)

`install.sh` installs missing Ubuntu packages with `sudo` automatically.

## Fresh install

```bash
# Put the project on the server (or clone it from GitHub), then:
git clone https://github.com/HadiJad/leitner.git leitner
cd leitner
./install.sh
```

To update an existing clone later, simply run:

```bash
./update.sh
```

The installer (idempotent — safe to re-run):

1. installs missing OS packages (including `espeak-ng` for offline pronunciation),
2. validates `venv/` and rebuilds it when it is missing or was created with a
   different Python version (portable tarballs between servers),
3. installs `requirements.txt`,
4. creates `.env` and `.secret_key`,
5. creates `media/pronunciation/{generated,custom,online}`,
6. runs Django checks and database migrations,
7. compiles Persian translations and clears/recollects static files,
8. tries online human recordings + IPA first (bounded by
   `ONLINE_FETCH_LIMIT`, default 50, so installation stays quick), then
   generates offline phonetics/audio for every remaining English/German card
   (skip with `SKIP_PRONUNCIATION=1`, force offline with
   `PRONUNCIATION_ONLINE=0`); refreshes German cards that start with an article
   so only the word itself is transcribed/played; finally prepares audio for
   every example word on `/pronunciation/` (US/UK for English, DE for German).
   Afterwards, new English words download their IPA + US/UK audio
   automatically while the user types and when the card is saved,
9. **guarantees a default admin account** — if the username does not exist it
   creates `admin` / `admin+123` (override with `ADMIN_USER` / `ADMIN_PASS`)
   and prints the credentials. Existing accounts are never overwritten,
10. starts the app and health-checks `GET /login/` (skip with `AUTO_START=0`).

```bash
REBUILD_VENV=1 ./install.sh              # force a fresh virtualenv
PRONUNCIATION_ONLINE=0 ./install.sh      # strictly offline pronunciation
ADMIN_USER=me ADMIN_PASS=secret ./install.sh   # custom default admin
```

### Fully offline install

On a machine with internet access, download the Python wheels:

```bash
./make_offline_bundle.sh
```

Copy the whole project (including `wheels/`) to the offline server. Install
`espeak-ng` from the Ubuntu installation media if it is not already present,
then run:

```bash
OFFLINE=1 ./install.sh
```

`OFFLINE=1` skips `apt-get` and `pip` network access, uses `./wheels`, and
disables online pronunciation during installation. The application itself
still serves everything from the local disk and works on a LAN without
internet.

After install:

- Site: `http://<server-ip>:8003/login/`
- Django admin: `http://<server-ip>:8003/admin/`
- Box manager (staff users): `http://<server-ip>:8003/manage/` — full access
  to every user's boxes and cards

Users are created by an administrator at `/admin/auth/user/add/`. Tick
`Staff status` for users who should access `/manage/`.

## Features

- One Leitner box per learning goal: create, rename, delete (with a
  confirmation dialog; deleting a box deletes all its cards).
- Per-box review intervals for compartments 1-5, defaulting to the standard
  Leitner schedule (now / 3 / 7 / 14 / 30 days). Changing an interval
  immediately recalculates the next-review date of every card currently in
  that compartment of that box.
- Review pop-ups right after login: every box compartment due today is shown
  as a toast for 5 seconds, in the user's language.
- **Edit card content everywhere:** the study overlay has a pencil button,
  and both **All Cards** and **/manage/** include inline edit forms. Saving a
  change regenerates the pronunciation for the edited side and keeps a
  reversed twin in sync.
- **Word search on All Cards:** search the question and answer text together
  with the box filter, so a specific word can be found, edited, tested or
  deleted quickly. The `/manage/` card table has the same search field.
- The classic study overlay (flying cards, ✓/✗) is scoped to the selected
  box; the staff panel can study all cards ignoring schedules.
- **Online-first pronunciation:** while you type an English or German word in
  the **New card** form, a live preview fetches its IPA (US + UK for English,
  DE for German), the intonation indicator and both American/British human
  recordings, and stores them on this server. Saving the card reuses the same
  files. Editing a card refreshes the changed side in the same way. The app
  first tries free dictionary projects (dictionaryapi.dev and
  Wiktionary/Wikimedia Commons); if the internet is unavailable it generates
  phonetics and a WAV file locally with `espeak-ng`; if audio synthesis fails
  it still keeps the phonetics. Downloaded files keep playing offline.
  German cards may be written with their article (`der Hund`, `die Katze`,
  `ein Haus`); the article stays in the card text but is ignored for the
  phonetics and audio, so only the word itself is downloaded/pronounced.
- **One-click batch download:** the **All Cards**, box and dashboard pages
  have a “Download online pronunciations” button. It processes a small batch
  of cards that still lack an internet recording and can be clicked again for
  the rest.
- **Automatic language by IP:** opening the site from an Iranian IP switches
  the UI to Persian; any other country switches it to English. Cloudflare /
  reverse-proxy country headers are used when present, otherwise a cached
  HTTPS lookup resolves the visitor IP (see `AUTO_LANGUAGE_BY_IP` and
  `GEOIP_*` below). A manual language switch is remembered in the browser and
  disables automatic detection; visit `/lang/set/?lang=auto&next=/` to remove
  the override.
- **PWA / mobile:** `/manifest.webmanifest` (language-aware, RTL/LTR), local
  PNG icons, `/sw.js` root-scoped service worker (offline page, cached static
  assets and cached pronunciation audio), install button, iOS Add-to-Home-Screen
  hint, safe-area support and responsive mobile CSS. Installability requires
  HTTPS (or `localhost`) as required by browsers; over plain HTTP the UI still
  works but the browser will not enable the service worker/install prompt.
- **One-click safe update:** `./update.sh` fetches the latest `main` from
  GitHub, saves local changes as a patch, backs up the database and then runs
  `install.sh` without touching `db.sqlite3`, `media/`, `.env` or
  `.secret_key`.
- **Different manual uploads:** every card side on the **All Cards** page has
  independent US, UK and DE upload / replace / remove controls. English cards
  can therefore have different American and British files, while German cards
  have one German file. This works even when neither the internet nor
  `espeak-ng` is available.
- **Pronunciation guide:** `/pronunciation/` teaches IPA, vowels, consonants,
  American vs British differences, German sounds, syllables, stress, sentence
  intonation and a practice routine, in Persian or English depending on the
  active language. Every example word now has a play icon (US + UK for
  English, DE for German). The installer pre-caches human recordings when the
  internet is available and fills the rest with `espeak-ng`; later clicks also
  try the internet first and then keep the file locally.
- **The `/manage/` card table stays compact:** it shows only Question, Answer,
  Owner, Leitner box, compartment, due date, mastery date, status and the
  actions column (edit / move). Pronunciation chips and audio controls are
  deliberately not rendered there; edit the card in All Cards if you need the
  audio tools.

## Pronunciation

Set a card's language to English (`en`) or German (`de`) and save it. For
each side written in that language the app fills:

- `front_phonetic` / `back_phonetic` — IPA transcriptions keyed by accent
  (`us`, `uk` for English; `de` for German);
- `front_audio` / `back_audio` — paths relative to `MEDIA_ROOT`. Online
  recordings live under `media/pronunciation/online/`; generated WAV files
  under `media/pronunciation/generated/`.

**Order of preference**

1. Human recording + IPA from the internet (dictionaryapi.dev for English
   phonetics, English/German Wiktionary for audio, Wikimedia Commons for the
   media files).
2. Local `espeak-ng` IPA + WAV.
3. IPA only when audio synthesis is not possible.
4. Manual upload per accent (US, UK, DE) on the **All Cards** page.

Only the card side that contains Latin text in the chosen language receives
pronunciation; the Persian translation stays clean. German cards keep their
article in the text, but the article is ignored for IPA/audio: `der Hund`
gets the pronunciation of `Hund`, `die Katze` of `Katze`, and `ein Haus` of
`Haus`. Audio is served by Django from `/pronunciation/audio/<path>`, so it
plays on a LAN with no internet after it has been downloaded or generated.

To use the online downloads, the server must be able to reach
`api.dictionaryapi.dev`, `en.wiktionary.org`, `de.wiktionary.org`,
`commons.wikimedia.org` and `upload.wikimedia.org` over HTTPS. If outbound
access is blocked, set `PRONUNCIATION_ONLINE=0`; the app then uses
`espeak-ng` only and everything still works.

**Live preview while typing.** The New-card form calls
`/pronunciation/lookup/?word=<word>&language=en|de` (URL name
`cards:api_word_pronunciation`) after a short pause. The response contains
`phonetic` (keyed `us`/`uk`/`de`), `audio` (ready-to-play local URLs), an
`intonation` flag and a `source` (`online`, `offline` or `none`). The preview
updates for the question and answer fields separately and disappears when the
selected language is Persian or the text has no Latin word. The endpoint is
login-protected and uses exactly the same downloader/cache as saving a card,
so the word is never downloaded twice. With `PRONUNCIATION_ONLINE=0` it works
completely offline and returns `espeak-ng` results (or `source: none` when the
engine is not installed).

The guide page at `/pronunciation/` uses
`/pronunciation/word/<language>/<accent>/<word>/` for its example play
buttons. Each click reuses a cached file, otherwise it tries a human online
recording and finally the offline `espeak-ng` voice.

Useful commands:

```bash
# Try the internet first, then generate offline for whatever is missing
./venv/bin/python manage.py generate_pronunciations

# Only the local espeak-ng engine (fully offline)
./venv/bin/python manage.py generate_pronunciations --offline

# Download online recordings only, for cards that still lack one
./venv/bin/python manage.py fetch_online_pronunciations

# Rebuild everything (useful after changing the voice)
./venv/bin/python manage.py generate_pronunciations --force

# Only one box or language
./venv/bin/python manage.py generate_pronunciations --box 2 --language en

# Refresh German cards written with der/die/das/ein/... (article ignored)
./venv/bin/python manage.py fix_german_articles

# Prepare the example words of /pronunciation/ (online budget 90s, then offline)
./venv/bin/python manage.py generate_guide_audio
./venv/bin/python manage.py generate_guide_audio --offline
```

The in-app button is the same operation as
`fetch_online_pronunciations`, limited to `PRONUNCIATION_FETCH_BATCH` cards per
click so the request stays responsive.

If the internet and `espeak-ng` are both unavailable, cards are still created
normally and every card side offers separate US/UK/DE manual upload controls.
The pronunciation guide is available at
`http://<server-ip>:8003/pronunciation/`.

## Configuration

`install.sh` creates `.env` from `.env.example`. Edit it and restart:

```ini
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,*
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:8003,http://127.0.0.1:8003
HOST=0.0.0.0
PORT=8003
WORKERS=3
PRONUNCIATION_ONLINE=1
PRONUNCIATION_ONLINE_TIMEOUT=4
PRONUNCIATION_FETCH_BATCH=8
PRONUNCIATION_FETCH_SECONDS=20
# Automatic UI language by IP country (IR -> fa, other countries -> en)
AUTO_LANGUAGE_BY_IP=1
GEOIP_COUNTRY_URL=https://ipwho.is/{ip}
GEOIP_TIMEOUT=2
GEOIP_CACHE_SECONDS=604800
GEOIP_FAILURE_CACHE_SECONDS=3600
GEOIP_TRUST_PROXY_HEADERS=1
```

- `DJANGO_ALLOWED_HOSTS` — comma-separated host names. Keep `*` only if the
  server is not behind a trusted reverse proxy.
- `DJANGO_CSRF_TRUSTED_ORIGINS` — add the public scheme and domain when using
  a domain or HTTPS proxy, for example `https://leitner.example.com`.
- `PORT` / `WORKERS` — Gunicorn bind port and worker count.
- `DJANGO_DEBUG=0` in production.
- `PRONUNCIATION_ONLINE` — `1` tries human internet recordings first for new /
  edited words and the batch button; `0` disables all outbound pronunciation
  requests for a strictly offline server.
- `PRONUNCIATION_ONLINE_TIMEOUT` — seconds per HTTP request (keep it small so
  typing previews, card creation and the batch button stay responsive).
- `PRONUNCIATION_FETCH_BATCH` — cards processed by one click of the download
  button.
- `PRONUNCIATION_FETCH_SECONDS` — wall-clock budget for one click; the button
  stops early on a slow connection so the request never hits the Gunicorn
  timeout.
- `AUTO_LANGUAGE_BY_IP=1` — enable automatic language selection by IP country
  (Iran -> Persian, everywhere else -> English). Set to `0` to use only the
  normal cookie / `Accept-Language` behaviour.
- `GEOIP_COUNTRY_URL` — HTTPS endpoint with an `{ip}` placeholder returning a
  JSON `country_code` (or a bare two-letter code). Default
  `https://ipwho.is/{ip}`. Cloudflare's `CF-IPCountry` and reverse-proxy
  `X-Country-Code` / `X-GeoIP-Country` headers are used first and need no
  internet request on the server.
- `GEOIP_TIMEOUT`, `GEOIP_CACHE_SECONDS`, `GEOIP_FAILURE_CACHE_SECONDS` —
  lookup timeout and cache lifetimes. `GEOIP_TRUST_PROXY_HEADERS=1` reads the
  client IP from `X-Forwarded-For` / `X-Real-IP` / `CF-Connecting-IP`.

The secret key is stored in `.secret_key` (mode `600`) and is generated on
first install. Back it up together with the database.

## PWA on mobile

The site is installable as a Progressive Web App:

- `GET /manifest.webmanifest` returns a language-aware manifest (RTL Persian
  or LTR English) with 192/512/maskable icons.
- `GET /sw.js` serves the service worker from the root with
  `Service-Worker-Allowed: /`. It precaches the local CSS/JS/icon assets,
  answers navigations from the network and falls back to
  `/static/offline.html` when offline, and caches pronunciation audio on
  first play (up to 200 files).
- The topbar install button appears when the browser fires
  `beforeinstallprompt`; on iOS Safari it explains Share -> Add to Home Screen.
- Authenticated HTML pages are never stored in the browser cache, so a shared
  device cannot leak another user's cards.

PWA installation/service workers require **HTTPS** (or `http://localhost`).
For a public domain put the app behind an HTTPS reverse proxy (for example
Caddy), then set the public origin in `.env`:

```ini
DJANGO_CSRF_TRUSTED_ORIGINS=https://leitner.example.com
DJANGO_ALLOWED_HOSTS=leitner.example.com,localhost,127.0.0.1
```

## Service commands

```bash
./start.sh      # start Gunicorn in the background
./stop.sh       # stop it
./restart.sh    # stop + start
./status.sh     # process status + local HTTP check
```

Logs are written to `logs/access.log` and `logs/error.log`.

## Upgrade an existing install (safe updater)

Run `update.sh` from the project directory on the server:

```bash
./update.sh
```

It is safe for live data:

1. fetches the latest `main` from `origin` (GitHub) **before** stopping the app;
2. stops Gunicorn only after the download succeeded;
3. saves any local changes to tracked source files to a timestamped patch in
   `backups/`;
4. backs up `db.sqlite3` (and `.env` / `.secret_key`) to `backups/`; set
   `BACKUP_MEDIA=1` to also archive `media/`;
5. resets only tracked source files to the remote commit — `db.sqlite3`,
   `media/`, `logs/`, `.env`, `.secret_key` and `backups/` are git-ignored and
   stay untouched;
6. runs `install.sh` (venv validation, requirements, migrations,
   `collectstatic --clear`, default-admin check, health check and restart).

Options: `UPDATE_BRANCH=main`, `AUTO_START=0`, `SKIP_OS_DEPS=0`,
`SKIP_PRONUNCIATION=0`, `BACKUP_MEDIA=1`, `REPO_URL=...`. If the directory is
not a git checkout yet, `update.sh` initializes it against
`https://github.com/HadiJad/leitner.git` first.

Manual equivalent (not recommended):

```bash
git pull                 # or copy the new files over
sudo apt install espeak-ng
./stop.sh
source venv/bin/activate
pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py collectstatic --noinput --clear
python manage.py fetch_online_pronunciations
python manage.py generate_pronunciations --offline
python manage.py fix_german_articles
python manage.py generate_guide_audio --offline
deactivate
./start.sh
```

Back up `db.sqlite3` **and** `media/` before upgrading. Clearing
`staticfiles/` with `--clear` removes stale CSS/JS from older versions and
guarantees the new pronunciation/PWA styles and scripts are served.

## Backup and restore

```bash
cp db.sqlite3 "db.backup.$(date +%Y%m%d_%H%M%S).sqlite3"
tar -czf "media.backup.$(date +%Y%m%d_%H%M%S).tar.gz" media/
```

To restore, stop the app, replace `db.sqlite3` and `media/`, then start again.
`install.sh` and `update.sh` make timestamped database backups in `backups/`
automatically when they find an existing database. Generated pronunciation
files can be recreated with `generate_pronunciations`; uploaded files live in
`media/pronunciation/custom/` and should be kept.

## Backup and restore

```bash
cp db.sqlite3 "db.backup.$(date +%Y%m%d_%H%M%S).sqlite3"
tar -czf "media.backup.$(date +%Y%m%d_%H%M%S).tar.gz" media/
```

To restore, stop the app, replace `db.sqlite3` and `media/`, then start again.
`install.sh` also makes a database backup automatically when it finds an
existing database. Generated pronunciation files can be recreated with
`generate_pronunciations`; uploaded files live in `media/pronunciation/custom/`
and should be kept.

## Optional: run on boot with systemd

Use either `./start.sh` or systemd, not both. Example unit
(`/etc/systemd/system/leitner.service`):

```ini
[Unit]
Description=Leitner Box
After=network.target

[Service]
User=leitner
Group=leitner
WorkingDirectory=/opt/leitner
EnvironmentFile=/opt/leitner/.env
ExecStart=/opt/leitner/venv/bin/gunicorn leitner.wsgi:application \
    --bind 0.0.0.0:8003 --workers 3 --timeout 60
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now leitner
sudo systemctl status leitner
```

Replace `/opt/leitner` and `leitner` with your actual path and service user.

## Troubleshooting

- **`python3-venv` / `ensurepip` errors** — run
  `sudo apt install python3-venv python3-pip`.
- **Missing Persian translations** — install `gettext`, then run
  `python manage.py compilemessages -l fa`.
- **Static files missing** — run
  `python manage.py collectstatic --noinput --clear` and restart.
- **New pronunciation styles/buttons do not appear after an update** — the
  old `staticfiles/` tree is cached; run
  `python manage.py collectstatic --noinput --clear` and restart. WhiteNoise
  rescans static files at startup.
- **No automatic pronunciation / `espeak-ng not found`** — install it with
  `sudo apt install espeak-ng`, then run
  `python manage.py generate_pronunciations --offline` and `./restart.sh`.
  Online pronunciation and per-accent manual upload are always available.
- **Online pronunciation does not download anything** — check
  `PRONUNCIATION_ONLINE=1` in `.env` and that the server can reach
  `dictionaryapi.dev`, `en.wiktionary.org`, `de.wiktionary.org` and
  `upload.wikimedia.org`. Set `PRONUNCIATION_ONLINE=0` if the server must stay
  fully offline; the local engine and manual upload still work.
- **The batch button reports “still need an internet recording”** — the free
  dictionary projects may not have every word or every accent. Click again
  later, use `generate_pronunciations --offline`, or upload the missing US/UK
  file manually.
- **CSRF verification failed** — add the public origin to
  `DJANGO_CSRF_TRUSTED_ORIGINS` in `.env`.
- **Port already in use** — change `PORT` in `.env` and restart.
- **Permission errors on SQLite/logs** — run the app as the user that owns
  the project directory, or fix ownership with `chown`.

## Project layout

```text
cards/        models (LeitnerBox + Card + CardAudioUpload), views, APIs,
              translations, online + offline pronunciation engines,
              geo.py / language_utils.py / middleware.py (IP language + PWA)
templates/    boxes overview, box detail/settings, cards, admin panel,
              pronunciation guide, _pwa_head.html
static/       CSS, study.js, pwa.js, sw.js, local Vazirmatn + IPA fonts,
              SVG icon, PWA icons/, offline.html, audio playback
media/        generated + online + uploaded pronunciation audio (not in git)
locale/fa/    Persian Django .po/.mo files
DOCS_FA.md    developer documentation (Persian)
DOCS_EN.md    developer documentation (English)
install.sh    fresh-server installer (OS deps incl. espeak-ng, venv validation)
update.sh     safe GitHub updater (backups, patch, reset source, reinstall)
make_offline_bundle.sh  downloads ./wheels for a fully offline install
start.sh      Gunicorn service helpers
```
