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
        self.analytics = Analytics(Path(self.config.DATA_DIR))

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

    @commands.command(name="analytics")
    async def analytics(self, ctx, *args):
        """
        Show analytics and usage statistics.

        Usage:
            !analytics - Show global statistics
            !analytics <command> - Show command-specific statistics
            !analytics top - Show top commands and users
            !analytics user @mention - Show user statistics
        """
        if not self._is_admin(ctx):
            await ctx.send("❌ This command requires admin privileges.")
            return

        if not args:
            # Show global statistics
            await self._show_global_stats(ctx)
        elif args[0].lower() == "top":
            # Show top commands and users
            await self._show_top_stats(ctx)
        elif args[0].lower() == "user":
            # Show user statistics
            if len(args) > 1:
                # Try to extract user ID from mention
                user_id = None
                if ctx.message.mentions:
                    user_id = ctx.message.mentions[0].id
                else:
                    try:
                        user_id = int(args[1].strip('<@!>'))
                    except:
                        await ctx.send("❌ Invalid user mention or ID.")
                        return
                
                await self._show_user_stats(ctx, user_id)
            else:
                await ctx.send("❌ Please mention a user: `!analytics user @username`")
        else:
            # Show command-specific statistics
            command_name = args[0]
            await self._show_command_stats(ctx, command_name)

    async def _show_global_stats(self, ctx):
        """Show global statistics."""
        global_stats = self.analytics.get_global_stats()
        total_commands = len(self.analytics.data["commands"])
        total_users = len(self.analytics.data["users"])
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
            name="📝 Commands & Users",
            value=f"**Total Commands:** {total_commands}\n"
                  f"**Total Users:** {total_users}\n"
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

        if top_users:
            users_text = "\n".join([
                f"<@{user_id}>: {count} calls"
                for user_id, count in top_users[:3]
            ])
            embed.add_field(
                name="👥 Top Users",
                value=users_text,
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
        """Show top commands and users."""
        top_commands = self.analytics.get_top_commands(limit=10)
        top_users = self.analytics.get_top_users(limit=10)

        embed = discord.Embed(
            title=f"{BotEmoji.INFO} Top Commands & Users",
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

        if top_users:
            users_text = "\n".join([
                f"**{i+1}.** <@{user_id}> - {count:,} calls"
                for i, (user_id, count) in enumerate(top_users)
            ])
            embed.add_field(
                name="👥 Top Users",
                value=users_text,
                inline=False
            )

        await ctx.send(embed=embed)

    async def _show_user_stats(self, ctx, user_id: int):
        """Show statistics for a specific user."""
        stats = self.analytics.get_user_stats(user_id)
        
        if not stats:
            await ctx.send(f"❌ No analytics data found for user <@{user_id}>.")
            return

        # Get top commands for this user
        top_commands = sorted(
            stats["commands_used"].items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]

        embed = discord.Embed(
            title=f"📊 User Analytics: <@{user_id}>",
            color=0x9b59b6,
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(
            name="📈 Usage Statistics",
            value=f"**Total Calls:** {stats['total_calls']:,}\n"
                  f"**Commands Used:** {len(stats['commands_used'])}\n"
                  f"**First Seen:** {stats['first_seen'][:10]}\n"
                  f"**Last Seen:** {stats['last_seen'][:10]}",
            inline=False
        )

        if top_commands:
            commands_text = "\n".join([
                f"• `{cmd}`: {count} calls"
                for cmd, count in top_commands[:10]
            ])
            embed.add_field(
                name="🔧 Most Used Commands",
                value=commands_text,
                inline=False
            )

        await ctx.send(embed=embed)

    @commands.command(name="clearanalytics")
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

    @commands.command(name="exportanalytics")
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


async def setup(bot):
    """Setup function for the analytics cog."""
    await bot.add_cog(AnalyticsCommands(bot))
