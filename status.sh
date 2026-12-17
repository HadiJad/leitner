#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"

if [ -f .env ]; then
    set -a
    # shellcheck disable=SC1091
    . ./.env
    set +a
fi

PIDFILE="gunicorn.pid"
PORT="${PORT:-8003}"

if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
    IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
    echo "✅ Running (PID $(cat "$PIDFILE"))"
    echo "🌐 http://${IP:-127.0.0.1}:${PORT}"
    if command -v espeak-ng >/dev/null 2>&1 || command -v espeak >/dev/null 2>&1; then
        echo "🔊 Offline pronunciation: espeak-ng available"
    else
        echo "🔇 Offline pronunciation: espeak-ng missing (online/manual only)"
    fi
    if [ "${PRONUNCIATION_ONLINE:-1}" = "0" ]; then
        echo "🔒 Online pronunciation: disabled (fully offline mode)"
    else
        echo "🌐 Online pronunciation: enabled (optional, offline fallback)"
    fi
    curl -s -o /dev/null -w "HTTP: %{http_code}\n" "http://127.0.0.1:${PORT}/login/" || true
else
    echo "⏹️ Not running."
    exit 1
fi
