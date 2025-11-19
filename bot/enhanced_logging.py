"""
Enhanced Logging Module with Rotation and Structured Context
Provides advanced logging capabilities with log rotation and contextual metadata.
"""

import json
import logging
import logging.handlers
import os
from datetime import datetime, timezone
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Any, Dict, Optional


class StructuredFormatter(logging.Formatter):
    """Custom formatter that adds structured context to log messages."""

    def __init__(self, include_extra: bool = True):
        super().__init__()
        self.include_extra = include_extra

    def format(self, record: logging.LogRecord) -> str:
        # Get the base message
        message = record.getMessage()

        # Create structured data
        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": message,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add extra context fields if available
        if self.include_extra and hasattr(record, "__dict__"):
            extra_fields = {
                k: v
                for k, v in record.__dict__.items()
                if k
                not in {
                    "name",
                    "msg",
                    "args",
                    "levelname",
                    "levelno",
                    "pathname",
                    "filename",
                    "module",
                    "lineno",
                    "funcName",
                    "created",
                    "msecs",
                    "relativeCreated",
                    "thread",
                    "threadName",
                    "processName",
                    "process",
                    "getMessage",
                    "exc_info",
                    "exc_text",
                    "stack_info",
                }
            }
            log_data.update(extra_fields)

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_data, default=str)


class ContextualLogger:
    """Logger wrapper that automatically adds context to log records."""

    def __init__(self, logger: logging.Logger, context: Dict[str, Any]):
        self.logger = logger
        self.context = context

    def _log_with_context(self, level: int, message: str, *args, **kwargs):
        """Log message with automatic context injection."""
        extra = kwargs.get("extra", {})
        extra.update(self.context)
        kwargs["extra"] = extra
        self.logger.log(level, message, *args, **kwargs)

    def debug(self, message: str, *args, **kwargs):
        self._log_with_context(logging.DEBUG, message, *args, **kwargs)

    def info(self, message: str, *args, **kwargs):
        self._log_with_context(logging.INFO, message, *args, **kwargs)

    def warning(self, message: str, *args, **kwargs):
        self._log_with_context(logging.WARNING, message, *args, **kwargs)

    def error(self, message: str, *args, **kwargs):
        self._log_with_context(logging.ERROR, message, *args, **kwargs)

    def critical(self, message: str, *args, **kwargs):
        self._log_with_context(logging.CRITICAL, message, *args, **kwargs)


def setup_enhanced_logging(
    log_level: str = "INFO",
    log_dir: str = "logs",
    enable_rotation: bool = True,
    rotation_when: str = "midnight",
    rotation_interval: int = 1,
    backup_count: int = 30,
    structured_console: bool = False,
    structured_file: bool = True,
) -> logging.Logger:
    """
    Set up enhanced logging with rotation and structured output.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory to store log files
        enable_rotation: Whether to enable log rotation
        rotation_when: When to rotate ('midnight', 'H', 'D', 'W0'-'W6')
        rotation_interval: Rotation interval
        backup_count: Number of backup files to keep
        structured_console: Use structured format for console output
        structured_file: Use structured format for file output

    Returns:
        Configured logger instance
    """
    # Create logs directory if it doesn't exist
    logs_dir = Path(log_dir)
    logs_dir.mkdir(exist_ok=True)

    # Set up root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Console handler
    console_handler = logging.StreamHandler()
    if structured_console:
        console_handler.setFormatter(StructuredFormatter(include_extra=False))
    else:
        console_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
    logger.addHandler(console_handler)

    # File handler with rotation
    if enable_rotation:
        file_handler = TimedRotatingFileHandler(
            filename=logs_dir / "bot.log",
            when=rotation_when,
            interval=rotation_interval,
            backupCount=backup_count,
            encoding="utf-8",
        )
    else:
        file_handler = logging.FileHandler(
            filename=logs_dir / f"bot_{datetime.now().strftime('%Y%m%d')}.log",
            encoding="utf-8",
        )

    if structured_file:
        file_handler.setFormatter(StructuredFormatter(include_extra=True))
    else:
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    logger.addHandler(file_handler)

    # Set up separate audit log if enabled
    if os.getenv("ENABLE_AUDIT_LOG", "true").lower() == "true":
        audit_handler = TimedRotatingFileHandler(
            filename=logs_dir / "audit.log",
            when=rotation_when,
            interval=rotation_interval,
            backupCount=backup_count,
            encoding="utf-8",
        )
        audit_handler.setFormatter(StructuredFormatter(include_extra=True))

        audit_logger = logging.getLogger("admin_audit")
        audit_logger.addHandler(audit_handler)
        audit_logger.setLevel(logging.INFO)
        audit_logger.propagate = False  # Don't propagate to root logger

    return logger


def get_contextual_logger(
    name: str,
    command: Optional[str] = None,
    user_id: Optional[int] = None,
    user_name: Optional[str] = None,
    guild_id: Optional[int] = None,
    guild_name: Optional[str] = None,
    channel_id: Optional[int] = None,
    **additional_context,
) -> ContextualLogger:
    """
    Get a logger with automatic context injection.

    Args:
        name: Logger name
        command: Command being executed
        user_id: Discord user ID
        user_name: Discord username
        guild_id: Discord guild ID
        guild_name: Discord guild name
        channel_id: Discord channel ID
        **additional_context: Additional context fields

    Returns:
        ContextualLogger instance
    """
    context = {}

    if command:
        context["command"] = command
    if user_id:
        context["user_id"] = str(user_id)
    if user_name:
        context["user_name"] = user_name
    if guild_id:
        context["guild_id"] = str(guild_id)
    if guild_name:
        context["guild_name"] = guild_name
    if channel_id:
        context["channel_id"] = str(channel_id)

    context.update(additional_context)

    logger = logging.getLogger(name)
    return ContextualLogger(logger, context)


def log_command_execution(
    command: str,
    user_id: int,
    user_name: str,
    guild_id: Optional[int] = None,
    guild_name: Optional[str] = None,
    channel_id: Optional[int] = None,
    success: bool = True,
    error_message: Optional[str] = None,
    execution_time: Optional[float] = None,
):
    """
    Log command execution with full context.

    Args:
        command: Command name
        user_id: Discord user ID
        user_name: Discord username
        guild_id: Discord guild ID
        guild_name: Discord guild name
        channel_id: Discord channel ID
        success: Whether command succeeded
        error_message: Error message if failed
        execution_time: Command execution time in seconds
    """
    logger = get_contextual_logger(
        "command_execution",
        command=command,
        user_id=user_id,
        user_name=user_name,
        guild_id=guild_id,
        guild_name=guild_name,
        channel_id=channel_id,
        success=success,
        execution_time=execution_time,
    )

    if success:
        logger.info(f"Command '{command}' executed successfully")
    else:
        logger.error(f"Command '{command}' failed: {error_message or 'Unknown error'}")


def log_admin_action(
    action: str,
    user_id: int,
    user_name: str,
    details: Optional[str] = None,
    guild_id: Optional[int] = None,
    guild_name: Optional[str] = None,
):
    """
    Log admin action for audit purposes with full context.

    Args:
        action: Action performed
        user_id: Discord user ID
        user_name: Discord username
        details: Additional details
        guild_id: Discord guild ID
        guild_name: Discord guild name
    """
    audit_logger = logging.getLogger("admin_audit")

    context = {
        "action": action,
        "user_id": str(user_id),
        "user_name": user_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    if guild_id:
        context["guild_id"] = str(guild_id)
    if guild_name:
        context["guild_name"] = guild_name
    if details:
        context["details"] = details

    audit_logger.info(f"Admin action: {action}", extra=context)
