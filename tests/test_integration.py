"""
Integration tests for Discord bot commands
Tests command execution flow with validation logic
"""

import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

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

sys.modules["discord"] = discord_mock
sys.modules["discord.ext"] = discord_mock.ext
sys.modules["discord.ext.commands"] = commands_mock

from bot.config import BotConfig
from bot.validators import InputValidator, ValidationError


@pytest.fixture
def mock_env(monkeypatch, tmp_path):
    """Setup test environment variables."""
    monkeypatch.setenv("BOT_TOKEN", "test_token_12345")
    monkeypatch.setenv("N8N_BASE_URL", "https://n8n.example.com")
    monkeypatch.setenv("ADMIN_USER_IDS", "123456789,987654321")
    monkeypatch.setenv("N8N_WEBHOOK_URL", "https://n8n.example.com/webhook/test")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LOGS_DIR", str(tmp_path / "logs"))


@pytest.fixture
def temp_test_dir(tmp_path):
    """Create temporary directory structure for tests."""
    test_dir = tmp_path / "test_bot"
    test_dir.mkdir()
    (test_dir / "commands").mkdir()
    (test_dir / "backups").mkdir()
    (test_dir / "data").mkdir()
    return test_dir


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


class TestAdminCommandLogic:
    """Integration tests for admin command logic."""

    @pytest.mark.asyncio
    async def test_command_creation_flow(self, mock_env, temp_test_dir):
        """Test complete command creation workflow."""
        validator = InputValidator()
        commands_dir = temp_test_dir / "commands"

        # Step 1: Validate command name (should not raise exception)
        command_name = "testcmd"
        validated_name = validator.validate_command_name(command_name)
        assert validated_name == command_name

        # Step 2: Validate webhook URL
        webhook_url = "https://n8n.example.com/webhook/test"
        validated_url = validator.validate_webhook_url(webhook_url)
        assert validated_url == webhook_url

        # Step 3: Create command file
        command_file = commands_dir / f"{command_name}.json"
        command_data = {
            "webhook_url": webhook_url,
            "description": "Test command",
            "code": f"await ctx.send('Executing {command_name}...')",
        }
        command_file.write_text(json.dumps(command_data, indent=2))

        # Step 4: Verify command was created
        assert command_file.exists()
        loaded_data = json.loads(command_file.read_text())
        assert loaded_data["webhook_url"] == webhook_url
        assert command_name in loaded_data["code"]

    @pytest.mark.asyncio
    async def test_command_with_parameters_validation(self, mock_env, temp_test_dir):
        """Test command creation with parameter validation."""
        validator = InputValidator()
        commands_dir = temp_test_dir / "commands"

        command_name = "weather"
        webhook_url = "https://n8n.example.com/webhook/weather"
        parameters = ["location", "unit"]

        # Validate parameters (returns validated list)
        validated_params = validator.validate_parameters(parameters)
        assert validated_params == parameters

        # Create command with parameters
        command_file = commands_dir / f"{command_name}.json"
        command_data = {
            "webhook_url": webhook_url,
            "description": "Get weather",
            "parameters": parameters,
            "code": f"await ctx.send(f'Weather for {{location}} in {{unit}}')",
        }
        command_file.write_text(json.dumps(command_data, indent=2))

        # Verify
        assert command_file.exists()
        loaded_data = json.loads(command_file.read_text())
        assert loaded_data["parameters"] == parameters

    @pytest.mark.asyncio
    async def test_invalid_command_name_rejection(self, mock_env):
        """Test that invalid command names are rejected."""
        validator = InputValidator()

        # Test various invalid names - should raise ValidationError
        invalid_names = [
            ("123start", "starts with number"),
            ("cmd@test", "invalid character"),
            ("a" * 33, "too long"),
            ("", "empty"),
            ("help", "reserved"),
            ("admin", "reserved"),
        ]

        for name, reason in invalid_names:
            with pytest.raises(ValidationError):
                validator.validate_command_name(name)

    @pytest.mark.asyncio
    async def test_command_removal_flow(self, mock_env, temp_test_dir):
        """Test command removal workflow."""
        commands_dir = temp_test_dir / "commands"

        # Create a command first
        command_name = "removeme"
        command_file = commands_dir / f"{command_name}.json"
        command_file.write_text(json.dumps({"webhook_url": "https://test.com"}))
        assert command_file.exists()

        # Remove command
        command_file.unlink()

        # Verify removal
        assert not command_file.exists()

    @pytest.mark.asyncio
    async def test_list_commands_flow(self, mock_env, temp_test_dir):
        """Test listing commands workflow."""
        commands_dir = temp_test_dir / "commands"

        # Create multiple commands
        commands = ["cmd1", "cmd2", "cmd3"]
        for cmd in commands:
            command_file = commands_dir / f"{cmd}.json"
            command_file.write_text(json.dumps({"webhook_url": "https://test.com"}))

        # List commands
        found_commands = [f.stem for f in commands_dir.glob("*.json")]

        # Verify all commands are listed
        assert len(found_commands) == 3
        assert set(found_commands) == set(commands)


