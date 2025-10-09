"""
Admin Commands Cog - Slash Commands Only
Handles dynamic command creation and management with slash commands.
"""

import discord
from datetime import datetime, timezone
from pathlib import Path
from discord import app_commands
from discord.ext import commands

from bot.config import BotConfig
from bot.command_config import CommandNames, BotEmoji, BotSettings
from bot.validators import InputValidator, ValidationError
from bot.utils import (
    log_admin_action, handle_exception, RateLimiter,
    cleanup_old_backups, hot_reload_command
)
from cogs.admin_utils import (
    load_custom_commands, save_custom_commands,
    parse_webhook_url, generate_command_file
)


class AdminCommands(commands.Cog):
    """Admin-only slash commands for command creation and management."""

    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()
        self.validator = InputValidator()
        self.rate_limiter = RateLimiter()

        # Paths
        self.custom_commands_file = Path("data/custom_commands.json")
        self.custom_commands_dir = Path("cogs")
        self.backups_dir = Path("backups")

        # Ensure directories exist
        self.custom_commands_dir.mkdir(exist_ok=True)
        self.backups_dir.mkdir(exist_ok=True)
        Path("data").mkdir(exist_ok=True)

        # Load existing custom commands
        self.custom_commands = load_custom_commands(self.custom_commands_file)
        
        # Get or create the shared command group
        if not hasattr(bot, 'n8n_command_group'):
            bot.n8n_command_group = app_commands.Group(
                name=BotSettings.SLASH_COMMAND_PREFIX,
                description=f"n8n bot commands - Create and manage workflow integrations"
            )
            bot.tree.add_command(bot.n8n_command_group)
        
        # Register slash commands
        self._register_slash_commands()

    def _register_slash_commands(self):
        """Register all slash commands to the command group."""
        group = self.bot.n8n_command_group
        
        group.command(name=CommandNames.ADD_COMMAND, description="Create a new custom command")(self.add_command)
        group.command(name=CommandNames.LIST_COMMANDS, description="List all custom commands")(self.list_commands)
        group.command(name=CommandNames.REMOVE_COMMAND, description="Remove a custom command")(self.remove_command)
        group.command(name=CommandNames.RELOAD, description="Reload command cogs")(self.reload)
        group.command(name=CommandNames.EXPORT_COMMANDS, description="Export command configurations")(self.export_commands)
        group.command(name=CommandNames.CLEANUP_BACKUPS, description="Clean old backup files")(self.cleanup_backups)

    async def _check_admin(self, interaction: discord.Interaction) -> bool:
        """Check if interaction user has admin privileges."""
        if not self.bot.is_admin(interaction.user):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return False
        return True

    # =========================================================================
    # SLASH COMMANDS
    # =========================================================================
    
    async def add_command(
        self,
        interaction: discord.Interaction,
        name: str,
        webhook: str,
        method: str = "POST",
        param1: str = None,
        param2: str = None,
        param3: str = None,
        param4: str = None,
        param5: str = None
    ):
        """Create a new custom command"""
        if not await self._check_admin(interaction):
            return
        
        await interaction.response.defer(ephemeral=True)
        
        # Build params list
        params = [p for p in [param1, param2, param3, param4, param5] if p]
        
        try:
            # Validate inputs
            validated_name = self.validator.validate_command_name(name)
            validated_url = self.validator.validate_webhook_url(webhook, self.config.ALLOW_LOCAL_WEBHOOKS)
            validated_params = self.validator.validate_parameters(params)
            http_method = method.upper()
            
            if http_method not in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                await interaction.followup.send(f"❌ Invalid HTTP method: {http_method}", ephemeral=True)
                return
            
            # Check if exists
            if validated_name in self.custom_commands:
                await interaction.followup.send(
                    f"❌ Command `{validated_name}` already exists. Remove it first with /{BotSettings.SLASH_COMMAND_PREFIX} {CommandNames.REMOVE_COMMAND}",
                    ephemeral=True
                )
                return
            
            # Determine template type
            if len(validated_params) == 0:
                template_type = "simple_command"
            elif len(validated_params) == 1:
                template_type = "single_param"
            else:
                template_type = "multi_param"
            
            # Generate command file
            await generate_command_file(
                validated_name, validated_url, validated_params,
                template_type, interaction.user.name, http_method,
                self.custom_commands_dir
            )
            
            # Register command
            self.custom_commands[validated_name] = {
                "name": validated_name,
                "webhook_url": validated_url,
                "webhook_endpoint": parse_webhook_url(validated_url, self.config.N8N_BASE_URL),
                "parameters": validated_params,
                "template_type": template_type,
                "created_by": interaction.user.id,
                "created_by_name": interaction.user.name,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "enabled": True
            }
            
            save_custom_commands(self.custom_commands_file, self.custom_commands)
            
            # Hot-reload
            success, reload_msg = await hot_reload_command(self.bot, f"custom_{validated_name}")
            
            if not success:
                await interaction.followup.send(
                    f"⚠️ Command created but failed to load: {reload_msg}",
                    ephemeral=True
                )
                return
            
            # Log action
            log_admin_action(
                interaction.user.id, interaction.user.name,
                "CREATE_COMMAND",
                f"Command: {validated_name}, URL: {validated_url}, Params: {validated_params}"
            )
            
            params_str = ' '.join(f'<{p}>' for p in validated_params) if validated_params else ''
            await interaction.followup.send(
                f"✅ **Command Created Successfully!**\n\n"
                f"**Name:** `{validated_name}`\n"
                f"**Webhook:** `{validated_url}`\n"
                f"**Method:** `{http_method}`\n"
                f"**Parameters:** {', '.join(validated_params) or 'None'}\n"
                f"**Usage:** `/{BotSettings.SLASH_COMMAND_PREFIX} {validated_name} {params_str}`\n\n"
                f"🚀 Command is ready to use!",
                ephemeral=True
            )
            
        except ValidationError as e:
            await interaction.followup.send(f"❌ Validation Error: {e.message}", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
    
    async def list_commands(self, interaction: discord.Interaction):
        """List all custom commands"""
        if not await self._check_admin(interaction):
            return
        
        if not self.custom_commands:
            await interaction.response.send_message(
                "📋 No custom commands created yet.\n\n"
                f"Use `/{BotSettings.SLASH_COMMAND_PREFIX} {CommandNames.ADD_COMMAND}` to create one!",
                ephemeral=True
            )
            return
        
        embed = discord.Embed(
            title=f"📋 Custom Commands ({len(self.custom_commands)})",
            color=0x00ff00
        )
        
        for cmd_name, cmd_data in sorted(self.custom_commands.items()):
            params = cmd_data.get('parameters', [])
            params_str = ', '.join(params) if params else 'None'
            embed.add_field(
                name=f"/{BotSettings.SLASH_COMMAND_PREFIX} {cmd_name}",
                value=f"**Parameters:** {params_str}\n**Created by:** {cmd_data.get('created_by_name', 'Unknown')}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def remove_command(self, interaction: discord.Interaction, name: str):
        """Remove a custom command"""
        if not await self._check_admin(interaction):
            return
        
        await interaction.response.defer(ephemeral=True)
        
        if name not in self.custom_commands:
            await interaction.followup.send(f"❌ Command `{name}` not found.", ephemeral=True)
            return
        
        try:
            # Remove from registry
            del self.custom_commands[name]
            save_custom_commands(self.custom_commands_file, self.custom_commands)
            
            # Unload cog
            cog_name = f"cogs.custom_{name}"
            try:
                await self.bot.unload_extension(cog_name)
            except:
                pass
            
            # Delete file
            cog_file = self.custom_commands_dir / f"custom_{name}.py"
            if cog_file.exists():
                cog_file.unlink()
            
            log_admin_action(interaction.user.id, interaction.user.name, "DELETE_COMMAND", f"Command: {name}")
            
            await interaction.followup.send(f"✅ Command `{name}` removed successfully!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
    
    async def reload(self, interaction: discord.Interaction, cog: str = None):
        """Reload command cogs"""
        if not await self._check_admin(interaction):
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            if cog:
                await self.bot.reload_extension(f"cogs.{cog}")
                await interaction.followup.send(f"✅ Reloaded cog: {cog}", ephemeral=True)
            else:
                # Reload all cogs
                reloaded = []
                for ext in list(self.bot.extensions.keys()):
                    try:
                        await self.bot.reload_extension(ext)
                        reloaded.append(ext)
                    except:
                        pass
                await interaction.followup.send(f"✅ Reloaded {len(reloaded)} cogs", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)
    
    async def export_commands(self, interaction: discord.Interaction):
        """Export command configurations"""
        if not await self._check_admin(interaction):
            return
        
        await interaction.response.send_message(
            "✅ Commands exported to data/custom_commands.json",
            ephemeral=True
        )
    
    async def cleanup_backups(self, interaction: discord.Interaction, days: int = None):
        """Clean old backup files"""
        if not await self._check_admin(interaction):
            return
        
        try:
            retention_days = days or self.config.BACKUP_RETENTION_DAYS
            deleted_files = cleanup_old_backups(self.backups_dir, retention_days)
            
            await interaction.response.send_message(
                f"🧹 Deleted {len(deleted_files)} old backups (>{retention_days} days)",
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(f"❌ Error: {str(e)}", ephemeral=True)


async def setup(bot):
    """Setup function for the admin cog."""
    await bot.add_cog(AdminCommands(bot))
