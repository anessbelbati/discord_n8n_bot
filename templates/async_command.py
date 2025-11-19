"""
Auto-generated command: {command_name}
Generated on: {timestamp}
Description: {description}
"""

import asyncio
import os

import discord
import requests
from discord.ext import commands

from bot.config import BotConfig
from bot.validators import ValidationError


class {class_name}(commands.Cog):
    """
    Custom command cog for {command_name} with async processing.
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
        # Validate parameters
        params = {{
            {param_validation_code}
        }}

        # Check for empty parameters
        for name, value in params.items():
            if not value or not value.strip():
                await ctx.send(f"❌ {{name}} cannot be empty.")
                return

        # Send initial processing message
        processing_msg = await ctx.send("⏳ Starting long-running process...")

        # Create webhook payload
        payload = {{
            "user": ctx.author.name,
            "user_id": str(ctx.author.id),
            "channel_id": str(ctx.channel.id),
            "command": "{command_name}",
            "guild_id": str(ctx.guild.id) if ctx.guild else None,
            "timestamp": ctx.message.created_at.isoformat(),
            **{{name: value.strip() for name, value in params.items()}},
        }}

        # Send to n8n webhook
        webhook_url = self.config.get_n8n_webhook_url("{webhook_endpoint}").rstrip('/')
        try:
            # Make the request
            response = requests.post(
                webhook_url,
                json=payload,
                timeout=self.config.WEBHOOK_TIMEOUT
            )

            if response.status_code >= 400:
                await processing_msg.edit(content="❌ Failed to process your request. Please try again later.")
                return

            # For async commands, we expect n8n to respond immediately with a job ID
            response_data = response.json() if response.content else {{}}

            if "job_id" in response_data:
                job_id = response_data["job_id"]
                await processing_msg.edit(
                    content=f"🔄 Process started! Job ID: `{{job_id}}`\n"
                            f"This may take a while. I'll notify you when it's complete."
                )

                # Start monitoring the job status
                asyncio.create_task(self._monitor_job(ctx, job_id))
            else:
                await processing_msg.edit(
                    content="✅ Process started successfully! "
                           "You'll receive the results when complete."
                )

        except requests.exceptions.Timeout:
            await processing_msg.edit(content="⏰ Request timed out. Please try again later.")
        except requests.exceptions.ConnectionError:
            await processing_msg.edit(content="🔌 Unable to connect to the service. Please try again later.")
        except Exception as e:
            await processing_msg.edit(content="❌ An unexpected error occurred.")

    async def _monitor_job(self, ctx, job_id: str):
        """
        Monitor the status of a long-running job.

        Args:
            ctx: Discord context
            job_id: Job ID to monitor
        """
        max_attempts = 30  # Check for up to 5 minutes (30 * 10 seconds)
        attempt = 0

        while attempt < max_attempts:
            try:
                # Check job status
                status_url = self.config.get_n8n_webhook_url(f"job-status/{{job_id}}")
                response = requests.get(status_url, timeout=10)

                if response.status_code == 200:
                    status_data = response.json()
                    status = status_data.get("status", "unknown")

                    if status == "completed":
                        await ctx.send(
                            f"✅ **Job Completed!**\n\n"
                            f"Job ID: `{{job_id}}`\n"
                            f"{{status_data.get('result', 'No result details available.')}}"
                        )
                        return
                    elif status == "failed":
                        await ctx.send(
                            f"❌ **Job Failed**\n\n"
                            f"Job ID: `{{job_id}}`\n"
                            f"Error: {{status_data.get('error', 'Unknown error')}}"
                        )
                        return

                attempt += 1
                if attempt < max_attempts:
                    await asyncio.sleep(10)  # Wait 10 seconds between checks

            except Exception as e:
                attempt += 1
                if attempt < max_attempts:
                    await asyncio.sleep(10)

        # Job monitoring timed out
        await ctx.send(
            f"⏰ **Job Status Unknown**\n\n"
            f"Job ID: `{{job_id}}`\n"
            f"The job is still running, but I stopped checking after 5 minutes. "
            f"Please check the status manually or contact support."
        )

    @commands.command(name="{command_name}_status")
    async def {command_name}_status(self, ctx, job_id: str):
        """
        Check the status of a {command_name} job.

        Args:
            job_id: Job ID to check
        """
        if not job_id or not job_id.strip():
            await ctx.send("❌ Job ID cannot be empty.")
            return

        await ctx.send("🔍 Checking job status...")

        try:
            status_url = self.config.get_n8n_webhook_url(f"job-status/{{job_id.strip()}}")
            response = requests.get(status_url, timeout=10)

            if response.status_code == 200:
                status_data = response.json()
                status = status_data.get("status", "unknown")

                if status == "completed":
                    await ctx.send(
                        f"✅ **Job Completed**\n\n"
                        f"Job ID: `{{job_id.strip()}}`\n"
                        f"{{status_data.get('result', 'No result details available.')}}"
                    )
                elif status == "failed":
                    await ctx.send(
                        f"❌ **Job Failed**\n\n"
                        f"Job ID: `{{job_id.strip()}}`\n"
                        f"Error: {{status_data.get('error', 'Unknown error')}}"
                    )
                elif status == "running":
                    await ctx.send(
                        f"🔄 **Job Running**\n\n"
                        f"Job ID: `{{job_id.strip()}}`\n"
                        f"Progress: {{status_data.get('progress', 'Unknown')}}"
                    )
                else:
                    await ctx.send(
                        f"❓ **Unknown Status**\n\n"
                        f"Job ID: `{{job_id.strip()}}`\n"
                        f"Status: {{status}}"
                    )
            else:
                await ctx.send(f"❌ Could not retrieve status for job `{job_id.strip()}`")

        except requests.exceptions.Timeout:
            await ctx.send("⏰ Status check timed out. Please try again later.")
        except requests.exceptions.ConnectionError:
            await ctx.send("🔌 Unable to connect to the service. Please try again later.")
        except Exception as e:
            await ctx.send("❌ An unexpected error occurred while checking job status.")


async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog({class_name}(bot))