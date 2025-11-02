"""
Interactive Command Builder Cog
Provides Discord UI (buttons/modals) for easy command creation
"""

import discord
from discord.ext import commands
import logging
from pathlib import Path

from bot.modal_forms import CommandTypeSelectView
from bot.validators import InputValidator, ValidationError
from bot.utils import generate_code_from_template
from bot.permission_hooks import check_command_permissions


class InteractiveBuilder(commands.Cog):
    """Interactive command builder using Discord UI."""

    def __init__(self, bot):
        self.bot = bot
        self.logger = logging.getLogger(__name__)

    @commands.command(name="buildcommand")
    @check_command_permissions()
    async def build_command(self, ctx):
        """
        🎨 Interactive command builder with Discord UI.

        Opens an interactive menu with buttons to create different types of commands.
        This is easier than using text commands with complex syntax.

        Usage:
            !buildcommand

        The bot will show buttons for different command types:
        - ⚡ Simple Command (no parameters)
        - 1️⃣ Single Parameter
        - 🔢 Multiple Parameters
        - 📎 File Upload
        - ⏳ Async Command (long-running tasks)

        Click a button, fill out the form, and the command will be created automatically!
        """
        embed = discord.Embed(
            title="🎨 Interactive Command Builder",
            description="Choose the type of command you want to create:",
            color=0x00ff00
        )

        embed.add_field(
            name="⚡ Simple Command",
            value="No parameters needed",
            inline=True
        )

        embed.add_field(
            name="1️⃣ Single Parameter",
            value="One input parameter",
            inline=True
        )

        embed.add_field(
            name="🔢 Multiple Parameters",
            value="Multiple input parameters",
            inline=True
        )

        embed.add_field(
            name="📎 File Upload",
            value="Accepts file attachments",
            inline=True
        )

        embed.add_field(
            name="⏳ Async Command",
            value="Long-running processes",
            inline=True
        )

        embed.set_footer(text="Click a button below to get started!")

        view = CommandTypeSelectView()
        await ctx.send(embed=embed, view=view)

        # Wait for user interaction
        await view.wait()

        if view.selected_type is None:
            return  # User cancelled

        # Process the command creation
        await self._create_command_from_modal(ctx, view.selected_type, view.modal_data)

    async def _create_command_from_modal(self, ctx, command_type: str, data: dict):
        """
        Create a command from modal data.

        Args:
            ctx: Discord context
            command_type: Type of command (simple, single_param, etc.)
            data: Data from the modal form
        """
        try:
            raw_name = data["command_name"].strip()
            description = data["description"].strip()
            raw_webhook = data["webhook_endpoint"].strip()

            try:
                command_name = InputValidator.validate_command_name(raw_name.lower())
            except ValidationError as exc:
                await ctx.send(f"? Invalid command name: {exc.message}")
                return

            cog_file = Path(f"cogs/{command_name}.py")
            if cog_file.exists():
                await ctx.send(f"? Command {command_name} already exists!")
                return

            try:
                webhook_endpoint = InputValidator.validate_webhook_url(raw_webhook)
            except ValidationError as exc:
                await ctx.send(f"? Invalid webhook URL: {exc.message}")
                return

            sanitized_data = data.copy()
            sanitized_data.update({
                "command_name": command_name,
                "description": description,
                "webhook_endpoint": webhook_endpoint,
            })

            if command_type == "simple":
                await self._create_simple_command(ctx, sanitized_data)
            elif command_type == "single_param":
                await self._create_single_param_command(ctx, sanitized_data)
            elif command_type == "multi_param":
                await self._create_multi_param_command(ctx, sanitized_data)
            elif command_type == "file_upload":
                await self._create_file_upload_command(ctx, sanitized_data)
            elif command_type == "async_command":
                await self._create_async_command(ctx, sanitized_data)
            else:
                await ctx.send(f"? Unknown command type: {command_type}")

        except Exception as exc:
            self.logger.error("Error creating command from modal: %s", exc, exc_info=True)
            await ctx.send(f"? Failed to create command: {exc}")

            self.logger.error("Error creating command from modal: %s", exc, exc_info=True)
            await ctx.send(f"? Failed to create command: {exc}")

            self.logger.error(f"Error creating command from modal: {e}", exc_info=True)
            await ctx.send(f"❌ Failed to create command: {str(e)}")

    async def _create_simple_command(self, ctx, data: dict):
        """Create a simple command."""
        command_name = data["command_name"].strip().lower()
        description = data["description"].strip()
        webhook_endpoint = data["webhook_endpoint"].strip()
        http_method = data.get("http_method", "POST").upper()

        # Generate code
        code = generate_code_from_template(
            template_type="simple_command",
            command_name=command_name,
            webhook_endpoint=webhook_endpoint,
            description=description,
            http_method=http_method
        )

        # Save to file
        cog_file = Path(f"cogs/{command_name}.py")
        cog_file.write_text(code, encoding="utf-8")

        # Load the cog
        await self.bot.load_extension(f"cogs.{command_name}")

        # Send success message
        embed = discord.Embed(
            title="✅ Command Created Successfully!",
            description=f"Command `!{command_name}` is now available.",
            color=0x00ff00
        )

        embed.add_field(name="Type", value="Simple Command", inline=True)
        embed.add_field(name="HTTP Method", value=http_method, inline=True)
        embed.add_field(name="Webhook", value=webhook_endpoint, inline=False)
        embed.add_field(name="Usage", value=f"`!{command_name}`", inline=False)

        await ctx.send(embed=embed)

    async def _create_single_param_command(self, ctx, data: dict):
        """Create a single parameter command."""
        command_name = data["command_name"].strip().lower()
        description = data["description"].strip()
        webhook_endpoint = data["webhook_endpoint"].strip()
        param_name = data["param_name"].strip().lower()
        param_description = data["param_description"].strip()

        # Generate code
        code = generate_code_from_template(
            template_type="single_param",
            command_name=command_name,
            webhook_endpoint=webhook_endpoint,
            description=description,
            param_name=param_name,
            param_description=param_description
        )

        # Save to file
        cog_file = Path(f"cogs/{command_name}.py")
        cog_file.write_text(code, encoding="utf-8")

        # Load the cog
        await self.bot.load_extension(f"cogs.{command_name}")

        # Send success message
        embed = discord.Embed(
            title="✅ Command Created Successfully!",
            description=f"Command `!{command_name}` is now available.",
            color=0x00ff00
        )

        embed.add_field(name="Type", value="Single Parameter Command", inline=True)
        embed.add_field(name="Parameter", value=f"`{param_name}`", inline=True)
        embed.add_field(name="Webhook", value=webhook_endpoint, inline=False)
        embed.add_field(name="Usage", value=f"`!{command_name} <{param_name}>`", inline=False)

        await ctx.send(embed=embed)

    async def _create_multi_param_command(self, ctx, data: dict):
        """Create a multi-parameter command."""
        command_name = data["command_name"].strip().lower()
        description = data["description"].strip()
        webhook_endpoint = data["webhook_endpoint"].strip()
        parameters_str = data["parameters"].strip()

        # Parse parameters (format: "name:Name, email:Email address")
        try:
            params = []
            for param in parameters_str.split(","):
                param = param.strip()
                if ":" in param:
                    param_name, param_desc = param.split(":", 1)
                    params.append({
                        "name": param_name.strip().lower(),
                        "description": param_desc.strip()
                    })
                else:
                    params.append({
                        "name": param.lower(),
                        "description": f"{param} parameter"
                    })

            if len(params) > 10:
                await ctx.send("❌ Maximum 10 parameters allowed!")
                return

            # Generate code
            code = generate_code_from_template(
                template_type="multi_param",
                command_name=command_name,
                webhook_endpoint=webhook_endpoint,
                description=description,
                params=params
            )

            # Save to file
            cog_file = Path(f"cogs/{command_name}.py")
            cog_file.write_text(code, encoding="utf-8")

            # Load the cog
            await self.bot.load_extension(f"cogs.{command_name}")

            # Send success message
            param_names = [p["name"] for p in params]
            embed = discord.Embed(
                title="✅ Command Created Successfully!",
                description=f"Command `!{command_name}` is now available.",
                color=0x00ff00
            )

            embed.add_field(name="Type", value="Multi-Parameter Command", inline=True)
            embed.add_field(name="Parameters", value=f"`{', '.join(param_names)}`", inline=True)
            embed.add_field(name="Webhook", value=webhook_endpoint, inline=False)
            embed.add_field(
                name="Usage",
                value=f"`!{command_name} <{' '.join(param_names)}>`",
                inline=False
            )

            await ctx.send(embed=embed)

        except Exception as e:
            self.logger.error(f"Error parsing parameters: {e}")
            await ctx.send(f"❌ Invalid parameter format. Use: `name:Description, email:Email address`")

    async def _create_file_upload_command(self, ctx, data: dict):
        """Create a file upload command."""
        command_name = data["command_name"].strip().lower()
        description = data["description"].strip()
        webhook_endpoint = data["webhook_endpoint"].strip()
        http_method = data.get("http_method", "POST").upper()
        parameters_str = data.get("parameters", "").strip()

        # Parse optional parameters
        params = []
        if parameters_str:
            for param in parameters_str.split(","):
                param = param.strip()
                if ":" in param:
                    param_name, param_desc = param.split(":", 1)
                    params.append({
                        "name": param_name.strip().lower(),
                        "description": param_desc.strip()
                    })

        # Generate code
        code = generate_code_from_template(
            template_type="file_upload",
            command_name=command_name,
            webhook_endpoint=webhook_endpoint,
            description=description,
            http_method=http_method,
            params=params
        )

        # Save to file
        cog_file = Path(f"cogs/{command_name}.py")
        cog_file.write_text(code, encoding="utf-8")

        # Load the cog
        await self.bot.load_extension(f"cogs.{command_name}")

        # Send success message
        embed = discord.Embed(
            title="✅ Command Created Successfully!",
            description=f"Command `!{command_name}` is now available.",
            color=0x00ff00
        )

        embed.add_field(name="Type", value="File Upload Command", inline=True)
        embed.add_field(name="HTTP Method", value=http_method, inline=True)
        embed.add_field(name="Webhook", value=webhook_endpoint, inline=False)

        usage = f"`!{command_name}"
        if params:
            param_names = [p["name"] for p in params]
            usage += f" <{' '.join(param_names)}>"
        usage += "` (attach a file)"

        embed.add_field(name="Usage", value=usage, inline=False)

        await ctx.send(embed=embed)

    async def _create_async_command(self, ctx, data: dict):
        """Create an async command."""
        command_name = data["command_name"].strip().lower()
        description = data["description"].strip()
        webhook_endpoint = data["webhook_endpoint"].strip()
        parameters_str = data.get("parameters", "").strip()

        # Parse parameters
        params = []
        if parameters_str:
            for param in parameters_str.split(","):
                param = param.strip()
                if ":" in param:
                    param_name, param_desc = param.split(":", 1)
                    params.append({
                        "name": param_name.strip().lower(),
                        "description": param_desc.strip()
                    })

        # Generate code
        code = generate_code_from_template(
            template_type="async_command",
            command_name=command_name,
            webhook_endpoint=webhook_endpoint,
            description=description,
            params=params
        )

        # Save to file
        cog_file = Path(f"cogs/{command_name}.py")
        cog_file.write_text(code, encoding="utf-8")

        # Load the cog
        await self.bot.load_extension(f"cogs.{command_name}")

        # Send success message
        embed = discord.Embed(
            title="✅ Async Command Created Successfully!",
            description=f"Command `!{command_name}` is now available.",
            color=0x00ff00
        )

        embed.add_field(name="Type", value="Async Command (Long-Running)", inline=True)
        embed.add_field(name="Webhook", value=webhook_endpoint, inline=False)

        usage = f"`!{command_name}"
        if params:
            param_names = [p["name"] for p in params]
            usage += f" <{' '.join(param_names)}>"
        usage += "`"

        embed.add_field(name="Usage", value=usage, inline=False)
        embed.add_field(
            name="Status Command",
            value=f"`!{command_name}_status <job_id>`",
            inline=False
        )

        await ctx.send(embed=embed)


async def setup(bot):
    """Load the Interactive Builder cog."""
    await bot.add_cog(InteractiveBuilder(bot))