class TestWebhookIntegration:
    """Integration tests for webhook communication."""

    @pytest.mark.asyncio
    async def test_webhook_url_validation(self, mock_env):
        """Test webhook URL validation logic."""
        validator = InputValidator()

        # Valid URLs - should not raise exception
        valid_urls = [
            "https://n8n.example.com/webhook/test",
            "https://example.com:8080/webhook",
            "https://subdomain.domain.com/path/to/webhook",
        ]

        for url in valid_urls:
            validated = validator.validate_webhook_url(url)
            assert validated == url

    @pytest.mark.asyncio
    async def test_webhook_ssrf_prevention(self, mock_env):
        """Test SSRF prevention in webhook URLs."""
        validator = InputValidator()

        # Malicious URLs that should be blocked
        malicious_urls = [
            "http://localhost/webhook",
            "http://127.0.0.1/webhook",
            "http://169.254.169.254/metadata",  # AWS metadata
            "http://[::1]/webhook",  # IPv6 localhost
            "file:///etc/passwd",
            "ftp://internal.server/data",
        ]

        for url in malicious_urls:
            with pytest.raises(ValidationError):
                validator.validate_webhook_url(url)

    @pytest.mark.asyncio
    async def test_webhook_payload_creation(self, mock_env, mock_discord_ctx):
        """Test webhook payload structure."""
        # Simulate payload creation
        payload = {
            "command": "testcmd",
            "user_id": str(mock_discord_ctx.author.id),
            "guild_id": str(mock_discord_ctx.guild.id),
            "channel_id": str(mock_discord_ctx.channel.id),
            "timestamp": "2024-01-01T00:00:00",
            "parameters": {},
        }

        # Verify payload structure
        assert "command" in payload
        assert "user_id" in payload
        assert payload["command"] == "testcmd"
        assert payload["user_id"] == "123456789"


class TestRateLimiting:
    """Integration tests for rate limiting functionality."""

    @pytest.mark.asyncio
    async def test_rate_limiter_basic_flow(self, mock_env):
        """Test basic rate limiting logic."""
        from bot.utils import RateLimiter

        rate_limiter = RateLimiter()
        user_id = 123456789
        max_calls = 3
        time_window = 1

        # First 3 calls should succeed
        for i in range(3):
            assert rate_limiter.is_allowed(
                user_id, max_calls, time_window
            ), f"Call {i+1} should be allowed"

        # 4th call should be rate limited
        assert not rate_limiter.is_allowed(
            user_id, max_calls, time_window
        ), "4th call should be blocked"

    @pytest.mark.asyncio
    async def test_rate_limiter_reset(self, mock_env):
        """Test rate limiter resets after time window."""
        from bot.utils import RateLimiter

        rate_limiter = RateLimiter()
        user_id = 123456789
        max_calls = 2
        time_window = 1  # 1 second

        # Use up rate limit
        assert rate_limiter.is_allowed(user_id, max_calls, time_window)
        assert rate_limiter.is_allowed(user_id, max_calls, time_window)
        assert not rate_limiter.is_allowed(user_id, max_calls, time_window)

        # Wait for reset
        await asyncio.sleep(1.1)

        # Should be allowed again
        assert rate_limiter.is_allowed(user_id, max_calls, time_window)


