# Backend Dockerfile (updated)

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system deps + unzip for awscli
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential libpq-dev gcc g++ curl unzip \
    && rm -rf /var/lib/apt/lists/*

# Install AWS CLI v2 (so entrypoint can use aws s3 cp)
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

# Copy whatever small model metadata is present (e.g. model_info.json)
# This will happily copy model_info.json or do nothing if folder empty.
COPY ./model /app/model

# Copy entrypoint and make executable
COPY ./entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# Default envs (non-sensitive defaults)
ENV MODEL_PATH=/app/model/model_pipeline.pkl
ENV MODEL_INFO_PATH=/app/model/model_info.json
ENV RELOAD_TOKEN=changeme

EXPOSE 8000

CMD ["/app/entrypoint.sh"]
