"""
Discord n8n Bot - Core Module
Main entry point for the modular Discord bot with dynamic command creation.
"""

import os
import sys
from pathlib import Path

import discord
from discord.ext import commands

# Add the bot directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from command_config import BotSettings
from config import BotConfig
from utils import RateLimiter, setup_logging


class DiscordN8nBot(commands.Bot):
    """
    Enhanced Discord bot with dynamic command creation and n8n integration.
    """

    def __init__(self):
        # Load configuration
        self.config = BotConfig()

        # Set up bot intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True

        # Initialize bot
        super().__init__(
            command_prefix=self.config.COMMAND_PREFIX,
            intents=intents,
            help_command=None,  # We'll use our own help system
        )

        # Set up logging
        self.logger = setup_logging(self.config.LOG_LEVEL)

        # Bot state
        self.custom_commands = {}
        self.admin_roles = set()
        self.command_rate_limiter = RateLimiter()

        # Global command rate limit check
        self.add_check(self._global_rate_limit_check)

    async def setup_hook(self):
        """Set up the bot before connecting to Discord."""
        self.logger.info("Setting up Discord n8n Bot...")

        # Load cogs
        await self.load_cogs()

        # Set up error handlers
        self.tree.on_error = self.on_tree_error
        self.on_command_error = self.on_command_error_generic

    async def load_cogs(self):
        """Auto-discover and load all cogs from the cogs directory."""
        cogs_dir = Path("cogs")

        if not cogs_dir.exists():
            self.logger.warning("Cogs directory not found")
            return

        # Track loaded cogs to avoid duplicates
        loaded_cogs = set()

        # Load all Python files in cogs directory except __init__.py
        for cog_file in cogs_dir.glob("*.py"):
            if cog_file.name.startswith("__"):
                continue

            cog_name = f"cogs.{cog_file.stem}"
            try:
                await self.load_extension(cog_name)
                loaded_cogs.add(cog_file.stem)
                self.logger.info(f"✅ Loaded cog: {cog_name}")
            except Exception as e:
                self.logger.error(f"❌ Failed to load cog {cog_name}: {e}")

    async def on_ready(self):
        """Called when the bot is ready and connected to Discord."""
        self.logger.info(f"✅ Bot ready: {self.user.name}")
        self.logger.info(f"🔗 Logged in as {self.user.id}")
        self.logger.info(f"📊 Connected to {len(self.guilds)} servers")

        # Set bot status - customizable from command_config.py
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching, name=BotSettings.STATUS_MESSAGE
            )
        )

    async def on_tree_error(self, interaction, error):
        """Handle application command errors."""
        self.logger.error(f"Tree error: {error}")

        if isinstance(error, discord.app_commands.errors.MissingPermissions):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.", ephemeral=True
            )
        elif isinstance(error, discord.app_commands.errors.CommandNotFound):
            await interaction.response.send_message(
                "❌ Command not found.", ephemeral=True
            )
        else:
            await interaction.response.send_message(
                "❌ An error occurred while executing this command.", ephemeral=True
            )

    async def on_command_error_generic(self, ctx, error):
        """Handle traditional command errors."""
        self.logger.error(f"Command error: {error}")

        if isinstance(error, commands.errors.CheckFailure):
            # Rate limit or permission check failures
            await ctx.send(str(error))
        elif isinstance(error, commands.errors.CommandNotFound):
            await ctx.send(
                "❌ Command not found. Use `!help` to see available commands."
            )
        elif isinstance(error, commands.errors.MissingPermissions):
            await ctx.send("❌ You don't have permission to use this command.")
        elif isinstance(error, commands.errors.MissingRequiredArgument):
            await ctx.send(f"❌ Missing required argument: `{error.param}`")
        else:
            await ctx.send("❌ An error occurred while executing this command.")

    async def _global_rate_limit_check(self, ctx: commands.Context) -> bool:
        """Check rate limits for command execution (bypasses admins/owners)."""
        # Skip checks for bots
        if getattr(ctx.author, "bot", False):
            return True

        # Skip rate limit for bot owner and admins
        if self.is_admin(ctx.author):
            return True

        limit = self.config.RATE_LIMIT_COMMANDS_PER_HOUR
        if limit <= 0:
            return True

        # Check rate limit
        if not self.command_rate_limiter.is_allowed(ctx.author.id, limit, 3600):
            raise commands.CheckFailure(
                f"❌ **Rate Limit Exceeded**\n\n"
                f"You've reached the maximum of {limit} commands per hour. Please try again later."
            )

        return True

    def is_admin(self, user: discord.Member) -> bool:
        """Check if a user has admin privileges."""
        # Check if user is bot owner
        if self.config.BOT_OWNER_ID and user.id == self.config.BOT_OWNER_ID:
            return True

        # Check if user is in additional admins list (from command_config.py)
        if user.id in BotSettings.ADDITIONAL_ADMIN_IDS:
            return True

        # Check if user has admin role
        guild_permissions = getattr(user, "guild_permissions", None)
        if guild_permissions and guild_permissions.administrator:
            return True

        # Check custom admin roles
        user_roles_attr = getattr(user, "roles", None)
        if user_roles_attr:
            user_roles = {role.id for role in user_roles_attr}
            if user_roles & self.config.ADMIN_ROLE_IDS:
                return True

        return False

    async def run_async(self):
        """Start the bot with error handling (async)."""
        try:
            await self.start(self.config.BOT_TOKEN)
        except discord.errors.LoginFailure:
            self.logger.critical("❌ Invalid bot token!")
            sys.exit(1)
        except Exception as e:
            self.logger.critical(f"❌ Failed to start bot: {e}")
            sys.exit(1)


async def main():
    """Main entry point (async)."""
    bot = DiscordN8nBot()
    await bot.run_async()


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
