# Base Image: The official lightweight Python 3.11 on Debian Linux
FROM python:3.15-slim

# Copy the 'uv' binary from the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set the working directory inside the container
WORKDIR /app

# Install system C-compilers needed for tree-sitter, greenlet, psycopg
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Leverage Docker layer caching: copy only dependency files first
COPY pyproject.toml uv.lock ./

# Install production dependencies into /app/.venv (skip dev tools like pytest)
RUN uv sync --frozen --no-dev --no-install-project

# Add the virtual environment to PATH so uvicorn/alembic work directly
ENV PATH="/app/.venv/bin:$PATH"

# Copy the backend application code into /app
COPY . .

# Run as a non-root user for container security
RUN useradd --create-home --shell /bin/bash appuser \
    && chown -R appuser:appuser /app

USER appuser

# Set Python environment variables
# - PYTHONPATH: Allows importing 'app.*' and 'services.*' seamlessly
ENV PYTHONPATH=/app

# - PYTHONUNBUFFERED: Flushes logs immediately to terminal without delay
ENV PYTHONUNBUFFERED=1

# Default fallback command (overridden per service in docker-compose.yml)
CMD ["uvicorn", "services.accounts.main:app", "--host", "0.0.0.0", "--port", "8001"]
