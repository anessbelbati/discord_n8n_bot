"""
Simple unit tests for health check module (without complex async mocking)
"""

import pytest
from unittest.mock import MagicMock

from bot.health_check import (
    HealthCheckServer,
    HealthCheckManager,
    check_discord_connectivity,
    create_healthcheck_command
)


class TestHealthCheckServer:
    """Test health check server functionality."""

    def test_health_check_server_creation(self):
        """Test health check server creation."""
        mock_bot = MagicMock()
        mock_bot.is_ready.return_value = True
        mock_bot.latency = 0.1
        
        server = HealthCheckServer(host="127.0.0.1", port=8081, bot_instance=mock_bot)
        
        assert server.host == "127.0.0.1"
        assert server.port == 8081
        assert server.bot_instance == mock_bot
        assert server.start_time > 0
        assert not server.is_ready

    def test_setup_routes(self):
        """Test route setup."""
        mock_bot = MagicMock()
        server = HealthCheckServer(bot_instance=mock_bot)
        
        # This should not raise an exception
        import asyncio
        async def test_setup():
            await server.setup_routes()
            assert server.app is not None
        
        # Run the async function
        asyncio.run(test_setup())

    def test_set_ready(self):
        """Test setting readiness status."""
        mock_bot = MagicMock()
        server = HealthCheckServer(bot_instance=mock_bot)
        
        assert not server.is_ready
        server.set_ready(True)
        assert server.is_ready
        server.set_ready(False)
        assert not server.is_ready


class TestHealthCheckManager:
    """Test health check manager."""

    def test_health_manager_creation(self):
        """Test health manager creation."""
        mock_bot = MagicMock()
        manager = HealthCheckManager(mock_bot)
        
        assert manager.bot == mock_bot
        assert manager.health_server is None
        assert manager._health_check_task is None


class TestDiscordConnectivity:
    """Test Discord connectivity check."""

    @pytest.mark.asyncio
    async def test_check_discord_connectivity_invalid_token(self):
        """Test Discord connectivity check with invalid token."""
        # Test with invalid token (should return False)
        result = await check_discord_connectivity("invalid_token")
        assert result is False


class TestCreateHealthcheckCommand:
    """Test health check command creation."""

    def test_create_healthcheck_command_default(self):
        """Test creating health check command with defaults."""
        command = create_healthcheck_command()
        
        assert "curl -f http://0.0.0.0:8080/health || exit 1" in command

    def test_create_healthcheck_command_custom(self):
        """Test creating health check command with custom host/port."""
        command = create_healthcheck_command("127.0.0.1", 9090)
        
        assert "curl -f http://127.0.0.1:9090/health || exit 1" in command