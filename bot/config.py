"""
Configuration Management Module
Handles loading and validating all environment variables and configuration.
"""

import logging
import os
from typing import Optional
from urllib.parse import urlparse


class BotConfig:
    """
    Centralized configuration management with validation.
    """

    def __init__(self):
        self._load_config()
        self._validate_config()

    def _load_config(self):
        """Load all environment variables."""
        # Required configuration
        self.BOT_TOKEN = os.getenv("BOT_TOKEN")
        self.N8N_BASE_URL = os.getenv("N8N_BASE_URL")

        # Optional configuration with defaults
        self.COMMAND_PREFIX = os.getenv("COMMAND_PREFIX", "!")
        self.LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
        self.MAX_COMMANDS_PER_USER = int(os.getenv("MAX_COMMANDS_PER_USER", "10"))
        self.WEBHOOK_TIMEOUT = int(os.getenv("WEBHOOK_TIMEOUT", "30"))
        self.BOT_OWNER_ID = self._parse_int_env("BOT_OWNER_ID")

        # Security configuration
        admin_roles = os.getenv("ADMIN_ROLE_IDS", "").split(",")
        self.ADMIN_ROLE_IDS = {
            int(role.strip()) for role in admin_roles if role.strip()
        }

        allowed_guilds = os.getenv("ALLOWED_GUILD_IDS", "").split(",")
        self.ALLOWED_GUILD_IDS = {
            int(guild.strip()) for guild in allowed_guilds if guild.strip()
        }

        self.ALLOW_LOCAL_WEBHOOKS = (
            os.getenv("ALLOW_LOCAL_WEBHOOKS", "false").lower() == "true"
        )

        # Feature flags
        self.ENABLE_FILE_UPLOADS = (
            os.getenv("ENABLE_FILE_UPLOADS", "true").lower() == "true"
        )
        self.ENABLE_AUDIT_LOG = os.getenv("ENABLE_AUDIT_LOG", "true").lower() == "true"

        # Backup configuration
        self.BACKUP_RETENTION_DAYS = int(os.getenv("BACKUP_RETENTION_DAYS", "30"))
        self.AUTO_BACKUP_ENABLED = (
            os.getenv("AUTO_BACKUP_ENABLED", "true").lower() == "true"
        )

        # Rate limiting
        self.RATE_LIMIT_COMMANDS_PER_HOUR = int(
            os.getenv("RATE_LIMIT_COMMANDS_PER_HOUR", "50")
        )
        self.RATE_LIMIT_COMMAND_CREATION_PER_DAY = int(
            os.getenv("RATE_LIMIT_COMMAND_CREATION_PER_DAY", "5")
        )

        # File upload limits
        self.MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "10"))

    def _validate_config(self):
        """Validate all configuration values."""
        errors = []

        # Required fields
        if not self.BOT_TOKEN:
            errors.append("BOT_TOKEN is required")

        if not self.N8N_BASE_URL:
            errors.append("N8N_BASE_URL is required")

        # URL validation
        if self.N8N_BASE_URL and not self._is_valid_url(self.N8N_BASE_URL):
            errors.append("N8N_BASE_URL must be a valid URL")

        # Log level validation
        valid_log_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if self.LOG_LEVEL not in valid_log_levels:
            errors.append(f"LOG_LEVEL must be one of: {', '.join(valid_log_levels)}")

        # Numeric validation
        if self.MAX_COMMANDS_PER_USER <= 0:
            errors.append("MAX_COMMANDS_PER_USER must be greater than 0")

        if self.WEBHOOK_TIMEOUT <= 0:
            errors.append("WEBHOOK_TIMEOUT must be greater than 0")

        # File upload limits validation
        if self.MAX_FILE_SIZE_MB <= 0:
            errors.append("MAX_FILE_SIZE_MB must be greater than 0")

        if (
            self.MAX_FILE_SIZE_MB > 100
        ):  # Discord's limit is 25MB, set a reasonable upper bound
            errors.append("MAX_FILE_SIZE_MB cannot exceed 100")

        # Security validation
        if not self.ALLOW_LOCAL_WEBHOOKS and self._is_local_url(self.N8N_BASE_URL):
            errors.append("Local webhooks not allowed in production mode")

        if errors:
            error_msg = "Configuration validation failed:\n" + "\n".join(
                f"- {error}" for error in errors
            )
            logging.critical(error_msg)
            raise ValueError(error_msg)

    @staticmethod
    def _parse_int_env(key: str, default: Optional[int] = None) -> Optional[int]:
        """Parse an integer environment variable."""
        value = os.getenv(key)
        if not value:
            return default

        try:
            return int(value)
        except ValueError:
            logging.warning(f"Invalid integer value for {key}: {value}")
            return default

    @staticmethod
    def _is_valid_url(url: str) -> bool:
        """Check if a URL is valid."""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False

    @staticmethod
    def _is_local_url(url: str) -> bool:
        """Check if a URL points to localhost or private network."""
        try:
            parsed = urlparse(url)
            hostname = parsed.hostname

            if not hostname:
                return False

            # Localhost variants
            if hostname in ["localhost", "127.0.0.1", "::1"]:
                return True

            # Private IP ranges
            if hostname.startswith(("10.", "192.168.", "172.")):
                return True

            return False
        except Exception:
            return True  # Assume local if we can't parse

    def is_guild_allowed(self, guild_id: int) -> bool:
        """Check if the bot is allowed to run in a specific guild."""
        if not self.ALLOWED_GUILD_IDS:
            return True  # No restriction

        return guild_id in self.ALLOWED_GUILD_IDS

    def is_admin_role(self, role_id: int) -> bool:
        """Check if a role ID is in the admin roles list."""
        return role_id in self.ADMIN_ROLE_IDS

    def get_n8n_webhook_url(self, endpoint: str) -> str:
        """Construct a full n8n webhook URL."""
        base_url = self.N8N_BASE_URL.rstrip("/")
        endpoint = endpoint.lstrip("/")
        return f"{base_url}/{endpoint}"

    def __str__(self) -> str:
        """String representation of configuration (without sensitive data)."""
        return (
            f"BotConfig(\n"
            f"  N8N_BASE_URL={self.N8N_BASE_URL},\n"
            f"  COMMAND_PREFIX={self.COMMAND_PREFIX},\n"
            f"  LOG_LEVEL={self.LOG_LEVEL},\n"
            f"  MAX_COMMANDS_PER_USER={self.MAX_COMMANDS_PER_USER},\n"
            f"  WEBHOOK_TIMEOUT={self.WEBHOOK_TIMEOUT},\n"
            f"  MAX_FILE_SIZE_MB={self.MAX_FILE_SIZE_MB},\n"
            f"  ALLOW_LOCAL_WEBHOOKS={self.ALLOW_LOCAL_WEBHOOKS},\n"
            f"  ADMIN_ROLES={len(self.ADMIN_ROLE_IDS)} roles,\n"
            f"  ALLOWED_GUILDS={len(self.ALLOWED_GUILD_IDS)} guilds\n"
            f")"
        )
