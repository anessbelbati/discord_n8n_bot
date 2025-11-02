"""
Help System Cog
Provides comprehensive help information for all bot commands.
"""

import discord
from contextlib import suppress
from typing import Optional

from discord import app_commands
from discord.ext import commands

from bot.config import BotConfig
from bot.command_config import CommandNames, HelpText, BotEmoji, get_basic_commands_help, get_admin_commands_help


class HelpSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()

    async def cog_load(self):
        with suppress(KeyError):
            self.bot.tree.remove_command(CommandNames.HELP)
        self.bot.tree.add_command(self.help_slash)

    async def cog_unload(self):
        with suppress(KeyError):
            self.bot.tree.remove_command(CommandNames.HELP)

    async def help_command(self, ctx, command_name: str = None):
        if command_name:
            await self._show_command_help(ctx, command_name)
        else:
            await self._show_main_help(ctx)

    @app_commands.command(name=CommandNames.HELP, description="Show help for a specific command or the full overview.")
    @app_commands.describe(command_name="Optional command name to get detailed help for.")
    async def help_slash(self, interaction: discord.Interaction, command_name: Optional[str] = None):
        await interaction.response.defer(thinking=True, ephemeral=True)
        ctx = await commands.Context.from_interaction(interaction)
        await self.help_command(ctx, command_name)

    async def _show_main_help(self, ctx):
        embed = discord.Embed(
            title=HelpText.BOT_TITLE,
            description=HelpText.BOT_DESCRIPTION,
            color=0x00ff00
        )

        embed.add_field(name=HelpText.CATEGORY_BASIC, value=get_basic_commands_help(), inline=False)

        custom_commands = self._get_custom_commands()
        if custom_commands:
            commands_list = "\n".join([f"!{cmd}" for cmd in sorted(custom_commands.keys())])
            embed.add_field(name=HelpText.CATEGORY_CUSTOM, value=f"Available: {len(custom_commands)} commands\n{commands_list}", inline=False)
        else:
            embed.add_field(
                name=HelpText.CATEGORY_CUSTOM,
                value="No custom commands created yet. Use `/commands addcommand` to create one.",
                inline=False,
            )

        embed.add_field(name=HelpText.CATEGORY_ADMIN, value=get_admin_commands_help(), inline=False)
        embed.add_field(name=HelpText.CATEGORY_EXAMPLES, value=HelpText.EXAMPLES, inline=False)
        embed.add_field(name=HelpText.CATEGORY_GETTING_STARTED, value=HelpText.GETTING_STARTED, inline=False)

        embed.set_footer(text=f"Prefix: {self.config.COMMAND_PREFIX} | {HelpText.BOT_FOOTER}")
        await ctx.send(embed=embed)

    async def _show_command_help(self, ctx, command_name: str):
        command_name = command_name.lower()
        builtin_help = self._get_builtin_command_help(command_name)
        if builtin_help:
            await ctx.send(embed=builtin_help)
            return

        custom_commands = self._get_custom_commands()
        if command_name in custom_commands:
            await self._show_custom_command_help(ctx, command_name)
            return

        await ctx.send(f"{BotEmoji.ERROR} Command {command_name} not found. Use /{CommandNames.HELP} to see all available commands.")

    def _get_builtin_command_help(self, command_name: str):
        builtin_commands = {
            CommandNames.HELP: {"name": CommandNames.HELP, "description": HelpText.HELP_DESC, "usage": HelpText.HELP_USAGE},
            CommandNames.PING: {"name": CommandNames.PING, "description": HelpText.PING_DESC, "usage": HelpText.PING_USAGE},
            CommandNames.INFO: {"name": CommandNames.INFO, "description": HelpText.INFO_DESC, "usage": HelpText.INFO_USAGE},
            CommandNames.LIST_COMMANDS: {"name": CommandNames.LIST_COMMANDS, "description": HelpText.LIST_COMMANDS_DESC, "usage": f"!{CommandNames.LIST_COMMANDS}"},
        }
        
        if command_name not in builtin_commands:
            return None

        cmd_info = builtin_commands[command_name]
        embed = discord.Embed(title=f"{BotEmoji.INFO} Command Help: /{cmd_info['name']}", description=cmd_info["description"], color=0x00ff00)
        embed.add_field(name="Usage", value=f"{cmd_info['usage']}", inline=False)
        return embed

    async def _show_custom_command_help(self, ctx, command_name: str):
        custom_commands = self._get_custom_commands()
        cmd_info = custom_commands.get(command_name)
        if not cmd_info:
            await ctx.send(f"{BotEmoji.ERROR} Custom command {command_name} not found.")
            return

        embed = discord.Embed(title=f"Custom Command: !{command_name}", color=0x00ff00)
        embed.add_field(name="Webhook", value=f"{cmd_info.get('webhook_url', 'Unknown')}", inline=False)
        await ctx.send(embed=embed)

    def _get_custom_commands(self):
        admin_cog = self.bot.get_cog("AdminCommands")
        return admin_cog.custom_commands if admin_cog else {}


async def setup(bot):
    await bot.add_cog(HelpSystem(bot))
