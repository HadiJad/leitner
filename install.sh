#!/usr/bin/env bash
# ============================================================================
# Leitner Box - one-shot installer for any fresh Ubuntu server (20.04/22.04/24.04)
#
# Usage:
#   ./install.sh                 # normal install (recreates broken venv, starts app)
#   REBUILD_VENV=1 ./install.sh  # force-delete venv and rebuild it from scratch
#   AUTO_START=0 ./install.sh    # install but do not start the app
#   SKIP_OS_DEPS=1 ./install.sh  # skip apt-get (packages already installed)
#   SKIP_PRONUNCIATION=1 ./install.sh  # do not pre-generate pronunciation audio
#   PRONUNCIATION_ONLINE=0 ./install.sh  # do not try internet pronunciation
#   ONLINE_FETCH_LIMIT=200 ./install.sh  # cards fetched online during install
#   OFFLINE=1 ./install.sh       # fully offline install from ./wheels
#   ADMIN_USER=... ADMIN_PASS=... ./install.sh   # custom default admin credentials
#
# What it does:
#   1. Installs required OS packages (python3, venv, pip, curl, gettext,
#      espeak-ng for the offline pronunciation engine)
#   2. Stops any already-running instance
#   3. Backs up db.sqlite3
#   4. Validates the virtualenv: recreates it if missing, broken, or built
#      with a different Python version (ported tarballs from other servers)
#   5. Installs Python dependencies from requirements.txt (or ./wheels when
#      OFFLINE=1)
#   6. Creates .env / .secret_key and media/pronunciation directories
#   7. Runs Django checks, migrations, compilemessages, collectstatic
#   8. Tries online human pronunciation first, then generates offline
#      phonetics/audio for every remaining card; refreshes German cards that
#      begin with an article and prepares the example audio of /pronunciation/.
#      Later, whenever a user types/saves an English word, its IPA and US/UK
#      audio are downloaded automatically and cached for offline playback.
#   9. Creates the default admin (admin / admin+123) if no superuser exists
#  10. Opens the port in ufw (if active)
#  11. Starts the app with gunicorn and verifies it responds
# ============================================================================
set -Eeuo pipefail
trap 'printf "ERROR: install failed at line %s\n" "$LINENO" >&2' ERR

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APP_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${VENV_DIR:-$APP_DIR/venv}"
REBUILD_VENV="${REBUILD_VENV:-0}"
SKIP_OS_DEPS="${SKIP_OS_DEPS:-0}"
SKIP_PRONUNCIATION="${SKIP_PRONUNCIATION:-0}"
AUTO_START="${AUTO_START:-1}"
OFFLINE="${OFFLINE:-0}"
PRONUNCIATION_ONLINE="${PRONUNCIATION_ONLINE:-1}"
ONLINE_FETCH_LIMIT="${ONLINE_FETCH_LIMIT:-50}"
ADMIN_USER="${ADMIN_USER:-admin}"
ADMIN_PASS="${ADMIN_PASS:-admin+123}"

say() { printf '%s\n' "$*"; }
warn() { printf 'WARNING: %s\n' "$*" >&2; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

# OFFLINE=1 means: no apt-get, no pip index.  The Python wheels must already
# be present in ./wheels (create them on a connected machine with
# ./make_offline_bundle.sh).
PIP_EXTRA=()
if [ "$OFFLINE" = "1" ]; then
    SKIP_OS_DEPS=1
    if [ ! -d "$APP_DIR/wheels" ]; then
        die "OFFLINE=1 requires the ./wheels directory. Run ./make_offline_bundle.sh on a connected machine first."
    fi
    PIP_EXTRA=(--no-index --find-links "$APP_DIR/wheels")
fi

if [ "$(id -u)" -eq 0 ]; then
    SUDO=""
else
    SUDO="sudo"
fi

# Remove a path even if it is owned by another user (e.g. old root-owned venv).
rm_force() {
    rm -rf "$1" 2>/dev/null || $SUDO rm -rf "$1" || die "Could not remove $1"
}

say "============================================"
say " Leitner Box - fresh Ubuntu installation"
say "============================================"

# --- OS packages -----------------------------------------------------------
# gettext is optional (the repo ships compiled .mo files); the rest are required.
if [ "$SKIP_OS_DEPS" != "1" ]; then
    if have apt-get; then
        need=()
        have "$PYTHON_BIN" || need+=(python3)
        "$PYTHON_BIN" -c 'import venv, ensurepip' >/dev/null 2>&1 || need+=(python3-venv)
        "$PYTHON_BIN" -m pip --version >/dev/null 2>&1 || need+=(python3-pip)
        have curl || need+=(curl)
        have hostname || need+=(hostname)
        if ! have espeak-ng && ! have espeak; then
            need+=(espeak-ng)
        fi
        optional=()
        have msgfmt || optional+=(gettext)

        if [ "${#need[@]}" -gt 0 ] || [ "${#optional[@]}" -gt 0 ]; then
            if [ -n "$SUDO" ]; then
                $SUDO -v 2>/dev/null || SUDO=""
            fi
            if [ -z "$SUDO" ] && [ "$(id -u)" -ne 0 ]; then
                if [ "${#need[@]}" -gt 0 ]; then
                    die "sudo is required to install OS packages: ${need[*]}"
                fi
                warn "No sudo; skipping optional packages: ${optional[*]} (compiled .mo files are used)."
                optional=()
            fi
            pkgs=("${need[@]}" "${optional[@]}")
            if [ "${#pkgs[@]}" -gt 0 ]; then
                say "Installing OS packages: ${pkgs[*]}"
                DEBIAN_FRONTEND=noninteractive $SUDO apt-get update
                DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y "${pkgs[@]}"
            fi
        else
            say "OS packages are already present."
        fi
    else
        warn "apt-get not found; install python3, python3-venv, python3-pip, curl, gettext and espeak-ng manually."
    fi
else
    say "Skipping OS package installation (SKIP_OS_DEPS=1)."
fi

have "$PYTHON_BIN" || die "python3 is required."
PY_VERSION="$("$PYTHON_BIN" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
say "Python: $PY_VERSION"
case "$PY_VERSION" in
    3.10|3.11|3.12) ;;
    *) warn "Django 4.2 officially supports Python 3.8-3.12; $PY_VERSION may work but is not officially supported." ;;
