"""
Unit tests for bot.config module
"""

import pytest

from bot.config import BotConfig


class TestBotConfig:
    """Test cases for BotConfig class."""

    def test_config_loads_required_vars(self, mock_env):
        """Test configuration loads required environment variables."""
        config = BotConfig()

        assert config.BOT_TOKEN == "test_token_123456789"
        assert config.N8N_BASE_URL == "https://n8n.example.com"

    def test_config_loads_optional_vars_with_defaults(self, mock_env):
        """Test configuration loads optional vars with defaults."""
        config = BotConfig()

        assert config.COMMAND_PREFIX == "!"
        assert config.LOG_LEVEL == "DEBUG"
        assert config.MAX_COMMANDS_PER_USER == 10
        assert config.WEBHOOK_TIMEOUT == 30

    def test_config_missing_bot_token_raises_error(self, monkeypatch):
        """Test missing BOT_TOKEN raises ValueError."""
        monkeypatch.setenv("N8N_BASE_URL", "https://n8n.example.com")
        monkeypatch.delenv("BOT_TOKEN", raising=False)

        with pytest.raises(ValueError) as exc:
            BotConfig()
        assert "BOT_TOKEN is required" in str(exc.value)

    def test_config_missing_n8n_url_raises_error(self, monkeypatch):
        """Test missing N8N_BASE_URL raises ValueError."""
        monkeypatch.setenv("BOT_TOKEN", "test_token")
        monkeypatch.delenv("N8N_BASE_URL", raising=False)

        with pytest.raises(ValueError) as exc:
            BotConfig()
        assert "N8N_BASE_URL is required" in str(exc.value)

    def test_config_invalid_log_level_raises_error(self, mock_env, monkeypatch):
        """Test invalid log level raises ValueError."""
        monkeypatch.setenv("LOG_LEVEL", "INVALID")

        with pytest.raises(ValueError) as exc:
            BotConfig()
        assert "LOG_LEVEL must be one of" in str(exc.value)

    def test_config_parses_admin_roles(self, mock_env, monkeypatch):
        """Test admin role IDs are parsed correctly."""
        monkeypatch.setenv("ADMIN_ROLE_IDS", "123456,789012,345678")

        config = BotConfig()
        assert config.ADMIN_ROLE_IDS == {123456, 789012, 345678}

    def test_config_handles_empty_admin_roles(self, mock_env, monkeypatch):
        """Test empty admin roles handled correctly."""
        monkeypatch.setenv("ADMIN_ROLE_IDS", "")

        config = BotConfig()
        assert config.ADMIN_ROLE_IDS == set()

    def test_config_parses_allowed_guilds(self, mock_env, monkeypatch):
        """Test allowed guild IDs are parsed correctly."""
        monkeypatch.setenv("ALLOWED_GUILD_IDS", "111,222,333")

        config = BotConfig()
        assert config.ALLOWED_GUILD_IDS == {111, 222, 333}

    def test_config_security_flags(self, mock_env):
        """Test security flags parsed correctly."""
        config = BotConfig()

        assert config.ALLOW_LOCAL_WEBHOOKS is True
        assert config.ENABLE_FILE_UPLOADS is True

    def test_config_get_n8n_webhook_url(self, mock_env):
        """Test n8n webhook URL construction."""
        config = BotConfig()

        url = config.get_n8n_webhook_url("webhook/test")
        assert url == "https://n8n.example.com/webhook/test"

        # Test with leading slash
        url = config.get_n8n_webhook_url("/webhook/test")
        assert url == "https://n8n.example.com/webhook/test"

    def test_config_is_guild_allowed_no_restriction(self, mock_env):
        """Test guild allowed when no restriction."""
        config = BotConfig()

        assert config.is_guild_allowed(12345) is True
        assert config.is_guild_allowed(67890) is True

    def test_config_is_guild_allowed_with_restriction(self, mock_env, monkeypatch):
        """Test guild allowed with restriction."""
        monkeypatch.setenv("ALLOWED_GUILD_IDS", "111,222")
        config = BotConfig()

        assert config.is_guild_allowed(111) is True
        assert config.is_guild_allowed(222) is True
        assert config.is_guild_allowed(333) is False

    def test_config_is_admin_role(self, mock_env, monkeypatch):
        """Test admin role check."""
        monkeypatch.setenv("ADMIN_ROLE_IDS", "123,456")
        config = BotConfig()

        assert config.is_admin_role(123) is True
        assert config.is_admin_role(456) is True
        assert config.is_admin_role(789) is False

    def test_config_negative_values_rejected(self, mock_env, monkeypatch):
        """Test negative values for numeric configs rejected."""
        monkeypatch.setenv("MAX_COMMANDS_PER_USER", "-1")

        with pytest.raises(ValueError) as exc:
            BotConfig()
        assert "must be greater than 0" in str(exc.value)

    def test_config_webhook_timeout_negative_rejected(self, mock_env, monkeypatch):
        """Test negative webhook timeout rejected."""
        monkeypatch.setenv("WEBHOOK_TIMEOUT", "-5")

        with pytest.raises(ValueError) as exc:
            BotConfig()
        assert "must be greater than 0" in str(exc.value)

    def test_config_str_representation(self, mock_env):
        """Test string representation doesn't leak sensitive data."""
        config = BotConfig()
        config_str = str(config)

        # Should not contain bot token
        assert "test_token" not in config_str

        # Should contain non-sensitive info
        assert "N8N_BASE_URL" in config_str
        assert "COMMAND_PREFIX" in config_str

    def test_config_admin_roles_with_invalid_entries(self, mock_env, monkeypatch):
        """Test invalid admin role IDs are skipped with warning."""
        monkeypatch.setenv("ADMIN_ROLE_IDS", "123,invalid,456,notanumber")

        config = BotConfig()
        # Should only contain valid IDs
        assert config.ADMIN_ROLE_IDS == {123, 456}

    def test_config_is_local_url_public_172_ranges(self, mock_env):
        """Test public 172.x addresses are not flagged as local."""
        config = BotConfig()

        # Public 172.x addresses should NOT be local
        public_urls = [
            "https://172.0.0.1/webhook",
            "https://172.15.255.255/webhook",
            "https://172.32.0.0/webhook",
            "https://172.255.255.255/webhook",
        ]

        for url in public_urls:
            assert config._is_local_url(url) is False, f"{url} should not be local"

    def test_config_is_local_url_private_172_ranges(self, mock_env):
        """Test RFC1918 172.16.0.0/12 range is flagged as local."""
        config = BotConfig()

        # Private 172.16.0.0/12 should be local
        private_urls = [
            "https://172.16.0.0/webhook",
            "https://172.16.0.1/webhook",
            "https://172.20.0.0/webhook",
            "https://172.31.255.255/webhook",
        ]

        for url in private_urls:
            assert config._is_local_url(url) is True, f"{url} should be local"

    def test_config_is_local_url_other_ranges(self, mock_env):
        """Test other RFC1918 ranges are correctly identified."""
        config = BotConfig()

        # Private ranges
        assert config._is_local_url("https://10.0.0.1/webhook") is True
        assert config._is_local_url("https://192.168.1.1/webhook") is True
        assert config._is_local_url("https://127.0.0.1/webhook") is True

        # Public addresses
        assert config._is_local_url("https://8.8.8.8/webhook") is False
        assert config._is_local_url("https://1.1.1.1/webhook") is False
