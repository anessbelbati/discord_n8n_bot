"""
Tests for Interactive Command Builder
"""

import importlib
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

discord_module = sys.modules.get("discord")
if isinstance(discord_module, Mock):
    for name in list(sys.modules):
        if name == "discord" or name.startswith("discord."):
            sys.modules.pop(name, None)
discord = importlib.import_module("discord")

from cogs.interactive_builder import InteractiveBuilder
from bot.modal_forms import (
    COMMAND_TYPE_BUTTON_LABELS,
    COMMAND_TYPE_VIEW_TIMEOUT,
    CommandTypeSelectView,
    SimpleCommandModal,
)

modal_forms_module = sys.modules.get("bot.modal_forms")
if not isinstance(CommandTypeSelectView, type):
    modal_forms_module = (
        importlib.reload(modal_forms_module)
        if modal_forms_module
        else importlib.import_module("bot.modal_forms")
    )
    CommandTypeSelectView = modal_forms_module.CommandTypeSelectView
    SimpleCommandModal = modal_forms_module.SimpleCommandModal

interactive_builder_module = sys.modules.get("cogs.interactive_builder")
if not isinstance(InteractiveBuilder, type):
    interactive_builder_module = (
        importlib.reload(interactive_builder_module)
        if interactive_builder_module
        else importlib.import_module("cogs.interactive_builder")
    )
    InteractiveBuilder = interactive_builder_module.InteractiveBuilder


