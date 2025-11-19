# Enhanced Logging & Health Check Documentation

## Overview

This document describes the enhanced logging and health check features added to the Discord n8n Bot. These improvements provide better operational visibility, automated log rotation, structured logging with context, and real-time health monitoring.

## Enhanced Logging

### Features

- **Log Rotation**: Automatic log rotation using `TimedRotatingFileHandler`
- **Structured Logging**: JSON-formatted logs with contextual metadata
- **Contextual Loggers**: Automatic injection of Discord context (user, guild, channel, command)
- **Audit Logging**: Separate audit log for admin actions
- **Configurable Handlers**: Separate configuration for console and file handlers

### Configuration

Environment variables for logging configuration:

```bash
# Basic logging
LOG_LEVEL=INFO                    # DEBUG, INFO, WARNING, ERROR, CRITICAL
ENABLE_AUDIT_LOG=true             # Enable separate audit logging

# Advanced logging (optional)
ENABLE_ADVANCED_LOGGING=false     # Enable advanced features
ENABLE_PERFORMANCE_MONITORING=false # Enable performance metrics
```

### Log Files

The enhanced logging system creates the following log files in the `logs/` directory:

- `bot.log` - Main application log (rotates daily, keeps 30 backups)
- `audit.log` - Admin action audit log (if `ENABLE_AUDIT_LOG=true`)
- `bot.log.YYYY-MM-DD` - Rotated log files

### Structured Log Format

File logs use JSON structure for better parsing and analysis:

```json
{
  "timestamp": "2024-01-15T10:30:45.123456+00:00",
  "level": "INFO",
  "logger": "command_execution",
  "message": "Command 'weather' executed successfully",
  "module": "enhanced_logging",
  "function": "log_command_execution",
  "line": 142,
  "command": "weather",
  "user_id": "123456789",
  "user_name": "TestUser",
  "guild_id": "987654321",
  "guild_name": "TestGuild",
  "channel_id": "111222333",
  "success": true,
  "execution_time": 0.75
}
```

### Usage Examples

#### Basic Enhanced Logging

```python
from bot.enhanced_logging import setup_enhanced_logging

# Setup enhanced logging with rotation
logger = setup_enhanced_logging(
    log_level="INFO",
    enable_rotation=True,
    structured_console=False,  # Human-readable console
    structured_file=True       # JSON file logs
)
```

#### Contextual Logging

```python
from bot.enhanced_logging import get_contextual_logger

# Get logger with automatic Discord context
logger = get_contextual_logger(
    name="command_handler",
    command="weather",
    user_id=123456789,
    user_name="TestUser",
    guild_id=987654321,
    guild_name="TestGuild"
)

logger.info("Command processing started")
```

#### Command Execution Logging

```python
from bot.enhanced_logging import log_command_execution

# Log command execution with full context
log_command_execution(
    command="weather",
    user_id=123456789,
    user_name="TestUser",
    guild_id=987654321,
    guild_name="TestGuild",
    channel_id=111222333,
    success=True,
    execution_time=0.75
)
```

#### Admin Action Logging

```python
from bot.enhanced_logging import log_admin_action

# Log admin action for audit
log_admin_action(
    action="create_command",
    user_id=123456789,
    user_name="AdminUser",
    details="Created command 'testcmd' with webhook",
    guild_id=987654321,
    guild_name="AdminGuild"
)
```

## Health Check System

### Features

- **Lightweight HTTP Server**: Built with aiohttp for minimal overhead
- **Multiple Endpoints**: Health, readiness, detailed status, and metrics
- **Real-time Bot Status**: Checks Discord connection and latency
- **Prometheus Metrics**: Optional metrics export for monitoring systems
- **Docker Integration**: Native Docker health check support

### Endpoints

#### `/health` (Basic Health Check)
Always returns 200 if the health server is running. Used for basic liveness checks.

```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:45.123456+00:00",
  "uptime": 3600.5
}
```

#### `/ready` (Readiness Probe)
Returns 200 only if the bot is ready to handle Discord commands.

```json
{
  "status": "ready",
  "timestamp": "2024-01-15T10:30:45.123456+00:00",
  "discord_latency": 0.1,
  "ping_time": 0.05
}
```

