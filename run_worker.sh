#!/usr/bin/env bash
set -euo pipefail

set -a
source .env
set +a

exec uvicorn workers.qwen_worker.worker:app \
    --host 0.0.0.0 \
    --port "${PORT:-8002}" \
    --workers 1
