#!/usr/bin/env bash
set -euo pipefail

# Allow overriding with env vars:
# S3_MODEL_URI - full s3://bucket/path/to/model.pkl (optional)
# MODEL_PATH - local path inside container to save the model (default: /app/model/model_pipeline.pkl)
# MODEL_INFO_PATH - local path to model metadata (default: /app/model/model_info.json)
# AWS_REGION - optional region for aws cli
# APP_HOST / APP_PORT / WEB_CONCURRENCY - uvicorn options

MODEL_PATH="${MODEL_PATH:-/app/model/model_pipeline.pkl}"
MODEL_INFO_PATH="${MODEL_INFO_PATH:-/app/model/model_info.json}"
S3_MODEL_URI="${S3_MODEL_URI:-}"
AWS_REGION="${AWS_REGION:-}"
AWS_REGION_OPT=""

if [ -n "${AWS_REGION}" ]; then
  AWS_REGION_OPT="--region ${AWS_REGION}"
fi

# Ensure model directory exists
mkdir -p "$(dirname "${MODEL_PATH}")"

# If S3_MODEL_URI is set (non-empty), attempt download
if [ -n "${S3_MODEL_URI}" ]; then
  echo "S3_MODEL_URI is set. Attempting to download model from ${S3_MODEL_URI}"
  if ! command -v aws >/dev/null 2>&1; then
    echo "aws CLI not found. Skipping S3 download; ensure model is available locally at ${MODEL_PATH}."
  else
    # parse bucket and key robustly
    BUCKET="$(echo "${S3_MODEL_URI}" | awk -F/ '{print $3}')"
    KEY="$(echo "${S3_MODEL_URI}" | cut -d'/' -f4-)"
    if aws s3 cp ${AWS_REGION_OPT} "s3://${BUCKET}/${KEY}" "${MODEL_PATH}"; then
      echo "Downloaded model to ${MODEL_PATH}"
    else
      echo "Warning: failed to download model from S3 (${S3_MODEL_URI})."
      echo "Continue startup; ensure ${MODEL_PATH} exists if you want the app to load a model at startup."
    fi
  fi
else
  echo "S3_MODEL_URI not set. Expecting local model at ${MODEL_PATH} (or model will be loaded on demand)."
fi

# Optional: print env info (but avoid printing secrets)
echo "MODEL_PATH=${MODEL_PATH}"
echo "MODEL_INFO_PATH=${MODEL_INFO_PATH}"

# Uvicorn launch - configurable via env vars
HOST="${APP_HOST:-0.0.0.0}"
PORT="${APP_PORT:-8000}"
WORKERS="${WEB_CONCURRENCY:-1}"

exec uvicorn app.main:app --host "${HOST}" --port "${PORT}" --workers "${WORKERS}"
