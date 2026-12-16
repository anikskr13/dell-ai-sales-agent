#!/usr/bin/env bash
set -euo pipefail
alembic upgrade head
python -m app.seed
uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" &
web=$!
celery -A app.tasks worker --pool=solo --concurrency=1 --without-gossip --without-mingle -l WARNING &
worker=$!
celery -A app.tasks beat -l WARNING --schedule=/tmp/atlas-beat &
beat=$!
trap 'kill "$web" "$worker" "$beat" 2>/dev/null || true' EXIT
trap 'exit 0' INT TERM
wait -n
exit 1