class TestInteractiveBuilder:
    """Test the interactive command builder cog."""

    @pytest.fixture
    def bot(self):
        """Create a mock bot."""
        bot = AsyncMock()
        bot.load_extension = AsyncMock()
        return bot

    @pytest.fixture
    def cog(self, bot):
        """Create interactive builder cog."""
        return InteractiveBuilder(bot)

    @pytest.fixture
    def ctx(self):
        """Create mock context."""
        ctx = AsyncMock()
        ctx.send = AsyncMock()
        ctx.author = MagicMock()
        ctx.author.name = "test_user"
        ctx.author.id = 12345
        return ctx

    @pytest.mark.asyncio
    async def test_build_command_shows_menu(self, cog, ctx):
        """Test that buildcommand shows the interactive menu."""
        with patch.object(CommandTypeSelectView, 'wait', new_callable=AsyncMock):
            # Call the command callback directly
            await cog.build_command.callback(cog, ctx)

        # Check that an embed was sent
        assert ctx.send.called
        call_args = ctx.send.call_args
        assert 'embed' in call_args.kwargs
        assert 'view' in call_args.kwargs

        embed = call_args.kwargs['embed']
        assert "Interactive Command Builder" in embed.title

    @pytest.mark.asyncio
    async def test_create_simple_command_success(self, cog, ctx):
        """Test creating a simple command."""
        data = {
            "command_name": "test_cmd",
            "description": "Test command",
            "webhook_endpoint": "test-webhook",
            "http_method": "POST"
        }

        with patch('pathlib.Path.write_text') as mock_write:
            with patch('pathlib.Path.exists', return_value=False):
                with patch('cogs.interactive_builder.generate_code_from_template', return_value="# test code"):
                    await cog._create_simple_command(ctx, data)

        # Verify code was generated and written
        assert mock_write.called
        
        # Verify cog was loaded
        assert cog.bot.load_extension.called

        # Verify success message
        assert ctx.send.called
        call_args = ctx.send.call_args
        assert 'embed' in call_args.kwargs

    @pytest.mark.asyncio
    async def test_create_command_invalid_name(self, cog, ctx):
        """Test creating command with invalid name."""
        data = {
            "command_name": "invalid name!",
            "description": "Test command",
            "webhook_endpoint": "test-webhook"
        }

        await cog._create_command_from_modal(ctx, "simple", data)

        # Should send error message
        assert ctx.send.called
        call_args = ctx.send.call_args[0][0]
        assert "Invalid command name" in call_args

    @pytest.mark.asyncio
    async def test_create_command_already_exists(self, cog, ctx):
        """Test creating command that already exists."""
        data = {
            "command_name": "existing_cmd",
            "description": "Test command",
            "webhook_endpoint": "test-webhook"
        }

        with patch('pathlib.Path.exists', return_value=True):
            await cog._create_command_from_modal(ctx, "simple", data)

        # Should send error message
        assert ctx.send.called
        call_args = ctx.send.call_args[0][0]
        assert "already exists" in call_args

    @pytest.mark.asyncio
    async def test_create_single_param_command(self, cog, ctx):
        """Test creating a single parameter command."""
        data = {
            "command_name": "search",
            "description": "Search for something",
            "webhook_endpoint": "search-webhook",
            "param_name": "query",
            "param_description": "Search query"
        }

        with patch('pathlib.Path.write_text'):
            with patch('pathlib.Path.exists', return_value=False):
                with patch('cogs.interactive_builder.generate_code_from_template', return_value="# test code"):
                    await cog._create_single_param_command(ctx, data)

        # Verify success
        assert cog.bot.load_extension.called
        assert ctx.send.called

    @pytest.mark.asyncio
    async def test_create_multi_param_command(self, cog, ctx):
        """Test creating a multi-parameter command."""
        data = {
            "command_name": "create",
            "description": "Create something",
            "webhook_endpoint": "create-webhook",
            "parameters": "name:Item name, count:Item count"
        }

        with patch('pathlib.Path.write_text'):
            with patch('pathlib.Path.exists', return_value=False):
                with patch('cogs.interactive_builder.generate_code_from_template', return_value="# test code"):
                    await cog._create_multi_param_command(ctx, data)

        # Verify success
        assert cog.bot.load_extension.called
        assert ctx.send.called

    @pytest.mark.asyncio
    async def test_create_multi_param_too_many(self, cog, ctx):
        """Test creating command with too many parameters."""
        params = ",".join([f"param{i}:Param {i}" for i in range(15)])
        data = {
            "command_name": "bigcmd",
            "description": "Too many params",
            "webhook_endpoint": "test-webhook",
            "parameters": params
        }

        with patch('pathlib.Path.exists', return_value=False):
            await cog._create_multi_param_command(ctx, data)

        # Should send error
        assert ctx.send.called
        call_args = ctx.send.call_args[0][0]
        assert "Maximum 10 parameters" in call_args

    @pytest.mark.asyncio
    async def test_create_file_upload_command(self, cog, ctx):
        """Test creating a file upload command."""
        data = {
            "command_name": "upload",
            "description": "Upload a file",
            "webhook_endpoint": "upload-webhook",
            "http_method": "POST",
            "parameters": "category:File category"
        }

        with patch('pathlib.Path.write_text'):
            with patch('pathlib.Path.exists', return_value=False):
                with patch('cogs.interactive_builder.generate_code_from_template', return_value="# test code"):
                    await cog._create_file_upload_command(ctx, data)

        # Verify success
        assert cog.bot.load_extension.called
        assert ctx.send.called

    @pytest.mark.asyncio
    async def test_create_async_command(self, cog, ctx):
        """Test creating an async command."""
        data = {
            "command_name": "process",
            "description": "Process data",
            "webhook_endpoint": "process-webhook",
            "parameters": "data:Data to process"
        }

        with patch('pathlib.Path.write_text'):
            with patch('pathlib.Path.exists', return_value=False):
                with patch('cogs.interactive_builder.generate_code_from_template', return_value="# test code"):
                    await cog._create_async_command(ctx, data)

        # Verify success
        assert cog.bot.load_extension.called
        assert ctx.send.called

    @pytest.mark.asyncio
    async def test_create_command_with_invalid_webhook(self, cog, ctx):
        """Test creating command with invalid webhook URL."""
        data = {
            "command_name": "testcmd",
            "description": "Test command",
            "webhook_endpoint": "javascript:alert(1)"  # SSRF attempt
        }

        await cog._create_command_from_modal(ctx, "simple", data)

        # Should send error
        assert ctx.send.called
        call_args = ctx.send.call_args[0][0]
        assert "Invalid webhook" in call_args


class TestCommandTypeSelectView:
    """Test the command type selection view."""

    def test_view_has_all_buttons(self):
        """Test that view has all command type buttons."""
        assert len(COMMAND_TYPE_BUTTON_LABELS) == 6

    def test_view_timeout(self):
        """Test view timeout is set."""
        assert COMMAND_TYPE_VIEW_TIMEOUT == 180


class TestModalForms:
    """Test modal form validation."""

    @pytest.mark.asyncio
    async def test_simple_command_modal_fields(self):
        """Test simple command modal has required fields."""
        modal = SimpleCommandModal()
        
        # Check that required fields exist
        assert hasattr(modal, 'command_name')
        assert hasattr(modal, 'description')
        assert hasattr(modal, 'webhook_endpoint')
        assert hasattr(modal, 'http_method')

    @pytest.mark.asyncio
    async def test_modal_field_validation(self):
        """Test modal field constraints."""
        modal = SimpleCommandModal()
        
        # Command name constraints
        assert modal.command_name.required is True
        assert modal.command_name.min_length == 2
        assert modal.command_name.max_length == 32

        # Description constraints
        assert modal.description.required is True
        assert modal.description.min_length == 5
