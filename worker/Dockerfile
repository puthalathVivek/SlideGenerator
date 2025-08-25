# Use lightweight Python Alpine image
FROM python:3.12-alpine

# Set working directory
WORKDIR /workspace

# Install system dependencies (needed for LLM SDKs, cryptography, etc.)
RUN apk add --no-cache gcc musl-dev libffi-dev openssl-dev

# Install Python dependencies
COPY requirements.txt /workspace/requirements.txt
RUN pip install --no-cache-dir -r /workspace/requirements.txt

# Copy worker code
COPY . /workspace

# Start Celery worker (use celery_app as entrypoint)
CMD ["celery", "-A", "worker.celery_app", "worker", "--loglevel=INFO"]
