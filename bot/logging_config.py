"""
Centralized Logging Configuration Module

Provides structured logging with correlation IDs, configurable formats,
and sensitive data scrubbing for the Discord n8n Bot.
"""

import json
import logging
import logging.config
import os
import re
import uuid
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union


# Context variable for correlation ID tracking
correlation_id: ContextVar[Optional[str]] = ContextVar('correlation_id', default=None)


class CorrelationFilter(logging.Filter):
    """Add correlation ID to log records."""
    
    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = correlation_id.get() or 'no-correlation'
        return True


class SensitiveDataFilter(logging.Filter):
    """Scrub sensitive data from log messages."""
    
    # Patterns for sensitive data
    SENSITIVE_PATTERNS = [
        (re.compile(r'token["\s]*[:=]["\s]*([^"\s,}]+)', re.IGNORECASE), 'token="***"'),
        (re.compile(r'password["\s]*[:=]["\s]*([^"\s,}]+)', re.IGNORECASE), 'password="***"'),
        (re.compile(r'secret["\s]*[:=]["\s]*([^"\s,}]+)', re.IGNORECASE), 'secret="***"'),
        (re.compile(r'key["\s]*[:=]["\s]*([^"\s,}]+)', re.IGNORECASE), 'key="***"'),
        (re.compile(r'Bearer\s+([^\s]+)', re.IGNORECASE), 'Bearer ***'),
        (re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'), '***@***.***'),
    ]
    
    def filter(self, record: logging.LogRecord) -> bool:
        if hasattr(record, 'msg') and isinstance(record.msg, str):
            message = record.msg
            for pattern, replacement in self.SENSITIVE_PATTERNS:
                message = pattern.sub(replacement, message)
            record.msg = message
        return True


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'correlation_id': getattr(record, 'correlation_id', 'no-correlation'),
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ('name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'lineno', 'funcName', 'created',
                          'msecs', 'relativeCreated', 'thread', 'threadName',
                          'processName', 'process', 'getMessage', 'exc_info',
                          'exc_text', 'stack_info', 'correlation_id'):
                log_entry[key] = value
        
        return json.dumps(log_entry, default=str)


def get_logging_config() -> Dict[str, Any]:
    """
    Generate logging configuration based on environment variables.
    
    Environment Variables:
        LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        LOG_FORMAT: Format type ('json' or 'text')
        LOG_JSON: Boolean flag for JSON formatting
        LOG_SAMPLING_RATE: Float between 0.0 and 1.0 for log sampling
    
    Returns:
        Logging configuration dictionary
    """
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    log_format = os.getenv('LOG_FORMAT', 'text').lower()
    log_json = os.getenv('LOG_JSON', 'false').lower() in ('true', '1', 'yes')
    log_sampling_rate = float(os.getenv('LOG_SAMPLING_RATE', '1.0'))
    
    # Override format if LOG_JSON is explicitly set
    if log_json:
        log_format = 'json'
    
    # Create logs directory
    logs_dir = Path('logs')
    logs_dir.mkdir(exist_ok=True)
    
    # Base configuration
    config = {
        'version': 1,
        'disable_existing_loggers': False,
        'filters': {
            'correlation': {
                '()': CorrelationFilter,
            },
            'sensitive_data': {
                '()': SensitiveDataFilter,
            },
        },
        'formatters': {
            'json': {
                '()': JSONFormatter,
            },
            'text': {
                'format': '%(asctime)s - %(name)s - %(levelname)s - [%(correlation_id)s] - %(message)s',
                'datefmt': '%Y-%m-%d %H:%M:%S',
            },
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'level': log_level,
                'formatter': log_format,
                'filters': ['correlation', 'sensitive_data'],
                'stream': 'ext://sys.stdout',
            },
            'file': {
                'class': 'logging.handlers.RotatingFileHandler',
                'level': log_level,
                'formatter': log_format,
                'filters': ['correlation', 'sensitive_data'],
                'filename': str(logs_dir / f"bot_{datetime.now().strftime('%Y%m%d')}.log"),
                'maxBytes': 10485760,  # 10MB
                'backupCount': 5,
                'encoding': 'utf-8',
            },
        },
        'loggers': {
            'discord': {
                'level': 'WARNING',
                'propagate': True,
            },
            'discord.http': {
                'level': 'WARNING',
                'propagate': True,
            },
            'aiohttp': {
                'level': 'WARNING',
                'propagate': True,
            },
        },
        'root': {
            'level': log_level,
            'handlers': ['console', 'file'],
        },
    }
    
    return config


def setup_logging() -> logging.Logger:
    """
    Initialize centralized logging configuration.
    
    Returns:
        Root logger instance
    """
    config = get_logging_config()
    logging.config.dictConfig(config)
    
    logger = logging.getLogger(__name__)
    logger.info("Centralized logging initialized")
    logger.info("Log level: %s", config['root']['level'])
    logger.info("Log format: %s", 'JSON' if isinstance(config['formatters'].get('json'), dict) else 'Text')
    
    return logging.getLogger()


def set_correlation_id(cid: Optional[str] = None) -> str:
    """
    Set correlation ID for the current context.
    
    Args:
        cid: Optional correlation ID. If None, generates a new UUID.
    
    Returns:
        The correlation ID that was set
    """
    if cid is None:
        cid = str(uuid.uuid4())[:8]  # Short UUID for readability
    
    correlation_id.set(cid)
    return cid


def get_correlation_id() -> Optional[str]:
    """Get the current correlation ID."""
    return correlation_id.get()


def clear_correlation_id() -> None:
    """Clear the current correlation ID."""
    correlation_id.set(None)


# Convenience function for backward compatibility
def setup_logging_legacy(log_level: str = "INFO") -> logging.Logger:
    """
    Legacy setup_logging function for backward compatibility.
    
    Args:
        log_level: Logging level (will be overridden by environment variables)
    
    Returns:
        Root logger instance
    """
    # Set environment variable if not already set
    if 'LOG_LEVEL' not in os.environ:
        os.environ['LOG_LEVEL'] = log_level
    
    return setup_logging()