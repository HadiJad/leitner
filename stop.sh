#!/usr/bin/env bash
cd "$(dirname "$0")"
APP_DIR="$(pwd)"
PIDFILE="$APP_DIR/gunicorn.pid"

# Stopping never deletes generated/uploaded pronunciation audio: it lives in
# media/pronunciation/{generated,custom} and is preserved across restarts.

if [ -f "$PIDFILE" ]; then
    PID=$(cat "$PIDFILE" 2>/dev/null || true)
    if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
        kill -TERM "$PID" 2>/dev/null || true
        for i in {1..10}; do kill -0 "$PID" 2>/dev/null || break; sleep 1; done
        kill -9 "$PID" 2>/dev/null || true
        echo "Stopped (PID $PID)."
    fi
    rm -f "$PIDFILE"
fi

# Also stop orphaned gunicorn masters bound to this app directory.
pkill -f "gunicorn.*--chdir $APP_DIR" 2>/dev/null || true
exit 0