esac

# --- Stop any already-running instance -------------------------------------
if [ -f gunicorn.pid ]; then
    OLD_PID="$(cat gunicorn.pid 2>/dev/null || true)"
    if [ -n "$OLD_PID" ] && kill -0 "$OLD_PID" 2>/dev/null; then
        say "Stopping running instance (PID $OLD_PID)..."
        kill -TERM "$OLD_PID" 2>/dev/null || true
        for _ in {1..10}; do kill -0 "$OLD_PID" 2>/dev/null || break; sleep 1; done
        kill -9 "$OLD_PID" 2>/dev/null || true
    fi
    rm -f gunicorn.pid
fi
# Kill orphan gunicorn masters bound to this app directory, if any.
pkill -f "gunicorn.*--chdir $APP_DIR" 2>/dev/null || true

# --- Database backup -------------------------------------------------------
if [ -f db.sqlite3 ]; then
    BACKUP="db.backup.$(date +%Y%m%d_%H%M%S).sqlite3"
    cp db.sqlite3 "$BACKUP"
    say "Database backup: $BACKUP"
fi

# --- Virtualenv: validate or rebuild ---------------------------------------
VENV_PY="$VENV_DIR/bin/python"

venv_ok() {
    [ -x "$VENV_PY" ] || return 1
    "$VENV_PY" -c 'import sys' >/dev/null 2>&1 || return 1
    "$VENV_PY" -m pip --version >/dev/null 2>&1 || return 1
    # The venv must be based on the same interpreter we are using now,
    # otherwise a venv ported from another server silently misbehaves.
    local v_venv v_host base_venv base_host
    v_venv="$("$VENV_PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null)" || return 1
    v_host="$("$PYTHON_BIN" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
    [ "$v_venv" = "$v_host" ] || return 1
    base_venv="$("$VENV_PY" -c 'import sys; print(sys.base_prefix)' 2>/dev/null)" || return 1
    base_host="$("$PYTHON_BIN" -c 'import sys; print(sys.base_prefix)')"
    [ "$base_venv" = "$base_host" ] || return 1
}

if [ "$REBUILD_VENV" = "1" ]; then
    say "REBUILD_VENV=1 -> deleting the existing virtualenv..."
    rm_force "$VENV_DIR"
elif [ -d "$VENV_DIR" ]; then
    if venv_ok; then
        say "Existing virtualenv is healthy (Python $("$VENV_PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])'))."
    else
        warn "Existing venv is broken or was built with a different Python version."
        say "Deleting and recreating the virtualenv..."
        rm_force "$VENV_DIR"
    fi
fi

if [ ! -x "$VENV_PY" ]; then
    say "Creating virtualenv in $VENV_DIR"
    "$PYTHON_BIN" -m venv "$VENV_DIR" || die "Failed to create virtualenv (is python3-venv installed?)"
fi

say "Installing Python dependencies..."
if [ "$OFFLINE" != "1" ]; then
    "$VENV_PY" -m pip install --upgrade pip --disable-pip-version-check -q
fi
"$VENV_PY" -m pip install -r requirements.txt --disable-pip-version-check -q "${PIP_EXTRA[@]}"

# --- Local configuration ---------------------------------------------------
if [ ! -f .env ] && [ -f .env.example ]; then
    cp .env.example .env
    say "Created .env from .env.example"
