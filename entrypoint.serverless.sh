#!/usr/bin/env bash
set -euo pipefail

: "${AUDIO_WORKER_TOKEN:?AUDIO_WORKER_TOKEN não configurado}"

# RunPod Serverless Network Volume é montado em /runpod-volume.
VOLUME_PATH="${ZELIA_VOLUME_PATH:-/runpod-volume}"
export HF_HOME="${HF_HOME:-$VOLUME_PATH/huggingface}"
export HF_HUB_CACHE="${HF_HUB_CACHE:-$HF_HOME/hub}"
export HF_ASSETS_CACHE="${HF_ASSETS_CACHE:-$HF_HOME/assets}"

mkdir -p "$HF_HUB_CACHE" "$HF_ASSETS_CACHE"
echo "Cache Hugging Face persistente: $HF_HOME"
echo "Worker iniciado; referências de voz são recebidas por requisição."

exec uvicorn workers.qwen_worker.worker:app \
    --host 0.0.0.0 \
    --port "${PORT:-8002}" \
    --workers 1