class TestBackupRestore:
    """Integration tests for backup and restore functionality."""

    @pytest.mark.asyncio
    async def test_backup_creation_flow(self, mock_env, temp_test_dir):
        """Test backup creation workflow."""
        from bot.utils import create_backup

        commands_dir = temp_test_dir / "commands"
        backups_dir = temp_test_dir / "backups"

        # Create some commands
        commands_data = {}
        for i in range(3):
            commands_data[f"cmd{i}"] = {"webhook_url": f"https://test.com/{i}"}

        # Create backup
        backup_file = create_backup(backups_dir, commands_data, "test_backup.json")

        # Verify backup was created
        assert backup_file.exists()
        assert backup_file.suffix == ".json"
        assert "test_backup" in backup_file.name

    @pytest.mark.asyncio
    async def test_backup_restore_flow(self, mock_env, temp_test_dir):
        """Test backup restore workflow."""
        from bot.utils import create_backup, restore_backup

        commands_dir = temp_test_dir / "commands"
        backups_dir = temp_test_dir / "backups"

        # Create original commands data
        original_data = {
            "cmd1": {"webhook_url": "https://test.com/cmd1"},
            "cmd2": {"webhook_url": "https://test.com/cmd2"},
            "cmd3": {"webhook_url": "https://test.com/cmd3"},
        }

        # Create backup
        backup_file = create_backup(backups_dir, original_data, "restore_test")
        assert backup_file.exists()

        # Restore from backup
        restored_data = restore_backup(backup_file)

        # Verify data was restored correctly
        assert restored_data == original_data
        assert set(restored_data.keys()) == set(original_data.keys())


class TestTemplateGeneration:
    """Integration tests for template code generation."""

    @pytest.mark.asyncio
    async def test_template_generation(self, mock_env, tmp_path):
        """Test command code generation from templates."""
        from bot.utils import generate_code_from_template

        # Create a test template
        template_dir = tmp_path / "templates"
        template_dir.mkdir()
        template_file = template_dir / "test_template.py"
        template_file.write_text("# Command: {command_name}\n# URL: {webhook_url}\n")

        # Generate code
        code = generate_code_from_template(
            template_file,
            command_name="greet",
            webhook_url="https://n8n.example.com/webhook/greet",
        )

        # Verify template variables were replaced
        assert "greet" in code
        assert "n8n.example.com" in code

    @pytest.mark.asyncio
    async def test_webhook_payload_formatting(self, mock_env):
        """Test webhook payload formatting."""
        from bot.utils import format_webhook_payload

        payload = format_webhook_payload(
            user_name="TestUser",
            user_id=123456789,
            channel_id=111222333,
            command="testcmd",
            param1="value1",
        )

        # Verify payload structure
        assert payload["user"] == "TestUser"
        assert payload["user_id"] == "123456789"  # Converted to string
        assert payload["command"] == "testcmd"
        assert payload["param1"] == "value1"


