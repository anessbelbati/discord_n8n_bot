"""
Analytics Commands Cog
Provides commands to view usage statistics and analytics
"""

import discord
from discord.ext import commands
from pathlib import Path
from datetime import datetime, timezone

from bot.config import BotConfig
from bot.analytics import Analytics
from bot.command_config import BotEmoji


class AnalyticsCommands(commands.Cog):
    """Analytics and statistics commands."""

    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()
        self.analytics = Analytics(Path(self.config.DATA_DIR), enabled=self.config.ENABLE_ANALYTICS)

    def _is_admin(self, ctx) -> bool:
        """Check if user is admin."""
        # Bot owner is always admin
        if ctx.author.id == self.config.BOT_OWNER_ID:
            return True

        # Check if user has administrator permission
        if ctx.guild and ctx.author.guild_permissions.administrator:
            return True

        # Check custom admin roles
        if ctx.guild:
            user_roles = {role.id for role in ctx.author.roles}
            if user_roles & self.config.ADMIN_ROLE_IDS:
                return True

        return False

    # @commands.command(name="analytics", aliases=["stats"])
    async def analytics(self, ctx, *args):
        """
        Show analytics and usage statistics.

        Usage:
            !analytics (or !stats) - Show global statistics
            !analytics <command> - Show command-specific statistics
            !analytics top - Show top commands
        """
        if not self._is_admin(ctx):
            await ctx.send("❌ This command requires admin privileges.")
            return

        if not args:
            # Show global statistics
            await self._show_global_stats(ctx)
        elif args[0].lower() == "top":
            # Show top commands
            await self._show_top_stats(ctx)
        else:
            # Show command-specific statistics
            command_name = args[0]
            await self._show_command_stats(ctx, command_name)

    async def _show_global_stats(self, ctx):
        """Show global statistics."""
        global_stats = self.analytics.get_global_stats()
        total_commands = len(self.analytics.data["commands"])
        success_rate = self.analytics.get_success_rate()
        
        # Get daily usage for last 7 days
        daily_usage = self.analytics.get_daily_usage(days=7)
        daily_avg = sum(daily_usage.values()) / max(len(daily_usage), 1)

        # Get top command
        top_commands = self.analytics.get_top_commands(limit=1)
        top_cmd = top_commands[0] if top_commands else ("None", 0)

        embed = discord.Embed(
            title=f"{BotEmoji.INFO} Global Analytics",
            description="Overall bot usage statistics",
            color=0x00ff00,
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(
            name="📊 Total Statistics",
            value=f"**Total Calls:** {global_stats['total_calls']:,}\n"
                  f"**Total Errors:** {global_stats['total_errors']:,}\n"
                  f"**Success Rate:** {success_rate:.1f}%",
            inline=False
        )

        embed.add_field(
            name="📝 Commands",
            value=f"**Total Commands:** {total_commands}\n"
                  f"**Most Used:** `{top_cmd[0]}` ({top_cmd[1]} calls)",
            inline=False
        )

        embed.add_field(
            name="📈 Recent Activity (7 days)",
            value=f"**Daily Average:** {daily_avg:.1f} calls\n"
                  f"**Total (7 days):** {sum(daily_usage.values())} calls",
            inline=False
        )

        embed.set_footer(text=f"Tracking since {global_stats['start_date'][:10]}")
        
        await ctx.send(embed=embed)

    async def _show_command_stats(self, ctx, command_name: str):
        """Show statistics for a specific command."""
        stats = self.analytics.get_command_stats(command_name)
        
        if not stats:
            await ctx.send(f"❌ No analytics data found for command `{command_name}`.")
            return

        success_rate = self.analytics.get_success_rate(command_name)
        
        # Get top users for this command
        top_users = sorted(
            stats["top_users"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]

        embed = discord.Embed(
            title=f"📊 Analytics: `{command_name}`",
            color=0x3498db,
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(
            name="📈 Usage Statistics",
            value=f"**Total Calls:** {stats['total_calls']:,}\n"
                  f"**Successful:** {stats['success_count']:,}\n"
                  f"**Errors:** {stats['error_count']:,}\n"
                  f"**Success Rate:** {success_rate:.1f}%",
            inline=False
        )

        embed.add_field(
            name="⚡ Performance",
            value=f"**Avg Response Time:** {stats['avg_response_time_ms']:.0f}ms\n"
                  f"**First Used:** {stats['first_called'][:10]}\n"
                  f"**Last Used:** {stats['last_called'][:10]}",
            inline=False
        )

        # Show error breakdown if there are errors
        if stats["error_count"] > 0 and stats.get("errors_by_type"):
            error_text = "\n".join([
                f"• {error_type}: {count}"
                for error_type, count in sorted(
                    stats["errors_by_type"].items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:5]
            ])
            embed.add_field(
                name="❌ Error Breakdown",
                value=error_text,
                inline=False
            )

        await ctx.send(embed=embed)

    async def _show_top_stats(self, ctx):
        """Show top commands."""
        top_commands = self.analytics.get_top_commands(limit=10)

        embed = discord.Embed(
            title=f"{BotEmoji.INFO} Top Commands",
            color=0xf39c12,
            timestamp=datetime.now(timezone.utc)
        )

        if top_commands:
            commands_text = "\n".join([
                f"**{i+1}.** `{name}` - {count:,} calls"
                for i, (name, count) in enumerate(top_commands)
            ])
            embed.add_field(
                name="🏆 Top Commands",
                value=commands_text,
                inline=False
            )
        else:
            embed.description = "No command usage data available yet."

        await ctx.send(embed=embed)

    # @commands.command(name="clearanalytics")
    async def clear_analytics(self, ctx, days: int = 30):
        """
        Clear old analytics data.

        Usage: !clearanalytics [days]
        Default: 30 days
        """
        if not self._is_admin(ctx):
            await ctx.send("❌ This command requires admin privileges.")
            return

        if days < 1:
            await ctx.send("❌ Days must be at least 1.")
            return

        self.analytics.clear_old_data(days)
        await ctx.send(f"{BotEmoji.SUCCESS} Cleared analytics data older than {days} days.")

    # @commands.command(name="exportanalytics")
    async def export_analytics(self, ctx):
        """Export analytics data to a file."""
        if not self._is_admin(ctx):
            await ctx.send("❌ This command requires admin privileges.")
            return

        try:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            export_file = Path(self.config.DATA_DIR) / f"analytics_export_{timestamp}.json"
            
            self.analytics.export_analytics(export_file)
            
            await ctx.send(
                f"{BotEmoji.SUCCESS} Analytics exported to `{export_file.name}`\n"
                f"File location: `{export_file}`"
            )
        except Exception as e:
            await ctx.send(f"{BotEmoji.ERROR} Failed to export analytics: {e}")

    # @commands.command(name="botstats")
    async def show_bot_stats(self, ctx):
        """
        Show overall bot statistics and information.
        
        Displays bot uptime, server count, total commands, and system info.
        Available to all users.
        """
        import psutil
        import platform
        
        # Calculate uptime
        uptime = datetime.now(timezone.utc) - self.bot.start_time if hasattr(self.bot, 'start_time') else None
        uptime_str = str(uptime).split('.')[0] if uptime else "Unknown"
        
        # Get bot info
        guild_count = len(self.bot.guilds)
        total_members = sum(guild.member_count for guild in self.bot.guilds)
        total_commands = len([cmd for cmd in self.bot.commands if not cmd.hidden])
        
        # Get system info
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        memory_used = memory.used / (1024 ** 3)  # Convert to GB
        memory_total = memory.total / (1024 ** 3)
        
        embed = discord.Embed(
            title="🤖 Bot Statistics",
            description=f"**{self.bot.user.name}** - Running Discord n8n Bot v2.0",
            color=discord.Color.blue(),
            timestamp=datetime.now(timezone.utc)
        )
        
        # Bot Info
        embed.add_field(
            name="📊 Bot Info",
            value=(
                f"**Uptime:** {uptime_str}\n"
                f"**Servers:** {guild_count}\n"
                f"**Total Members:** {total_members}\n"
                f"**Commands:** {total_commands}"
            ),
            inline=True
        )
        
        # System Info
        embed.add_field(
            name="💻 System Info",
            value=(
                f"**Platform:** {platform.system()}\n"
                f"**Python:** {platform.python_version()}\n"
                f"**CPU Usage:** {cpu_percent}%\n"
                f"**Memory:** {memory_used:.1f}/{memory_total:.1f} GB ({memory.percent}%)"
            ),
            inline=True
        )
        
        # Get command usage stats if admin
        if self._is_admin(ctx):
            global_stats = self.analytics.get_global_stats()
            success_rate = self.analytics.get_success_rate()
            
            embed.add_field(
                name="📈 Usage Stats (Admin Only)",
                value=(
                    f"**Total Commands Run:** {global_stats['total_executions']}\n"
                    f"**Successful:** {global_stats['successful_executions']}\n"
                    f"**Failed:** {global_stats['failed_executions']}\n"
                    f"**Success Rate:** {success_rate:.1f}%"
                ),
                inline=False
            )
        
        embed.set_footer(text=f"Requested by {ctx.author.display_name}")
        embed.set_thumbnail(url=self.bot.user.avatar.url if self.bot.user.avatar else None)
        
        await ctx.send(embed=embed)


async def setup(bot):
    """Setup function for the analytics cog."""
    await bot.add_cog(AnalyticsCommands(bot))
