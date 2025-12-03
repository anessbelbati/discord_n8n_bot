"""
Core bot module for the Discord n8n integration.

Provides a custom Bot subclass with dynamic command loading, analytics
integration, and structured logging.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import Set

import discord
from discord import app_commands
from discord.ext import commands

# Ensure local imports resolve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from command_config import BotSettings  # noqa: E402
from config import BotConfig  # noqa: E402
from logging_config import setup_logging, set_correlation_id  # noqa: E402
from bot.metrics import metrics_collector  # noqa: E402


class DiscordN8nBot(commands.Bot):
    """Discord bot with dynamic command creation and n8n integration."""

    def __init__(self) -> None:
        self.config = BotConfig()

        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True

        super().__init__(
            command_prefix=self.config.COMMAND_PREFIX,
            intents=intents,
            help_command=None,
        )

        self.logger = setup_logging()

        self.n8n_command_group = app_commands.Group(
            name="n8n",
            description="n8n bot commands - workflow automation for Discord",
        )
        self.tree.add_command(self.n8n_command_group)
        self.logger.info("Created n8n command group")

        self.command_management_group = app_commands.Group(
            name="commands",
            description="Manage custom commands for the Discord n8n bot",
        )
        self.tree.add_command(self.command_management_group)
        self.logger.info("Created commands management group")

        self.custom_commands: dict = {}
        self.admin_roles: Set[int] = set()

        try:
            from analytics import Analytics

            self.analytics = Analytics(Path(self.config.DATA_DIR), enabled=self.config.ENABLE_ANALYTICS)
            self.logger.info(
                "Analytics initialized: %s (enabled=%s)",
                self.analytics.analytics_file,
                self.config.ENABLE_ANALYTICS,
            )
        except Exception as exc:  # pragma: no cover - defensive logging
            self.logger.error("Failed to initialize analytics: %s", exc, exc_info=True)
            self.analytics = None

    async def setup_hook(self) -> None:
        """Set up the bot before connecting to Discord."""
        self.logger.info("Setting up Discord n8n Bot...")

        # Initialize metrics
        metrics_collector.set_bot_info(
            version="1.0.0",  # TODO: Get from version file
            environment=os.getenv("ENVIRONMENT", "development"),
            command_prefix=self.config.COMMAND_PREFIX
        )
        
        # Start metrics server if enabled
        metrics_port = int(os.getenv("METRICS_PORT", "8000"))
        if os.getenv("ENABLE_METRICS", "true").lower() == "true":
            if metrics_collector.start_metrics_server(metrics_port):
                self.logger.info(f"Metrics server started on port {metrics_port}")
            else:
                self.logger.warning("Failed to start metrics server")

        from permission_hooks import setup_permission_hooks

        await setup_permission_hooks(self)
        self.logger.info("Permission system initialized")

        await self.load_cogs()

        self.tree.on_error = self.on_tree_error
        self.on_command_error = self.on_command_error_generic

    async def load_cogs(self) -> None:
        """Auto-discover and load all cogs from the cogs directory."""
        cogs_dir = Path("cogs")
        if not cogs_dir.exists():
            self.logger.warning("Cogs directory not found")
            return

        loaded_cogs: Set[str] = set()

        for cog_file in cogs_dir.glob("*.py"):
            if cog_file.name.startswith("__"):
                continue
            
            # Skip backup files and utility files that aren't proper cogs
            if any(skip_pattern in cog_file.name for skip_pattern in ["_backup", "_old", "admin_utils"]):
                self.logger.info("Skipping non-cog file: %s", cog_file.name)
                continue

            cog_name = f"cogs.{cog_file.stem}"
            try:
                await self.load_extension(cog_name)
                loaded_cogs.add(cog_file.stem)
                self.logger.info("Loaded cog: %s", cog_name)
            except Exception as exc:  # pragma: no cover - already logged
                self.logger.error("Failed to load cog %s: %s", cog_name, exc, exc_info=True)

    async def on_ready(self) -> None:
        """Called when the bot is ready and connected to Discord."""
        if not hasattr(self, "start_time"):
            from datetime import datetime, timezone

            self.start_time = datetime.now(timezone.utc)

        self.logger.info("Bot ready: %s", self.user.name)
        self.logger.info("Logged in as %s", self.user.id)
        self.logger.info("Connected to %d servers", len(self.guilds))

        # Update metrics
        metrics_collector.set_active_connections(len(self.guilds))
        metrics_collector.update_uptime()

        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=BotSettings.STATUS_MESSAGE,
            )
        )

    async def on_command_completion(self, ctx: commands.Context) -> None:
        """Called when a command completes successfully."""
        if not self.analytics:
            return

        try:
            command_name = ctx.command.name if ctx.command else "unknown"
            self.logger.info("Tracking command: %s", command_name)
            self.analytics.track_command(
                command_name=command_name,
                user_id=ctx.author.id,
                success=True,
            )
            self.logger.info("Command tracked successfully")
        except Exception as exc:  # pragma: no cover - defensive
            self.logger.error("Failed to track command completion: %s", exc, exc_info=True)

    async def on_tree_error(self, interaction: discord.Interaction, error: Exception) -> None:
        """Handle application command errors."""
        self.logger.error("Tree error: %s", error, exc_info=True)

        # Record error metrics
        command_name = interaction.command.name if interaction.command else "unknown"
        error_type = type(error).__name__
        metrics_collector.record_error("app_command", command_name, "error", str(error))

        if isinstance(error, discord.app_commands.errors.MissingPermissions):
            await interaction.response.send_message(
                "You don't have permission to use this command.",
                ephemeral=True,
            )
        elif isinstance(error, discord.app_commands.errors.CommandNotFound):
            await interaction.response.send_message("Command not found.", ephemeral=True)
        else:
            await interaction.response.send_message(
                "An error occurred while executing this command.",
                ephemeral=True,
            )

    async def on_command_error_generic(self, ctx: commands.Context, error: Exception) -> None:
        """Handle traditional command errors."""
        self.logger.error("Command error: %s", error, exc_info=True)

        # Record error metrics
        command_name = ctx.command.name if ctx.command else "unknown"
        metrics_collector.record_error("command", command_name, "error", str(error))

        if self.analytics:
            try:
                self.analytics.track_command(
                    command_name=command_name,
                    user_id=ctx.author.id,
                    success=False,
                    error_type=str(error),
                )
            except Exception as exc:  # pragma: no cover - defensive
                self.logger.error("Failed to track command error: %s", exc, exc_info=True)

        if isinstance(error, commands.errors.CommandNotFound):
            await ctx.send("Command not found. Use `!help` to see available commands.")
        elif isinstance(error, commands.errors.MissingPermissions):
            await ctx.send("You don't have permission to use this command.")
        elif isinstance(error, commands.errors.MissingRequiredArgument):
            await ctx.send(f"Missing required argument: `{error.param}`")
        else:
            await ctx.send("An error occurred while executing this command.")

    def is_admin(self, user: discord.Member) -> bool:
        """Check if a user has admin privileges."""
        if user.id == self.config.BOT_OWNER_ID:
            return True

        if user.id in BotSettings.ADDITIONAL_ADMIN_IDS:
            return True

        if user.guild_permissions.administrator:
            return True

        user_roles = {role.id for role in user.roles}
        return bool(user_roles & self.config.ADMIN_ROLE_IDS)

    async def run_async(self) -> None:
        """Start the bot with error handling (async)."""
        try:
            await self.start(self.config.BOT_TOKEN)
        except discord.errors.LoginFailure as exc:
            self.logger.critical("Invalid bot token: %s", exc)
            sys.exit(1)
        except Exception as exc:
            self.logger.critical("Failed to start bot: %s", exc, exc_info=True)
            sys.exit(1)


async def main() -> None:
    """Main entry point (async)."""
    bot = DiscordN8nBot()
    await bot.run_async()


if __name__ == "__main__":
    asyncio.run(main())
