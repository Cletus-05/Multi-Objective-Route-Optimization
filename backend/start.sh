#!/usr/bin/env bash
# MORO Backend Startup Script
# Usage: ./start.sh [--reload] [--port 8000]

set -e

PORT=${PORT:-8000}
HOST=${HOST:-0.0.0.0}
RELOAD_FLAG=""

for arg in "$@"; do
  case $arg in
    --reload) RELOAD_FLAG="--reload" ;;
    --port=*) PORT="${arg#*=}" ;;
    --port) shift; PORT="$1" ;;
  esac
done

# Activate venv if present
if [ -d ".venv" ]; then
  source .venv/bin/activate
  echo "✓ Virtual environment activated"
fi

# Create data dirs
mkdir -p data/gtfs data/cache

echo ""
echo "  ◈ MORO Backend"
echo "  ─────────────────────────────────"
echo "  Host : $HOST"
echo "  Port : $PORT"
echo "  Docs : http://localhost:$PORT/docs"
echo "  ─────────────────────────────────"
echo ""

uvicorn app.main:app \
  --host "$HOST" \
  --port "$PORT" \
  --timeout-keep-alive 120 \
  $RELOAD_FLAG
