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


class {class_name}(commands.Cog):
    """
    Custom command cog for {command_name}.
    """

    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()

    @commands.command(name="{command_name}")
    async def {command_name}(self, ctx):
        """
        {description}
        """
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
        }}

        # Send to n8n webhook
        webhook_url = self.config.get_n8n_webhook_url("{webhook_endpoint}").rstrip('/')
        try:
            # Use the configured HTTP method ({http_method})
            if "{http_method}" == "GET":
                response = requests.get(
                    webhook_url,
                    params=payload,
                    timeout=self.config.WEBHOOK_TIMEOUT
                )
            else:
                # POST, PUT, DELETE, PATCH use JSON body
                response = requests.request(
                    "{http_method}",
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