# Discord-n8n Bot - Technical Specification & Guidelines

## Project Philosophy

Build a **modular, secure, open-source** Discord bot that allows non-technical users to create custom commands dynamically through Discord interface, with full bidirectional communication to n8n workflows.

***

## Architecture Principles

### 1. Separation of Concerns

**Core Bot Layer**
- Handles Discord connection and event loop
- Manages bot lifecycle (startup, shutdown, reconnection)
- Auto-discovers and loads command modules
- Provides global error handling

**Command Layer (Cogs/Modules)**
- Each command is isolated in its own module
- Commands don't know about each other
- Easy to add/remove without affecting others
- Support hot-reloading for development

**Utility Layer**
- Input validation (sanitize all user inputs)
- Webhook communication logic
- File I/O operations
- Logging and monitoring
- Backup/restore functionality

**Configuration Layer**
- Environment-based configuration (dev, staging, prod)
- Secrets management (tokens, URLs)
- Feature flags for enabling/disabling functionality
- Validate all configuration at startup

### 2. Security-First Design

**Input Validation**
- Whitelist allowed characters in command names (alphanumeric, underscore, dash only)
- Validate webhook URLs (must be HTTPS in production, check against SSRF)
- Rate limiting on command creation (max N commands per user per day)
- Prevent code injection in dynamically generated commands

**Access Control**
- Admin commands require specific Discord role or bot ownership
- Optional server-level restrictions (bot only works in specific guilds)
- Audit log all admin actions (who created what command when)
- Ability to revoke commands

**Data Protection**
- Never log sensitive information (tokens, full webhook URLs)
- Backup files should be encrypted if stored remotely
- Clean up temporary files after operations
- Don't expose internal error messages to users

### 3. Modularity & Extensibility

**Plugin Architecture**
- Commands are discovered automatically from directory
- No need to manually register new commands in core bot
- Support for command dependencies (if command X needs library Y)
- Template system for generating new command modules

**Event-Driven**
- Use Discord events (on_message, on_command_error, etc.)
- Decouple bot logic from Discord library (easier to swap libraries)
- Support webhooks for external triggers

***

## Project Structure Guidelines

### Directory Organization

```
Root Level:
- Separate bot logic from infrastructure (Docker, configs)
- Keep tests alongside source code
- Documentation at root level for visibility

Bot Application:
- /bot/ - Core bot logic (main, config, utilities)
- /cogs/ - All command modules (examples and custom)
- /templates/ - Command generation templates
- /examples/ - n8n workflows and use cases for users
- /docs/ - Comprehensive documentation

Infrastructure:
- Docker files at root
- Environment files (.env, .env.example)
- Requirements files (separate dev and prod)

Supporting:
- /tests/ - Unit and integration tests
- /scripts/ - Setup, maintenance, backup scripts
- /logs/ - Runtime logs (gitignored)
- /backups/ - Command backups (gitignored)
```

### File Naming Conventions

**Bot Core:**
- `bot.py` - Main entry point
- `config.py` - Configuration management
- `validators.py` - All input validation logic
- `utils.py` - Shared utility functions

**Command Modules:**
- `admin.py` - Admin-only commands
- `help.py` - Help system
- `examples.py` - Example commands for users
- `custom_<name>.py` - Dynamically generated commands (prefix pattern)

**Templates:**
- `<type>_command.py` - Template files (simple, single_param, multi_param, file_upload, async)

***

## Module Responsibilities

### Main Bot Module

**Responsibilities:**
- Initialize Discord client with proper intents
- Auto-discover and load all command modules
- Set up global error handlers
- Manage bot lifecycle (graceful shutdown)
- Display startup information (loaded cogs, connection status)
- Handle reconnection logic

**Does NOT:**
- Contain business logic
- Know about specific commands
- Handle configuration parsing

### Configuration Module

**Responsibilities:**
- Load environment variables
- Validate required configuration exists
- Provide type-safe configuration access
- Parse complex configuration (lists, booleans from strings)
- Fail fast if configuration is invalid

**Does NOT:**
- Contain default values for secrets
- Modify environment during runtime
- Handle file I/O

### Validator Module

**Responsibilities:**
- Validate command names (length, characters, reserved words)
- Validate webhook URLs (format, HTTPS, SSRF prevention)
- Validate parameter names
- Return clear error messages for validation failures
- No side effects (pure functions)

