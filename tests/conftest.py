"""
Pytest configuration and shared fixtures
"""

import pytest
import os
import sys
from pathlib import Path
from unittest.mock import Mock, AsyncMock

# Add bot directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def mock_env(monkeypatch):
    """Set up mock environment variables for testing."""
    monkeypatch.setenv("BOT_TOKEN", "test_token_123456789")
    monkeypatch.setenv("N8N_BASE_URL", "https://n8n.example.com")
    monkeypatch.setenv("COMMAND_PREFIX", "!")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("ALLOW_LOCAL_WEBHOOKS", "true")
    monkeypatch.setenv("WEBHOOK_TIMEOUT", "30")
    monkeypatch.setenv("MAX_COMMANDS_PER_USER", "10")


@pytest.fixture
def mock_discord_context():
    """Create a mock Discord context for testing commands."""
    ctx = AsyncMock()
    ctx.author = Mock()
    ctx.author.id = 123456789
    ctx.author.name = "TestUser"
    ctx.author.roles = []
    ctx.author.guild_permissions.administrator = False
    
    ctx.guild = Mock()
    ctx.guild.id = 987654321
    
    ctx.channel = Mock()
    ctx.channel.id = 111222333
    
    ctx.message = Mock()
    ctx.message.created_at = Mock()
    ctx.message.created_at.isoformat = Mock(return_value="2024-01-01T00:00:00")
    ctx.message.attachments = []
    
    ctx.send = AsyncMock()
    
    return ctx


@pytest.fixture
def mock_discord_bot():
    """Create a mock Discord bot for testing."""
    bot = Mock()
    bot.logger = Mock()
    bot.logger.info = Mock()
    bot.logger.error = Mock()
    bot.logger.warning = Mock()
    bot.logger.debug = Mock()
    
    bot.latency = 0.05
    bot.user = Mock()
    bot.user.name = "TestBot"
    bot.user.id = 999888777
    
    bot.guilds = []
    bot.users = []
    
    return bot


@pytest.fixture
def temp_test_dir(tmp_path):
    """Create temporary directory for testing file operations."""
    test_dir = tmp_path / "test_data"
    test_dir.mkdir()
    
    # Create subdirectories
    (test_dir / "logs").mkdir()
    (test_dir / "backups").mkdir()
    (test_dir / "data").mkdir()
    (test_dir / "cogs").mkdir()
    
    return test_dir
