# Environment Variables Reference

Complete documentation of all environment variables used by the Discord n8n Bot.

## Quick Reference

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `BOT_TOKEN` | String | Yes | - | Discord bot token |
| `N8N_BASE_URL` | URL | Yes | - | n8n instance URL |
| `COMMAND_PREFIX` | String | No | `!` | Command prefix |
| `LOG_LEVEL` | String | No | `INFO` | Logging level |
| `MAX_COMMANDS_PER_USER` | Integer | No | `10` | Max custom commands per user |
| `WEBHOOK_TIMEOUT` | Integer | No | `30` | Webhook timeout in seconds |
| `BOT_OWNER_ID` | Integer | No | - | Discord user ID of bot owner |
| `ADMIN_ROLE_IDS` | String | No | - | Comma-separated role IDs |
| `ALLOWED_GUILD_IDS` | String | No | - | Comma-separated guild IDs (empty = all allowed) |
| `ALLOW_LOCAL_WEBHOOKS` | Boolean | No | `false` | Allow localhost webhooks (dev only) |
| `ENABLE_FILE_UPLOADS` | Boolean | No | `true` | Enable file upload feature |
| `ENABLE_AUDIT_LOG` | Boolean | No | `true` | Enable audit logging |
| `BACKUP_RETENTION_DAYS` | Integer | No | `30` | Backup retention period |
| `AUTO_BACKUP_ENABLED` | Boolean | No | `true` | Enable automatic backups |
| `RATE_LIMIT_COMMAND_CREATION_PER_DAY` | Integer | No | `5` | Command creation rate limit |
| `RATE_LIMIT_COMMANDS_PER_HOUR` | Integer | No | `50` | General command rate limit |

## Detailed Configuration

### Required Variables

#### BOT_TOKEN
- **Type**: String
- **Required**: Yes
- **Example**: `BOT_TOKEN=MjM4NDk0NzU4OTc4NDk2NTEy.Cu1z1Q.7sSfRiJ2nQJ8NT40Hm14wWgm`
- **Description**: Discord bot token from the Developer Portal. Keep this secret!
- **Where to get**: 
  1. Go to https://discord.com/developers/applications
  2. Select your application
  3. Go to Bot tab
  4. Copy the token under "TOKEN"
  5. Store securely in `.env` (never commit)

#### N8N_BASE_URL
- **Type**: URL (string)
- **Required**: Yes
- **Production Example**: `N8N_BASE_URL=https://n8n.example.com`
- **Development Example**: `N8N_BASE_URL=http://n8n:5678` (with docker-compose)
- **Description**: Base URL of the n8n instance. Must include protocol (http/https).
- **Security Notes**:
  - **Production**: HTTPS only. HTTP will be rejected in production mode.
  - **Development**: Can use HTTP with local/private IPs when `ALLOW_LOCAL_WEBHOOKS=true`
  - Path component is optional (trailing slashes handled automatically)

### Optional Bot Settings

#### COMMAND_PREFIX
- **Type**: String
- **Default**: `!`
- **Example**: `COMMAND_PREFIX=!` or `COMMAND_PREFIX=/`
- **Description**: The prefix used for all bot commands. Can be any single character or string.

