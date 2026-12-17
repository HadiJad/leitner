#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
APP_DIR="$(pwd)"

# Do not inherit host PYTHON* settings that could break the venv interpreter.
unset PYTHONHOME PYTHONPATH || true

if [ -f .env ]; then
    set -a
    # shellcheck disable=SC1091
    . ./.env
    set +a
fi

VENV_PY="$APP_DIR/venv/bin/python"
VENV_GUNICORN="$APP_DIR/venv/bin/gunicorn"
PIDFILE="$APP_DIR/gunicorn.pid"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8003}"
WORKERS="${WORKERS:-3}"

[ -x "$VENV_GUNICORN" ] || { echo "ERROR: venv not ready. Run ./install.sh first."; exit 1; }
[ -f "$APP_DIR/.secret_key" ] || { echo "ERROR: .secret_key missing. Run ./install.sh first."; exit 1; }

mkdir -p "$APP_DIR/logs" \
         "$APP_DIR/media/pronunciation/generated" \
         "$APP_DIR/media/pronunciation/custom" \
         "$APP_DIR/media/pronunciation/online"

if ! command -v espeak-ng >/dev/null 2>&1 && ! command -v espeak >/dev/null 2>&1; then
    echo "WARNING: espeak-ng not found — offline pronunciation is disabled." >&2
    echo "         Online pronunciation (if enabled) and manual upload still work." >&2
    echo "         Install it with: sudo apt install espeak-ng" >&2
fi

if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    echo "Already running (PID $(cat "$PIDFILE"))"
    exit 0
fi

# Clean up a stale pidfile and any orphaned gunicorn for this app.
rm -f "$PIDFILE"
pkill -f "gunicorn.*--chdir $APP_DIR" 2>/dev/null || true

"$VENV_GUNICORN" leitner.wsgi:application \
    --chdir "$APP_DIR" \
    --bind "$HOST:$PORT" \
    --workers "$WORKERS" \
    --timeout 60 \
    --pid "$PIDFILE" \
    --daemon \
    --access-logfile "$APP_DIR/logs/access.log" \
    --error-logfile "$APP_DIR/logs/error.log"

sleep 1

if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
    echo "Started on http://${IP:-127.0.0.1}:${PORT}"
else
    echo "Failed to start. Last log lines:"
    tail -n 30 "$APP_DIR/logs/error.log" 2>/dev/null || true
    exit 1
fi
