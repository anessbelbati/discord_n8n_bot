"""
Configuration Management Module
Handles loading and validating all environment variables and configuration.
"""

import ipaddress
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
        self.ADMIN_ROLE_IDS = set()
        for role in admin_roles:
            role = role.strip()
            if role:
                try:
                    self.ADMIN_ROLE_IDS.add(int(role))
                except ValueError:
                    logging.warning(
                        f"Invalid admin role ID (non-integer): {role}. Skipping."
                    )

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
        """Check if a URL points to localhost or private network using proper IP range checks."""
        try:
            parsed = urlparse(url)
            hostname = parsed.hostname

            if not hostname:
                return False

            # Localhost variants
            if hostname.lower() in ["localhost", "127.0.0.1", "::1"]:
                return True

            # Try to parse as IP address
            try:
                ip = ipaddress.ip_address(hostname)
                # Check against RFC1918 private ranges and loopback/link-local
                private_ranges = [
                    ipaddress.IPv4Network("10.0.0.0/8"),
                    ipaddress.IPv4Network("172.16.0.0/12"),
                    ipaddress.IPv4Network("192.168.0.0/16"),
                    ipaddress.IPv4Network("127.0.0.0/8"),
                    ipaddress.IPv4Network("169.254.0.0/16"),
                    ipaddress.IPv6Network("::1/128"),
                    ipaddress.IPv6Network("fc00::/7"),
                ]
                for network in private_ranges:
                    if ip in network:
                        return True
                return False
            except ValueError:
                # Not an IP address, check hostname patterns
                pass

            # Check for common private hostname patterns
            hostname_lower = hostname.lower()
            private_patterns = [
                ".local",
                ".localhost",
                "internal",
                "private",
                "dev.",
                "test.",
                "staging.",
            ]

            for pattern in private_patterns:
                if pattern in hostname_lower:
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
            f"  ALLOW_LOCAL_WEBHOOKS={self.ALLOW_LOCAL_WEBHOOKS},\n"
            f"  ADMIN_ROLES={len(self.ADMIN_ROLE_IDS)} roles,\n"
            f"  ALLOWED_GUILDS={len(self.ALLOWED_GUILD_IDS)} guilds\n"
            f")"
        )
