"""
Admin Commands Cog
Handles dynamic command creation and management with security and validation.
"""

import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import discord
from discord.ext import commands, tasks

from bot.command_config import BotEmoji, CommandNames
from bot.config import BotConfig
from bot.utils import (RateLimiter, cleanup_old_backups, create_backup,
                       generate_code_from_template, handle_exception,
                       log_admin_action, restore_backup)
from bot.validators import InputValidator, ValidationError


class AdminCommands(commands.Cog):
    """
    Admin-only commands for dynamic command creation and management.
    """

    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()
        self.validator = InputValidator()
        self.rate_limiter = RateLimiter()

        # Command registry for tracking custom commands
        self.custom_commands_file = Path("data/custom_commands.json")
        self.custom_commands_dir = Path("cogs")
        self.backups_dir = Path("backups")

        # Ensure directories exist
        self.custom_commands_dir.mkdir(exist_ok=True)
        self.backups_dir.mkdir(exist_ok=True)
        Path("data").mkdir(exist_ok=True)

        # Load existing custom commands
        self.custom_commands = self._load_custom_commands()

        # Start automatic backup task if enabled
        if self.config.AUTO_BACKUP_ENABLED:
            self.auto_backup_task.start()

    def _load_custom_commands(self) -> dict:
        """Load custom commands from file."""
        if self.custom_commands_file.exists():
            try:
                with open(self.custom_commands_file, "r", encoding="utf-8") as f:
                    commands = json.load(f)
                    updated = False
                    for cmd_name, cmd_data in commands.items():
                        if "created_by" not in cmd_data:
                            cmd_data["created_by"] = cmd_data.get("owner_id") or 0
                            updated = True
                        if "created_by_name" not in cmd_data:
                            cmd_data["created_by_name"] = "Unknown"
                            updated = True
                    if updated:
                        self.custom_commands = commands
                        self._save_custom_commands()
                    return commands
            except Exception as e:
                self.bot.logger.error(f"Failed to load custom commands: {e}")
                return {}
        return {}

    def _save_custom_commands(self):
        """Save custom commands to file."""
        try:
            with open(self.custom_commands_file, "w", encoding="utf-8") as f:
                json.dump(self.custom_commands, f, indent=2, default=str)
        except Exception as e:
            self.bot.logger.error(f"Failed to save custom commands: {e}")
            raise

    def _count_user_commands(self, user_id: int) -> int:
        """Count the number of commands created by a specific user."""
        count = 0
        for cmd_data in self.custom_commands.values():
            if cmd_data.get("created_by") == user_id:
                count += 1
        return count

    def _check_admin(self, ctx: commands.Context) -> bool:
        """Check if user has admin privileges."""
        if not self.bot.is_admin(ctx.author):
            raise commands.MissingPermissions(["admin"])
        return True

    @tasks.loop(hours=24)
    async def auto_backup_task(self):
        """Automatically backup custom commands data."""
        try:
            backup_data = {
                "action": "auto_backup",
                "commands": self.custom_commands,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            backup_file = create_backup(self.backups_dir, backup_data)
            self.bot.logger.info(f"Auto backup created: {backup_file.name}")

            # Clean up old backups
            deleted = cleanup_old_backups(
                self.backups_dir, self.config.BACKUP_RETENTION_DAYS
            )
            if deleted:
                self.bot.logger.info(f"Cleaned up {len(deleted)} old backups")
        except Exception as e:
            self.bot.logger.error(f"Auto backup failed: {e}")

    @auto_backup_task.before_loop
    async def before_auto_backup(self):
        """Wait for the bot to be ready before starting the backup task."""
        await self.bot.wait_until_ready()

    def cog_unload(self):
        """Cancel the auto backup task when the cog is unloaded."""
        if self.config.AUTO_BACKUP_ENABLED:
            self.auto_backup_task.cancel()

    def _parse_webhook_url(self, webhook_url: str) -> str:
        """Parse and validate webhook URL."""
        # Extract endpoint from full URL if needed
        if webhook_url.startswith("http"):
            # Convert full URL to endpoint format
            if webhook_url.startswith(self.config.N8N_BASE_URL):
                return webhook_url[len(self.config.N8N_BASE_URL) :].lstrip("/")
            else:
                return webhook_url
        else:
            return webhook_url

    @commands.command(name="addcommand")
    async def add_command(self, ctx, command_name: str, webhook_url: str, *args):
        """
        Create a new custom command.

        Usage: !addcommand <name> <webhook_url> [method] [params...]

        Args:
            command_name: Name for the new command
            webhook_url: n8n webhook URL or endpoint
            *args: Optional: HTTP method (GET/POST/PUT/DELETE/PATCH) and parameter names
                   Examples:
                   - !addcommand test https://... GET
                   - !addcommand greet https://... POST name
                   - !addcommand update https://... PUT id status
        """
        self._check_admin(ctx)

        # Rate limiting check
        if not self.rate_limiter.is_allowed(
            ctx.author.id,
            self.config.RATE_LIMIT_COMMAND_CREATION_PER_DAY,
            86400,  # 24 hours
        ):
            await ctx.send(
                "❌ You've reached the command creation limit for today. Please try again tomorrow."
            )
            return

        try:
            # Check per-user command limit
            user_command_count = self._count_user_commands(ctx.author.id)
            self.validator.validate_command_creation_request(
                ctx.author.id, user_command_count, self.config.MAX_COMMANDS_PER_USER
            )

            # Validate command name
            validated_name = self.validator.validate_command_name(command_name)

            # Validate webhook URL
            validated_url = self.validator.validate_webhook_url(
                webhook_url, self.config.ALLOW_LOCAL_WEBHOOKS
            )

            # Extract HTTP method if provided (first arg might be GET/POST/PUT/DELETE/PATCH)
            http_method = "POST"  # Default
            params_start = 0
            if args and len(args) > 0:
                first_arg = args[0].upper()
                if first_arg in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                    http_method = first_arg
                    params_start = 1  # Skip the method in params

            # Validate parameters (skip first arg if it was HTTP method)
            validated_params = self.validator.validate_parameters(
                list(args[params_start:])
            )

            # Check if command already exists
            if validated_name in self.custom_commands:
                await ctx.send(
                    f"❌ Command `{validated_name}` already exists. Use `!removecommand {validated_name}` first."
                )
                return

            # Determine template type based on parameters
            if len(validated_params) == 0:
                template_type = "simple_command"
            elif len(validated_params) == 1:
                template_type = "single_param"
            else:
                template_type = "multi_param"

            # Generate command file
            await self._generate_command_file(
                validated_name,
                validated_url,
                validated_params,
                template_type,
                ctx.author.name,
                http_method,  # Pass HTTP method
            )

            # Register command
            self.custom_commands[validated_name] = {
                "name": validated_name,
                "webhook_url": validated_url,
                "webhook_endpoint": self._parse_webhook_url(validated_url),
                "parameters": validated_params,
                "template_type": template_type,
                "created_by": ctx.author.id,
                "created_by_name": ctx.author.name,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "enabled": True,
            }

            # Save to file
            self._save_custom_commands()

            # Create backup if enabled
            if self.config.AUTO_BACKUP_ENABLED:
                backup_data = {
                    "action": "create_command",
                    "command": validated_name,
                    "commands": self.custom_commands,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                create_backup(self.backups_dir, backup_data)

            # Load the new cog
            cog_name = f"custom_{validated_name}"
            try:
                await self.bot.load_extension(f"cogs.{cog_name}")
                self.bot.logger.info(f"Loaded new cog: {cog_name}")
            except Exception as e:
                await ctx.send(f"⚠️ Command created but failed to load: {e}")
                return

            # Log admin action
            log_admin_action(
                ctx.author.id,
                ctx.author.name,
                "CREATE_COMMAND",
                f"Command: {validated_name}, URL: {validated_url}, Params: {validated_params}",
                self.config,
            )

            await ctx.send(
                f"✅ **Command Created Successfully!**\n\n"
                f"**Name:** `{validated_name}`\n"
                f"**Webhook:** `{validated_url}`\n"
                f"**Parameters:** {', '.join(validated_params) or 'None'}\n"
                f"**Usage:** `!{validated_name}{' ' + ' '.join(f'<{p}>' for p in validated_params) if validated_params else ''}`"
            )

        except ValidationError as e:
            await ctx.send(f"❌ Validation Error: {e.message}")
        except Exception as e:
            error_msg = handle_exception(e, "add_command")
            await ctx.send(error_msg)

    @commands.command(name="addfilecommand")
    async def add_file_command(self, ctx, command_name: str, webhook_url: str, *args):
        """
        Create a new custom command that accepts file uploads.

        Usage: !addfilecommand <name> <webhook_url> [params...]

        Args:
            command_name: Name for the new command
            webhook_url: n8n webhook URL or endpoint
            *args: Optional parameter names
        """
        self._check_admin(ctx)

        # Check if file uploads are enabled
        if not self.config.ENABLE_FILE_UPLOADS:
            await ctx.send(
                "❌ File upload commands are currently disabled. Contact the bot administrator."
            )
            return

        try:
            # Check per-user command limit
            user_command_count = self._count_user_commands(ctx.author.id)
            self.validator.validate_command_creation_request(
                ctx.author.id, user_command_count, self.config.MAX_COMMANDS_PER_USER
            )

            # Validate command name
            validated_name = self.validator.validate_command_name(command_name)

            # Validate webhook URL
            validated_url = self.validator.validate_webhook_url(
                webhook_url, self.config.ALLOW_LOCAL_WEBHOOKS
            )

            # Validate parameters
            validated_params = self.validator.validate_parameters(list(args))

            # Check if command already exists
            if validated_name in self.custom_commands:
                await ctx.send(
                    f"❌ Command `{validated_name}` already exists. Use `!removecommand {validated_name}` first."
                )
                return

            # Generate file upload command
            await self._generate_command_file(
                validated_name,
                validated_url,
                validated_params,
                "file_upload",
                ctx.author.name,
            )

            # Register command
            self.custom_commands[validated_name] = {
                "name": validated_name,
                "webhook_url": validated_url,
                "webhook_endpoint": self._parse_webhook_url(validated_url),
                "parameters": validated_params,
                "template_type": "file_upload",
                "created_by": ctx.author.id,
                "created_by_name": ctx.author.name,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "enabled": True,
            }

            # Save to file
            self._save_custom_commands()

            # Create backup if enabled
            if self.config.AUTO_BACKUP_ENABLED:
                backup_data = {
                    "action": "create_file_command",
                    "command": validated_name,
                    "commands": self.custom_commands,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                create_backup(self.backups_dir, backup_data)

            # Load the new cog
            cog_name = f"custom_{validated_name}"
            try:
                await self.bot.load_extension(f"cogs.{cog_name}")
                self.bot.logger.info(f"Loaded new file command cog: {cog_name}")
            except Exception as e:
                await ctx.send(f"⚠️ Command created but failed to load: {e}")
                return

            # Log admin action
            log_admin_action(
                ctx.author.id,
                ctx.author.name,
                "CREATE_FILE_COMMAND",
                f"Command: {validated_name}, URL: {validated_url}, Params: {validated_params}",
                self.config,
            )

            await ctx.send(
                f"✅ **File Command Created Successfully!**\n\n"
                f"**Name:** `{validated_name}`\n"
                f"**Webhook:** `{validated_url}`\n"
                f"**Parameters:** {', '.join(validated_params) or 'None'}\n"
                f"**Usage:** `!{validated_name}{' ' + ' '.join(f'<{p}>' for p in validated_params) if validated_params else ''}` (attach file)\n"
                f"**URL Usage:** `!{validated_name}_url <file_url>{' ' + ' '.join(f'<{p}>' for p in validated_params) if validated_params else ''}`"
            )

        except ValidationError as e:
            await ctx.send(f"❌ Validation Error: {e.message}")
        except Exception as e:
            error_msg = handle_exception(e, "add_file_command")
            await ctx.send(error_msg)

    @commands.command(name=CommandNames.LIST_COMMANDS)
    async def list_commands(self, ctx):
        """List all custom commands."""
        self._check_admin(ctx)

        if not self.custom_commands:
            await ctx.send("📝 No custom commands found.")
            return

        # Create embed for command list
        embed = discord.Embed(
            title="📋 Custom Commands",
            description=f"Total: {len(self.custom_commands)} commands",
            color=0x00FF00,
        )

        for name, cmd_data in self.custom_commands.items():
            status = "✅" if cmd_data.get("enabled", True) else "❌"
            params = ", ".join(cmd_data.get("parameters", [])) or "None"
            creator = cmd_data.get("created_by_name", "Unknown")
            created_at = cmd_data.get("created_at", "Unknown")

            embed.add_field(
                name=f"{status} {name}",
                value=(
                    f"**Webhook:** `{cmd_data.get('webhook_endpoint', 'N/A')}`\n"
                    f"**Parameters:** {params}\n"
                    f"**Created by:** {creator}\n"
                    f"**Created:** {created_at[:10]}"
                ),
                inline=False,
            )

        await ctx.send(embed=embed)

    @commands.command(name="removecommand")
    async def remove_command(self, ctx, command_name: str):
        """
        Remove a custom command.

        Usage: !removecommand <name>
        """
        self._check_admin(ctx)

        try:
            validated_name = self.validator.validate_command_name(command_name)

            if validated_name not in self.custom_commands:
                await ctx.send(f"❌ Command `{validated_name}` not found.")
                return

            # Create backup before removal
            backup_data = {
                "action": "remove_command",
                "command_data": self.custom_commands[validated_name],
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            backup_file = create_backup(self.backups_dir, backup_data)

            # Remove command file
            cog_file = self.custom_commands_dir / f"custom_{validated_name}.py"
            if cog_file.exists():
                cog_file.unlink()

            # Unload cog if loaded
            cog_name = f"cogs.custom_{validated_name}"
            try:
                await self.bot.unload_extension(cog_name)
                self.bot.logger.info(f"Unloaded cog: {cog_name}")
            except:
                pass  # Cog might not be loaded

            # Remove from registry
            removed_data = self.custom_commands.pop(validated_name)
            self._save_custom_commands()

            # Log admin action
            log_admin_action(
                ctx.author.id,
                ctx.author.name,
                "REMOVE_COMMAND",
                f"Command: {validated_name}, Backup: {backup_file.name}",
                self.config,
            )

            await ctx.send(
                f"✅ **Command Removed**\n\n"
                f"Command `{validated_name}` has been removed.\n"
                f"Backup saved to: `{backup_file.name}`"
            )

        except ValidationError as e:
            await ctx.send(f"❌ Validation Error: {e.message}")
        except Exception as e:
            error_msg = handle_exception(e, "remove_command")
            await ctx.send(error_msg)

    @commands.command(name="reload")
    async def reload_cog(self, ctx, cog_name: str = None):
        """
        Reload a specific cog or all custom cogs.

        Usage: !reload [cog_name]
        """
        self._check_admin(ctx)

        if cog_name:
            # Reload specific cog
            cog_name = cog_name.lower()
            if cog_name.startswith("custom_"):
                cog_name = f"cogs.{cog_name}"
            else:
                cog_name = f"cogs.custom_{cog_name}"

            try:
                await self.bot.reload_extension(cog_name)
                await ctx.send(f"✅ Reloaded cog: `{cog_name}`")
                self.bot.logger.info(f"Reloaded cog: {cog_name}")
            except Exception as e:
                await ctx.send(f"❌ Failed to reload cog `{cog_name}`: {e}")
        else:
            # Reload all custom cogs
            reloaded = []
            failed = []

            for cmd_name in self.custom_commands.keys():
                cog_name = f"cogs.custom_{cmd_name}"
                try:
                    await self.bot.reload_extension(cog_name)
                    reloaded.append(cmd_name)
                except Exception as e:
                    failed.append(f"{cmd_name}: {e}")

            await ctx.send(
                f"🔄 **Reload Complete**\n\n"
                f"✅ Reloaded: {len(reloaded)} cogs\n"
                f"❌ Failed: {len(failed)} cogs"
            )

            if failed:
                await ctx.send(
                    f"Failed cogs:\n" + "\n".join(f"• {failure}" for failure in failed)
                )

    @commands.command(name="exportcommands")
    async def export_commands(self, ctx):
        """Export all custom commands to JSON."""
        self._check_admin(ctx)

        try:
            # Create export data
            export_data = {
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "exported_by": ctx.author.name,
                "bot_version": "1.0.0",
                "commands": self.custom_commands,
            }

            # Save to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_file = Path(f"exports/commands_export_{timestamp}.json")
            export_file.parent.mkdir(exist_ok=True)

            with open(export_file, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=2, default=str)

            # Send file to user
            await ctx.send(
                f"📤 **Commands Exported**\n\n"
                f"Exported {len(self.custom_commands)} commands to `{export_file.name}`"
            )

            # Send file if not too large
            if export_file.stat().st_size < 8 * 1024 * 1024:  # 8MB Discord limit
                await ctx.send(file=discord.File(export_file))
            else:
                await ctx.send(
                    "File too large to send. Please download it from the server."
                )

        except Exception as e:
            error_msg = handle_exception(e, "export_commands")
            await ctx.send(error_msg)

    @commands.command(name="cleanupbackups")
    async def cleanup_backups(self, ctx, days: int = None):
        """Clean up old backup files."""
        self._check_admin(ctx)

        try:
            retention_days = days or self.config.BACKUP_RETENTION_DAYS
            deleted_files = cleanup_old_backups(self.backups_dir, retention_days)

            await ctx.send(
                f"🧹 **Backup Cleanup Complete**\n\n"
                f"Deleted {len(deleted_files)} old backup files older than {retention_days} days."
            )

            log_admin_action(
                ctx.author.id,
                ctx.author.name,
                "CLEANUP_BACKUPS",
                f"Deleted {len(deleted_files)} files, retention: {retention_days} days",
                self.config,
            )

        except Exception as e:
            error_msg = handle_exception(e, "cleanup_backups")
            await ctx.send(error_msg)

    async def _generate_command_file(
        self,
        name: str,
        webhook_url: str,
        params: list,
        template_type: str,
        creator: str,
        http_method: str = "POST",
    ):
        """Generate a Python file for a custom command."""
        # Prepare template variables
        class_name = f"{name.capitalize()}Command"
        webhook_endpoint = self._parse_webhook_url(webhook_url)
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        description = f"Auto-generated command: {name}"

        # Prepare parameter variables
        param_list = ", ".join([f"{p}: str" for p in params])
        param_help_text = ""
        param_validation_code = ""

        for i, param in enumerate(params):
            param_help_text += f"            {param}: Description for {param}\n"
            param_validation_code += f'            "{param}": {param},\n'

        # Select template (template_type already includes the full name)
        template_file = Path(f"templates/{template_type}.py")

        # Prepare template variables based on template type
        if template_type == "single_param":
            # Single parameter template needs specific variables
            param_name = params[0] if params else "param"
            template_vars = {
                "command_name": name,
                "class_name": class_name,
                "webhook_endpoint": webhook_endpoint,
                "timestamp": timestamp,
                "description": description,
                "param_name": param_name,
                "param_description": f"Description for {param_name}",
                "param_validation_code": f"# Validate {param_name}",
                "http_method": http_method,
            }
        elif template_type == "file_upload":
            param_list_extra = ", " + param_list if param_list else ""
            param_help_text_extra = param_help_text.replace(
                "            ", "                "
            )
            param_validation_code_extra = param_validation_code.replace(
                '            "{param}": {param},', '                "{param}": {param},'
            )

            template_vars = {
                "command_name": name,
                "class_name": class_name,
                "webhook_endpoint": webhook_endpoint,
                "timestamp": timestamp,
                "description": description,
                "param_list": param_list,
                "param_help_text": param_help_text,
                "param_validation_code": param_validation_code,
                "param_list_extra": param_list_extra,
                "param_help_text_extra": param_help_text_extra,
                "param_validation_code_extra": param_validation_code_extra,
                "http_method": http_method,
            }
        else:
            # Simple command and multi_param templates
            template_vars = {
                "command_name": name,
                "class_name": class_name,
                "webhook_endpoint": webhook_endpoint,
                "timestamp": timestamp,
                "description": description,
                "param_list": param_list,
                "param_help_text": param_help_text,
                "param_validation_code": param_validation_code,
                "http_method": http_method,
            }

        # Generate code
        code = generate_code_from_template(template_file, **template_vars)

        # Write to file
        cog_file = self.custom_commands_dir / f"custom_{name}.py"
        with open(cog_file, "w", encoding="utf-8") as f:
            f.write(code)

        self.bot.logger.info(f"Generated command file: {cog_file}")


async def setup(bot):
    """Setup function for the admin cog."""
    await bot.add_cog(AdminCommands(bot))
