#!/usr/bin/env bash
set -euo pipefail

: "${AUDIO_WORKER_TOKEN:?AUDIO_WORKER_TOKEN não configurado}"

VOLUME_PATH="${ZELIA_VOLUME_PATH:-/workspace}"
PERSISTENT_ENGINE="$VOLUME_PATH/zelia-audio-studio/engine"

if [[ ! -d "$PERSISTENT_ENGINE/references" ]]; then
    echo "ERRO: referências não encontradas em $PERSISTENT_ENGINE/references"
    exit 1
fi

if [[ ! -f "$PERSISTENT_ENGINE/voices.json" ]]; then
    echo "ERRO: catálogo voices.json não encontrado."
    exit 1
fi

for file in \
    referencia_alexandre.wav \
    referencia_bruna.wav \
    referencia_renan.wav \
    referencia_jeff.wav
do
    if [[ ! -s "$PERSISTENT_ENGINE/references/$file" ]]; then
        echo "ERRO: referência ausente ou vazia: $file"
        exit 1
    fi
done

export HF_HOME="${HF_HOME:-$VOLUME_PATH/huggingface}"
export HF_HUB_CACHE="${HF_HUB_CACHE:-$HF_HOME/hub}"
export HF_ASSETS_CACHE="${HF_ASSETS_CACHE:-$HF_HOME/assets}"

mkdir -p \
    "$HF_HUB_CACHE" \
    "$HF_ASSETS_CACHE" \
    "$PERSISTENT_ENGINE/generated"

rm -rf /app/engine/references
rm -rf /app/engine/generated
rm -f /app/engine/voices.json

ln -s "$PERSISTENT_ENGINE/references" /app/engine/references
ln -s "$PERSISTENT_ENGINE/generated" /app/engine/generated
ln -s "$PERSISTENT_ENGINE/voices.json" /app/engine/voices.json

echo "Volume persistente conectado."
echo "Cache Hugging Face: $HF_HOME"
echo "Catálogo e referências conectados."

exec uvicorn workers.qwen_worker.worker:app \
    --host 0.0.0.0 \
    --port "${PORT:-8002}" \
    --workers 1
