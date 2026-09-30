# ==============================================================================
# Stage 1: Build Stage (Dependency compilation & wheel building)
# ==============================================================================
FROM python:3.11-slim AS builder

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# Install build-time OS dependencies for compiling C-extensions (psycopg2, PyMuPDF, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create dedicated virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# ==============================================================================
# Stage 2: Production Runtime Stage (Slim, secure, non-root)
# ==============================================================================
FROM python:3.11-slim AS runner

LABEL maintainer="AgriSaarthi AI Team" \
      description="AgriSaarthi AI Multilingual Farm Advisory Backend" \
      version="1.0.0"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8000

# Install minimal runtime shared libraries (libpq for PostgreSQL connectivity)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy pre-built virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv

# Security Hardening: Create non-root system user and group
RUN groupadd -g 10001 agrigroup && \
    useradd -u 10001 -g agrigroup -s /bin/bash -m appuser

WORKDIR /app

# Pre-create data directories with appropriate permissions for ChromaDB persistence
RUN mkdir -p /app/data/chroma_db /app/data/books && \
    chown -R appuser:agrigroup /app

# Copy application source code with non-root ownership
COPY --chown=appuser:agrigroup . /app

# Switch to unprivileged user
USER appuser

EXPOSE 8000

# Docker Healthcheck checking endpoint responsiveness
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/docs')" || exit 1

# Production ASGI Command
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
