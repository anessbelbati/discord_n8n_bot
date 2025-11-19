"""
Unit tests for bot.validators module
"""

import ipaddress

import pytest

from bot.validators import InputValidator, ValidationError


class TestInputValidator:
    """Test cases for InputValidator class."""

    # =========================================================================
    # Command Name Validation Tests
    # =========================================================================

    def test_validate_command_name_valid(self):
        """Test valid command names."""
        assert InputValidator.validate_command_name("weather") == "weather"
        assert InputValidator.validate_command_name("get_data") == "get_data"
        assert InputValidator.validate_command_name("cmd-123") == "cmd-123"
        assert InputValidator.validate_command_name("MyCommand") == "mycommand"

    def test_validate_command_name_empty(self):
        """Test empty command name raises error."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_command_name("")
        assert "cannot be empty" in str(exc.value.message)

    def test_validate_command_name_too_short(self):
        """Test command name too short."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_command_name("a")
        assert "at least 2 characters" in str(exc.value.message)

    def test_validate_command_name_too_long(self):
        """Test command name too long."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_command_name("a" * 33)
        assert "cannot exceed 32 characters" in str(exc.value.message)

    def test_validate_command_name_invalid_start(self):
        """Test command name starting with number or special char."""
        with pytest.raises(ValidationError):
            InputValidator.validate_command_name("123cmd")

        with pytest.raises(ValidationError):
            InputValidator.validate_command_name("_command")

    def test_validate_command_name_invalid_characters(self):
        """Test command name with invalid characters."""
        with pytest.raises(ValidationError):
            InputValidator.validate_command_name("cmd@test")

        with pytest.raises(ValidationError):
            InputValidator.validate_command_name("cmd test")

        with pytest.raises(ValidationError):
            InputValidator.validate_command_name("cmd.test")

    def test_validate_command_name_reserved(self):
        """Test reserved command names."""
        reserved = ["help", "ping", "admin", "config"]
        for name in reserved:
            with pytest.raises(ValidationError) as exc:
                InputValidator.validate_command_name(name)
            assert "reserved" in str(exc.value.message).lower()

    # =========================================================================
    # Webhook URL Validation Tests
    # =========================================================================

    def test_validate_webhook_url_valid_https(self):
        """Test valid HTTPS URL."""
        url = "https://n8n.example.com/webhook/test"
        result = InputValidator.validate_webhook_url(url, allow_local=False)
        assert result == url

    def test_validate_webhook_url_http_production(self):
        """Test HTTP URL rejected in production."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_webhook_url(
                "http://n8n.example.com/webhook/test", allow_local=False
            )
        assert "HTTPS is required" in str(exc.value.message)

    def test_validate_webhook_url_http_allowed_dev(self):
        """Test HTTP URL allowed in development."""
        url = "http://localhost:5678/webhook/test"
        result = InputValidator.validate_webhook_url(url, allow_local=True)
        assert result == url

    def test_validate_webhook_url_empty(self):
        """Test empty URL raises error."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_webhook_url("")
        assert "cannot be empty" in str(exc.value.message)

    def test_validate_webhook_url_invalid_scheme(self):
        """Test invalid URL scheme."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_webhook_url("ftp://example.com")
        assert "HTTP or HTTPS" in str(exc.value.message)

    def test_validate_webhook_url_localhost_blocked(self):
        """Test localhost blocked in production."""
        localhost_urls = [
            ("https://localhost/webhook", "Private IP"),
            ("https://127.0.0.1/webhook", "Private IP"),
            ("https://[::1]/webhook", "Private IP"),  # IPv6 needs brackets in URL
        ]

        for url, expected_msg in localhost_urls:
            with pytest.raises(ValidationError) as exc:
                InputValidator.validate_webhook_url(url, allow_local=False)
            # Accept either the specific error message or generic URL error
            assert (
                expected_msg in str(exc.value.message)
                or "not allowed" in str(exc.value.message)
                or "valid hostname" in str(exc.value.message)
            )

    def test_validate_webhook_url_private_ips_blocked(self):
        """Test private IP addresses blocked."""
        private_urls = [
            "https://192.168.1.1/webhook",
            "https://10.0.0.1/webhook",
            "https://172.16.0.1/webhook",
        ]

        for url in private_urls:
            with pytest.raises(ValidationError) as exc:
                InputValidator.validate_webhook_url(url, allow_local=False)
            assert "Private IP" in str(exc.value.message) or "not allowed" in str(
                exc.value.message
            )

    def test_validate_webhook_url_dangerous_ports(self):
        """Test dangerous ports blocked."""
        dangerous_ports = [22, 3306, 5432, 6379, 27017]

        for port in dangerous_ports:
            url = f"https://example.com:{port}/webhook"
            with pytest.raises(ValidationError) as exc:
                InputValidator.validate_webhook_url(url)
            assert "Port is not allowed" in str(exc.value.message)

    # =========================================================================
    # Parameter Validation Tests
    # =========================================================================

    def test_validate_parameters_valid(self):
        """Test valid parameter names."""
        params = ["location", "user_name", "count"]
        result = InputValidator.validate_parameters(params)
        assert result == params

    def test_validate_parameters_empty_list(self):
        """Test empty parameter list."""
        result = InputValidator.validate_parameters([])
        assert result == []

    def test_validate_parameters_skip_empty(self):
        """Test empty strings are skipped."""
        params = ["location", "", "count"]
        result = InputValidator.validate_parameters(params)
        assert result == ["location", "count"]

    def test_validate_parameters_too_long(self):
        """Test parameter name too long."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_parameters(["a" * 21])
        assert "too long" in str(exc.value.message)

    def test_validate_parameters_invalid_start(self):
        """Test parameter starting with number."""
        with pytest.raises(ValidationError):
            InputValidator.validate_parameters(["123param"])

    def test_validate_parameters_invalid_characters(self):
        """Test parameter with invalid characters."""
        with pytest.raises(ValidationError):
            InputValidator.validate_parameters(["param-name"])

    def test_validate_parameters_reserved(self):
        """Test reserved parameter names."""
        reserved = ["user", "user_id", "channel_id", "command", "guild_id"]

        for param in reserved:
            with pytest.raises(ValidationError) as exc:
                InputValidator.validate_parameters([param])
            assert "reserved" in str(exc.value.message).lower()

    def test_validate_parameters_duplicates(self):
        """Test duplicate parameter names."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_parameters(["location", "count", "location"])
        assert "Duplicate" in str(exc.value.message)

    # =========================================================================
    # Private IP Detection Tests
    # =========================================================================

    def test_is_private_ip_ipv4(self):
        """Test private IPv4 detection."""
        private_ips = [
            "10.0.0.1",
            "192.168.1.1",
            "172.16.0.1",
            "127.0.0.1",
            "169.254.1.1",
        ]

        for ip_str in private_ips:
            ip = ipaddress.ip_address(ip_str)
            assert InputValidator._is_private_ip(ip) is True

    def test_is_private_ip_public(self):
        """Test public IP not flagged as private."""
        public_ips = ["8.8.8.8", "1.1.1.1", "208.67.222.222"]

        for ip_str in public_ips:
            ip = ipaddress.ip_address(ip_str)
            assert InputValidator._is_private_ip(ip) is False

    def test_is_private_hostname_localhost_variants(self):
        """Test localhost variant detection."""
        localhost_variants = ["localhost", "127.0.0.1", "::1"]

        for hostname in localhost_variants:
            assert InputValidator._is_private_hostname(hostname) is True

    # =========================================================================
    # Sanitize Filename Tests
    # =========================================================================

    def test_sanitize_filename_normal(self):
        """Test normal filename unchanged."""
        assert InputValidator.sanitize_filename("document.pdf") == "document.pdf"

    def test_sanitize_filename_remove_path_separators(self):
        """Test path separators removed."""
        assert (
            InputValidator.sanitize_filename("../../etc/passwd") == "_.._.._etc_passwd"
        )
        assert (
            InputValidator.sanitize_filename("path/to/file.txt") == "path_to_file.txt"
        )

    def test_sanitize_filename_remove_dangerous_chars(self):
        """Test dangerous characters removed."""
        assert InputValidator.sanitize_filename('file<>:"|?*.txt') == "file.txt"

    def test_sanitize_filename_leading_dot(self):
        """Test leading dot handled."""
        result = InputValidator.sanitize_filename(".hidden")
        assert result.startswith("_")

    def test_sanitize_filename_length_limit(self):
        """Test filename length limited."""
        long_name = "a" * 150 + ".txt"
        result = InputValidator.sanitize_filename(long_name)
        assert len(result) <= 100
        assert result.endswith(".txt")

    # =========================================================================
    # Description Validation Tests
    # =========================================================================

    def test_validate_description_valid(self):
        """Test valid description."""
        desc = "This is a test command"
        assert InputValidator.validate_description(desc) == desc

    def test_validate_description_empty(self):
        """Test empty description returns default."""
        result = InputValidator.validate_description("")
        assert result == "No description provided"

    def test_validate_description_too_long(self):
        """Test description too long."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_description("a" * 201)
        assert "cannot exceed 200 characters" in str(exc.value.message)

    def test_validate_description_invalid_chars(self):
        """Test description with invalid characters."""
        with pytest.raises(ValidationError):
            InputValidator.validate_description("Test <script>alert()</script>")

    # =========================================================================
    # Timeout Validation Tests
    # =========================================================================

    def test_validate_timeout_valid(self):
        """Test valid timeout."""
        assert InputValidator.validate_timeout("30") == 30

    def test_validate_timeout_invalid_format(self):
        """Test invalid timeout format."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_timeout("abc")
        assert "must be a number" in str(exc.value.message)

    def test_validate_timeout_too_small(self):
        """Test timeout too small."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_timeout("0")
        assert "at least 1 second" in str(exc.value.message)

    def test_validate_timeout_too_large(self):
        """Test timeout too large."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_timeout("301")
        assert "cannot exceed 300 seconds" in str(exc.value.message)

    # =========================================================================
    # HTTPS URL Validation Tests
    # =========================================================================

    def test_validate_https_url_valid(self):
        """Test valid HTTPS URLs."""
        assert (
            InputValidator.validate_https_url("https://example.com/file.txt")
            == "https://example.com/file.txt"
        )
        assert (
            InputValidator.validate_https_url("https://cdn.example.org/data.json")
            == "https://cdn.example.org/data.json"
        )
        assert (
            InputValidator.validate_https_url("https://api.service.com:8443/endpoint")
            == "https://api.service.com:8443/endpoint"
        )

    def test_validate_https_url_empty(self):
        """Test empty URL raises error."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_https_url("")
        assert "cannot be empty" in str(exc.value.message)

    def test_validate_https_url_http_only(self):
        """Test HTTP URLs are rejected."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_https_url("http://example.com/file.txt")
        assert "Only HTTPS URLs are allowed" in str(exc.value.message)

    def test_validate_https_url_localhost_blocked(self):
        """Test localhost URLs are blocked."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_https_url("https://localhost/file.txt")
        assert "Private IP addresses and localhost are not allowed" in str(
            exc.value.message
        )

    def test_validate_https_url_private_ip_blocked(self):
        """Test private IP URLs are blocked."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_https_url("https://192.168.1.100/file.txt")
        assert "Private IP addresses and localhost are not allowed" in str(
            exc.value.message
        )

        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_https_url("https://10.0.0.50/file.txt")
        assert "Private IP addresses and localhost are not allowed" in str(
            exc.value.message
        )

    def test_validate_https_url_invalid_port(self):
        """Test invalid ports are blocked."""
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_https_url("https://example.com:8080/file.txt")
        assert "Only ports 443 and 8443 are allowed" in str(exc.value.message)

    def test_validate_https_url_with_allowed_domains(self):
        """Test URL validation with allowed domains."""
        allowed_domains = ["example.com", "*.trusted.org"]

        # Valid domains
        assert (
            InputValidator.validate_https_url(
                "https://example.com/file.txt", allowed_domains
            )
            == "https://example.com/file.txt"
        )
        assert (
            InputValidator.validate_https_url(
                "https://api.trusted.org/file.txt", allowed_domains
            )
            == "https://api.trusted.org/file.txt"
        )

        # Invalid domain
        with pytest.raises(ValidationError) as exc:
            InputValidator.validate_https_url(
                "https://malicious.com/file.txt", allowed_domains
            )
        assert "not in the allowed domains list" in str(exc.value.message)

    def test_matches_domain_pattern(self):
        """Test domain pattern matching."""
        # Exact match
        assert InputValidator._matches_domain_pattern("example.com", "example.com")

        # Wildcard patterns
        assert InputValidator._matches_domain_pattern(
            "api.example.com", "*.example.com"
        )
        assert InputValidator._matches_domain_pattern("sub.domain.org", "*.domain.org")

        # Subdomain patterns
        assert InputValidator._matches_domain_pattern("example.com", ".example.com")
        assert InputValidator._matches_domain_pattern("sub.example.com", ".example.com")

        # Non-matches
        assert not InputValidator._matches_domain_pattern("evil.com", "example.com")
        assert not InputValidator._matches_domain_pattern(
            "api.evil.com", "*.example.com"
        )
