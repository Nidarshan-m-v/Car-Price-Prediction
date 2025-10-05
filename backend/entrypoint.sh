#!/usr/bin/env bash
set -e

# If S3_MODEL_URI specified, download model to MODEL_PATH
if [ -n "s3://usedcar-price-models-v1/models/model_pipeline_v1.pkl" ]; then
  echo "S3_MODEL_URI is set. Attempting to download model from s3://usedcar-price-models-v1/models/model_pipeline_v1.pkl"
  if ! command -v aws >/dev/null 2>&1; then
    echo "aws CLI not found. Install or bake aws cli in image, or ensure model is local."
  else
    BUCKET=$(echo "s3://usedcar-price-models-v1/models/model_pipeline_v1.pkl" | awk -F/ '{print $3}')
    KEY=$(echo "s3://usedcar-price-models-v1/models/model_pipeline_v1.pkl" | cut -d'/' -f4-)
    mkdir -p "$(dirname "/app/model/model_pipeline.pkl")"
    aws s3 cp "s3://$BUCKET/$KEY" "/app/model/model_pipeline.pkl"
    echo "Downloaded model to /app/model/model_pipeline.pkl"
  fi
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
