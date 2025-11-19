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
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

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
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Expose port for health checks (if needed)
EXPOSE 8080

# Default command
CMD ["python", "bot/bot.py"]