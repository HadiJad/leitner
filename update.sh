#!/usr/bin/env bash
# ============================================================================
# Leitner Box - safe in-place updater
#
# Downloads the latest code from the GitHub repository and reinstalls it
# WITHOUT touching user data:
#   * db.sqlite3, media/ (uploaded/generated audio), logs/, .env and
#     .secret_key are ignored by git and are never overwritten;
#   * a timestamped database backup (and optionally a media archive) is made
#     BEFORE anything is changed;
#   * local uncommitted edits to tracked source files are saved as a patch in
#     backups/ before the source tree is reset to the remote commit.
#
# Usage:
#   ./update.sh                      # fetch main, update, migrate, restart
#   UPDATE_BRANCH=main ./update.sh   # choose another branch
#   AUTO_START=0 ./update.sh         # update without starting the service
#   BACKUP_MEDIA=1 ./update.sh       # also tar backups of media/
#   SKIP_OS_DEPS=0 ./update.sh       # also run apt-get for OS packages
#   SKIP_PRONUNCIATION=0 ./update.sh # also refresh pronunciation files
#   REPO_URL=https://github.com/HadiJad/leitner.git ./update.sh
#   REMOTE=origin UPDATE_BRANCH=main ./update.sh
# ============================================================================
set -Eeuo pipefail
trap 'printf "ERROR: update failed at line %s\n" "$LINENO" >&2' ERR

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APP_DIR"

REMOTE="${REMOTE:-origin}"
BRANCH="${UPDATE_BRANCH:-main}"
REPO_URL="${REPO_URL:-https://github.com/HadiJad/leitner.git}"
AUTO_START="${AUTO_START:-1}"
BACKUP_MEDIA="${BACKUP_MEDIA:-0}"
SKIP_OS_DEPS="${SKIP_OS_DEPS:-1}"
SKIP_PRONUNCIATION="${SKIP_PRONUNCIATION:-1}"

say() { printf '%s\n' "$*"; }
warn() { printf 'WARNING: %s\n' "$*" >&2; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }

have git || die "git is required to update from GitHub (sudo apt install git)."

say "============================================"
say " Leitner Box - update from GitHub"
say "============================================"

mkdir -p backups logs

# Make git accept a directory copied between users/owners.
git config --global --add safe.directory "$APP_DIR" >/dev/null 2>&1 || true

# --- Ensure this directory is a git checkout of the project -----------------
if [ ! -d .git ]; then
    say "No .git directory found; initializing a checkout of $REPO_URL ..."
    git init -q
    git remote add "$REMOTE" "$REPO_URL" 2>/dev/null \
        || git remote set-url "$REMOTE" "$REPO_URL"
fi

if ! git remote get-url "$REMOTE" >/dev/null 2>&1; then
    say "Adding missing remote '$REMOTE' -> $REPO_URL"
    git remote add "$REMOTE" "$REPO_URL"
fi

# --- Fetch latest commit BEFORE stopping the running application -----------
say "Fetching $REMOTE/$BRANCH ..."
if ! git fetch --prune "$REMOTE" "$BRANCH"; then
    die "Could not fetch from GitHub. The running application (if any) was NOT touched."
fi

TARGET="$(git rev-parse "$REMOTE/$BRANCH")"
CURRENT="$(git rev-parse HEAD 2>/dev/null || true)"

if [ -n "$CURRENT" ] && [ "$CURRENT" = "$TARGET" ]; then
    say "Code is already at the latest commit ($(git rev-parse --short "$TARGET"))."
else
    say "Updating code: ${CURRENT:0:7} -> ${TARGET:0:7}"
fi

# --- Preserve any local modifications to tracked files as a patch ----------
if [ -n "$CURRENT" ]; then
    TRACKED_CHANGES="$(git status --porcelain --untracked-files=no || true)"
    if [ -n "$TRACKED_CHANGES" ]; then
        PATCH="backups/local-changes.$(date +%Y%m%d_%H%M%S).patch"
        if git diff HEAD > "$PATCH" 2>/dev/null; then
            say "Local tracked changes saved as patch: $PATCH"
        else
            rm -f "$PATCH"
            warn "Could not save local tracked changes; they will be discarded."
        fi
    fi
fi

# --- Stop the application so the database can be backed up consistently ----
if [ -x ./stop.sh ]; then
    say "Stopping the application (if running)..."
    ./stop.sh || warn "stop.sh reported an issue; continuing."
fi

# --- Backup user data before changing anything ------------------------------
STAMP="$(date +%Y%m%d_%H%M%S)"
if [ -f db.sqlite3 ]; then
    DB_BACKUP="backups/db.backup.${STAMP}.sqlite3"
    cp -p db.sqlite3 "$DB_BACKUP"
    say "Database backup: $DB_BACKUP"
else
    warn "No db.sqlite3 found; a new database will be created by install.sh."
fi

if [ -f .env ]; then
    cp -p .env "backups/env.${STAMP}.backup"
fi
if [ -f .secret_key ]; then
    cp -p .secret_key "backups/secret_key.${STAMP}.backup"
    chmod 600 "backups/secret_key.${STAMP}.backup" 2>/dev/null || true
fi

if [ "$BACKUP_MEDIA" = "1" ] && [ -d media ]; then
    MEDIA_BACKUP="backups/media.backup.${STAMP}.tar.gz"
    tar -czf "$MEDIA_BACKUP" media
    say "Media backup: $MEDIA_BACKUP"
fi

# --- Switch the source tree to the exact remote commit ----------------------
# Ignored data (db.sqlite3, media/, logs/, .env, .secret_key, backups/) is
# never tracked by git and therefore stays untouched on disk.
if git symbolic-ref -q HEAD >/dev/null 2>&1; then
    git reset --hard "$TARGET"
else
    git checkout -B "$BRANCH" "$TARGET"
fi
# Keep the local branch name/tracking meaningful when possible.
CURRENT_BRANCH="$(git symbolic-ref --short -q HEAD || true)"
if [ -n "$CURRENT_BRANCH" ] && [ "$CURRENT_BRANCH" != "$BRANCH" ]; then
    git branch -f "$BRANCH" "$TARGET"
    git checkout -q "$BRANCH"
fi
git branch --set-upstream-to="$REMOTE/$BRANCH" "$BRANCH" >/dev/null 2>&1 || true

say "Updated source to: $(git log -1 --format='%h %s' "$TARGET")"

chmod +x install.sh update.sh start.sh stop.sh restart.sh status.sh \
    make_offline_bundle.sh 2>/dev/null || true

# --- Reinstall/refresh everything while preserving data ---------------------
# install.sh is idempotent: validates venv, installs requirements, keeps
# .env/.secret_key, runs checks/migrations/collectstatic, ensures the default
# admin exists, and starts the service when AUTO_START=1.
if [ ! -x ./install.sh ]; then
    die "install.sh is missing or not executable after update."
fi

say "Running install.sh (SKIP_OS_DEPS=$SKIP_OS_DEPS, SKIP_PRONUNCIATION=$SKIP_PRONUNCIATION, AUTO_START=$AUTO_START)..."
SKIP_OS_DEPS="$SKIP_OS_DEPS" \
SKIP_PRONUNCIATION="$SKIP_PRONUNCIATION" \
AUTO_START="$AUTO_START" \
./install.sh

say ""
say "============================================"
say " Update complete"
say "============================================"
say "Commit:  $(git rev-parse --short HEAD)"
say "Backups: $APP_DIR/backups"
if [ "$AUTO_START" != "1" ]; then
    say "The service was not auto-started (AUTO_START=0). Run ./start.sh when ready."
fi
