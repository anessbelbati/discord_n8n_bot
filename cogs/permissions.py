"""
Permissions Management Cog
Commands for managing command permissions
"""

import discord
from discord.ext import commands
import logging

from bot.permissions import PermissionsManager


class Permissions(commands.Cog):
    """Manage command permissions."""

    def __init__(self, bot):
        self.bot = bot
        self.permissions_manager = PermissionsManager()
        self.logger = logging.getLogger(__name__)

    # @commands.command(name="setpermission")
    @commands.has_permissions(administrator=True)
    async def set_permission(self, ctx, command_name: str, permission_type: str, *values):
        """
        🔒 Set permissions for a command.

        Usage:
            !setpermission <command|global> <type> <value>

        Permission Types:
            admin_only <true|false>     - Restrict to admins only
            allow_role <@role>          - Allow specific roles
            deny_role <@role>           - Deny specific roles
            allow_user <@user>          - Allow specific users
            deny_user <@user>           - Deny specific users
            allow_channel <#channel>    - Allow in specific channels
            deny_channel <#channel>     - Deny in specific channels

        Examples:
            !setpermission mycommand admin_only true
            !setpermission global allow_role @Moderators
            !setpermission search deny_channel #general
            !setpermission backup allow_user @AdminUser

        Use "global" as command name to set global permissions for all commands.
        """
        if not values:
            await ctx.send("❌ Please provide a value for the permission.")
            return

        try:
            # Map friendly names to internal names
            perm_map = {
                "admin_only": "admin_only",
                "allow_role": "allowed_roles",
                "deny_role": "denied_roles",
                "allow_user": "allowed_users",
                "deny_user": "denied_users",
                "allow_channel": "allowed_channels",
                "deny_channel": "denied_channels"
            }

            if permission_type not in perm_map:
                await ctx.send(
                    f"❌ Invalid permission type: `{permission_type}`\n"
                    f"Valid types: `{', '.join(perm_map.keys())}`"
                )
                return

            internal_type = perm_map[permission_type]

            # Handle admin_only specially
            if permission_type == "admin_only":
                value = values[0].lower() in ["true", "yes", "1", "on"]
                self.permissions_manager.set_command_permission(
                    command_name,
                    internal_type,
                    value,
                    "set"
                )
                status = "enabled" if value else "disabled"
                await ctx.send(f"✅ Admin-only for `{command_name}` has been {status}.")
                return

            # Handle role/user/channel mentions
            processed_values = []
            for value in values:
                # Extract ID from mention
                if value.startswith("<@&") and value.endswith(">"):  # Role
                    role_id = value[3:-1]
                    processed_values.append(role_id)
                elif value.startswith("<@") and value.endswith(">"):  # User
                    user_id = value[2:-1].replace("!", "")
                    processed_values.append(user_id)
                elif value.startswith("<#") and value.endswith(">"):  # Channel
                    channel_id = value[2:-1]
                    processed_values.append(channel_id)
                else:
                    # Assume it's an ID
                    processed_values.append(value)

            # Add each value
            for val in processed_values:
                self.permissions_manager.set_command_permission(
                    command_name,
                    internal_type,
                    val,
                    "add"
                )

            await ctx.send(
                f"✅ Permission `{permission_type}` set for `{command_name}` "
                f"with {len(processed_values)} value(s)."
            )

        except Exception as e:
            self.logger.error(f"Error setting permission: {e}", exc_info=True)
            await ctx.send(f"❌ Failed to set permission: {str(e)}")

    # @commands.command(name="removepermission")
    @commands.has_permissions(administrator=True)
    async def remove_permission(self, ctx, command_name: str, permission_type: str, *values):
        """
        🔓 Remove specific permissions from a command.

        Usage:
            !removepermission <command|global> <type> <value>

        Examples:
            !removepermission mycommand allow_role @Moderators
            !removepermission global deny_user @User
            !removepermission search deny_channel #general
        """
        if not values:
            await ctx.send("❌ Please provide a value to remove.")
            return

        try:
            perm_map = {
                "allow_role": "allowed_roles",
                "deny_role": "denied_roles",
                "allow_user": "allowed_users",
                "deny_user": "denied_users",
                "allow_channel": "allowed_channels",
                "deny_channel": "denied_channels"
            }

            if permission_type not in perm_map:
                await ctx.send(f"❌ Invalid permission type: `{permission_type}`")
                return

            internal_type = perm_map[permission_type]

            # Process mentions
            processed_values = []
            for value in values:
                if value.startswith("<@&") and value.endswith(">"):
                    role_id = value[3:-1]
                    processed_values.append(role_id)
                elif value.startswith("<@") and value.endswith(">"):
                    user_id = value[2:-1].replace("!", "")
                    processed_values.append(user_id)
                elif value.startswith("<#") and value.endswith(">"):
                    channel_id = value[2:-1]
                    processed_values.append(channel_id)
                else:
                    processed_values.append(value)

            # Remove each value
            for val in processed_values:
                self.permissions_manager.set_command_permission(
                    command_name,
                    internal_type,
                    val,
                    "remove"
                )

            await ctx.send(
                f"✅ Removed `{permission_type}` from `{command_name}` "
                f"for {len(processed_values)} value(s)."
            )

        except Exception as e:
            self.logger.error(f"Error removing permission: {e}", exc_info=True)
            await ctx.send(f"❌ Failed to remove permission: {str(e)}")

    # @commands.command(name="clearpermissions")
    @commands.has_permissions(administrator=True)
    async def clear_permissions(self, ctx, command_name: str):
        """
        🗑️ Clear all permissions for a command.

        Usage:
            !clearpermissions <command>

        Examples:
            !clearpermissions mycommand
            !clearpermissions global  (clears global permissions)
        """
        self.permissions_manager.remove_command_permissions(command_name)
        await ctx.send(f"✅ All permissions cleared for `{command_name}`.")

    # @commands.command(name="showpermissions")
    async def show_permissions(self, ctx, command_name: str = None):
        """
        📋 Show permissions for a command or all commands.

        Usage:
            !showpermissions [command]

        Examples:
            !showpermissions              - Show global permissions
            !showpermissions mycommand    - Show permissions for mycommand
            !showpermissions all          - Show all command permissions
        """
        if command_name == "all":
            # Show all command permissions
            all_perms = self.permissions_manager.get_all_command_permissions()
            
            if not all_perms:
                await ctx.send("📋 No command-specific permissions set.")
                return

            embed = discord.Embed(
                title="📋 All Command Permissions",
                color=0x3498db
            )

            for cmd, perms in list(all_perms.items())[:25]:  # Limit to 25 fields
                summary = self.permissions_manager.get_permissions_summary(cmd)
                lines = summary.split("\n")[1:]  # Skip the header
                embed.add_field(
                    name=f"`{cmd}`",
                    value="\n".join(lines) if lines else "No restrictions",
                    inline=False
                )

            if len(all_perms) > 25:
                embed.set_footer(text=f"Showing 25 of {len(all_perms)} commands")

            await ctx.send(embed=embed)

        else:
            # Show specific command or global permissions
            summary = self.permissions_manager.get_permissions_summary(command_name)
            await ctx.send(summary)

    # @commands.command(name="exportpermissions")
    @commands.has_permissions(administrator=True)
    async def export_permissions(self, ctx):
        """
        📤 Export all permissions as JSON.

        Usage:
            !exportpermissions

        Sends a JSON file with all permission settings.
        """
        try:
            import io
            from datetime import datetime

            permissions_json = self.permissions_manager.export_permissions()
            
            # Create file
            file_content = io.BytesIO(permissions_json.encode('utf-8'))
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"permissions_export_{timestamp}.json"

            await ctx.send(
                "📤 Here's your permissions export:",
                file=discord.File(file_content, filename=filename)
            )

        except Exception as e:
            self.logger.error(f"Error exporting permissions: {e}", exc_info=True)
            await ctx.send(f"❌ Failed to export permissions: {str(e)}")

    # @commands.command(name="importpermissions")
    @commands.has_permissions(administrator=True)
    async def import_permissions(self, ctx):
        """
        📥 Import permissions from JSON file.

        Usage:
            !importpermissions (attach a JSON file)

        Replaces all current permissions with the imported settings.
        ⚠️ This will overwrite existing permissions!
        """
        if not ctx.message.attachments:
            await ctx.send("❌ Please attach a JSON file to import.")
            return

        try:
            attachment = ctx.message.attachments[0]
            
            if not attachment.filename.endswith('.json'):
                await ctx.send("❌ Please attach a JSON file.")
                return

            # Read file
            content = await attachment.read()
            permissions_json = content.decode('utf-8')

            # Import
            success = self.permissions_manager.import_permissions(permissions_json)

            if success:
                await ctx.send("✅ Permissions imported successfully!")
            else:
                await ctx.send("❌ Failed to import permissions. Check the JSON format.")

        except Exception as e:
            self.logger.error(f"Error importing permissions: {e}", exc_info=True)
            await ctx.send(f"❌ Failed to import permissions: {str(e)}")

    # @commands.command(name="resetpermissions")
    @commands.has_permissions(administrator=True)
    async def reset_permissions(self, ctx):
        """
        ⚠️ Reset all permissions to default.

        Usage:
            !resetpermissions

        This will remove ALL permission settings!
        """
        # Ask for confirmation
        await ctx.send(
            "⚠️ **WARNING:** This will delete ALL permission settings!\n"
            "Type `CONFIRM` within 30 seconds to proceed."
        )

        def check(m):
            return m.author == ctx.author and m.channel == ctx.channel and m.content == "CONFIRM"

        try:
            import asyncio
            await self.bot.wait_for('message', check=check, timeout=30.0)
            
            self.permissions_manager.reset_permissions()
            await ctx.send("✅ All permissions have been reset to default.")

        except asyncio.TimeoutError:
            await ctx.send("❌ Reset cancelled - no confirmation received.")


async def setup(bot):
    """Load the Permissions cog."""
    await bot.add_cog(Permissions(bot))
