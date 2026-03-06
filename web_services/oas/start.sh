#!/bin/sh

set -e

echo "Starting GNSS data web service..."

HOST=${HOST:-0.0.0.0}
PORT=${PORT:-8000}

echo "Starting in development mode..."
exec uvicorn app.main:app \
    --host "${HOST}" \
    --port "${PORT}" \
    --reload
