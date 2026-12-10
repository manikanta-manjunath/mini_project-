#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

PORT="${1:-3000}"

echo "Starting LITHIO..."

if command -v node >/dev/null 2>&1; then
    exec node server.js --port "$PORT" --open
elif command -v python3 >/dev/null 2>&1; then
    exec python3 server.py --port "$PORT" --open
else
    echo "Error: Neither Node.js nor Python 3 is installed."
    exit 1
fi
