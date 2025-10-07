# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Discord bot that integrates with n8n workflows via webhooks. The bot uses a modular cog-based architecture where each command simply triggers different n8n webhooks, with all business logic handled in n8n.

## Architecture

- **Main bot file**: `bot.py` - Initializes the Discord bot and auto-loads all cogs
- **Command modules**: `cogs/` directory - Each file contains a cog with related commands
- **Configuration**: `.env` - Contains Discord token and n8n base URL
- **Dependencies**: `requirements.txt` - Python dependencies (discord.py, requests, python-dotenv)

### Command Pattern

All commands follow this pattern:
1. User invokes Discord command (e.g., `!getpdf`, `!invoice INV-123`)
2. Bot sends immediate acknowledgment message
3. Bot constructs payload with user info and command details
4. Bot posts payload to corresponding n8n webhook endpoint
5. n8n handles all business logic and responses

### Webhook Payload Structure

Standard payload sent to n8n:
```python
payload = {
    'user': ctx.author.name,
    'user_id': ctx.author.id,
    'channel_id': str(ctx.channel.id),
    'command': 'command_name',
    # Additional parameters specific to command
}
```

## Common Development Commands

### Setup and Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Run bot locally
python bot.py
```

### Docker Commands
```bash
# Build image
docker build -t discord-bot .

# Run locally with environment file
docker run -d --name discord-bot --env-file .env discord-bot

# Check logs
docker logs discord-bot

# Deploy with Docker Compose
docker-compose up -d --build

# Stop and restart
docker-compose down
docker-compose up -d
```

## Adding New Commands

1. Create new cog file in `cogs/` directory
2. Implement commands following the webhook pattern
3. Add cog filename to `cogs_list` in `bot.py`
4. Rebuild Docker container if needed

### Cog Template

```python
import discord
import os
import requests
from discord.ext import commands

N8N_BASE_URL = os.getenv("N8N_BASE_URL")

class NewFeature(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def newcommand(self, ctx, arg: str):
        """Command description"""
        await ctx.send("⏳ Processing...")

        payload = {
            'user': ctx.author.name,
            'user_id': ctx.author.id,
            'channel_id': str(ctx.channel.id),
            'command': 'newcommand',
            'arg': arg
        }

        requests.post(f"{N8N_BASE_URL}/webhook/newcommand", json=payload)

def setup(bot):
    bot.add_cog(NewFeature(bot))
```

## Discord Bot Configuration

- Requires Message Content Intent and Server Members Intent enabled
- Command prefix: `!`
- Required permissions: Send Messages, Read Message History, Attach Files

## Environment Variables

Required in `.env`:
- `TOKEN`: Discord bot token
- `N8N_BASE_URL`: Base URL of n8n instance (e.g., https://your-n8n-instance.com)