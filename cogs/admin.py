"""
Admin Commands Cog
Handles dynamic command creation and management with security and validation.
"""

import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from contextlib import suppress
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from bot.config import BotConfig
from bot.command_config import CommandNames, BotEmoji
from bot.validators import InputValidator, ValidationError
from bot.utils import (
    create_backup, restore_backup, cleanup_old_backups,
    generate_code_from_template, log_admin_action, handle_exception,
    RateLimiter
)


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

    async def cog_load(self) -> None:
        """Register slash commands when the cog is loaded."""
        group = getattr(self.bot, "command_management_group", None)
        if not group:
            self.bot.logger.warning("Command management group not available; slash commands not registered")
            return

        command_names = [
            "addcommand",
            "quickcommand",
            "addfilecommand",
            "addasynccommand",
            "listcommands",
            "delete",
            "reload",
            "exportcommands",
            "cleanupbackups",
        ]

        for name in command_names:
            with suppress(KeyError):
                group.remove_command(name)

        # Create Command objects with proper names and descriptions
        add_command_cmd = app_commands.Command(
            name="addcommand",
            description="Create a new custom command backed by an n8n webhook.",
            callback=self.add_command_slash
        )
        
        quick_command_cmd = app_commands.Command(
            name="quickcommand",
            description="Rapidly scaffold an n8n workflow and Discord command with optional flags.",
            callback=self.quick_command_slash
        )
        
        add_file_command_cmd = app_commands.Command(
            name="addfilecommand",
            description="Create a file-upload command mapped to an n8n webhook.",
            callback=self.add_file_command_slash
        )
        
        add_async_command_cmd = app_commands.Command(
            name="addasynccommand",
            description="Create an async command for long running workflows.",
            callback=self.add_async_command_slash
        )
        
        list_commands_cmd = app_commands.Command(
            name="listcommands",
            description="List all custom commands configured for this bot.",
            callback=self.list_commands_slash
        )
        
        remove_command_cmd = app_commands.Command(
            name="delete",
            description="Delete an existing custom command and optional workflow.",
            callback=self.remove_command_slash
        )
        
        reload_cog_cmd = app_commands.Command(
            name="reload",
            description="Reload bot cogs or a specific cog.",
            callback=self.reload_cog_slash
        )
        
        export_commands_cmd = app_commands.Command(
            name="exportcommands",
            description="Export all custom commands as a backup.",
            callback=self.export_commands_slash
        )
        
        cleanup_backups_cmd = app_commands.Command(
            name="cleanupbackups",
            description="Delete backup files older than the retention period.",
            callback=self.cleanup_backups_slash
        )

        group.add_command(add_command_cmd)
        group.add_command(quick_command_cmd)
        group.add_command(add_file_command_cmd)
        group.add_command(add_async_command_cmd)
        group.add_command(list_commands_cmd)
        group.add_command(remove_command_cmd)
        group.add_command(reload_cog_cmd)
        group.add_command(export_commands_cmd)
        group.add_command(cleanup_backups_cmd)

        self.bot.logger.info("Admin slash commands registered")

    async def cog_unload(self) -> None:
        """Remove slash commands when the cog is unloaded."""
        group = getattr(self.bot, "command_management_group", None)
        if not group:
            return

        for name in [
            "addcommand",
            "quickcommand",
            "addfilecommand",
            "addasynccommand",
            "commands",
            "delete",
            "reload",
            "exportcommands",
            "cleanupbackups",
        ]:
            with suppress(KeyError):
                group.remove_command(name)
    def _load_custom_commands(self) -> dict:
        """Load custom commands from file."""
        if self.custom_commands_file.exists():
            try:
                with open(self.custom_commands_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                self.bot.logger.error(f"Failed to load custom commands: {e}")
                return {}
        return {}

    def _save_custom_commands(self):
        """Save custom commands to file."""
        try:
            with open(self.custom_commands_file, 'w', encoding='utf-8') as f:
                json.dump(self.custom_commands, f, indent=2, default=str)
        except Exception as e:
            self.bot.logger.error(f"Failed to save custom commands: {e}")
            raise

    def _check_admin(self, ctx: commands.Context) -> bool:
        """Check if user has admin privileges."""
        if not self.bot.is_admin(ctx.author):
            raise commands.MissingPermissions(["admin"])
        return True

    def _parse_webhook_url(self, webhook_url: str) -> str:
        """Parse and validate webhook URL."""
        # Extract endpoint from full URL if needed
        if webhook_url.startswith("http"):
            # Convert full URL to endpoint format
            if webhook_url.startswith(self.config.N8N_BASE_URL):
                return webhook_url[len(self.config.N8N_BASE_URL):].lstrip("/")
            else:
                return webhook_url
        else:
            return webhook_url

    async def add_command(self, ctx, command_name: str, webhook_url: str, *args):
        """
        Create a new custom command.

        Usage: /commands addcommand <name> <webhook_url> [method] [params...]

        Args:
            command_name: Name for the new command
            webhook_url: n8n webhook URL or endpoint
            *args: Optional: HTTP method (GET/POST/PUT/DELETE/PATCH) and parameter names
                   Examples:
                   - /commands addcommand test https://... GET
                   - /commands addcommand greet https://... POST name
                   - /commands addcommand update https://... PUT id status
        """
        self._check_admin(ctx)

        # Rate limiting check
        if not self.rate_limiter.is_allowed(
            ctx.author.id,
            self.config.RATE_LIMIT_COMMAND_CREATION_PER_DAY,
            86400  # 24 hours
        ):
            await ctx.send("âŒ You've reached the command creation limit for today. Please try again tomorrow.")
            return

        try:
            # Validate command name
            validated_name = self.validator.validate_command_name(command_name)

            # Validate webhook URL
            validated_url = self.validator.validate_webhook_url(
                webhook_url,
                self.config.ALLOW_LOCAL_WEBHOOKS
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
            validated_params = self.validator.validate_parameters(list(args[params_start:]))

            # Check if command already exists
            if validated_name in self.custom_commands:
                await ctx.send(f"âŒ Command `{validated_name}` already exists. Use `/commands {CommandNames.REMOVE_COMMAND} {validated_name}` first.")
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
                http_method  # Pass HTTP method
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
                "enabled": True
            }

            # Save to file
            self._save_custom_commands()

            # Hot-reload the command (no bot restart needed!)
            from bot.utils import hot_reload_command
            success, reload_msg = await hot_reload_command(self.bot, f"custom_{validated_name}")
            
            if not success:
                await ctx.send(f"âš ï¸ Command created but failed to load: {reload_msg}\n"
                             f"Please restart the bot or contact an administrator.")
                return

            # Log admin action
            log_admin_action(
                ctx.author.id,
                ctx.author.name,
                "CREATE_COMMAND",
                f"Command: {validated_name}, URL: {validated_url}, Params: {validated_params}"
            )

            await ctx.send(
                f"âœ… **Command Created Successfully!**\n\n"
                f"**Name:** `{validated_name}`\n"
                f"**Webhook:** `{validated_url}`\n"
                f"**Parameters:** {', '.join(validated_params) or 'None'}\n"
                f"**Usage:** `!{validated_name}{' ' + ' '.join(f'<{p}>' for p in validated_params) if validated_params else ''}`\n\n"
                f"ðŸš€ Command is **ready to use immediately** (no restart required)!"
            )

        except ValidationError as e:
            await ctx.send(f"âŒ Validation Error: {e.message}")
        except Exception as e:
            error_msg = handle_exception(e, "add_command")
            await ctx.send(error_msg)

    async def quick_command(self, ctx, command_name: str, *params):
        """
        ðŸš€ Create a command with automatic n8n workflow creation!
        
        This command will:
        1. Create an n8n workflow for you automatically
        2. Generate the webhook URL
        3. Create the Discord command
        4. Link everything together
        
        No manual n8n work required! Just customize the workflow afterwards.
        
        Usage: /commands quickcommand <name> [options] [params...]
        
        Options (prefix with --):
            --method=<METHOD>     HTTP method (GET/POST/PUT/DELETE/PATCH) [default: POST]
            --type=<TYPE>         Response type: text, embed, file [default: text]
            --template=<NAME>     Workflow template to use [default: simple]
        
        Args:
            command_name: Name for the new command
            params: Optional parameter names (e.g., name, message, etc.)
        
        Examples:
            /commands quickcommand hello
            /commands quickcommand greet name
            /commands quickcommand feedback --method=POST title message rating
            /commands quickcommand search --type=embed query
            /commands quickcommand report --method=GET --type=file
        
        Requirements:
            - n8n must be configured (/n8n setup first if not done)
            - Admin permissions required
        """
        self._check_admin(ctx)
        
        # Parse options and parameters
        http_method = "POST"  # default
        response_type = "text"  # default
        template_name = "simple"  # default
        actual_params = []
        
        for param in params:
            if param.startswith('--'):
                # Parse option
                if '=' in param:
                    key, value = param[2:].split('=', 1)
                    if key == 'method':
                        http_method = value.upper()
                        if http_method not in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                            await ctx.send(f"âŒ Invalid HTTP method: {http_method}. Use GET, POST, PUT, DELETE, or PATCH.")
                            return
                    elif key == 'type':
                        response_type = value.lower()
                        if response_type not in ["text", "embed", "file"]:
                            await ctx.send(f"âŒ Invalid response type: {response_type}. Use text, embed, or file.")
                            return
                    elif key == 'template':
                        template_name = value.lower()
                else:
                    await ctx.send(f"âŒ Invalid option format: {param}. Use --key=value format.")
                    return
            else:
                # Regular parameter
                actual_params.append(param)
        
        # Check if n8n is configured
        if not hasattr(self.bot, 'n8n_client') or not self.bot.n8n_client:
            await ctx.send(
                "âŒ **n8n Not Configured**\n\n"
                "Please run `/n8n setup` first to connect your n8n instance.\n"
                "This command requires n8n API access to create workflows automatically."
            )
            return
        
        # Rate limiting check
        if not self.rate_limiter.is_allowed(
            ctx.author.id,
            self.config.RATE_LIMIT_COMMAND_CREATION_PER_DAY,
            86400
        ):
            await ctx.send("âŒ You've reached the command creation limit for today.")
            return
        
        try:
            # Validate command name
            validated_name = self.validator.validate_command_name(command_name)
            
            # Validate parameters
            validated_params = self.validator.validate_parameters(actual_params)
            
            # Check if command already exists
            if validated_name in self.custom_commands:
                await ctx.send(f"âŒ Command `{validated_name}` already exists. Use `/commands {CommandNames.REMOVE_COMMAND} {validated_name}` first.")
                return
            
            # Show progress
            progress_msg = await ctx.send(
                f"ðŸ”„ **Creating Command: {validated_name}**\n\n"
                f"Step 1/3: Creating n8n workflow... â³"
            )
            
            # Step 1: Create workflow in n8n
            try:
                workflow_id, webhook_url = await self.bot.n8n_client.create_workflow_from_template(
                    command_name=validated_name
                )
            except Exception as e:
                await progress_msg.edit(content=
                    f"âŒ **Workflow Creation Failed**\n\n"
                    f"Error: {str(e)}\n\n"
                    f"Please check:\n"
                    f"- n8n is running and accessible\n"
                    f"- API key is valid\n"
                    f"- You have permission to create workflows"
                )
                return
            
            # Step 2: Update progress
            await progress_msg.edit(content=
                f"ðŸ”„ **Creating Command: {validated_name}**\n\n"
                f"Step 1/3: Creating n8n workflow... âœ…\n"
                f"Step 2/3: Generating Discord command... â³"
            )
            
            # Determine template type
            if len(validated_params) == 0:
                template_type = "simple_command"
            elif len(validated_params) == 1:
                template_type = "single_param"
            else:
                template_type = "multi_param"
            
            # Step 3: Generate command file
            await self._generate_command_file(
                validated_name,
                webhook_url,
                validated_params,
                template_type,
                ctx.author.name,
                http_method  # Use the parsed HTTP method
            )
            
            await progress_msg.edit(content=
                f"ðŸ”„ **Creating Command: {validated_name}**\n\n"
                f"Step 1/3: Creating n8n workflow... âœ…\n"
                f"Step 2/3: Generating Discord command... âœ…\n"
                f"Step 3/3: Activating command... â³"
            )
            
            # Step 4: Register command
            self.custom_commands[validated_name] = {
                "name": validated_name,
                "webhook_url": webhook_url,
                "webhook_endpoint": self._parse_webhook_url(webhook_url),
                "parameters": validated_params,
                "template_type": template_type,
                "created_by": ctx.author.id,
                "created_by_name": ctx.author.name,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "enabled": True,
                "n8n_workflow_id": workflow_id,
                "auto_generated": True
            }
            
            self._save_custom_commands()
            
            # Step 5: Hot-reload
            from bot.utils import hot_reload_command
            success, reload_msg = await hot_reload_command(self.bot, f"custom_{validated_name}")
            
            if not success:
                await progress_msg.edit(content=
                    f"âš ï¸ **Partially Complete**\n\n"
                    f"Workflow created but command failed to load: {reload_msg}\n"
                    f"Please restart the bot."
                )
                return
            
            # Log action
            log_admin_action(
                ctx.author.id,
                ctx.author.name,
                "QUICK_COMMAND",
                f"Command: {validated_name}, Workflow ID: {workflow_id}, Params: {validated_params}"
            )
            
            # Success!
            await progress_msg.edit(content=
                f"âœ… **Command Created Successfully!**\n\n"
                f"**Command Name:** `!{validated_name}`\n"
                f"**Parameters:** {', '.join(validated_params) or 'None'}\n"
                f"**HTTP Method:** {http_method}\n"
                f"**Response Type:** {response_type}\n"
                f"**Workflow ID:** `{workflow_id}`\n"
                f"**Webhook URL:** `{webhook_url}`\n\n"
                f"**Usage:** `!{validated_name}{' ' + ' '.join(f'<{p}>' for p in validated_params) if validated_params else ''}`\n\n"
                f"ðŸš€ **Ready to use immediately!**\n\n"
                f"ðŸ’¡ **Next Steps:**\n"
                f"1. Test the command: `!{validated_name}`\n"
                f"2. Open workflow in n8n: `{self.bot.n8n_client.base_url}/workflow/{workflow_id}`\n"
                f"3. Customize the 'Process Command' node to return your own data\n"
                f"4. Add more nodes (database queries, API calls, etc.)"
            )
            
        except ValidationError as e:
            await ctx.send(f"âŒ Validation Error: {e.message}")
        except Exception as e:
            error_msg = handle_exception(e, "quick_command")
            await ctx.send(error_msg)

    async def add_file_command(self, ctx, command_name: str, webhook_url: str, *args):
        """
        Create a new custom command that accepts file uploads.

        Usage: /commands addfilecommand <name> <webhook_url> [HTTP_METHOD] [params...]

        Args:
            command_name: Name for the new command
            webhook_url: n8n webhook URL or endpoint
            *args: HTTP method (optional) and parameter names
        """
        self._check_admin(ctx)

        try:
            # Validate command name
            validated_name = self.validator.validate_command_name(command_name)

            # Validate webhook URL
            validated_url = self.validator.validate_webhook_url(
                webhook_url,
                self.config.ALLOW_LOCAL_WEBHOOKS
            )

            # Parse HTTP method and parameters
            http_method = "POST"  # Default
            params_start = 0
            
            if args and args[0].upper() in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                http_method = args[0].upper()
                params_start = 1
            
            # Validate parameters (skip first arg if it was HTTP method)
            validated_params = self.validator.validate_parameters(list(args[params_start:]))

            # Check if command already exists
            if validated_name in self.custom_commands:
                await ctx.send(f"âŒ Command `{validated_name}` already exists. Use `/commands {CommandNames.REMOVE_COMMAND} {validated_name}` first.")
                return

            # Generate file upload command
            await self._generate_command_file(
                validated_name,
                validated_url,
                validated_params,
                "file_upload",
                ctx.author.name,
                http_method
            )

            # Register command
            self.custom_commands[validated_name] = {
                "name": validated_name,
                "webhook_url": validated_url,
                "webhook_endpoint": self._parse_webhook_url(validated_url),
                "parameters": validated_params,
                "template_type": "file_upload",
                "http_method": http_method,
                "created_by": ctx.author.id,
                "created_by_name": ctx.author.name,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "enabled": True
            }

            # Save to file
            self._save_custom_commands()

            # Load the new cog
            cog_name = f"custom_{validated_name}"
            try:
                await self.bot.load_extension(f"cogs.{cog_name}")
                self.bot.logger.info(f"Loaded new file command cog: {cog_name}")
            except Exception as e:
                await ctx.send(f"âš ï¸ Command created but failed to load: {e}")
                return

            # Log admin action
            log_admin_action(
                ctx.author.id,
                ctx.author.name,
                "CREATE_FILE_COMMAND",
                f"Command: {validated_name}, URL: {validated_url}, Method: {http_method}, Params: {validated_params}"
            )

            await ctx.send(
                f"âœ… **File Command Created Successfully!**\n\n"
                f"**Name:** `{validated_name}`\n"
                f"**Webhook:** `{validated_url}`\n"
                f"**HTTP Method:** `{http_method}`\n"
                f"**Parameters:** {', '.join(validated_params) or 'None'}\n"
                f"**Usage:** `!{validated_name}{' ' + ' '.join(f'<{p}>' for p in validated_params) if validated_params else ''}` (attach file)\n"
                f"**URL Usage:** `!{validated_name}_url <file_url>{' ' + ' '.join(f'<{p}>' for p in validated_params) if validated_params else ''}`"
            )

        except ValidationError as e:
            await ctx.send(f"âŒ Validation Error: {e.message}")
        except Exception as e:
            error_msg = handle_exception(e, "add_file_command")
            await ctx.send(error_msg)

    async def add_async_command(self, ctx, command_name: str, webhook_url: str, *args):
        """
        Create a new async command for long-running operations.

        Usage: /commands addasynccommand <name> <webhook_url> [HTTP_METHOD] [params...]

        Args:
            command_name: Name for the new async command
            webhook_url: n8n webhook URL or endpoint
            *args: HTTP method (optional) and parameter names
        """
        self._check_admin(ctx)

        try:
            # Validate command name
            validated_name = self.validator.validate_command_name(command_name)

            # Validate webhook URL
            validated_url = self.validator.validate_webhook_url(
                webhook_url,
                self.config.ALLOW_LOCAL_WEBHOOKS
            )

            # Check if command already exists
            if validated_name in self.custom_commands:
                await ctx.send(f"âŒ Command `{validated_name}` already exists. Use `/commands {CommandNames.REMOVE_COMMAND} {validated_name}` first.")
                return

            # Parse HTTP method and parameters
            http_method = "POST"  # Default
            params_start = 0
            
            if args and args[0].upper() in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                http_method = args[0].upper()
                params_start = 1
            
            # Validate parameters (skip first arg if it was HTTP method)
            validated_params = self.validator.validate_parameters(list(args[params_start:]))

            # Generate async command file (always use async_command template)
            await self._generate_command_file(
                validated_name,
                validated_url,
                validated_params,
                "async_command",
                ctx.author.name,
                http_method
            )

            # Register command
            self.custom_commands[validated_name] = {
                "name": validated_name,
                "webhook_url": validated_url,
                "webhook_endpoint": self._parse_webhook_url(validated_url),
                "parameters": validated_params,
                "template_type": "async_command",
                "http_method": http_method,
                "created_by": ctx.author.id,
                "created_by_name": ctx.author.name,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "enabled": True
            }

            # Save to file
            self._save_custom_commands()

            # Load the new cog
            cog_name = f"custom_{validated_name}"
            try:
                await self.bot.load_extension(f"cogs.{cog_name}")
                self.bot.logger.info(f"Loaded new async command cog: {cog_name}")
            except Exception as e:
                await ctx.send(f"âš ï¸ Command created but failed to load: {e}")
                return

            # Log admin action
            log_admin_action(
                ctx.author.id,
                ctx.author.name,
                "CREATE_ASYNC_COMMAND",
                f"Command: {validated_name}, URL: {validated_url}, Method: {http_method}, Params: {validated_params}"
            )

            params_usage = ' '.join(f'<{p}>' for p in validated_params) if validated_params else ''
            status_cmd = f"{validated_name}_status"
            
            await ctx.send(
                f"âœ… **Async Command Created Successfully!**\n\n"
                f"**Name:** `{validated_name}`\n"
                f"**Webhook:** `{validated_url}`\n"
                f"**HTTP Method:** `{http_method}`\n"
                f"**Parameters:** {', '.join(validated_params) or 'None'}\n"
                f"**Usage:** `!{validated_name} {params_usage}`\n"
                f"**Status Check:** `!{status_cmd} <job_id>`\n\n"
                f"ðŸ’¡ This command supports long-running operations. Users will receive a job ID to check status later."
            )

        except ValidationError as e:
            await ctx.send(f"âŒ Validation Error: {e.message}")
        except Exception as e:
            error_msg = handle_exception(e, "add_async_command")
            await ctx.send(error_msg)

    async def list_commands(self, ctx):
        """List all custom commands."""
        self._check_admin(ctx)

        if not self.custom_commands:
            await ctx.send("ðŸ“ No custom commands found.")
            return

        # Create embed for command list
        embed = discord.Embed(
            title="ðŸ“‹ Custom Commands",
            description=f"Total: {len(self.custom_commands)} commands",
            color=0x00ff00
        )

        for name, cmd_data in self.custom_commands.items():
            status = "âœ…" if cmd_data.get("enabled", True) else "âŒ"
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
                inline=False
            )

        await ctx.send(embed=embed)

    async def remove_command(self, ctx, command_name: str):
        """
        Remove a custom command.

        Usage: /commands delete <name>
        """
        self._check_admin(ctx)

        try:
            validated_name = self.validator.validate_command_name(command_name)

            if validated_name not in self.custom_commands:
                await ctx.send(f"âŒ Command `{validated_name}` not found.")
                return

            command_data = self.custom_commands[validated_name]
            
            # Check if this is an auto-generated workflow command
            has_workflow = command_data.get('auto_generated', False) and command_data.get('n8n_workflow_id')
            workflow_deleted = False
            
            if has_workflow:
                # Ask user if they want to delete the workflow too
                workflow_id = command_data.get('n8n_workflow_id')
                confirm_msg = await ctx.send(
                    f"âš ï¸ **Workflow Deletion Confirmation**\n\n"
                    f"This command has an associated n8n workflow (ID: `{workflow_id}`).\n\n"
                    f"Do you want to delete the workflow too?\n"
                    f"React with âœ… to delete workflow, âŒ to keep it, or â­ï¸ to cancel removal."
                )
                
                # Add reaction options
                await confirm_msg.add_reaction('âœ…')
                await confirm_msg.add_reaction('âŒ')
                await confirm_msg.add_reaction('â­ï¸')
                
                def check(reaction, user):
                    return (
                        user == ctx.author and 
                        str(reaction.emoji) in ['âœ…', 'âŒ', 'â­ï¸'] and
                        reaction.message.id == confirm_msg.id
                    )
                
                try:
                    reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
                    
                    if str(reaction.emoji) == 'â­ï¸':
                        await ctx.send("âŒ Command removal cancelled.")
                        return
                    elif str(reaction.emoji) == 'âœ…':
                        # Delete the workflow using the bot's n8n client
                        try:
                            if hasattr(self.bot, 'n8n_client') and self.bot.n8n_client:
                                await self.bot.n8n_client.delete_workflow(workflow_id)
                                workflow_deleted = True
                                await ctx.send(f"âœ… Workflow `{workflow_id}` deleted from n8n.")
                            else:
                                await ctx.send("âš ï¸ n8n not configured. Workflow not deleted.")
                        except Exception as e:
                            self.bot.logger.error(f"Failed to delete workflow {workflow_id}: {str(e)}", exc_info=True)
                            await ctx.send(f"âš ï¸ Failed to delete workflow: {str(e)}")
                    
                except asyncio.TimeoutError:
                    await ctx.send("â±ï¸ Confirmation timeout. Keeping workflow, removing command only.")

            # Create backup before removal
            backup_data = {
                "action": "remove_command",
                "command_data": command_data,
                "workflow_deleted": workflow_deleted,
                "timestamp": datetime.now(timezone.utc).isoformat()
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
                f"Command: {validated_name}, Workflow deleted: {workflow_deleted}, Backup: {backup_file.name}"
            )

            workflow_info = ""
            if has_workflow:
                if workflow_deleted:
                    workflow_info = "\nðŸ—‘ï¸ Associated workflow deleted from n8n"
                else:
                    workflow_info = f"\nâš ï¸ Workflow `{workflow_id}` kept in n8n"

            await ctx.send(
                f"âœ… **Command Removed**\n\n"
                f"Command `{validated_name}` has been removed.\n"
                f"Backup saved to: `{backup_file.name}`{workflow_info}"
            )

        except ValidationError as e:
            await ctx.send(f"âŒ Validation Error: {e.message}")
        except Exception as e:
            error_msg = handle_exception(e, "remove_command")
            await ctx.send(error_msg)

    async def reload_cog(self, ctx, cog_name: str = None):
        """
        Reload a specific cog or all custom cogs.

        Usage: /commands reload [cog_name]
        Examples:
            /commands reload admin              â†’ Reload cogs.admin
            /commands reload cogs.n8n_setup     â†’ Reload cogs.n8n_setup
            /commands reload mycommand          â†’ Reload cogs.custom_mycommand
        """
        self._check_admin(ctx)

        if cog_name:
            # Reload specific cog
            original_name = cog_name
            cog_name = cog_name.lower()
            
            # If it already has "cogs." prefix, use as-is
            if cog_name.startswith("cogs."):
                extension_name = cog_name
            # If it starts with "custom_", add "cogs." prefix
            elif cog_name.startswith("custom_"):
                extension_name = f"cogs.{cog_name}"
            # Check if it's a built-in cog (admin, help, n8n_setup, etc.)
            elif cog_name in ['admin', 'help', 'examples', 'permissions', 'analytics', 
                             'interactive_builder', 'n8n_setup', 'custom_aness']:
                extension_name = f"cogs.{cog_name}"
            # Otherwise assume it's a custom command
            else:
                extension_name = f"cogs.custom_{cog_name}"

            try:
                await self.bot.reload_extension(extension_name)
                await ctx.send(f"âœ… Reloaded cog: `{extension_name}`")
                self.bot.logger.info(f"Reloaded cog: {extension_name}")
            except Exception as e:
                await ctx.send(f"âŒ Failed to reload cog `{extension_name}`: {e}")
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
                f"ðŸ”„ **Reload Complete**\n\n"
                f"âœ… Reloaded: {len(reloaded)} cogs\n"
                f"âŒ Failed: {len(failed)} cogs"
            )

            if failed:
                await ctx.send(f"Failed cogs:\n" + "\n".join(f"â€¢ {failure}" for failure in failed))

    async def export_commands(self, ctx):
        """Export all custom commands to JSON."""
        self._check_admin(ctx)

        try:
            # Create export data
            export_data = {
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "exported_by": ctx.author.name,
                "bot_version": "1.0.0",
                "commands": self.custom_commands
            }

            # Save to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_file = Path(f"exports/commands_export_{timestamp}.json")
            export_file.parent.mkdir(exist_ok=True)

            with open(export_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, default=str)

            # Send file to user
            await ctx.send(
                f"ðŸ“¤ **Commands Exported**\n\n"
                f"Exported {len(self.custom_commands)} commands to `{export_file.name}`"
            )

            # Send file if not too large
            if export_file.stat().st_size < 8 * 1024 * 1024:  # 8MB Discord limit
                await ctx.send(file=discord.File(export_file))
            else:
                await ctx.send("File too large to send. Please download it from the server.")

        except Exception as e:
            error_msg = handle_exception(e, "export_commands")
            await ctx.send(error_msg)

    async def cleanup_backups(self, ctx, days: int = None):
        """Clean up old backup files."""
        self._check_admin(ctx)

        try:
            retention_days = days or self.config.BACKUP_RETENTION_DAYS
            deleted_files = cleanup_old_backups(self.backups_dir, retention_days)

            await ctx.send(
                f"ðŸ§¹ **Backup Cleanup Complete**\n\n"
                f"Deleted {len(deleted_files)} old backup files older than {retention_days} days."
            )

            log_admin_action(
                ctx.author.id,
                ctx.author.name,
                "CLEANUP_BACKUPS",
                f"Deleted {len(deleted_files)} files, retention: {retention_days} days"
            )

        except Exception as e:
            error_msg = handle_exception(e, "cleanup_backups")
            await ctx.send(error_msg)

    @app_commands.describe(
        command_name="Command name to register (letters, numbers, hyphens, underscores).",
        webhook_url="Full n8n webhook URL or relative endpoint.",
        http_method="Optional HTTP method override.",
        parameters="Optional space-separated parameter names, e.g. 'name email'.",
    )
    @app_commands.choices(
        http_method=[
            app_commands.Choice(name="POST", value="POST"),
            app_commands.Choice(name="GET", value="GET"),
            app_commands.Choice(name="PUT", value="PUT"),
            app_commands.Choice(name="DELETE", value="DELETE"),
            app_commands.Choice(name="PATCH", value="PATCH"),
        ]
    )
    async def add_command_slash(
        self,
        interaction: discord.Interaction,
        command_name: str,
        webhook_url: str,
        http_method: Optional[str] = None,
        parameters: Optional[str] = None,
    ):
        await interaction.response.defer(thinking=True)
        ctx = await commands.Context.from_interaction(interaction)

        args = []
        if http_method:
            args.append(http_method)
        if parameters:
            args.extend(parameters.split())

        await self.add_command(ctx, command_name, webhook_url, *args)

    @app_commands.describe(
        command_name="Command name to register.",
        additional_args="Optional flags and parameters, e.g. '--method=POST --type=embed query'.",
    )
    async def quick_command_slash(
        self,
        interaction: discord.Interaction,
        command_name: str,
        additional_args: Optional[str] = None,
    ):
        await interaction.response.defer(thinking=True)
        ctx = await commands.Context.from_interaction(interaction)
        tokens = additional_args.split() if additional_args else []
        await self.quick_command(ctx, command_name, *tokens)

    @app_commands.describe(
        command_name="Command name to register.",
        webhook_url="Full n8n webhook URL or relative endpoint.",
        http_method="Optional HTTP method override.",
        parameters="Optional space-separated parameter names.",
    )
    @app_commands.choices(
        http_method=[
            app_commands.Choice(name="POST", value="POST"),
            app_commands.Choice(name="GET", value="GET"),
            app_commands.Choice(name="PUT", value="PUT"),
            app_commands.Choice(name="DELETE", value="DELETE"),
            app_commands.Choice(name="PATCH", value="PATCH"),
        ]
    )
    async def add_file_command_slash(
        self,
        interaction: discord.Interaction,
        command_name: str,
        webhook_url: str,
        http_method: Optional[str] = None,
        parameters: Optional[str] = None,
    ):
        await interaction.response.defer(thinking=True)
        ctx = await commands.Context.from_interaction(interaction)
        args = []
        if http_method:
            args.append(http_method)
        if parameters:
            args.extend(parameters.split())
        await self.add_file_command(ctx, command_name, webhook_url, *args)

    @app_commands.describe(
        command_name="Command name to register.",
        webhook_url="Full n8n webhook URL or relative endpoint.",
        http_method="Optional HTTP method override.",
        parameters="Optional space-separated parameter names.",
    )
    @app_commands.choices(
        http_method=[
            app_commands.Choice(name="POST", value="POST"),
            app_commands.Choice(name="GET", value="GET"),
            app_commands.Choice(name="PUT", value="PUT"),
            app_commands.Choice(name="DELETE", value="DELETE"),
            app_commands.Choice(name="PATCH", value="PATCH"),
        ]
    )
    async def add_async_command_slash(
        self,
        interaction: discord.Interaction,
        command_name: str,
        webhook_url: str,
        http_method: Optional[str] = None,
        parameters: Optional[str] = None,
    ):
        await interaction.response.defer(thinking=True)
        ctx = await commands.Context.from_interaction(interaction)
        args = []
        if http_method:
            args.append(http_method)
        if parameters:
            args.extend(parameters.split())
        await self.add_async_command(ctx, command_name, webhook_url, *args)

    async def list_commands_slash(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True, ephemeral=True)
        ctx = await commands.Context.from_interaction(interaction)
        await self.list_commands(ctx)

    @app_commands.describe(command_name="Name of the command to delete.")
    async def remove_command_slash(self, interaction: discord.Interaction, command_name: str):
        await interaction.response.defer(thinking=True)
        ctx = await commands.Context.from_interaction(interaction)
        await self.remove_command(ctx, command_name)

    @app_commands.describe(cog_name="Optional cog name to reload (defaults to all cogs).")
    async def reload_cog_slash(self, interaction: discord.Interaction, cog_name: Optional[str] = None):
        await interaction.response.defer(thinking=True)
        ctx = await commands.Context.from_interaction(interaction)
        await self.reload_cog(ctx, cog_name)

    async def export_commands_slash(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True, ephemeral=True)
        ctx = await commands.Context.from_interaction(interaction)
        await self.export_commands(ctx)

    @app_commands.describe(days="Optional retention period in days (default from settings).")
    async def cleanup_backups_slash(self, interaction: discord.Interaction, days: Optional[int] = None):
        await interaction.response.defer(thinking=True)
        ctx = await commands.Context.from_interaction(interaction)
        await self.cleanup_backups(ctx, days)

    async def _generate_command_file(self, name: str, webhook_url: str, params: list, template_type: str, creator: str, http_method: str = "POST"):
        """Generate a Python file for a custom command."""
        # Prepare template variables
        class_name = f"{name.capitalize()}Command"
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
        template_file = Path(f"templates/{template_type}.py.template")

        # Prepare template variables based on template type
        if template_type == "single_param":
            # Single parameter template needs specific variables
            param_name = params[0] if params else "param"
            template_vars = {
                "command_name": name,
                "class_name": class_name,
                "webhook_url": webhook_url,
                "timestamp": timestamp,
                "description": description,
                "param_name": param_name,
                "param_description": f"Description for {param_name}",
                "param_validation_code": f'# Validate {param_name}',
                "http_method": http_method,
            }
        elif template_type == "file_upload":
            param_list_extra = ", " + param_list if param_list else ""
            param_help_text_extra = param_help_text.replace("            ", "                ")
            param_validation_code_extra = param_validation_code.replace('            "{param}": {param},', '                "{param}": {param},')

            template_vars = {
                "command_name": name,
                "class_name": class_name,
                "webhook_url": webhook_url,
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
                "webhook_url": webhook_url,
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
        with open(cog_file, 'w', encoding='utf-8') as f:
            f.write(code)

        self.bot.logger.info(f"Generated command file: {cog_file}")


async def setup(bot):
    """Setup function for the admin cog."""
    await bot.add_cog(AdminCommands(bot))

