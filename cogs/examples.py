"""
Example Commands Cog
Provides example commands to demonstrate n8n integration capabilities.
"""

import discord
import requests
from contextlib import suppress
from discord import app_commands
from discord.ext import commands

from bot.config import BotConfig
from bot.command_config import CommandNames, BotEmoji, HelpText
from bot.utils import format_webhook_payload, safe_send_webhook


class ExampleCommands(commands.Cog):
    """
    Example commands demonstrating n8n bot capabilities.
    """

    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()

    async def cog_load(self):
        with suppress(KeyError):
            self.bot.tree.remove_command(CommandNames.PING)
        with suppress(KeyError):
            self.bot.tree.remove_command(CommandNames.INFO)

        self.bot.tree.add_command(self.ping_slash)
        self.bot.tree.add_command(self.info_slash)

    async def cog_unload(self):
        with suppress(KeyError):
            self.bot.tree.remove_command(CommandNames.PING)
        with suppress(KeyError):
            self.bot.tree.remove_command(CommandNames.INFO)

    async def ping(self, ctx):
        """Check bot connection and response time."""
        latency = round(self.bot.latency * 1000)
        await ctx.send(f"{BotEmoji.SUCCESS} Pong! Latency: {latency}ms")

    async def info(self, ctx):
        """Show detailed information about the bot."""
        embed = discord.Embed(
            title="ðŸ¤– Discord n8n Bot Information",
            color=0x00ff00
        )

        embed.add_field(name="ðŸ”§ Version", value="1.0.0", inline=True)
        embed.add_field(name="ðŸ“Š Servers", value=str(len(self.bot.guilds)), inline=True)
        embed.add_field(name="ðŸ‘¥ Users", value=str(len(self.bot.users)), inline=True)

        # Get custom commands count
        admin_cog = self.bot.get_cog("AdminCommands")
        custom_count = len(admin_cog.custom_commands) if admin_cog else 0
        embed.add_field(name="ðŸ”§ Custom Commands", value=str(custom_count), inline=True)

        embed.add_field(
            name="ðŸŒ n8n Instance",
            value=self.config.N8N_BASE_URL or "Not configured",
            inline=False
        )

        embed.add_field(
            name="âš™ï¸ Features",
            value=(
                "âœ… Dynamic command creation\n"
                "âœ… File upload support\n"
                "âœ… Multi-parameter commands\n"
                "âœ… Webhook integration\n"
                "âœ… Admin management\n"
                "âœ… Backup & restore"
            ),
            inline=False
        )

        embed.set_footer(text="Use /help to see all available commands")
        await ctx.send(embed=embed)

    @app_commands.command(name=CommandNames.PING, description=HelpText.PING_DESC)
    async def ping_slash(self, interaction: discord.Interaction):
        ctx = await commands.Context.from_interaction(interaction)
        await self.ping(ctx)

    @app_commands.command(name=CommandNames.INFO, description=HelpText.INFO_DESC)
    async def info_slash(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True, ephemeral=True)
        ctx = await commands.Context.from_interaction(interaction)
        await self.info(ctx)

    async def weather(self, ctx, location: str = None):
        """
        Example weather command that triggers an n8n workflow.

        Usage: !weather [location]
        """
        location = location or "current location"

        await ctx.send(f"ðŸŒ¤ï¸ Getting weather information for {location}...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="weather",
            location=location
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/weather")
        success = await safe_send_webhook(webhook_url, payload, self.config.WEBHOOK_TIMEOUT)

        if not success:
            await ctx.send("âŒ Weather service is currently unavailable. Please try again later.")

    async def time(self, ctx, timezone: str = None):
        """
        Example time command that triggers an n8n workflow.

        Usage: !time [timezone]
        """
        timezone = timezone or "UTC"

        await ctx.send(f"ðŸ• Getting time information for {timezone}...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="time",
            timezone=timezone
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/time")
        success = await safe_send_webhook(webhook_url, payload, self.config.WEBHOOK_TIMEOUT)

        if not success:
            await ctx.send("âŒ Time service is currently unavailable. Please try again later.")

    async def quote(self, ctx, category: str = None):
        """
        Example quote command that triggers an n8n workflow.

        Usage: !quote [category]
        """
        category = category or "random"

        await ctx.send(f"ðŸ’­ Getting a {category} quote...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="quote",
            category=category
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/quote")
        success = await safe_send_webhook(webhook_url, payload, self.config.WEBHOOK_TIMEOUT)

        if not success:
            await ctx.send("âŒ Quote service is currently unavailable. Please try again later.")

    async def calculate(self, ctx, expression: str):
        """
        Example calculator command that triggers an n8n workflow.

        Usage: !calculate <expression>
        """
        if not expression:
            await ctx.send("âŒ Please provide a mathematical expression.")
            return

        await ctx.send(f"ðŸ§® Calculating: `{expression}`...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="calculate",
            expression=expression
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/calculate")
        success = await safe_send_webhook(webhook_url, payload, self.config.WEBHOOK_TIMEOUT)

        if not success:
            await ctx.send("âŒ Calculator service is currently unavailable. Please try again later.")

    async def translate(self, ctx, text: str, target_lang: str = "en"):
        """
        Example translation command that triggers an n8n workflow.

        Usage: !translate <text> [target_language]
        """
        if not text:
            await ctx.send("âŒ Please provide text to translate.")
            return

        await ctx.send(f"ðŸŒ Translating to {target_lang.upper()}...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="translate",
            text=text,
            target_language=target_lang
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/translate")
        success = await safe_send_webhook(webhook_url, payload, self.config.WEBHOOK_TIMEOUT)

        if not success:
            await ctx.send("âŒ Translation service is currently unavailable. Please try again later.")

    async def test_webhook(self, ctx):
        """
        Test webhook connectivity to n8n.

        Usage: !testwebhook
        """
        await ctx.send("ðŸ”§ Testing webhook connectivity...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="test_webhook",
            test=True,
            timestamp=ctx.message.created_at.isoformat()
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/test")
        success = await safe_send_webhook(webhook_url, payload, self.config.WEBHOOK_TIMEOUT)

        if success:
            await ctx.send("âœ… Webhook test successful! n8n is reachable.")
        else:
            await ctx.send(
                "âŒ Webhook test failed. Please check:\n"
                "â€¢ n8n instance is running\n"
                "â€¢ N8N_BASE_URL is correct\n"
                "â€¢ Webhook endpoint exists in n8n"
            )

    async def show_examples(self, ctx):
        """Show example n8n workflow configurations."""
        embed = discord.Embed(
            title="ðŸ“š Example n8n Workflows",
            description="Here are some example n8n workflow configurations for common use cases:",
            color=0x00ff00
        )

        # Weather example
        embed.add_field(
            name="ðŸŒ¤ï¸ Weather Workflow",
            value=(
                "**Trigger:** Discord Trigger (Bot)\n"
                "**Nodes:**\n"
                "1. Discord Trigger - Receive command\n"
                "2. HTTP Request - Weather API\n"
                "3. Discord Bot - Send response\n\n"
                "**Payload received:**\n"
                "```json\n"
                "{\n"
                '  "user": "username",\n'
                '  "command": "weather",\n'
                '  "location": "New York"\n'
                "}\n"
                "```"
            ),
            inline=False
        )

        # File processing example
        embed.add_field(
            name="ðŸ“ File Processing Workflow",
            value=(
                "**Trigger:** Discord Trigger (Bot)\n"
                "**Nodes:**\n"
                "1. Discord Trigger - Receive file\n"
                "2. Code - Process file data\n"
                "3. Discord Bot - Send results\n\n"
                "**Payload received:**\n"
                "```json\n"
                "{\n"
                '  "user": "username",\n'
                '  "command": "convert",\n'
                '  "file": {\n'
                '    "filename": "document.pdf",\n'
                '    "data": "hex_encoded_content"\n'
                "  }\n"
                "}\n"
                "```"
            ),
            inline=False
        )

        # Multi-parameter example
        embed.add_field(
            name="ðŸ“Š Report Generation Workflow",
            value=(
                "**Trigger:** Discord Trigger (Bot)\n"
                "**Nodes:**\n"
                "1. Discord Trigger - Receive parameters\n"
                "2. Database - Query data\n"
                "3. Code - Generate report\n"
                "4. Discord Bot - Send file\n\n"
                "**Payload received:**\n"
                "```json\n"
                "{\n"
                '  "user": "username",\n'
                '  "command": "report",\n'
                '  "report_type": "sales",\n'
                '  "date_range": "2024-01"\n'
                "}\n"
                "```"
            ),
            inline=False
        )

        embed.set_footer(text="Use /commands addcommand to create commands for these workflows")
        await ctx.send(embed=embed)


async def setup(bot):
    """Setup function for the example commands cog."""
    await bot.add_cog(ExampleCommands(bot))