#### LOG_LEVEL
- **Type**: String (enum)
- **Default**: `INFO`
- **Valid Values**: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`
- **Examples**:
  - `LOG_LEVEL=DEBUG` - Verbose logging (development)
  - `LOG_LEVEL=INFO` - Standard logging (production)
  - `LOG_LEVEL=ERROR` - Errors only
- **Description**: Controls verbosity of bot logs.
- **Recommendations**:
  - Development: `DEBUG` for detailed troubleshooting
  - Production: `INFO` for normal operation, `WARNING` for minimal logging

#### MAX_COMMANDS_PER_USER
- **Type**: Integer
- **Default**: `10`
- **Valid Range**: 1-100+
- **Example**: `MAX_COMMANDS_PER_USER=10`
- **Description**: Maximum number of custom commands a single user can create.
- **Notes**:
  - Prevents single user from filling bot with commands
  - Applies across all servers
  - BOT_OWNER can exceed this limit

#### WEBHOOK_TIMEOUT
- **Type**: Integer (seconds)
- **Default**: `30`
- **Valid Range**: 1-300 seconds
- **Example**: `WEBHOOK_TIMEOUT=30`
- **Description**: How long to wait for n8n webhook response before timing out.
- **Notes**:
  - Includes n8n processing time
  - Discord has ~3 second interaction deadline
  - Higher values for complex workflows, lower for snappy response

#### BOT_OWNER_ID
- **Type**: Integer
- **Default**: Not set
- **Example**: `BOT_OWNER_ID=123456789123456789`
- **Description**: Discord user ID of the bot owner (enables owner-only commands).
- **Where to get**: Right-click your Discord profile → "Copy User ID"
- **Notes**:
  - Optional but recommended for production
  - Owner can execute commands in any server
  - Bypasses normal permission checks

### Security & Access Control

#### ADMIN_ROLE_IDS
- **Type**: String (comma-separated integers)
- **Default**: Empty (no admin roles)
- **Example**: `ADMIN_ROLE_IDS=123456789,987654321`
- **Description**: Discord role IDs that have access to admin commands.
- **Where to get roles**: Right-click Discord role → "Copy Role ID"
- **Admin Commands** (restricted to these roles or bot owner):
  - `!addcommand`
  - `!addfilecommand`
  - `!removecommand`
  - `!listcommands`
  - `!reload`
  - `!exportcommands`
  - `!cleanupbackups`
- **Notes**:
  - Empty = only bot owner can execute admin commands
  - Multiple roles: comma-separated, no spaces after commas
  - Members with these roles can execute admin commands in any server where bot is present

#### ALLOWED_GUILD_IDS
- **Type**: String (comma-separated integers)
- **Default**: Empty (all guilds allowed)
- **Example**: `ALLOWED_GUILD_IDS=123456789,987654321`
- **Description**: Whitelist of Discord server IDs where bot is active.
- **Where to get guilds**: Right-click Discord server → "Copy Server ID"
- **Notes**:
  - Empty = bot works in all servers where it's installed
  - Non-empty = bot ignores commands from servers not in this list
  - Useful for restricting to specific organizations

### Security Settings

#### ALLOW_LOCAL_WEBHOOKS
- **Type**: Boolean (`true` or `false`)
- **Default**: `false`
- **Example**: `ALLOW_LOCAL_WEBHOOKS=true` (dev) or `ALLOW_LOCAL_WEBHOOKS=false` (prod)
- **Description**: Controls whether localhost/private IP webhooks are allowed.
- **Security**: 
  - **Production**: MUST be `false` to prevent SSRF (Server-Side Request Forgery) attacks
  - **Development**: Can be `true` for local n8n instances
- **Blocked Ranges** (when `false`):
  - `localhost`, `127.0.0.1`, `::1`
  - `10.0.0.0/8`
  - `192.168.0.0/16`
  - `172.16.0.0/12`
- **Blocked Ports**: `1`, `11`, `13`, `15`, `17`, `19`, `20`, `21`, `22`, `23`, `25`, `37`, `42`, `43`, `49`, `53`, `69`, `77`, `79`, `87`, `95`, `101`, `102`, `103`, `104`, `109`, `110`, `111`, `113`, `115`, `117`, `119`, `123`, `125`, `135`, `139`, `143`, `179`, `389`, `427`, `443`, `427`, `465`, `512`, `513`, `514`, `515`, `526`, `530`, `531`, `532`, `540`, `548`, `556`, `563`, `587`, `601`, `636`, `993`, `995`, `2049`, `3659`, `4045`, `5060`, `5061`, `6000`, `10080`

#### ENABLE_FILE_UPLOADS
- **Type**: Boolean (`true` or `false`)
- **Default**: `true`
- **Example**: `ENABLE_FILE_UPLOADS=true` or `ENABLE_FILE_UPLOADS=false`
- **Description**: Controls whether users can upload files in custom commands.
- **File Limits**:
  - Standard Discord servers: 8 MB
  - Boosted Discord servers: Up to 100 MB
  - Configured by Discord, not this bot
- **Notes**:
  - Disable if your n8n workflows don't handle files
  - Improves security by reducing attack surface

#### ENABLE_AUDIT_LOG
- **Type**: Boolean (`true` or `false`)
- **Default**: `true`
- **Example**: `ENABLE_AUDIT_LOG=true`
- **Description**: Enables audit logging of admin actions.
- **Logged Actions**:
  - Command creation (`!addcommand`, `!addfilecommand`)
  - Command deletion (`!removecommand`)
  - Bot reload (`!reload`)
  - Command export (`!exportcommands`)
  - Backup cleanup (`!cleanupbackups`)
- **Log Location**: `logs/bot_YYYYMMDD.log`
- **Notes**:
  - Recommended for compliance and debugging
  - Minimal performance impact

### Rate Limiting

#### RATE_LIMIT_COMMAND_CREATION_PER_DAY
- **Type**: Integer
- **Default**: `5`
- **Valid Range**: 1-100+
- **Example**: `RATE_LIMIT_COMMAND_CREATION_PER_DAY=5`
- **Description**: Maximum custom commands a user can create per day.
- **Purpose**: Prevents spam and resource exhaustion
- **Notes**:
  - Reset daily at midnight UTC
  - Per-user limit (different users have independent limits)
  - Bot owner exempt
  - Applies across all servers

#### RATE_LIMIT_COMMANDS_PER_HOUR
- **Type**: Integer
- **Default**: `50`
- **Valid Range**: 1-1000+
- **Example**: `RATE_LIMIT_COMMANDS_PER_HOUR=50`
- **Description**: Maximum commands a user can execute per hour.
- **Purpose**: Prevents command spam and abuse
- **Notes**:
  - Reset hourly
  - Per-user limit
  - Applies to both custom and built-in commands
  - Bot owner exempt

### Backup Settings

#### BACKUP_RETENTION_DAYS
- **Type**: Integer (days)
- **Default**: `30`
- **Valid Range**: 1-365+
- **Example**: `BACKUP_RETENTION_DAYS=30`
- **Description**: How long to keep backup files before automatic deletion.
- **Storage Location**: `backups/` directory
- **Cleanup**: Automatic via `!cleanupbackups` or on bot startup
- **Notes**:
  - Prevents disk space issues
  - Keep longer for production (30-60 days recommended)
  - Manual backups via `!exportcommands` are not auto-deleted

#### AUTO_BACKUP_ENABLED
- **Type**: Boolean (`true` or `false`)
- **Default**: `true`
- **Example**: `AUTO_BACKUP_ENABLED=true`
- **Description**: Enables automatic backup of custom commands.
- **Backup Triggers**:
  - Command added (`!addcommand`)
  - Command modified
  - Command removed (`!removecommand`)
  - Bot startup
- **Manual Backup**: Use `!exportcommands` anytime
- **Notes**:
  - Recommended to keep enabled for disaster recovery
  - Low performance impact

## Environment File Templates

### Production (.env.example)
See `.env.example` in repository root. Use this for production deployments.

### Development (.env.dev.example)
See `.env.dev.example` in repository root. Use with `docker-compose.dev.yml`.

## Configuration Tips

### Development Setup
```bash
cp .env.dev.example .env.dev
# Edit to set your test BOT_TOKEN
nano .env.dev
```

### Production Setup
```bash
cp .env.example .env
# Edit carefully - all required fields
nano .env
# Never commit .env!
```

### Validation
The bot validates configuration on startup:
- Missing required fields → Fatal error
- Invalid values → Fatal error with details
- Type mismatches → Automatic conversion or error

### Common Issues

**Issue: "BOT_TOKEN is required"**
- Solution: Set `BOT_TOKEN` environment variable

**Issue: "N8N_BASE_URL must be a valid URL"**
- Solution: Ensure URL has protocol (http:// or https://)

**Issue: "Local webhooks not allowed in production mode"**
- Solution: Use HTTPS URL or set `ALLOW_LOCAL_WEBHOOKS=true` (dev only)

**Issue: "LOG_LEVEL must be one of: DEBUG, INFO, WARNING, ERROR, CRITICAL"**
- Solution: Use one of the valid values

**Issue: "ADMIN_ROLE_IDS format invalid"**
- Solution: Use comma-separated integers: `123456,789012`

## Security Best Practices

1. **Never commit `.env` files**
   - Add to `.gitignore` (already done)
   - Use secure storage for secrets

2. **Rotate secrets regularly**
   - Discord bot tokens: Regenerate every 6 months
   - n8n API keys if used: Annual rotation

3. **Use strong rate limits**
   - Command creation: 5-10 per day for normal users
   - Command execution: 50 per hour minimum

4. **Production security**
   - `ALLOW_LOCAL_WEBHOOKS=false` (CRITICAL)
   - `LOG_LEVEL=INFO` (not DEBUG)
   - `N8N_BASE_URL` must be HTTPS
   - Restrict `ADMIN_ROLE_IDS` to trusted roles

5. **Development security**
   - Use test/staging bot tokens
   - Can use `ALLOW_LOCAL_WEBHOOKS=true` locally
   - Can use HTTP for local n8n
   - Never push `.env` files

## References

- Discord Developer Portal: https://discord.com/developers/applications
- n8n Documentation: https://docs.n8n.io/
- Bot Repository: See README.md and CONTRIBUTING.md

---

**Last Updated**: November 2024
