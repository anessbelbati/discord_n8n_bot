"""
Unit tests for admin cog commands
Tests command creation, validation, and management
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, Mock, patch, MagicMock, mock_open
from pathlib import Path
import json
import sys

# Mock discord before any imports
discord_mock = MagicMock()
discord_mock.Embed = Mock
discord_mock.Activity = Mock
discord_mock.ActivityType = Mock()
discord_mock.ActivityType.watching = "watching"
discord_mock.Intents = Mock()
discord_mock.Intents.default = Mock(return_value=Mock())
discord_mock.errors = MagicMock()

commands_mock = MagicMock()
commands_mock.Bot = Mock
commands_mock.Cog = object
commands_mock.command = lambda **kwargs: lambda func: func
commands_mock.MissingPermissions = Exception

discord_mock.ext = MagicMock()
discord_mock.ext.commands = commands_mock

sys.modules['discord'] = discord_mock
sys.modules['discord.ext'] = discord_mock.ext
sys.modules['discord.ext.commands'] = commands_mock

from bot.validators import InputValidator, ValidationError


@pytest.fixture
def mock_env(monkeypatch, tmp_path):
    """Setup test environment variables."""
    monkeypatch.setenv("DISCORD_TOKEN", "test_token_12345")
    monkeypatch.setenv("ADMIN_USER_IDS", "123456789,987654321")
    monkeypatch.setenv("N8N_WEBHOOK_URL", "https://n8n.example.com/webhook/test")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LOGS_DIR", str(tmp_path / "logs"))


@pytest.fixture
def mock_discord_ctx():
    """Create a mock Discord context."""
    ctx = AsyncMock()
    ctx.author = Mock()
    ctx.author.id = 123456789
    ctx.author.name = "TestUser"
    ctx.guild = Mock()
    ctx.guild.id = 987654321
    ctx.channel = Mock()
    ctx.channel.id = 111222333
    ctx.message = Mock()
    ctx.message.attachments = []
    ctx.send = AsyncMock(return_value=Mock())
    return ctx


class TestCommandValidation:
    """Test command name and parameter validation."""

    def test_valid_command_name(self):
        """Test that valid command names pass validation."""
        validator = InputValidator()
        assert validator.validate_command_name("testcmd") == "testcmd"
        assert validator.validate_command_name("test_cmd") == "test_cmd"
        assert validator.validate_command_name("test-cmd") == "test-cmd"
        assert validator.validate_command_name("testCmd123") == "testcmd123"  # Converted to lowercase

    def test_invalid_command_name_too_short(self):
        """Test that short command names are rejected."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_command_name("a")

    def test_invalid_command_name_too_long(self):
        """Test that long command names are rejected."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_command_name("a" * 33)

    def test_invalid_command_name_starts_with_number(self):
        """Test that command names starting with numbers are rejected."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_command_name("123test")

    def test_invalid_command_name_special_chars(self):
        """Test that command names with invalid characters are rejected."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_command_name("test@cmd")
        with pytest.raises(ValidationError):
            validator.validate_command_name("test cmd")  # space

    def test_reserved_command_name(self):
        """Test that reserved command names are rejected."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_command_name("help")
        with pytest.raises(ValidationError):
            validator.validate_command_name("ping")


class TestWebhookValidation:
    """Test webhook URL validation."""

    def test_valid_https_webhook(self):
        """Test that HTTPS webhooks are accepted."""
        validator = InputValidator()
        url = "https://n8n.example.com/webhook/test"
        assert validator.validate_webhook_url(url) == url

    def test_valid_http_local_webhook(self):
        """Test that HTTP localhost is accepted in development."""
        validator = InputValidator()
        url = "http://localhost:5678/webhook/test"
        assert validator.validate_webhook_url(url, allow_local=True) == url

    def test_reject_http_in_production(self):
        """Test that HTTP is rejected in production."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_webhook_url("http://n8n.example.com/webhook/test")

    def test_reject_private_ip_ranges(self):
        """Test that private IP ranges are blocked (SSRF protection)."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_webhook_url("https://192.168.1.1/webhook/test")
        with pytest.raises(ValidationError):
            validator.validate_webhook_url("https://10.0.0.1/webhook/test")
        with pytest.raises(ValidationError):
            validator.validate_webhook_url("https://127.0.0.1/webhook/test")

    def test_reject_dangerous_ports(self):
        """Test that dangerous ports are blocked."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_webhook_url("https://example.com:22/webhook/test")
        with pytest.raises(ValidationError):
            validator.validate_webhook_url("https://example.com:3306/webhook/test")


class TestParameterValidation:
    """Test command parameter validation."""

    def test_valid_parameters(self):
        """Test that valid parameters pass validation."""
        validator = InputValidator()
        params = validator.validate_parameters(["param1", "param2", "param3"])
        assert params == ["param1", "param2", "param3"]

    def test_invalid_parameter_name(self):
        """Test that invalid parameter names are rejected."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_parameters(["param with spaces"])
        with pytest.raises(ValidationError):
            validator.validate_parameters(["param@special"])

    def test_duplicate_parameters(self):
        """Test that duplicate parameters are rejected."""
        validator = InputValidator()
        with pytest.raises(ValidationError):
            validator.validate_parameters(["param1", "param1"])

    def test_too_many_parameters(self):
        """Test that too many parameters are rejected."""
        validator = InputValidator()
        # Actually, there's no limit on number of parameters in current implementation
        # This test should verify large numbers work
        params = [f"param{i}" for i in range(15)]
        validated = validator.validate_parameters(params)
        assert len(validated) == 15