**Does NOT:**
- Make network calls
- Access database
- Log validation failures (that's the caller's job)

### Admin Command Module

**Responsibilities:**
- Implement dynamic command creation (!addcommand)
- Manage existing commands (!listcommands, !removecommand, !editcommand)
- Command hot-reloading (!reload)
- Export/import functionality
- Permission checking (is user admin?)
- Create backups before destructive operations

**Does NOT:**
- Contain user-facing commands
- Handle webhook communication
- Know about n8n specifics

### Utility Module

**Responsibilities:**
- Generate Python code from templates
- Backup/restore command files
- Set up logging infrastructure
- Common helper functions (format messages, parse parameters)

**Does NOT:**
- Contain Discord-specific logic
- Make configuration decisions
- Handle user input directly

***

## Command Creation System

### Dynamic Command Flow

**User Action:**
```
!addcommand weather https://n8n.example.com/webhook/weather params:city
```

**Bot Processing:**
1. Validate command name (not reserved, valid characters)
2. Validate webhook URL (HTTPS, not SSRF target)
3. Validate parameters (valid identifiers)
4. Check user permissions (admin role or bot owner)
5. Create backup of existing commands
6. Generate Python code from template
7. Write to file: `cogs/custom_weather.py`
8. Load new module into bot
9. Confirm success to user

**Error Handling:**
- If validation fails → clear error message, no files created
- If file write fails → restore from backup
- If module load fails → delete file, inform user
- All errors logged with context

### Template System

**Template Types:**
- **Simple** - No parameters, just trigger webhook
- **Single Parameter** - One required parameter
- **Multiple Parameters** - N required parameters
- **File Upload** - Accept file attachments from Discord
- **Async/Long-Running** - For tasks that take >3 seconds

**Template Variables:**
- Command name
- Webhook URL
- Parameter list
- Description
- Timeout settings
- Response handling

**Generation Logic:**
- Load template file
- Replace placeholders with actual values
- Add proper error handling
- Include docstrings for documentation
- Format code (consistent style)

***

## Data Flow Architecture

### Command Execution Flow

```
User types command in Discord
    ↓
Discord.py receives message
    ↓
Bot parses command and parameters
    ↓
Command module validates parameters
    ↓
Send "Processing..." message to user
    ↓
POST request to n8n webhook (with timeout)
    ↓
[n8n processes workflow]
    ↓
n8n sends response via Discord node
    ↓
User receives result in Discord
```

### Error Flow

```
Error occurs anywhere in chain
    ↓
Catch exception with context
    ↓
Log error with full details
    ↓
Send user-friendly message to Discord
    ↓
Don't expose internal details
```

***

## Configuration Management

### Environment Variables Strategy

**Required:**
- `BOT_TOKEN` - Discord bot token
- `N8N_BASE_URL` - n8n instance URL

**Optional with Defaults:**
- `COMMAND_PREFIX` - Default: `!`
- `LOG_LEVEL` - Default: `INFO`
- `MAX_COMMANDS_PER_USER` - Default: `10`
- `WEBHOOK_TIMEOUT` - Default: `30` seconds

**Security:**
- `ADMIN_ROLE_ID` - Discord role for admin commands
- `ALLOWED_GUILD_ID` - Restrict bot to specific server
- `ALLOW_LOCAL_WEBHOOKS` - Only `true` in development

**Validation:**
- Check all required vars at startup
- Fail immediately if missing
- Validate formats (URLs must be http/https)
- Type conversion with error handling

---

## Error Handling Patterns

### Graceful Degradation

**Command Not Found:**
- Suggest similar commands
- Show help command
- Don't spam or be annoying

**Network Errors:**
- Timeout after X seconds
- Retry logic for transient failures
- Clear message: "n8n is not responding"

**Permission Errors:**
- "You need Admin role to use this command"
- Don't reveal why user doesn't have permission

**Validation Errors:**
- Specific: "Command name cannot start with number"
- Not: "Invalid input"

### Logging Strategy

**Log Levels:**
- **DEBUG** - Command execution details, parameter values (no secrets)
- **INFO** - Command created/removed, bot startup, cog loading
- **WARNING** - Validation failures, network timeouts
- **ERROR** - Exceptions, failed operations, configuration issues
- **CRITICAL** - Bot shutdown, unrecoverable errors