#### `/status` (Detailed Status)
Comprehensive status information including bot statistics.

```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:45.123456+00:00",
  "uptime": 3600.5,
  "bot": {
    "is_ready": true,
    "connected": true,
    "latency": 0.1,
    "guilds": 5,
    "user_count": 1250,
    "user": {
      "id": "123456789",
      "username": "TestBot",
      "discriminator": "1234"
    }
  },
  "server": {
    "host": "0.0.0.0",
    "port": 8080,
    "last_discord_ping": 0.05
  }
}
```

#### `/metrics` (Basic Metrics)
Simple metrics for monitoring. Supports JSON and Prometheus formats.

JSON format (default):
```json
{
  "timestamp": "2024-01-15T10:30:45.123456+00:00",
  "uptime_seconds": 3600.5,
  "bot_ready": 1,
  "discord_latency_ms": 100,
  "guild_count": 5,
  "last_ping_ms": 50
}
```

Prometheus format (`?format=prometheus`):
```
# HELP bot_uptime_seconds Bot uptime in seconds
# TYPE bot_uptime_seconds gauge
bot_uptime_seconds 3600.5

# HELP bot_ready Bot readiness status
# TYPE bot_ready gauge
bot_ready 1

# HELP bot_discord_latency_ms Discord API latency in milliseconds
# TYPE bot_discord_latency_ms gauge
bot_discord_latency_ms 100
```

### Configuration

Environment variables for health check configuration:

```bash
# Health check server
HEALTH_CHECK_HOST=0.0.0.0    # Server bind address
HEALTH_CHECK_PORT=8080        # Server port
```

### Docker Integration

The health check system integrates with Docker's native health checking:

#### Dockerfile
```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1
```

#### Docker Compose
```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 40s
```

### Health Check States

| State | Description | HTTP Status | Container Health |
|-------|-------------|-------------|------------------|
| `healthy` | Health server running | 200 | healthy |
| `ready` | Bot connected to Discord | 200 | healthy |
| `degraded` | High Discord latency (>10s) | 200 | healthy (with warning) |
| `not_ready` | Bot not connected | 503 | unhealthy |
| `error` | Health check failed | 503 | unhealthy |

## Monitoring & Operations

### Log Monitoring

#### Using `jq` for JSON Log Parsing
```bash
# View all command executions
jq 'select(.command)' logs/bot.log

# View errors with context
jq 'select(.level == "ERROR")' logs/bot.log

# View admin actions
jq 'select(.logger == "admin_audit")' logs/audit.log

# View command execution times
jq 'select(.execution_time) | {command, execution_time, user_name}' logs/bot.log
```

#### Log Rotation Management
```bash
# List rotated log files
ls -la logs/bot.log.*

# Clean old logs (older than 30 days)
find logs/ -name "bot.log.*" -mtime +30 -delete
```

### Health Check Monitoring

#### Using curl
```bash
# Basic health check
curl http://localhost:8080/health

# Readiness check
curl http://localhost:8080/ready

# Detailed status
curl http://localhost:8080/status

# Metrics (JSON)
curl http://localhost:8080/metrics

# Metrics (Prometheus)
curl http://localhost:8080/metrics?format=prometheus
```

#### Using wget
```bash
# Health check with exit code
wget -q --spider http://localhost:8080/health
echo $?  # 0 = healthy, non-zero = unhealthy
```

### Docker Health Monitoring

#### Check Container Health
```bash
# View health status
docker ps --format "table {{.Names}}\t{{.Status}}"

# View health check logs
docker inspect discord-n8n-bot | jq '.[0].State.Health'

# Monitor health changes
docker events --filter container=discord-n8n-bot --filter event=health_status
```

#### Health Check Troubleshooting
```bash
# Test health check manually
docker exec discord-n8n-bot curl -f http://localhost:8080/health

# View bot logs
docker logs discord-n8n-bot

# View health check logs specifically
docker logs discord-n8n-bot | grep health
```

## Integration Examples

### Kubernetes Liveness/Readiness Probes

