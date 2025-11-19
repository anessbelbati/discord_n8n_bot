# Setup Guide

This comprehensive guide will help you set up and deploy the Discord n8n Bot in your environment.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Discord Bot Setup](#discord-bot-setup)
3. [n8n Instance Setup](#n8n-instance-setup)
4. [Bot Configuration](#bot-configuration)
5. [Local Development](#local-development)
6. [Docker Deployment](#docker-deployment)
7. [Production Deployment](#production-deployment)
8. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required

- **Python 3.11+** (for local development)
- **Discord Account** with server administration permissions
- **n8n Instance** (self-hosted or cloud)

### Optional

- **Docker & Docker Compose** (for containerized deployment)
- **Git** (for cloning repository)
- **Code Editor** (VS Code recommended)

## Discord Bot Setup

### 1. Create Discord Application

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click **New Application**
3. Enter a name (e.g., "n8n Integration Bot")
4. Click **Create**

### 2. Configure Bot

1. Navigate to the **Bot** tab
2. Click **Add Bot** → **Yes, do it!**
3. **Reset Token** → Copy and save the token (this is your `BOT_TOKEN`)
4. Enable **Privileged Gateway Intents**:
   - ✅ **MESSAGE CONTENT INTENT**
   - ✅ **SERVER MEMBERS INTENT**

### 3. Configure OAuth2

1. Go to **OAuth2** → **URL Generator**
2. Select scopes:
   - ✅ **bot**
3. Select bot permissions:
   - ✅ **Send Messages**
   - ✅ **Read Message History**
   - ✅ **Attach Files**
   - ✅ **Embed Links**
   - ✅ **Use External Emojis**
4. Copy the generated URL
5. Paste URL in browser and invite bot to your server

### 4. Get Bot Information

- **Bot User ID**: Right-click your bot in Discord → "Copy User ID"
- **Server ID**: Right-click your server → "Copy Server ID"

## n8n Instance Setup

### Option 1: Cloud n8n

1. Sign up at [n8n.cloud](https://n8n.cloud)
2. Create your account and workspace
3. Note your n8n instance URL (e.g., `https://your-workspace.n8n.cloud`)

### Option 2: Self-hosted n8n

#### Docker Setup

```bash
# Create n8n directory
mkdir n8n
cd n8n

# Create docker-compose.yml
cat > docker-compose.yml << EOF
version: '3.8'

services:
  n8n:
    image: n8nio/n8n:latest
    container_name: n8n
    restart: unless-stopped
    ports:
      - "5678:5678"
    environment:
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=admin
      - N8N_BASIC_AUTH_PASSWORD=your_secure_password
      - WEBHOOK_URL=http://localhost:5678/
    volumes:
      - n8n_data:/home/node/.n8n

volumes:
  n8n_data:
EOF

# Start n8n
docker-compose up -d
```

#### Access n8n

1. Open `http://localhost:5678` in your browser
2. Login with your credentials
3. Create your first workflow

## Bot Configuration

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/discord-n8n-bot.git
cd discord-n8n-bot
```

### 2. Environment Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit configuration
nano .env
```

### 3. Required Configuration

```env
# Discord Bot Token (from Discord Developer Portal)
BOT_TOKEN=your_discord_bot_token_here

# n8n Instance URL
N8N_BASE_URL=https://your-n8n-instance.com

# Bot Owner (your Discord User ID)
BOT_OWNER_ID=your_discord_user_id_here

# Admin Role IDs (comma-separated, optional)
ADMIN_ROLE_IDS=123456789,987654321
```

### 4. Optional Configuration

```env
# Bot Settings
COMMAND_PREFIX=!
LOG_LEVEL=INFO
MAX_COMMANDS_PER_USER=10
WEBHOOK_TIMEOUT=30

# Security
ALLOW_LOCAL_WEBHOOKS=false
ENABLE_FILE_UPLOADS=true
ENABLE_AUDIT_LOG=true

# Rate Limiting
RATE_LIMIT_COMMAND_CREATION_PER_DAY=5
RATE_LIMIT_COMMANDS_PER_HOUR=50

# Backup Settings
BACKUP_RETENTION_DAYS=30
AUTO_BACKUP_ENABLED=true
```

### 5. Quotas, Rate Limits & Backups

The bot enforces multiple protective controls out-of-the-box:

- **Per-user command quota** (`MAX_COMMANDS_PER_USER`): limits how many custom commands a single admin can own.
- **Hourly execution limit** (`RATE_LIMIT_COMMANDS_PER_HOUR`): caps how many commands non-admin users can run every hour. Owners/admins bypass this limit.
- **Daily creation limit** (`RATE_LIMIT_COMMAND_CREATION_PER_DAY`): slows runaway command creation.
- **File uploads toggle** (`ENABLE_FILE_UPLOADS`): disable all file upload command creation and execution when set to `false`.
- **Audit logging** (`ENABLE_AUDIT_LOG`): turn admin action logging on/off without code changes.
- **Automatic backups** (`AUTO_BACKUP_ENABLED`): when enabled, the bot snapshots the full custom command registry after modifications and via a scheduled task. Use `BACKUP_RETENTION_DAYS` to trim old snapshots.

Set any rate limit to `0` to disable it entirely.

## Local Development

### 1. Python Setup

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Run the Bot

```bash
# Start the bot
python bot.py
```

### 3. Test Basic Functionality

In Discord, try these commands:

```
!ping          # Test bot connection
!info          # Show bot information
!help          # Show help menu
!testwebhook   # Test n8n connectivity
```

## Docker Deployment

### 1. Build and Run

```bash
# Build and run with Docker Compose
docker-compose up -d

# Check logs
docker-compose logs -f bot

# Check status
docker-compose ps
```

### 2. Development with Docker

```bash
# Use development configuration
docker-compose -f docker-compose.dev.yml up -d

# Include n8n for local testing
docker-compose -f docker-compose.dev.yml --profile n8n up -d
```

### 3. Environment Files

Create `.env` file for production:

```env
BOT_TOKEN=your_production_token
N8N_BASE_URL=https://your-production-n8n.com
LOG_LEVEL=INFO
ALLOW_LOCAL_WEBHOOKS=false
```

## Production Deployment

### 1. Server Requirements

- **CPU**: 1+ cores
- **RAM**: 512MB+ recommended
- **Storage**: 1GB+ for logs and backups
- **Network**: Stable internet connection

### 2. Security Setup

```bash
# Create dedicated user (Linux)
sudo useradd -m -s /bin/false discordbot

# Set proper permissions
sudo chown -R discordbot:discordbot /path/to/discord-n8n-bot
sudo chmod 755 /path/to/discord-n8n-bot
```

### 3. Production Docker Compose

```yaml
version: '3.8'

services:
  bot:
    build: .
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
      - ./backups:/app/backups
    networks:
      - bot-network
    deploy:
      resources:
        limits:
          memory: 512M
          cpus: '0.5'
```

### 4. SSL/HTTPS Setup

If using a reverse proxy:

```nginx
# /etc/nginx/sites-available/discord-bot
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 5. Monitoring

```bash
# Health check script
#!/bin/bash
# health-check.sh

CONTAINER_NAME="discord-n8n-bot"
HEALTH_URL="http://localhost:8080/health"

if ! docker ps | grep -q $CONTAINER_NAME; then
    echo "Container not running"
    exit 1
fi

if ! curl -f $HEALTH_URL > /dev/null 2>&1; then
    echo "Health check failed"
    docker-compose restart bot
    exit 1
fi

echo "Bot is healthy"
```

## Creating Your First Commands

### 1. Test Webhook Connectivity

```
!testwebhook
```

### 2. Create Simple Command

```
!addcommand weather https://your-n8n-instance.com/webhook/weather
```

### 3. Test New Command

```
!weather New York
```

### 4. Create Command with Parameters

```
!addcommand invoice https://your-n8n-instance.com/webhook/invoice invoice_id
```

### 5. Test Parameter Command

```
!invoice INV-12345
```

## Troubleshooting

### Common Issues

#### Bot Not Responding

**Symptoms**: No response to any commands
**Solutions**:
1. Check if bot is online in Discord
2. Verify `BOT_TOKEN` is correct
3. Check bot logs: `docker-compose logs bot`

```
# Check bot status
docker-compose ps

# View recent logs
docker-compose logs --tail=50 bot
```

#### Webhook Errors

**Symptoms**: "n8n service unavailable" messages
**Solutions**:
1. Verify `N8N_BASE_URL` is correct
2. Test webhook connectivity: `!testwebhook`
3. Check n8n instance is running
4. Verify webhook endpoints exist in n8n

#### Permission Errors

**Symptoms**: "You don't have permission" messages
**Solutions**:
1. Check `ADMIN_ROLE_IDS` configuration
2. Verify user has the specified role
3. Check `BOT_OWNER_ID` is correct
4. Ensure bot has proper Discord permissions

#### File Upload Issues

**Symptoms**: File commands not working
**Solutions**:
1. Check `ENABLE_FILE_UPLOADS=true`
2. Verify bot has "Attach Files" permission
3. Check Discord file size limits
4. Verify n8n webhook can handle binary data

### Debug Mode

Enable debug logging:

```env
LOG_LEVEL=DEBUG
DEV_MODE=true
```

### Log Analysis

Check log files for errors:

```bash
# View logs
tail -f logs/bot_$(date +%Y%m%d).log

# Search for errors
grep "ERROR" logs/bot_*.log

# Check webhook calls
grep "webhook" logs/bot_*.log
```

### Performance Issues

Monitor resource usage:

```bash
# Docker stats
docker stats

# System resources
htop
df -h
```

### Getting Help

1. **Documentation**: Check full docs at `docs/`
2. **Issues**: [GitHub Issues](https://github.com/yourusername/discord-n8n-bot/issues)
3. **Discord**: Join our community Discord
4. **Logs**: Collect logs when reporting issues

### Backup and Recovery

#### Manual Backup

```bash
# Backup configuration
cp data/custom_commands.json backups/custom_commands_$(date +%Y%m%d_%H%M%S).json

# Backup logs
tar -czf backups/logs_$(date +%Y%m%d_%H%M%S).tar.gz logs/
```

#### Restore from Backup

```bash
# Stop bot
docker-compose down

# Restore commands
cp backups/custom_commands_20240115_120000.json data/custom_commands.json

# Restart bot
docker-compose up -d
```

---

## Next Steps

- **Explore Examples**: Check `examples/n8n-workflows.json`
- **Customize Commands**: Use `!addcommand` to create custom workflows
- **Set Up Monitoring**: Configure logging and alerts
- **Scale Deployment**: Add load balancing if needed
- **Security Review**: Review security best practices

For more advanced configurations and use cases, see the [Advanced Configuration](advanced-configuration.md) guide.