**Log Format:**
- Timestamp
- Level
- Module name
- Message
- Context (user ID, guild ID, command name)

**Don't Log:**
- Full tokens
- Complete webhook URLs (truncate to domain)
- User message content (privacy)

***

## Security Best Practices

### SSRF Prevention

- Whitelist allowed domains for webhooks (optional config)
- Block private IP ranges (10.x, 192.168.x, 172.x)
- Block localhost (except dev mode)
- Use HTTPS only in production

### Rate Limiting

- Limit command creation (X per user per day)
- Global rate limit (Y total custom commands)
- Cooldown between command executions
- Prevent command name squatting

### Code Injection Prevention

- Never use `eval()` or `exec()` on user input
- Template-based generation only
- Validate all template variables
- Static code analysis on generated files (optional)

### Audit Trail

- Log who created which command when
- Track command execution frequency
- Monitor failed authentication attempts
- Export audit logs periodically

***

## Docker Deployment Guidelines

### Container Design

**Single Responsibility:**
- One container for bot
- Stateless design (can restart anytime)
- Configuration via environment variables
- Logs to stdout/stderr

**Volumes:**
- `/app/logs` - Persistent logs
- `/app/backups` - Command backups
- `/app/cogs` - Mount for live development (optional)

**Health Checks:**
- Simple Python script that exits 0
- Don't need to connect to Discord for health check
- Check file system is writable

### Restart Policy

- `unless-stopped` for production
- Auto-restart on failure
- Log restart events
- Rate limit restarts (prevent crash loops)

***

## Documentation Requirements

### README.md Structure

1. **Hero Section** - What is it, why use it
2. **Quick Start** - 5 minutes to working bot
3. **Features** - Bullet points with examples
4. **Comparison Table** - vs alternatives
5. **Installation** - Step by step
6. **Usage** - Common commands
7. **Documentation Links** - To detailed guides
8. **Contributing** - How to help
9. **License** - Clear licensing

### Additional Docs

**Setup Guide:**
- Creating Discord bot application
- Getting bot token
- Setting up n8n instance
- Configuring environment
- Deploying with Docker

**Commands Reference:**
- Every command with examples
- Parameter explanations
- Expected behavior
- Screenshots

**n8n Integration:**
- How to structure n8n workflows
- Webhook node configuration
- Discord node for responses
- Sending files back to Discord
- Example workflows (importable JSON)

**Security Guide:**
- Best practices for production
- What to secure
- Common vulnerabilities
- Audit logging

***

## Testing Approach

### Unit Tests

- Test validators independently
- Test code generation functions
- Mock Discord client
- Mock HTTP requests to n8n
- Test configuration loading

### Integration Tests

- Test command loading mechanism
- Test end-to-end command creation
- Test error handling paths
- Test backup/restore functionality

### Manual Testing Checklist

- Create command with valid inputs
- Create command with invalid inputs
- Remove command
- Edit command
- List commands
- Reload cogs
- Bot restart persistence
- Multiple servers (if applicable)

***

## Open Source Considerations

### License

- MIT or GPL-3.0 (permissive for adoption)
- Clear attribution requirements
- Allow commercial use

### Community

- Code of conduct
- Contributing guidelines
- Issue templates (bug report, feature request)
- Pull request template
- Response SLAs (how fast you'll respond)

### Maintenance

- Semantic versioning
- Changelog
- Release notes
- Deprecation warnings
- Migration guides

***

## Launch Checklist

**Pre-Launch:**
- [ ] All core features implemented
- [ ] Security review complete
- [ ] Documentation written
- [ ] 3-5 example n8n workflows
- [ ] Video tutorial recorded
- [ ] Screenshots taken
- [ ] GitHub repo polished (logo, description, topics)
- [ ] License added
- [ ] Tests passing

**Launch Week:**
- [ ] Post on r/n8n
- [ ] Post on r/discordapp
- [ ] Post on r/selfhosted
- [ ] n8n community forum post
- [ ] Dev.to article
- [ ] YouTube tutorial live
- [ ] Product Hunt (optional)

**Post-Launch:**
- [ ] Respond to issues within 48 hours
- [ ] Monitor for security issues
- [ ] Collect user feedback
- [ ] Plan v2 features based on requests

***

This specification provides architectural guidance without prescribing implementation details. The key is keeping the bot simple, secure, and extensible while making it accessible to non-technical users through the dynamic command creation system.