```yaml
apiVersion: v1
kind: Pod
spec:
  containers:
  - name: discord-bot
    image: discord-n8n-bot:latest
    ports:
    - containerPort: 8080
    livenessProbe:
      httpGet:
        path: /health
        port: 8080
      initialDelaySeconds: 30
      periodSeconds: 10
    readinessProbe:
      httpGet:
        path: /ready
        port: 8080
      initialDelaySeconds: 5
      periodSeconds: 5
```

### Prometheus Monitoring

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'discord-bot'
    static_configs:
      - targets: ['bot-host:8080']
    metrics_path: '/metrics'
    params:
      format: ['prometheus']
```

### Grafana Dashboard

Key metrics to monitor:
- `bot_uptime_seconds` - Bot uptime
- `bot_ready` - Bot readiness status (0/1)
- `bot_discord_latency_ms` - Discord API latency
- `bot_guild_count` - Number of connected guilds

Alert thresholds:
- Discord latency > 1000ms (warning)
- Discord latency > 5000ms (critical)
- Bot not ready for > 60 seconds (critical)

## Troubleshooting

### Common Issues

#### Health Check Returns 503
1. Check if bot is connected to Discord
2. Verify Discord token is valid
3. Check network connectivity to Discord API
4. Review bot logs for connection errors

#### Log Rotation Not Working
1. Verify disk space is available
2. Check file permissions on logs directory
3. Ensure backup count is reasonable (default: 30)
4. Monitor log file sizes

#### High Memory Usage
1. Check log rotation frequency
2. Reduce backup count if needed
3. Monitor structured logging overhead
4. Consider log level adjustments

### Debug Commands

```bash
# Test health endpoints
curl -v http://localhost:8080/health
curl -v http://localhost:8080/ready
curl -v http://localhost:8080/status

# Check log files
tail -f logs/bot.log
tail -f logs/audit.log

# Monitor log rotation
watch -n 1 'ls -la logs/'

# Check Discord connectivity
python -c "
import asyncio
from bot.health_check import check_discord_connectivity
print(asyncio.run(check_discord_connectivity('YOUR_BOT_TOKEN')))
"
```

## Performance Considerations

### Logging Performance
- Structured logging adds minimal overhead (~10-15%)
- Log rotation prevents disk space issues
- Console logs remain human-readable for development
- File logs use JSON for machine processing

### Health Check Performance
- Health server uses < 5MB memory
- Endpoints respond in < 10ms
- Discord API calls are cached for 30 seconds
- No impact on bot command performance

### Resource Usage
- Enhanced logging: ~10-15% CPU overhead during high activity
- Health check server: ~1-2MB memory
- Log rotation: Minimal impact, occurs at midnight
- Audit logging: Depends on admin activity level

## Migration Guide

### From Basic Logging
1. Update imports:
   ```python
   # Old
   from bot.utils import setup_logging
   
   # New
   from bot.enhanced_logging import setup_enhanced_logging
   ```

2. Update setup:
   ```python
   # Old
   logger = setup_logging(log_level)
   
   # New
   logger = setup_enhanced_logging(
       log_level=log_level,
       enable_rotation=True,
       structured_console=False,
       structured_file=True
   )
   ```

3. Add contextual logging:
   ```python
   from bot.enhanced_logging import get_contextual_logger
   
   logger = get_contextual_logger(
       name="my_component",
       command=command_name,
       user_id=user_id,
       user_name=user_name
   )
   ```

### Health Check Integration
1. Update Dockerfile to include curl
2. Update health check commands
3. Expose port 8080 if needed
4. Configure monitoring endpoints

## Security Considerations

### Logging Security
- Audit logs capture all admin actions
- Structured logs don't contain sensitive data by default
- Log files should have appropriate permissions (644)
- Consider log encryption for sensitive environments

### Health Check Security
- Health endpoints don't expose sensitive information
- No authentication required (internal monitoring)
- Consider network policies for production
- Rate limiting not implemented (trusted network)

### Recommendations
- Restrict health endpoint access to monitoring systems
- Implement log aggregation and monitoring
- Set up alerts for unhealthy states
- Regular log backup and cleanup procedures