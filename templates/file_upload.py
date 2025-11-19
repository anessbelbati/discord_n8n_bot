"""
Auto-generated command: {command_name}
Generated on: {timestamp}
Description: {description}
"""

import discord
import os
import requests
import logging
from discord.ext import commands

from bot.config import BotConfig
from bot.validators import ValidationError, InputValidator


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
        # Check if file is attached
        if not ctx.message.attachments:
           await ctx.send("❌ Please attach a file to this command.")
           return

        # Get the first attachment
        attachment = ctx.message.attachments[0]

        # Validate file size
        max_size_bytes = self.config.MAX_FILE_SIZE_MB * 1024 * 1024
        if attachment.size > max_size_bytes:
           await ctx.send(
               f"❌ File size ({attachment.size / 1024 / 1024:.1f}MB) exceeds the maximum allowed size "
               f"of {{self.config.MAX_FILE_SIZE_MB}}MB."
           )
           logging.warning(
               f"File upload rejected: size limit exceeded - User: {{ctx.author.id}}, "
               f"File: {{attachment.filename}} ({{attachment.size}} bytes), "
               f"Command: {{ctx.command.name}}"
           )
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
           # Read file data with size limit to prevent memory issues
           file_data = await attachment.read()

           # Double-check size after reading (in case Discord metadata was wrong)
           if len(file_data) > max_size_bytes:
               await ctx.send(
                   f"❌ File size exceeds the maximum allowed size of {{self.config.MAX_FILE_SIZE_MB}}MB."
               )
               logging.warning(
                   f"File upload rejected: actual size exceeds limit - User: {{ctx.author.id}}, "
                   f"File: {{attachment.filename}} ({{len(file_data)}} bytes), "
                   f"Command: {{ctx.command.name}}"
               )
               return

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
        # Validate URL
        if not file_url or not file_url.strip():
           await ctx.send("❌ File URL cannot be empty.")
           return

        # Validate the URL for security
        try:
           validated_url = InputValidator.validate_https_url(file_url.strip())
        except ValidationError as e:
           await ctx.send(f"❌ Invalid file URL: {{e.message}}")
           logging.warning(
               f"File URL rejected: validation failed - User: {{ctx.author.id}}, "
               f"URL: {{file_url.strip()}}, Error: {{e.message}}, "
               f"Command: {{ctx.command.name}}"
           )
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
            "file_url": validated_url,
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