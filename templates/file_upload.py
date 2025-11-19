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
    Custom command cog for {command_name} with file upload support.
    """

    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()

    @commands.command(name="{command_name}")
    async def {command_name}(self, ctx, {param_list}):
        """
        {description}

        Args:
{param_help_text}
        """
        if not self.config.ENABLE_FILE_UPLOADS:
            await ctx.send("❌ File upload commands are disabled by the bot administrator.")
            return

        # Check if file is attached
        if not ctx.message.attachments:
            await ctx.send("❌ Please attach a file to this command.")
            return

        # Validate parameters
        params = {{
            {param_validation_code}
        }}

        # Check for empty parameters
        for name, value in params.items():
            if not value or not value.strip():
                await ctx.send(f"❌ {{name}} cannot be empty.")
                return

        # Send processing message
        await ctx.send("⏳ Processing your file...")

        try:
            # Get the first attachment
            attachment = ctx.message.attachments[0]

            # Download file content
            file_data = await attachment.read()
            file_info = {{
                "filename": attachment.filename,
                "size": attachment.size,
                "content_type": attachment.content_type,
                "url": attachment.url,
            }}

            # Create webhook payload
            payload = {{
                "user": ctx.author.name,
                "user_id": str(ctx.author.id),
                "channel_id": str(ctx.channel.id),
                "command": "{command_name}",
                "guild_id": str(ctx.guild.id) if ctx.guild else None,
                "timestamp": ctx.message.created_at.isoformat(),
                **{{name: value.strip() for name, value in params.items()}},
                "file": {{
                    **file_info,
                    "data": file_data.hex() if len(file_data) < 1024*1024 else None,  # Only include small files
                }},
            }}

            # Send to n8n webhook
            webhook_url = self.config.get_n8n_webhook_url("{webhook_endpoint}").rstrip('/')
            response = requests.post(
                webhook_url,
                json=payload,
                timeout=self.config.WEBHOOK_TIMEOUT
            )

            if response.status_code >= 400:
                await ctx.send("❌ Failed to process your file. Please try again later.")
            else:
                # Success message (n8n will send the actual response)
                pass

        except requests.exceptions.Timeout:
            await ctx.send("⏰ File upload timed out. Please try again later.")
        except requests.exceptions.ConnectionError:
            await ctx.send("🔌 Unable to connect to the service. Please try again later.")
        except Exception as e:
            await ctx.send("❌ An unexpected error occurred while processing your file.")

    @commands.command(name="{command_name}_url")
    async def {command_name}_url(self, ctx, file_url: str{param_list_extra}):
        """
        {description} (using URL instead of file upload)

        Args:
            file_url: URL to the file to process
{param_help_text_extra}
        """
        if not self.config.ENABLE_FILE_UPLOADS:
            await ctx.send("❌ File upload commands are disabled by the bot administrator.")
            return

        # Validate URL
        if not file_url or not file_url.strip():
            await ctx.send("❌ File URL cannot be empty.")
            return

        # Validate parameters
        params = {{
            {param_validation_code_extra}
        }}

        # Check for empty parameters
        for name, value in params.items():
            if not value or not value.strip():
                await ctx.send(f"❌ {{name}} cannot be empty.")
                return

        # Send processing message
        await ctx.send("⏳ Processing file from URL...")

        # Create webhook payload
        payload = {{
            "user": ctx.author.name,
            "user_id": str(ctx.author.id),
            "channel_id": str(ctx.channel.id),
            "command": "{command_name}",
            "guild_id": str(ctx.guild.id) if ctx.guild else None,
            "timestamp": ctx.message.created_at.isoformat(),
            "file_url": file_url.strip(),
            **{{name: value.strip() for name, value in params.items()}},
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
                await ctx.send("❌ Failed to process your file. Please try again later.")
            else:
                # Success message (n8n will send the actual response)
                pass

        except requests.exceptions.Timeout:
            await ctx.send("⏰ File processing timed out. Please try again later.")
        except requests.exceptions.ConnectionError:
            await ctx.send("🔌 Unable to connect to the service. Please try again later.")
        except Exception as e:
            await ctx.send("❌ An unexpected error occurred while processing your file.")


async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog({class_name}(bot))