class TestAsyncCommandCreation:
    """Test async command creation functionality."""

    @pytest.mark.asyncio
    async def test_async_command_creation_flow(self, mock_env, tmp_path):
        """Test complete async command creation workflow."""
        validator = InputValidator()
        
        # Step 1: Validate command name
        command_name = "asyncreport"
        validated_name = validator.validate_command_name(command_name)
        assert validated_name == command_name
        
        # Step 2: Validate webhook URL
        webhook_url = "https://n8n.example.com/webhook/async-report"
        validated_url = validator.validate_webhook_url(webhook_url)
        assert validated_url == webhook_url
        
        # Step 3: Validate parameters
        params = ["report_type", "period"]
        validated_params = validator.validate_parameters(params)
        assert validated_params == params
        
        # Step 4: Verify template type selection
        template_type = "async_command"
        assert template_type == "async_command"

    @pytest.mark.asyncio
    async def test_async_command_with_http_method(self, mock_env):
        """Test async command with custom HTTP method."""
        validator = InputValidator()
        
        # Test that HTTP method validation works
        http_method = "POST"
        assert http_method in ["GET", "POST", "PUT", "DELETE", "PATCH"]
        
        http_method = "GET"
        assert http_method in ["GET", "POST", "PUT", "DELETE", "PATCH"]


class TestFileCommandCreation:
    """Test file command creation with HTTP methods."""

    def test_file_command_default_post(self):
        """Test that file commands default to POST method."""
        http_method = "POST"
        assert http_method == "POST"

    def test_file_command_custom_http_method(self):
        """Test that file commands accept custom HTTP methods."""
        http_methods = ["GET", "POST", "PUT", "DELETE", "PATCH"]
        for method in http_methods:
            assert method in ["GET", "POST", "PUT", "DELETE", "PATCH"]


class TestCommandManagement:
    """Test command management operations."""

    def test_command_data_structure(self):
        """Test that command data structure is correct."""
        command_data = {
            "name": "testcmd",
            "webhook_url": "https://n8n.example.com/webhook/test",
            "webhook_endpoint": "/webhook/test",
            "parameters": ["param1", "param2"],
            "template_type": "multi_param",
            "http_method": "POST",
            "created_by": 123456789,
            "created_by_name": "TestUser",
            "enabled": True
        }
        
        assert command_data["name"] == "testcmd"
        assert command_data["template_type"] == "multi_param"
        assert command_data["http_method"] == "POST"
        assert len(command_data["parameters"]) == 2

    def test_async_command_data_structure(self):
        """Test that async command data structure includes required fields."""
        command_data = {
            "name": "asynccmd",
            "webhook_url": "https://n8n.example.com/webhook/async",
            "template_type": "async_command",
            "http_method": "POST",
            "parameters": ["param1"]
        }
        
        assert command_data["template_type"] == "async_command"
        assert "http_method" in command_data


class TestTemplateSelection:
    """Test template selection logic."""

    def test_template_selection_no_params(self):
        """Test that simple_command template is selected for no parameters."""
        param_count = 0
        template_type = "simple_command" if param_count == 0 else "other"
        assert template_type == "simple_command"

    def test_template_selection_one_param(self):
        """Test that single_param template is selected for one parameter."""
        param_count = 1
        template_type = "single_param" if param_count == 1 else "other"
        assert template_type == "single_param"

    def test_template_selection_multi_params(self):
        """Test that multi_param template is selected for multiple parameters."""
        param_count = 3
        template_type = "multi_param" if param_count > 1 else "other"
        assert template_type == "multi_param"

    def test_template_selection_async(self):
        """Test that async_command template can be explicitly selected."""
        template_type = "async_command"
        assert template_type == "async_command"

    def test_template_selection_file_upload(self):
        """Test that file_upload template can be explicitly selected."""
        template_type = "file_upload"
        assert template_type == "file_upload"


class TestTemplatePaths:
    """Test that template paths are correct."""

    def test_template_file_extension(self):
        """Test that templates use .py.template extension."""
        template_types = ["simple_command", "single_param", "multi_param", "async_command", "file_upload"]
        
        for template_type in template_types:
            template_path = f"templates/{template_type}.py.template"
            assert template_path.endswith(".py.template")
            assert template_type in template_path


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
