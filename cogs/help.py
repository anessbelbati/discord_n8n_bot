"""
Help System Cog
Provides comprehensive help information for all bot commands.
"""

import discord
from discord.ext import commands

from bot.command_config import (BotEmoji, CommandNames, HelpText,
                                get_admin_commands_help,
                                get_basic_commands_help)
from bot.config import BotConfig


class HelpSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()

    @commands.command(name=CommandNames.HELP)
    async def help_command(self, ctx, command_name: str = None):
        if command_name:
            await self._show_command_help(ctx, command_name)
        else:
            await self._show_main_help(ctx)

    async def _show_main_help(self, ctx):
        embed = discord.Embed(
            title=HelpText.BOT_TITLE,
            description=HelpText.BOT_DESCRIPTION,
            color=0x00FF00,
        )

        embed.add_field(
            name=HelpText.CATEGORY_BASIC, value=get_basic_commands_help(), inline=False
        )

        custom_commands = self._get_custom_commands()
        if custom_commands:
            commands_list = "\n".join(
                [f"!{cmd}" for cmd in sorted(custom_commands.keys())]
            )
            embed.add_field(
                name=HelpText.CATEGORY_CUSTOM,
                value=f"Available: {len(custom_commands)} commands\n{commands_list}",
                inline=False,
            )
        else:
            embed.add_field(
                name=HelpText.CATEGORY_CUSTOM,
                value="No custom commands created yet. Use !addcommand to create one.",
                inline=False,
            )

        embed.add_field(
            name=HelpText.CATEGORY_ADMIN,
            value=get_admin_commands_help(self.config.ENABLE_FILE_UPLOADS),
            inline=False,
        )
        embed.add_field(
            name=HelpText.CATEGORY_EXAMPLES, value=HelpText.EXAMPLES, inline=False
        )
        embed.add_field(
            name=HelpText.CATEGORY_GETTING_STARTED,
            value=HelpText.GETTING_STARTED,
            inline=False,
        )

        embed.set_footer(
            text=f"Prefix: {self.config.COMMAND_PREFIX} | {HelpText.BOT_FOOTER}"
        )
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

        await ctx.send(
            f"{BotEmoji.ERROR} Command {command_name} not found. Use !{CommandNames.HELP} to see all available commands."
        )

    def _get_builtin_command_help(self, command_name: str):
        builtin_commands = {
            CommandNames.HELP: {
                "name": CommandNames.HELP,
                "description": HelpText.HELP_DESC,
                "usage": HelpText.HELP_USAGE,
            },
            CommandNames.PING: {
                "name": CommandNames.PING,
                "description": HelpText.PING_DESC,
                "usage": HelpText.PING_USAGE,
            },
            CommandNames.INFO: {
                "name": CommandNames.INFO,
                "description": HelpText.INFO_DESC,
                "usage": HelpText.INFO_USAGE,
            },
            CommandNames.LIST_COMMANDS: {
                "name": CommandNames.LIST_COMMANDS,
                "description": HelpText.LIST_COMMANDS_DESC,
                "usage": f"!{CommandNames.LIST_COMMANDS}",
            },
        }

        if command_name not in builtin_commands:
            return None

        cmd_info = builtin_commands[command_name]
        embed = discord.Embed(
            title=f"{BotEmoji.INFO} Command Help: !{cmd_info['name']}",
            description=cmd_info["description"],
            color=0x00FF00,
        )
        embed.add_field(name="Usage", value=f"{cmd_info['usage']}", inline=False)
        return embed

    async def _show_custom_command_help(self, ctx, command_name: str):
        custom_commands = self._get_custom_commands()
        cmd_info = custom_commands.get(command_name)
        if not cmd_info:
            await ctx.send(f"{BotEmoji.ERROR} Custom command {command_name} not found.")
            return

        embed = discord.Embed(title=f"Custom Command: !{command_name}", color=0x00FF00)
        embed.add_field(
            name="Webhook",
            value=f"{cmd_info.get('webhook_url', 'Unknown')}",
            inline=False,
        )
        await ctx.send(embed=embed)

    def _get_custom_commands(self):
        admin_cog = self.bot.get_cog("AdminCommands")
        return admin_cog.custom_commands if admin_cog else {}


async def setup(bot):
    await bot.add_cog(HelpSystem(bot))