fi

if [ ! -f .secret_key ]; then
    say "Generating SECRET_KEY..."
    "$VENV_PY" -c "from django.core.management.utils import get_random_secret_key as k; print(k())" > .secret_key
fi
chmod 600 .secret_key .env 2>/dev/null || true

mkdir -p logs staticfiles media/pronunciation/generated \
    media/pronunciation/custom media/pronunciation/online

# --- Django setup ----------------------------------------------------------
say "Checking Django configuration..."
"$VENV_PY" manage.py check

say "Checking for uncommitted model changes..."
"$VENV_PY" manage.py makemigrations --check --dry-run

say "Applying migrations..."
"$VENV_PY" manage.py migrate --noinput

if have msgfmt; then
    say "Compiling Persian translations..."
    "$VENV_PY" manage.py compilemessages -l fa || warn "compilemessages failed; using the committed .mo files."
else
    say "gettext not found; using the committed .mo files."
fi

say "Collecting static files..."
"$VENV_PY" manage.py collectstatic --noinput --clear -v 0

# --- Offline pronunciation engine -----------------------------------------
# espeak-ng runs entirely on this server: no internet, no external API.
# Existing cards are pre-generated now; new cards are generated when saved.
if [ "$SKIP_PRONUNCIATION" != "1" ]; then
    ONLINE_MODE="$PRONUNCIATION_ONLINE"
    if [ "$OFFLINE" = "1" ]; then
        ONLINE_MODE=0
    fi

    # 1) Try human internet recordings + IPA first.
    if [ "$ONLINE_MODE" != "0" ]; then
        say "Downloading online pronunciations for existing cards (optional, up to $ONLINE_FETCH_LIMIT)..."
        PRONUNCIATION_ONLINE=1 "$VENV_PY" manage.py fetch_online_pronunciations \
            --limit "$ONLINE_FETCH_LIMIT" \
            || warn "Online pronunciation download failed; continuing with the offline engine."
    else
        say "Online pronunciation disabled for this install."
    fi

    # 2) Fill every remaining gap with the local espeak-ng engine.
    if have espeak-ng || have espeak; then
        say "Generating offline phonetics/audio for cards that still need them..."
        PRONUNCIATION_ONLINE=0 "$VENV_PY" manage.py generate_pronunciations --offline \
            || warn "Pronunciation generation failed; manual audio upload still works."
    else
        warn "espeak-ng is missing; offline phonetics/audio are disabled."
        warn "Online pronunciation (if enabled) and manual audio upload still work."
        warn "Install it later with: sudo apt install espeak-ng  then re-run ./install.sh"
    fi

    # 3) German article fix: old cards with "der/die/das ..." are refreshed so
    #    only the word itself is transcribed/played.
    say "Refreshing German cards that start with an article (der/die/das/...)..."
    if [ "$ONLINE_MODE" != "0" ]; then
        PRONUNCIATION_ONLINE=1 "$VENV_PY" manage.py fix_german_articles \
            || warn "German article refresh failed; it can be re-run manually."
    else
        PRONUNCIATION_ONLINE=0 "$VENV_PY" manage.py fix_german_articles --offline \
            || warn "German article refresh failed; it can be re-run manually."
    fi

    # 4) Example words of /pronunciation/ get playable audio too (US + UK for
    #    English, DE for German).  Online is attempted within a short budget,
    #    then the offline engine fills every remaining word.
    say "Preparing pronunciation-guide example audio..."
    if [ "$ONLINE_MODE" != "0" ]; then
        PRONUNCIATION_ONLINE=1 "$VENV_PY" manage.py generate_guide_audio \
            --budget 90 || warn "Guide audio preparation failed; the page retries on click."
    else
        PRONUNCIATION_ONLINE=0 "$VENV_PY" manage.py generate_guide_audio --offline \
            || warn "Guide audio preparation failed; the page retries on click."
    fi
else
    say "SKIP_PRONUNCIATION=1 -> skipping pronunciation generation."
fi

# --- Default admin account -------------------------------------------------
# Guarantees a ready-to-use "admin" account on any fresh deployment:
#  - No superuser at all  -> create ADMIN_USER/ADMIN_PASS (default admin/admin+123)
#  - Superusers exist but the ADMIN_USER login is missing -> create it too,
#    leaving every existing account untouched.
say "Ensuring the default admin account exists..."
SUPER_COUNT="$("$VENV_PY" manage.py shell -c \
    "from django.contrib.auth import get_user_model; print(get_user_model().objects.filter(is_superuser=True).count())" \
    2>/dev/null || echo 0)"
ADMIN_CREATED=0
ADMIN_STATUS="$("$VENV_PY" manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if User.objects.filter(username='''$ADMIN_USER''').exists():
    print('exists')
