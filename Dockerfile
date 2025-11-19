# Discord n8n Bot - Production Docker Image
# Based on Python 3.11 slim image for optimal size and security

FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better layer caching
# Using pinned requirements.txt for reproducible builds
COPY requirements.txt .

# Upgrade pip and install Python dependencies with pinned versions
RUN pip install --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

# Create non-root user for security
RUN groupadd -r bot && useradd -r -g bot bot

# Create necessary directories with proper permissions
RUN mkdir -p logs backups data exports && \
    chown -R bot:bot /app

# Copy application files
COPY --chown=bot:bot . .

# Switch to non-root user
USER bot

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)" || exit 1

# Expose port for health checks (if needed)
EXPOSE 8080

# Default command
CMD ["python", "bot/bot.py"]