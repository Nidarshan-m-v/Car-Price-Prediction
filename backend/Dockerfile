# Backend Dockerfile

# Use a lean base image for a small final container
FROM python:3.11-slim

# Set environment variables for Python's behavior
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set the working directory inside the container
WORKDIR /app

# Install system dependencies needed for various Python packages AND the AWS CLI dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    g++ \
    curl \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# === NEW STEP: Install AWS CLI ===
# This enables the entrypoint.sh script to use 'aws s3 cp'
RUN curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip" \
    && unzip awscliv2.zip \
    && ./aws/install \
    && rm -rf awscliv2.zip aws

# 1. Copy requirements file and install dependencies
# Build Context: Project Root (the '.' in the build command)
COPY ./requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# 2. Copy the application code (now correct based on your final folder structure)
COPY ./app /app/app

# 3. Copy model artifacts (local placeholder model and info)
# These are only used if S3_MODEL_URI is NOT set. We keep them small.
COPY ./model /app/model

# 4. Copy entrypoint script
COPY ./entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# Set default environment variables for the application
ENV MODEL_PATH=/app/model/model_pipeline.pkl
ENV MODEL_INFO_PATH=/app/model/model_info.json
ENV RELOAD_TOKEN=changeme

# Expose the port the FastAPI service runs on
EXPOSE 8000

# The command to run the application via the entrypoint script
CMD ["/app/entrypoint.sh"]