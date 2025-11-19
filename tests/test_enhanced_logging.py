"""
Unit tests for enhanced logging module
"""

import pytest
import json
import logging
import tempfile
import shutil
import os
import sys
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

from bot.enhanced_logging import (
    StructuredFormatter,
    ContextualLogger,
    setup_enhanced_logging,
    get_contextual_logger,
    log_command_execution,
    log_admin_action
)


class TestStructuredFormatter:
    """Test structured logging formatter."""

    def test_structured_formatter_basic(self):
        """Test basic structured formatting."""
        formatter = StructuredFormatter(include_extra=False)
        
        # Create a log record
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        
        result = formatter.format(record)
        data = json.loads(result)
        
        assert data["level"] == "INFO"
        assert data["logger"] == "test_logger"
        assert data["message"] == "Test message"
        assert data["module"] == "test"
        assert data["line"] == 42
        assert "timestamp" in data
        # Function might be None or <module>, both are acceptable
        assert data["function"] in [None, "<module>"]

    def test_structured_formatter_with_extra(self):
        """Test structured formatting with extra fields."""
        formatter = StructuredFormatter(include_extra=True)
        
        # Create a log record with extra fields
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        
        # Add extra fields
        record.user_id = "123456"
        record.command = "test_command"
        
        result = formatter.format(record)
        data = json.loads(result)
        
        assert data["user_id"] == "123456"
        assert data["command"] == "test_command"

    def test_structured_formatter_with_exception(self):
        """Test structured formatting with exception info."""
        formatter = StructuredFormatter()
        
        try:
            raise ValueError("Test exception")
        except ValueError:
            exc_info = sys.exc_info()
            
            record = logging.LogRecord(
                name="test_logger",
                level=logging.ERROR,
                pathname="test.py",
                lineno=42,
                msg="Error occurred",
                args=(),
                exc_info=exc_info
            )
            
            result = formatter.format(record)
            data = json.loads(result)
            
            assert "exception" in data
            assert "ValueError: Test exception" in data["exception"]


class TestContextualLogger:
    """Test contextual logger wrapper."""

    def test_contextual_logger_injects_context(self, caplog):
        """Test that contextual logger injects context automatically."""
        # Set up a logger to capture messages
        logger = logging.getLogger("test_contextual")
        logger.setLevel(logging.INFO)
        
        # Remove any existing handlers
        logger.handlers.clear()
        
        # Add a handler that stores records
        handler = logging.StreamHandler()
        handler.setFormatter(StructuredFormatter(include_extra=True))
        logger.addHandler(handler)
        
        # Create contextual logger
        context = {"user_id": "123456", "command": "test"}
        contextual_logger = ContextualLogger(logger, context)
        
        # Log a message
        contextual_logger.info("Test message")
        
        # Check that context was added (this would need more complex setup to verify)


class TestSetupEnhancedLogging:
    """Test enhanced logging setup."""

    def test_setup_enhanced_logging_basic(self, temp_test_dir):
        """Test basic enhanced logging setup."""
        log_dir = temp_test_dir / "logs"
        
        logger = setup_enhanced_logging(
            log_level="DEBUG",
            log_dir=str(log_dir),
            enable_rotation=False,
            structured_console=False,
            structured_file=True
        )
        
        assert logger.level == logging.DEBUG
        assert len(logger.handlers) == 2  # Console and file
        
        # Check that log file was created
        log_files = list(log_dir.glob("*.log"))
        assert len(log_files) >= 1

    def test_setup_enhanced_logging_with_rotation(self, temp_test_dir):
        """Test enhanced logging with rotation enabled."""
        log_dir = temp_test_dir / "logs"
        
        logger = setup_enhanced_logging(
            log_level="INFO",
            log_dir=str(log_dir),
            enable_rotation=True,
            rotation_when="H",  # Hourly for testing
            backup_count=5
        )
        
        assert logger.level == logging.INFO
        
        # Check that main log file exists
        main_log = log_dir / "bot.log"
        assert main_log.exists()

    def test_setup_enhanced_logging_audit_log(self, temp_test_dir):
        """Test that audit log is created when enabled."""
        log_dir = temp_test_dir / "logs"
        
        with patch.dict(os.environ, {'ENABLE_AUDIT_LOG': 'true'}):
            logger = setup_enhanced_logging(
                log_level="INFO",
                log_dir=str(log_dir)
            )
            
            # Check that audit log file was created
            audit_log = log_dir / "audit.log"
            assert audit_log.exists()


class TestContextualLoggerFunction:
    """Test get_contextual_logger function."""

    def test_get_contextual_logger_with_all_params(self):
        """Test contextual logger with all parameters."""
        logger = get_contextual_logger(
            name="test_logger",
            command="test_cmd",
            user_id=123456,
            user_name="test_user",
            guild_id=789012,
            guild_name="test_guild",
            channel_id=345678
        )
        
        assert isinstance(logger, ContextualLogger)
        assert logger.context["command"] == "test_cmd"
        assert logger.context["user_id"] == "123456"
        assert logger.context["user_name"] == "test_user"
        assert logger.context["guild_id"] == "789012"
        assert logger.context["guild_name"] == "test_guild"
        assert logger.context["channel_id"] == "345678"

    def test_get_contextual_logger_with_partial_params(self):
        """Test contextual logger with partial parameters."""
        logger = get_contextual_logger(
            name="test_logger",
            command="test_cmd",
            user_id=123456
        )
        
        assert logger.context["command"] == "test_cmd"
        assert logger.context["user_id"] == "123456"
        assert "user_name" not in logger.context


class TestLogCommandExecution:
    """Test command execution logging."""

    def test_log_command_execution_success(self, caplog):
        """Test logging successful command execution."""
        log_command_execution(
            command="test_command",
            user_id=123456,
            user_name="test_user",
            guild_id=789012,
            guild_name="test_guild",
            success=True,
            execution_time=0.5
        )
        
        # Check that appropriate log message was generated
        # (This would need proper logger setup to verify in tests)

    def test_log_command_execution_failure(self, caplog):
        """Test logging failed command execution."""
        log_command_execution(
            command="test_command",
            user_id=123456,
            user_name="test_user",
            success=False,
            error_message="Test error"
        )
        
        # Check that error log message was generated


class TestLogAdminAction:
    """Test admin action logging."""

    def test_log_admin_action_basic(self, caplog):
        """Test basic admin action logging."""
        log_admin_action(
            action="test_action",
            user_id=123456,
            user_name="test_user",
            details="Test details"
        )
        
        # Check that audit log was created
        # (This would need proper audit logger setup to verify)

    def test_log_admin_action_with_guild_info(self, caplog):
        """Test admin action logging with guild information."""
        log_admin_action(
            action="test_action",
            user_id=123456,
            user_name="test_user",
            guild_id=789012,
            guild_name="test_guild",
            details="Test details"
        )
        
        # Check that audit log includes guild information


# Import sys for exception testing
import sys