else:
    User.objects.create_superuser('''$ADMIN_USER''', 'admin@example.com', '''$ADMIN_PASS''')
    print('created')
" 2>/dev/null || echo error)"

if [ "$ADMIN_STATUS" = "created" ]; then
    say "Admin account created."
    ADMIN_CREATED=1
elif [ "$ADMIN_STATUS" = "exists" ]; then
    say "Admin account '$ADMIN_USER' already exists; its password was NOT changed."
else
    if [ "$SUPER_COUNT" = "0" ]; then
        die "Could not create the default admin account. Create one manually: $VENV_PY manage.py createsuperuser"
    fi
    warn "Could not verify the admin account; existing superusers remain unchanged."
fi

# Assign legacy ownerless boxes/cards to the first superuser, if any.
"$VENV_PY" manage.py shell -c "
from django.contrib.auth import get_user_model
from cards.models import Card, LeitnerBox
admin = get_user_model().objects.filter(is_superuser=True).first()
if admin:
    n = Card.objects.filter(owner__isnull=True).update(owner=admin)
    m = LeitnerBox.objects.filter(owner__isnull=True).update(owner=admin)
    if n or m:
        print(f'Assigned {n} ownerless cards and {m} ownerless boxes to {admin.username}')
" 2>/dev/null || true

chmod +x install.sh update.sh start.sh stop.sh restart.sh status.sh make_offline_bundle.sh 2>/dev/null || true

# --- Firewall --------------------------------------------------------------
PORT_VALUE="${PORT:-8003}"
if [ -f .env ]; then
    ENV_PORT="$(grep -E '^PORT=' .env | tail -n1 | cut -d= -f2- | tr -d '[:space:]' || true)"
    PORT_VALUE="${ENV_PORT:-$PORT_VALUE}"
    PORT_VALUE="${PORT_VALUE:-8003}"
fi
if have ufw && $SUDO ufw status 2>/dev/null | grep -q "Status: active"; then
    $SUDO ufw allow "${PORT_VALUE}/tcp" || true
    say "Opened TCP port ${PORT_VALUE} in ufw."
fi

# --- Start and verify ------------------------------------------------------
if [ "$AUTO_START" = "1" ]; then
    say "Starting the application..."
    ./start.sh

    sleep 2
    HTTP_CODE="$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:${PORT_VALUE}/login/" || echo 000)"
    if [ "$HTTP_CODE" = "200" ]; then
        say "Health check: OK (HTTP $HTTP_CODE on /login/)"
    else
        warn "Health check returned HTTP $HTTP_CODE. Check logs/error.log"
    fi
else
    say "AUTO_START=0 -> skipping application start."
fi

HOST_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
HOST_IP="${HOST_IP:-<server-ip>}"
say ""
say "============================================"
say " Installation complete"
say "============================================"
say "Start:   ./start.sh"
say "Stop:    ./stop.sh"
say "Restart: ./restart.sh"
say "Status:  ./status.sh"
say "Update:  ./update.sh   (latest code from GitHub, keeps database/media)"
say ""
say "Admin account (for /admin/ and /manage/):"
if [ "$ADMIN_CREATED" = "1" ]; then
    say "  Username: $ADMIN_USER"
    say "  Password: $ADMIN_PASS"
    say "  >>> Change this password after first login! <<<"
else
    say "  Username: $ADMIN_USER (already existed; password unchanged)"
fi
say ""
say "Site:    http://${HOST_IP}:${PORT_VALUE}/login/"
say "Admin:   http://${HOST_IP}:${PORT_VALUE}/admin/"
say "Manager: http://${HOST_IP}:${PORT_VALUE}/manage/"
say "Pronunciation guide: http://${HOST_IP}:${PORT_VALUE}/pronunciation/"
say ""
if [ "$PRONUNCIATION_ONLINE" != "0" ] && [ "$OFFLINE" != "1" ]; then
    say "Pronunciation: internet (human audio + IPA) first, espeak-ng offline fallback."
    say "New English words download IPA + US/UK audio while you type and when saved."
    say "Online lookup needs HTTPS access to api.dictionaryapi.dev, *.wiktionary.org and *.wikimedia.org."
    say "The 'Download online pronunciations' button fills missing words later."
else
    say "Pronunciation: fully offline with espeak-ng (PRONUNCIATION_ONLINE=0)."
fi
say "Every card side accepts separate US / UK / DE uploads on the All Cards page."
say ""
say "Edit .env to change ALLOWED_HOSTS, CSRF origins, port, workers or pronunciation."
say "Then run ./restart.sh."
if [ "$OFFLINE" = "1" ]; then
    say ""
    say "Offline install used ./wheels for Python packages."
    say "Make sure espeak-ng was installed from your OS media (it cannot be pip-installed)."
fi
