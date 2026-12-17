#!/usr/bin/env bash
# ============================================================================
# Create ./wheels for a fully offline installation.
#
# Run this once on a machine with internet access:
#   ./make_offline_bundle.sh
#
# Then copy the whole project directory (including ./wheels) to the offline
# server and run:
#   OFFLINE=1 ./install.sh
#
# Notes:
#   * Python packages are downloaded as wheels; no compiler is needed on the
#     offline server.
#   * espeak-ng is an OS package and cannot be installed from PyPI.  Install it
#     from your Ubuntu installation media (or copy its .deb files) before the
#     offline install, then use SKIP_OS_DEPS=1 (OFFLINE=1 does that
#     automatically).
# ============================================================================
set -Eeuo pipefail
cd "$(dirname "$0")"

PYTHON_BIN="${PYTHON_BIN:-python3}"
WHEELS_DIR="${WHEELS_DIR:-$PWD/wheels}"

if ! "$PYTHON_BIN" -m pip --version >/dev/null 2>&1; then
    echo "ERROR: pip is required. Install python3-pip first." >&2
    exit 1
fi

mkdir -p "$WHEELS_DIR"
echo "Downloading Python dependencies into $WHEELS_DIR ..."
"$PYTHON_BIN" -m pip download -r requirements.txt -d "$WHEELS_DIR" \
    --disable-pip-version-check

# pip itself is useful when the offline server has an older pip.
"$PYTHON_BIN" -m pip download pip -d "$WHEELS_DIR" \
    --disable-pip-version-check || true

echo ""
echo "Offline bundle ready: $WHEELS_DIR"
echo "Copy the project to the offline server and run: OFFLINE=1 ./install.sh"
