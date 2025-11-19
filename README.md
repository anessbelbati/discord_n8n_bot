# 🤖 Discord n8n Bot

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](https://www.docker.com/)
[![n8n](https://img.shields.io/badge/n8n-integrated-orange.svg)](https://n8n.io/)

A modular, secure, open-source Discord bot that allows non-technical users to create custom commands dynamically through Discord interface, with full bidirectional communication to n8n workflows.

## ✨ Features

- 🔧 **Dynamic Command Creation** - Create new Discord commands without writing code
- 🌐 **n8n Integration** - Seamless webhook communication with n8n workflows
- 📁 **File Upload Support** - Handle file attachments in commands
- 🔒 **Security-First Design** - Input validation, SSRF protection, access control
- 📊 **Admin Management** - Complete command lifecycle management
- 🐳 **Docker Ready** - Production-ready containerization
- 📝 **Enhanced Logging** - Structured logs with rotation and contextual metadata
- 🔍 **Health Monitoring** - Real-time health checks and readiness probes
- 🔄 **Hot Reloading** - Update commands without bot restart
- 💾 **Backup & Restore** - Automatic backup of command configurations

## 🚀 Quick Start

### Prerequisites

- Python 3.11+ or Docker
- Discord bot token
- n8n instance (optional for testing)

### 1. Create Discord Bot

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create **New Application** → Add **Bot**
3. Enable **Message Content Intent** and **Server Members Intent**
4. Copy the **Bot Token**
5. Generate OAuth2 URL with **bot** scope and **Send Messages** permission
6. Invite bot to your server

### 2. Set Up Environment

```bash
# Clone the repository
git clone https://github.com/yourusername/discord-n8n-bot.git
cd discord-n8n-bot

# Copy environment template
cp .env.example .env

# Edit .env with your configuration
nano .env
```

### 3. Run the Bot

**Option A: Python (Development)**
```bash
# Install dependencies
pip install -r requirements.txt

# Run the bot
python bot.py
```

**Option B: Docker (Production)**
```bash
# Build and run with Docker Compose
docker-compose up -d

# Check logs
docker-compose logs -f bot
```

### 4. Create Your First Command

```bash
# In Discord, as an admin:
!addcommand weather https://your-n8n-instance.com/webhook/weather

# Test the new command:
!weather New York
```

## 📖 Usage Guide

### Basic Commands

| Command | Description | Usage |
|---------|-------------|-------|
| `!help` | Show help menu | `!help [command]` |
| `!ping` | Test bot connection | `!ping` |
| `!info` | Show bot information | `!info` |
| `!testwebhook` | Test n8n connectivity | `!testwebhook` |

### Admin Commands

| Command | Description | Usage |
|---------|-------------|-------|
| `!addcommand` | Create simple command | `!addcommand <name> <webhook_url> [params...]` |
| `!addfilecommand` | Create file upload command | `!addfilecommand <name> <webhook_url> [params...]` |
| `!listcommands` | List all custom commands | `!listcommands` |
| `!removecommand` | Remove a command | `!removecommand <name>` |
| `!reload` | Reload commands | `!reload [cog_name]` |
| `!exportcommands` | Export command configurations | `!exportcommands` |
| `!cleanupbackups` | Clean old backups | `!cleanupbackups [days]` |

### Command Creation Examples

**Simple Command:**
```bash
!addcommand weather https://n8n.example.com/webhook/weather
```
Usage: `!weather New York`

**Command with Parameters:**
```bash
!addcommand invoice https://n8n.example.com/webhook/invoice invoice_id
```
Usage: `!invoice INV-12345`

**Multi-Parameter Command:**
```bash
!addcommand report https://n8n.example.com/webhook/report report_type date_range
```
Usage: `!report sales 2024-01`

**File Upload Command:**
```bash
!addfilecommand convert https://n8n.example.com/webhook/convert output_format
```
Usage: `!convert pdf` (attach file) or `!convert_url pdf <file_url>`

## 🔧 Configuration

### Environment Variables

Required variables:
- `BOT_TOKEN` - Discord bot token
- `N8N_BASE_URL` - n8n instance URL

Optional variables:
- `COMMAND_PREFIX` - Command prefix (default: `!`)
- `LOG_LEVEL` - Logging level (default: `INFO`)
- `MAX_COMMANDS_PER_USER` - Max custom commands per user (default: `10`)
- `WEBHOOK_TIMEOUT` - Webhook timeout in seconds (default: `30`)
- `ADMIN_ROLE_IDS` - Discord role IDs for admin access
- `ALLOW_LOCAL_WEBHOOKS` - Allow localhost webhooks (development only)

### Security Settings

- `ALLOW_LOCAL_WEBHOOKS=false` - Prevents SSRF attacks
- `ENABLE_FILE_UPLOADS=true` - Control file upload features
- `ENABLE_AUDIT_LOG=true` - Log admin actions
- `RATE_LIMIT_COMMAND_CREATION_PER_DAY=5` - Prevent spam

## 🏗️ Architecture

### Project Structure

```
discord-n8n-bot/
├── bot/                    # Core bot logic
│   ├── bot.py             # Main entry point
│   ├── config.py          # Configuration management
│   ├── validators.py      # Input validation
│   └── utils.py           # Utility functions
├── cogs/                  # Command modules
│   ├── admin.py           # Admin commands
│   ├── help.py            # Help system
│   └── examples.py        # Example commands
├── templates/             # Code generation templates
│   ├── simple_command.py
│   ├── single_param.py
│   ├── multi_param.py
│   ├── file_upload.py
│   └── async_command.py
├── logs/                  # Runtime logs
├── backups/               # Command backups
└── data/                  # Command registry
```

### Security Features

- **Input Validation** - Comprehensive validation for all user inputs
- **SSRF Prevention** - Blocks private IP ranges and localhost
- **Access Control** - Role-based admin permissions
- **Rate Limiting** - Prevent command creation spam
- **Code Injection Prevention** - Template-based generation only
- **Audit Logging** - Track all admin actions

## 🐳 Docker Deployment

### Production Deployment

```bash
# Start production stack
docker-compose up -d

# Scale if needed
docker-compose up -d --scale bot=2

# Update and restart
docker-compose pull
docker-compose up -d --force-recreate
```

### Development Deployment

```bash
# Start development environment
docker-compose -f docker-compose.dev.yml up -d

# Include n8n for local development
docker-compose -f docker-compose.dev.yml --profile n8n up -d

# View logs
docker-compose -f docker-compose.dev.yml logs -f bot
```

### Monitoring & Health Checks

The bot includes comprehensive health monitoring endpoints:

```bash
# Check bot health
curl http://localhost:8080/health

# Check bot readiness (Discord connection)
curl http://localhost:8080/ready

# View detailed status
curl http://localhost:8080/status

# View metrics (JSON format)
curl http://localhost:8080/metrics

# View metrics (Prometheus format)
curl http://localhost:8080/metrics?format=prometheus
```

#### Docker Health Monitoring

```bash
# View container health status
docker ps --format "table {{.Names}}\t{{.Status}}"

# View health check logs
docker inspect discord-n8n-bot | jq '.[0].State.Health'

# Monitor health changes
docker events --filter container=discord-n8n-bot --filter event=health_status
```

#### Log Monitoring

```bash
# View structured logs with jq
jq 'select(.command)' logs/bot.log

# View admin actions
jq 'select(.logger == "admin_audit")' logs/audit.log

# View errors with context
jq 'select(.level == "ERROR")' logs/bot.log
```

### Monitoring

```bash
# Health check
docker-compose ps

# Resource usage
docker stats

# Logs
docker-compose logs -f bot
```

## 🔗 n8n Integration

### Webhook Payload Format

The bot sends structured payloads to n8n webhooks:

```json
{
  "user": "username",
  "user_id": "123456789",
  "channel_id": "987654321",
  "command": "weather",
  "guild_id": "555666777",
  "timestamp": "2024-01-15T10:30:00Z",
  "location": "New York"
}
```

### Example n8n Workflow

1. **Discord Trigger** - Receive webhook from bot
2. **HTTP Request** - Call external API (weather service)
3. **Code** - Process response data
4. **Discord Bot** - Send results back to Discord

### Discord Response Node

In n8n, use the Discord Bot node to send responses:

```json
{
  "channelId": "{{ $json.channel_id }}",
  "content": "The weather in {{ $json.location }} is sunny, 72°F"
}
```

## 🔒 Security Best Practices

### Production Deployment

1. **Environment Variables** - Never commit `.env` files
2. **HTTPS Only** - Use HTTPS for n8n webhooks
3. **Network Security** - Use firewalls and VPNs
4. **Regular Updates** - Keep dependencies updated
5. **Backup Strategy** - Regular automated backups

### Admin Security

1. **Role-Based Access** - Limit admin commands to trusted roles
2. **Audit Logs** - Monitor command creation and usage
3. **Rate Limiting** - Prevent abuse and spam
4. **Input Validation** - All inputs are validated and sanitized
5. **Error Handling** - Don't expose internal errors to users

## 📚 Documentation

- **[Enhanced Logging & Health Checks](docs/LOGGING_HEALTHCHECK.md)** - Detailed guide for logging and monitoring features
- **[Project Documentation](PROJECT_DOCUMENTATION.md)** - Comprehensive technical documentation
- **[Contributing Guide](CONTRIBUTING.md)** - Development and contribution guidelines
- **[Changelog](CHANGELOG.md)** - Version history and updates

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Development Setup

```bash
# Clone repository
git clone https://github.com/yourusername/discord-n8n-bot.git
cd discord-n8n-bot

# Install development dependencies
pip install -r requirements-dev.txt

# Set up pre-commit hooks
pre-commit install

# Run tests
pytest

# Code formatting
black .
isort .
flake8 .
```

### Pull Request Process

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📝 Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and updates.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙋‍♂️ Support

- **Documentation**: [Full Documentation](docs/)
- **Issues**: [GitHub Issues](https://github.com/yourusername/discord-n8n-bot/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/discord-n8n-bot/discussions)
- **Community**: [Discord Server](https://discord.gg/yourserver)

## 🙏 Acknowledgments

- [n8n](https://n8n.io/) - Workflow automation platform
- [discord.py](https://discordpy.readthedocs.io/) - Discord API wrapper
- [Docker](https://www.docker.com/) - Containerization platform

---

**⭐ Star this repository if it helped you!**