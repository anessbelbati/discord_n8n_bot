"""
Unit tests for bot.config module
"""

import os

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

    def test_config_enable_file_uploads_default(self, mock_env):
        """Test that ENABLE_FILE_UPLOADS defaults to true."""
        config = BotConfig()
        assert config.ENABLE_FILE_UPLOADS is True

    def test_config_enable_file_uploads_disabled(self, mock_env, monkeypatch):
        """Test that ENABLE_FILE_UPLOADS can be disabled."""
        monkeypatch.setenv("ENABLE_FILE_UPLOADS", "false")
        config = BotConfig()
        assert config.ENABLE_FILE_UPLOADS is False

    def test_config_enable_audit_log_default(self, mock_env):
        """Test that ENABLE_AUDIT_LOG defaults to true."""
        config = BotConfig()
        assert config.ENABLE_AUDIT_LOG is True

    def test_config_enable_audit_log_disabled(self, mock_env, monkeypatch):
        """Test that ENABLE_AUDIT_LOG can be disabled."""
        monkeypatch.setenv("ENABLE_AUDIT_LOG", "false")
        config = BotConfig()
        assert config.ENABLE_AUDIT_LOG is False

    def test_config_auto_backup_enabled_default(self, mock_env):
        """Test that AUTO_BACKUP_ENABLED defaults to true."""
        config = BotConfig()
        assert config.AUTO_BACKUP_ENABLED is True

    def test_config_auto_backup_disabled(self, mock_env, monkeypatch):
        """Test that AUTO_BACKUP_ENABLED can be disabled."""
        monkeypatch.setenv("AUTO_BACKUP_ENABLED", "false")
        config = BotConfig()
        assert config.AUTO_BACKUP_ENABLED is False

    def test_config_rate_limit_commands_per_hour_default(self, mock_env):
        """Test that RATE_LIMIT_COMMANDS_PER_HOUR has default value."""
        config = BotConfig()
        assert config.RATE_LIMIT_COMMANDS_PER_HOUR == 50

    def test_config_rate_limit_commands_per_hour_custom(self, mock_env, monkeypatch):
        """Test that RATE_LIMIT_COMMANDS_PER_HOUR can be customized."""
        monkeypatch.setenv("RATE_LIMIT_COMMANDS_PER_HOUR", "100")
        config = BotConfig()
        assert config.RATE_LIMIT_COMMANDS_PER_HOUR == 100
