"""
Example Commands Cog
Provides example commands to demonstrate n8n integration capabilities.
"""

import discord
import requests
from discord.ext import commands

from bot.command_config import BotEmoji, CommandNames
from bot.config import BotConfig
from bot.utils import format_webhook_payload, safe_send_webhook


class ExampleCommands(commands.Cog):
    """
    Example commands demonstrating n8n bot capabilities.
    """

    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()

    @commands.command(name=CommandNames.PING)
    async def ping(self, ctx):
        """Check bot connection and response time."""
        latency = round(self.bot.latency * 1000)
        await ctx.send(f"{BotEmoji.SUCCESS} Pong! Latency: {latency}ms")

    @commands.command(name=CommandNames.INFO)
    async def info(self, ctx):
        """Show detailed information about the bot."""
        embed = discord.Embed(title="🤖 Discord n8n Bot Information", color=0x00FF00)

        embed.add_field(name="🔧 Version", value="1.0.0", inline=True)
        embed.add_field(name="📊 Servers", value=str(len(self.bot.guilds)), inline=True)
        embed.add_field(name="👥 Users", value=str(len(self.bot.users)), inline=True)

        # Get custom commands count
        admin_cog = self.bot.get_cog("AdminCommands")
        custom_count = len(admin_cog.custom_commands) if admin_cog else 0
        embed.add_field(name="🔧 Custom Commands", value=str(custom_count), inline=True)

        embed.add_field(
            name="🌐 n8n Instance",
            value=self.config.N8N_BASE_URL or "Not configured",
            inline=False,
        )

        embed.add_field(
            name="⚙️ Features",
            value=(
                "✅ Dynamic command creation\n"
                "✅ File upload support\n"
                "✅ Multi-parameter commands\n"
                "✅ Webhook integration\n"
                "✅ Admin management\n"
                "✅ Backup & restore"
            ),
            inline=False,
        )

        embed.set_footer(text="Use !help to see all available commands")
        await ctx.send(embed=embed)

    @commands.command(name="weather")
    async def weather(self, ctx, location: str = None):
        """
        Example weather command that triggers an n8n workflow.

        Usage: !weather [location]
        """
        location = location or "current location"

        await ctx.send(f"🌤️ Getting weather information for {location}...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="weather",
            location=location,
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/weather")
        success = await safe_send_webhook(
            webhook_url, payload, self.config.WEBHOOK_TIMEOUT
        )

        if not success:
            await ctx.send(
                "❌ Weather service is currently unavailable. Please try again later."
            )

    @commands.command(name="time")
    async def time(self, ctx, timezone: str = None):
        """
        Example time command that triggers an n8n workflow.

        Usage: !time [timezone]
        """
        timezone = timezone or "UTC"

        await ctx.send(f"🕐 Getting time information for {timezone}...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="time",
            timezone=timezone,
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/time")
        success = await safe_send_webhook(
            webhook_url, payload, self.config.WEBHOOK_TIMEOUT
        )

        if not success:
            await ctx.send(
                "❌ Time service is currently unavailable. Please try again later."
            )

    @commands.command(name="quote")
    async def quote(self, ctx, category: str = None):
        """
        Example quote command that triggers an n8n workflow.

        Usage: !quote [category]
        """
        category = category or "random"

        await ctx.send(f"💭 Getting a {category} quote...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="quote",
            category=category,
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/quote")
        success = await safe_send_webhook(
            webhook_url, payload, self.config.WEBHOOK_TIMEOUT
        )

        if not success:
            await ctx.send(
                "❌ Quote service is currently unavailable. Please try again later."
            )

    @commands.command(name="calculate")
    async def calculate(self, ctx, expression: str):
        """
        Example calculator command that triggers an n8n workflow.

        Usage: !calculate <expression>
        """
        if not expression:
            await ctx.send("❌ Please provide a mathematical expression.")
            return

        await ctx.send(f"🧮 Calculating: `{expression}`...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="calculate",
            expression=expression,
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/calculate")
        success = await safe_send_webhook(
            webhook_url, payload, self.config.WEBHOOK_TIMEOUT
        )

        if not success:
            await ctx.send(
                "❌ Calculator service is currently unavailable. Please try again later."
            )

    @commands.command(name="translate")
    async def translate(self, ctx, text: str, target_lang: str = "en"):
        """
        Example translation command that triggers an n8n workflow.

        Usage: !translate <text> [target_language]
        """
        if not text:
            await ctx.send("❌ Please provide text to translate.")
            return

        await ctx.send(f"🌐 Translating to {target_lang.upper()}...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="translate",
            text=text,
            target_language=target_lang,
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/translate")
        success = await safe_send_webhook(
            webhook_url, payload, self.config.WEBHOOK_TIMEOUT
        )

        if not success:
            await ctx.send(
                "❌ Translation service is currently unavailable. Please try again later."
            )

    @commands.command(name="testwebhook")
    async def test_webhook(self, ctx):
        """
        Test webhook connectivity to n8n.

        Usage: !testwebhook
        """
        await ctx.send("🔧 Testing webhook connectivity...")

        payload = format_webhook_payload(
            user_name=ctx.author.name,
            user_id=ctx.author.id,
            channel_id=ctx.channel.id,
            command="test_webhook",
            test=True,
            timestamp=ctx.message.created_at.isoformat(),
        )

        webhook_url = self.config.get_n8n_webhook_url("webhook/test")
        success = await safe_send_webhook(
            webhook_url, payload, self.config.WEBHOOK_TIMEOUT
        )

        if success:
            await ctx.send("✅ Webhook test successful! n8n is reachable.")
        else:
            await ctx.send(
                "❌ Webhook test failed. Please check:\n"
                "• n8n instance is running\n"
                "• N8N_BASE_URL is correct\n"
                "• Webhook endpoint exists in n8n"
            )

    @commands.command(name="examples")
    async def show_examples(self, ctx):
        """Show example n8n workflow configurations."""
        embed = discord.Embed(
            title="📚 Example n8n Workflows",
            description="Here are some example n8n workflow configurations for common use cases:",
            color=0x00FF00,
        )

        # Weather example
        embed.add_field(
            name="🌤️ Weather Workflow",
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
            inline=False,
        )

        # File processing example
        embed.add_field(
            name="📁 File Processing Workflow",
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
            inline=False,
        )

        # Multi-parameter example
        embed.add_field(
            name="📊 Report Generation Workflow",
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
            inline=False,
        )

        embed.set_footer(text="Use !addcommand to create commands for these workflows")
        await ctx.send(embed=embed)


async def setup(bot):
    """Setup function for the example commands cog."""
    await bot.add_cog(ExampleCommands(bot))
