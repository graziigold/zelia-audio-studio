#!/usr/bin/env bash
set -euo pipefail

exec uvicorn workers.qwen_worker.worker:app \
    --host 0.0.0.0 \
    --port "${PORT:-8001}" \
    --workers 1