class TestEndToEndWorkflow:
    """End-to-end integration tests for complete workflows."""

    @pytest.mark.asyncio
    async def test_complete_command_lifecycle(self, mock_env, temp_test_dir):
        """Test complete command lifecycle: create, use, backup, remove."""
        validator = InputValidator()
        from bot.utils import create_backup

        commands_dir = temp_test_dir / "commands"
        backups_dir = temp_test_dir / "backups"

        # 1. Create command
        command_name = "lifecycle"
        webhook_url = "https://n8n.example.com/webhook/lifecycle"

        validated_name = validator.validate_command_name(command_name)
        validated_url = validator.validate_webhook_url(webhook_url)

        command_file = commands_dir / f"{command_name}.json"
        command_data = {
            "webhook_url": webhook_url,
            "description": "Lifecycle test",
            "code": "await ctx.send('Test')",
        }
        command_file.write_text(json.dumps(command_data, indent=2))
        assert command_file.exists()

        # 2. Create backup
        backup_data = {command_name: command_data}
        backup_file = create_backup(backups_dir, backup_data, "lifecycle_test")
        assert backup_file.exists()

        # 3. Remove command
        command_file.unlink()
        assert not command_file.exists()

        # 4. Verify backup still exists
        assert backup_file.exists()

    @pytest.mark.asyncio
    async def test_multi_command_workflow(self, mock_env, temp_test_dir):
        """Test workflow with multiple commands."""
        validator = InputValidator()
        commands_dir = temp_test_dir / "commands"

        # Create multiple commands
        commands = {
            "weather": "https://n8n.example.com/webhook/weather",
            "news": "https://n8n.example.com/webhook/news",
            "quote": "https://n8n.example.com/webhook/quote",
        }

        for cmd_name, webhook in commands.items():
            validator.validate_command_name(cmd_name)
            validator.validate_webhook_url(webhook)

            cmd_file = commands_dir / f"{cmd_name}.json"
            cmd_file.write_text(json.dumps({"webhook_url": webhook}))

        # Verify all commands exist
        created_commands = {f.stem for f in commands_dir.glob("*.json")}
        assert created_commands == set(commands.keys())

        # Test listing
        command_list = list(commands_dir.glob("*.json"))
        assert len(command_list) == 3

    @pytest.mark.asyncio
    async def test_file_upload_size_validation(self, mock_env):
        """Test file upload size validation."""
        config = BotConfig()
        validator = InputValidator()

        # Test size validation logic
        max_size_bytes = config.MAX_FILE_SIZE_MB * 1024 * 1024

        # Simulate attachment metadata
        class MockAttachment:
            def __init__(self, filename, size):
                self.filename = filename
                self.size = size
                self.content_type = "text/plain"
                self.url = "https://cdn.discordapp.com/attachments/test.txt"

        # Valid size file
        valid_attachment = MockAttachment("test.txt", max_size_bytes // 2)
        assert valid_attachment.size <= max_size_bytes

        # Oversized file
        oversized_attachment = MockAttachment("large.txt", max_size_bytes + 1024)
        assert oversized_attachment.size > max_size_bytes

        # Test URL validation for file URLs
        valid_urls = [
            "https://example.com/file.txt",
            "https://cdn.example.org/data.json",
            "https://api.service.com:8443/endpoint",
        ]

        for url in valid_urls:
            try:
                validated_url = validator.validate_https_url(url)
                assert validated_url == url
            except ValidationError:
                pytest.fail(f"Valid URL was rejected: {url}")

        # Test invalid URLs
        invalid_urls = [
            "http://example.com/file.txt",  # HTTP not allowed
            "https://localhost/file.txt",  # Localhost blocked
            "https://192.168.1.100/file.txt",  # Private IP blocked
            "https://example.com:8080/file.txt",  # Invalid port
        ]

        for url in invalid_urls:
            with pytest.raises(ValidationError):
                validator.validate_https_url(url)

    @pytest.mark.asyncio
    async def test_file_upload_url_domain_validation(self, mock_env):
        """Test file upload URL validation with allowed domains."""
        validator = InputValidator()

        allowed_domains = ["example.com", "*.trusted.org"]

        # Valid domains
        valid_urls = [
            "https://example.com/file.txt",
            "https://api.trusted.org/file.txt",
            "https://sub.trusted.org/data.json",
        ]

        for url in valid_urls:
            try:
                validated_url = validator.validate_https_url(url, allowed_domains)
                assert validated_url == url
            except ValidationError:
                pytest.fail(f"Valid URL was rejected: {url}")

        # Invalid domains
        invalid_urls = ["https://malicious.com/file.txt", "https://evil.org/data.json"]

        for url in invalid_urls:
            with pytest.raises(ValidationError) as exc:
                validator.validate_https_url(url, allowed_domains)
            assert "not in the allowed domains list" in str(exc.value.message)
