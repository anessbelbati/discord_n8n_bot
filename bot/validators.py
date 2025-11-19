"""
Input Validation Module
Comprehensive validation for all user inputs to ensure security and prevent attacks.
"""

import ipaddress
import os
import re
from typing import List, Optional
from urllib.parse import urlparse


class ValidationError(Exception):
    """Custom exception for validation errors."""

    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(self.message)


class InputValidator:
    """
    Comprehensive input validation for security and data integrity.
    """

    # Reserved command names that cannot be used
    RESERVED_COMMANDS = {
        "help",
        "ping",
        "reload",
        "restart",
        "shutdown",
        "exit",
        "addcommand",
        "removecommand",
        "editcommand",
        "listcommands",
        "admin",
        "config",
        "debug",
        "test",
        "status",
        "info",
    }

    # Allowed characters in command names
    COMMAND_NAME_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]*$")

    # Parameter name pattern
    PARAM_NAME_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*$")

    # Private IP ranges for SSRF protection
    PRIVATE_IP_RANGES = [
        ipaddress.IPv4Network("10.0.0.0/8"),
        ipaddress.IPv4Network("172.16.0.0/12"),
        ipaddress.IPv4Network("192.168.0.0/16"),
        ipaddress.IPv4Network("127.0.0.0/8"),
        ipaddress.IPv4Network("169.254.0.0/16"),
        ipaddress.IPv6Network("::1/128"),
        ipaddress.IPv6Network("fc00::/7"),
    ]

    @classmethod
    def validate_command_name(cls, name: str) -> str:
        """
        Validate a command name according to security rules.

        Args:
            name: Command name to validate

        Returns:
            Normalized command name

        Raises:
            ValidationError: If command name is invalid
        """
        if not name:
            raise ValidationError("Command name cannot be empty", "name")

        # Normalize name
        name = name.strip().lower()

        # Length validation
        if len(name) < 2:
            raise ValidationError(
                "Command name must be at least 2 characters long", "name"
            )

        if len(name) > 32:
            raise ValidationError("Command name cannot exceed 32 characters", "name")

        # Pattern validation
        if not cls.COMMAND_NAME_PATTERN.match(name):
            raise ValidationError(
                "Command name must start with a letter and contain only letters, numbers, underscores, and dashes",
                "name",
            )

        # Reserved names
        if name in cls.RESERVED_COMMANDS:
            raise ValidationError(f"'{name}' is a reserved command name", "name")

        return name

    @classmethod
    def validate_webhook_url(cls, url: str, allow_local: bool = False) -> str:
        """
        Validate a webhook URL for security (SSRF prevention).

        Args:
            url: Webhook URL to validate
            allow_local: Whether to allow localhost/private URLs

        Returns:
            Normalized URL

        Raises:
            ValidationError: If URL is invalid or insecure
        """
        if not url:
            raise ValidationError("Webhook URL cannot be empty", "url")

        url = url.strip()

        try:
            parsed = urlparse(url)

            # Scheme validation
            if parsed.scheme not in ["http", "https"]:
                raise ValidationError("URL must use HTTP or HTTPS protocol", "url")

            # HTTPS requirement in production
            if not allow_local and parsed.scheme != "https":
                raise ValidationError("HTTPS is required for webhook URLs", "url")

            # Hostname validation
            if not parsed.hostname:
                raise ValidationError("URL must have a valid hostname", "url")

            # SSRF protection
            if not allow_local and cls._is_private_hostname(parsed.hostname):
                raise ValidationError(
                    "Private IP addresses and localhost are not allowed for security reasons",
                    "url",
                )

            # Port validation (avoid common internal ports)
            if parsed.port and parsed.port in [22, 3306, 5432, 6379, 27017]:
                raise ValidationError("Port is not allowed for security reasons", "url")

            return url

        except Exception as e:
            if isinstance(e, ValidationError):
                raise
            raise ValidationError("Invalid URL format", "url")

    @classmethod
    def validate_https_url(
        cls, url: str, allowed_domains: Optional[List[str]] = None
    ) -> str:
        """
        Validate an HTTPS URL for file uploads with strict security requirements.

        Args:
            url: URL to validate
            allowed_domains: Optional list of allowed domain patterns

        Returns:
            Normalized URL

        Raises:
            ValidationError: If URL is invalid or insecure
        """
        if not url:
            raise ValidationError("URL cannot be empty", "url")

        url = url.strip()

        try:
            parsed = urlparse(url)

            # Scheme validation - HTTPS only
            if parsed.scheme != "https":
                raise ValidationError(
                    "Only HTTPS URLs are allowed for file uploads", "url"
                )

            # Hostname validation
            if not parsed.hostname:
                raise ValidationError("URL must have a valid hostname", "url")

            # SSRF protection - always enforce for file uploads
            if cls._is_private_hostname(parsed.hostname):
                raise ValidationError(
                    "Private IP addresses and localhost are not allowed for file uploads",
                    "url",
                )

            # Port validation - only allow standard HTTPS port and alternatives
            if parsed.port and parsed.port not in [443, 8443]:
                raise ValidationError(
                    "Only ports 443 and 8443 are allowed for HTTPS file URLs", "url"
                )

            # Domain validation if allowed domains are specified
            if allowed_domains:
                hostname = parsed.hostname.lower()
                if not any(
                    cls._matches_domain_pattern(hostname, pattern)
                    for pattern in allowed_domains
                ):
                    raise ValidationError(
                        f"URL domain '{hostname}' is not in the allowed domains list",
                        "url",
                    )

            return url

        except Exception as e:
            if isinstance(e, ValidationError):
                raise
            raise ValidationError("Invalid URL format", "url")

    @classmethod
    def validate_parameters(cls, params: List[str]) -> List[str]:
        """
        Validate parameter names for command creation.

        Args:
            params: List of parameter names

        Returns:
            Normalized parameter names

        Raises:
            ValidationError: If any parameter is invalid
        """
        if not params:
            return []

        validated_params = []

        for param in params:
            param = param.strip()

            if not param:
                continue  # Skip empty parameters

            # Length validation
            if len(param) < 1:
                raise ValidationError("Parameter name cannot be empty", "parameters")

            if len(param) > 20:
                raise ValidationError(
                    f"Parameter name '{param}' is too long (max 20 characters)",
                    "parameters",
                )

            # Pattern validation
            if not cls.PARAM_NAME_PATTERN.match(param):
                raise ValidationError(
                    f"Parameter '{param}' must start with a letter and contain only letters, numbers, and underscores",
                    "parameters",
                )

            # Reserved parameter names
            reserved_params = ["user", "user_id", "channel_id", "command", "guild_id"]
            if param in reserved_params:
                raise ValidationError(
                    f"'{param}' is a reserved parameter name", "parameters"
                )

            # Check for duplicates
            if param in validated_params:
                raise ValidationError(
                    f"Duplicate parameter name: '{param}'", "parameters"
                )

            validated_params.append(param)

        return validated_params

    @classmethod
    def validate_description(cls, description: str) -> str:
        """
        Validate command description.

        Args:
            description: Description to validate

        Returns:
            Normalized description

        Raises:
            ValidationError: If description is invalid
        """
        if not description:
            return "No description provided"

        description = description.strip()

        # Length validation
        if len(description) > 200:
            raise ValidationError(
                "Description cannot exceed 200 characters", "description"
            )

        # Basic content validation
        if any(char in description for char in ["<", ">", "|"]):
            raise ValidationError(
                "Description contains invalid characters", "description"
            )

        return description

    @classmethod
    def validate_timeout(cls, timeout: str) -> int:
        """
        Validate timeout value.

        Args:
            timeout: Timeout string in seconds

        Returns:
            Timeout as integer

        Raises:
            ValidationError: If timeout is invalid
        """
        try:
            timeout_int = int(timeout)
        except ValueError:
            raise ValidationError("Timeout must be a number", "timeout")

        if timeout_int < 1:
            raise ValidationError("Timeout must be at least 1 second", "timeout")

        if timeout_int > 300:  # 5 minutes max
            raise ValidationError("Timeout cannot exceed 300 seconds", "timeout")

        return timeout_int

    @classmethod
    def _is_private_hostname(cls, hostname: str) -> bool:
        """
        Check if a hostname resolves to a private IP address.

        Args:
            hostname: Hostname to check

        Returns:
            True if hostname is private, False otherwise
        """
        # Check for localhost variants
        if hostname.lower() in ["localhost", "127.0.0.1", "::1"]:
            return True

        # Check if it's an IP address
        try:
            ip = ipaddress.ip_address(hostname)
            return cls._is_private_ip(ip)
        except ValueError:
            pass  # Not an IP address, continue with hostname checking

        # Check for common private hostname patterns
        private_patterns = [
            r".*\.local$",
            r".*\.localhost$",
            r"internal.*",
            r"private.*",
            r"dev.*",
            r"test.*",
            r"staging.*",
        ]

        for pattern in private_patterns:
            if re.match(pattern, hostname.lower()):
                return True

        return False

    @classmethod
    def _is_private_ip(cls, ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
        """
        Check if an IP address is in private ranges.

        Args:
            ip: IP address to check

        Returns:
            True if IP is private, False otherwise
        """
        for network in cls.PRIVATE_IP_RANGES:
            if ip in network:
                return True
        return False

    @classmethod
    def _matches_domain_pattern(cls, hostname: str, pattern: str) -> bool:
        """
        Check if a hostname matches a domain pattern.

        Args:
            hostname: Hostname to check
            pattern: Domain pattern (can include wildcards)

        Returns:
            True if hostname matches pattern
        """
        hostname = hostname.lower()
        pattern = pattern.lower()

        # Exact match
        if hostname == pattern:
            return True

        # Wildcard pattern (*.example.com)
        if pattern.startswith("*."):
            domain = pattern[2:]  # Remove '*.'
            return hostname == domain or hostname.endswith("." + domain)

        # Regular pattern matching for subdomains
        if pattern.startswith("."):
            domain = pattern[1:]  # Remove leading '.'
            return hostname == domain or hostname.endswith("." + domain)

        return False

    @classmethod
    def validate_command_creation_request(
        cls, user_id: int, command_count: int, limit: int
    ) -> None:
        """
        Validate if a user can create more commands (rate limiting).

        Args:
            user_id: Discord user ID
            command_count: Current command count for user
            limit: Maximum allowed commands

        Raises:
            ValidationError: If user has exceeded limit
        """
        if command_count >= limit:
            raise ValidationError(
                f"You have reached the maximum limit of {limit} custom commands. "
                f"Use !removecommand to delete existing commands first.",
                "rate_limit",
            )

    @classmethod
    def sanitize_filename(cls, filename: str) -> str:
        """
        Sanitize a filename to prevent directory traversal.

        Args:
            filename: Original filename

        Returns:
            Sanitized filename
        """
        # Remove dangerous characters first
        filename = re.sub(r'[<>:"|?*]', "", filename)

        # Remove directory separators
        filename = filename.replace("/", "_").replace("\\", "_")

        # Ensure it doesn't start with a dot (after other replacements)
        if filename.startswith("."):
            filename = "_" + filename

        # Limit length
        if len(filename) > 100:
            name, ext = os.path.splitext(filename)
            filename = name[: 100 - len(ext)] + ext

        return filename
