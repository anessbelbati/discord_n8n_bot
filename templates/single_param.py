"""
Auto-generated command: {command_name}
Generated on: {timestamp}
Description: {description}
"""

import os

import discord
import requests
from discord.ext import commands

from bot.config import BotConfig
from bot.validators import ValidationError


class {class_name}(commands.Cog):
    """
    Custom command cog for {command_name}.
    """

    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()

    @commands.command(name="{command_name}")
    async def {command_name}(self, ctx, {param_name}: str):
        """
        {description}

        Args:
            {param_name}: {param_description}
        """
        # Validate parameter
        if not {param_name} or not {param_name}.strip():
            await ctx.send("❌ {param_name} cannot be empty.")
            return

        {param_validation_code}

        # Send processing message
        await ctx.send("⏳ Processing your request...")

        # Create webhook payload
        payload = {{
            "user": ctx.author.name,
            "user_id": str(ctx.author.id),
            "channel_id": str(ctx.channel.id),
            "command": "{command_name}",
            "guild_id": str(ctx.guild.id) if ctx.guild else None,
            "timestamp": ctx.message.created_at.isoformat(),
            "{param_name}": {param_name}.strip(),
        }}

        # Send to n8n webhook
        webhook_url = self.config.get_n8n_webhook_url("{webhook_endpoint}").rstrip('/')
        try:
            response = requests.post(
                webhook_url,
                json=payload,
                timeout=self.config.WEBHOOK_TIMEOUT
            )

            if response.status_code >= 400:
                await ctx.send("❌ Failed to process your request. Please try again later.")
            else:
                # Success message (n8n will send the actual response)
                pass

        except requests.exceptions.Timeout:
            await ctx.send("⏰ Request timed out. Please try again later.")
        except requests.exceptions.ConnectionError:
            await ctx.send("🔌 Unable to connect to the service. Please try again later.")
        except Exception as e:
            await ctx.send("❌ An unexpected error occurred.")


async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog({class_name}(bot))