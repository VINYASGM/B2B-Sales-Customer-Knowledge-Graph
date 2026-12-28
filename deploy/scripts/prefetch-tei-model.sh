#!/usr/bin/env bash
set -euo pipefail

MODEL_ID="${TEI_MODEL_ID:-Qwen/Qwen3-Embedding-0.6B}"
VOLUME_NAME="${TEI_CACHE_VOLUME:-b2b-ckg_tei_cache}"
TEI_IMAGE="${TEI_IMAGE:-ghcr.io/huggingface/text-embeddings-inference:cpu-1.10}"

echo "Prefetching ${MODEL_ID} into Docker volume ${VOLUME_NAME} for HF_HUB_OFFLINE=1 hosts..."
docker volume create "${VOLUME_NAME}" >/dev/null
docker run --rm \
  -e HF_HOME=/data \
  -v "${VOLUME_NAME}:/data" \
  --entrypoint python3 \
  "${TEI_IMAGE}" \
  -c "from huggingface_hub import snapshot_download; snapshot_download('${MODEL_ID}')" \
  || {
    echo "Fallback: downloading via huggingface/hub Python container..." >&2
    docker run --rm \
      -e HF_HOME=/data \
      -v "${VOLUME_NAME}:/data" \
      python:3.13-slim \
      sh -c "pip install --no-cache-dir huggingface-hub && python -c \"from huggingface_hub import snapshot_download; snapshot_download('${MODEL_ID}')\""
  }

echo "TEI model cache ready in volume ${VOLUME_NAME}."
