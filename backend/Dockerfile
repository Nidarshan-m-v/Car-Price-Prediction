# Backend Dockerfile (safer, non-root user)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system deps + unzip for awscli
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ca-certificates build-essential libpq-dev gcc g++ curl unzip \
    && rm -rf /var/lib/apt/lists/*

# Install AWS CLI v2
RUN curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip" \
    && unzip awscliv2.zip \
    && ./aws/install \
    && rm -rf awscliv2.zip aws

# Copy requirements and install
COPY ./requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy application code
COPY ./app /app/app

# Ensure model directory exists so build won't fail if repo has no artifacts
RUN mkdir -p /app/model

# Copy small model metadata if present (model file should NOT be committed)
COPY ./model /app/model

# Add non-root user for runtime
RUN groupadd -r appuser && useradd -r -g appuser appuser \
    && chown -R appuser:appuser /app

# Copy and set entrypoint
COPY ./entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# Default envs
ENV MODEL_PATH=/app/model/model_pipeline.pkl
ENV MODEL_INFO_PATH=/app/model/model_info.json
ENV RELOAD_TOKEN=changeme

EXPOSE 8000

USER appuser

CMD ["/app/entrypoint.sh"]
