"""
Utility Functions Module
Shared utility functions for logging, code generation, and common operations.
"""

import logging
import os
import json
import shutil
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
import traceback


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """
    Set up structured logging for the bot.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)

    Returns:
        Configured logger instance
    """
    # Create logs directory if it doesn't exist
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)

    # Configure logging format
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Set up root logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler
    log_file = logs_dir / f"bot_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def create_backup(backup_dir: Path, data: Dict[str, Any], backup_name: Optional[str] = None) -> Path:
    """
    Create a backup of command data.

    Args:
        backup_dir: Directory to store backups
        data: Data to backup
        backup_name: Optional custom backup name

    Returns:
        Path to backup file
    """
    backup_dir.mkdir(parents=True, exist_ok=True)

    if not backup_name:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_name = f"backup_{timestamp}.json"

    backup_file = backup_dir / backup_name

    with open(backup_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, default=str)

    return backup_file


def restore_backup(backup_file: Path) -> Dict[str, Any]:
    """
    Restore data from a backup file.

    Args:
        backup_file: Path to backup file

    Returns:
        Restored data

    Raises:
        FileNotFoundError: If backup file doesn't exist
        json.JSONDecodeError: If backup file is corrupted
    """
    if not backup_file.exists():
        raise FileNotFoundError(f"Backup file not found: {backup_file}")

    with open(backup_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def cleanup_old_backups(backup_dir: Path, retention_days: int = 30) -> List[Path]:
    """
    Clean up old backup files.

    Args:
        backup_dir: Directory containing backups
        retention_days: Number of days to keep backups

    Returns:
        List of deleted files
    """
    if not backup_dir.exists():
        return []

    cutoff_time = datetime.now(timezone.utc).timestamp() - (retention_days * 24 * 3600)
    deleted_files = []

    for backup_file in backup_dir.glob("backup_*.json"):
        if backup_file.stat().st_mtime < cutoff_time:
            backup_file.unlink()
            deleted_files.append(backup_file)

    return deleted_files


def generate_code_from_template(template_path: Path, **kwargs) -> str:
    """
    Generate Python code from a template.

    Args:
        template_path: Path to template file
        **kwargs: Variables to substitute in template

    Returns:
        Generated code

    Raises:
        FileNotFoundError: If template file doesn't exist
    """
    if not template_path.exists():
        raise FileNotFoundError(f"Template file not found: {template_path}")

    with open(template_path, 'r', encoding='utf-8') as f:
        template = f.read()

    try:
        return template.format(**kwargs)
    except KeyError as e:
        raise ValueError(f"Missing template variable: {e}")


def format_discord_message(message: str, **kwargs) -> str:
    """
    Format a Discord message with variables.

    Args:
        message: Message template
        **kwargs: Variables to substitute

    Returns:
        Formatted message
    """
    return message.format(**kwargs)


def truncate_string(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate a string to a maximum length.

    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix


def format_webhook_payload(user_name: str, user_id: int, channel_id: int, command: str, **kwargs) -> Dict[str, Any]:
    """
    Create a standardized webhook payload for n8n.

    Args:
        user_name: Discord user name
        user_id: Discord user ID
        channel_id: Discord channel ID
        command: Command name
        **kwargs: Additional parameters

    Returns:
        Webhook payload
    """
    payload = {
        "user": user_name,
        "user_id": str(user_id),
        "channel_id": str(channel_id),
        "command": command,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    # Add additional parameters
    payload.update(kwargs)

    return payload


async def safe_send_webhook(url: str, payload: Dict[str, Any], timeout: int = 30) -> bool:
    """
    Safely send a webhook request with error handling.

    Args:
        url: Webhook URL
        payload: Data to send
        timeout: Request timeout in seconds

    Returns:
        True if successful, False otherwise
    """
    import aiohttp

    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as session:
            async with session.post(url, json=payload) as response:
                return response.status < 400
    except asyncio.TimeoutError:
        logging.warning(f"Webhook timeout: {url}")
        return False
    except Exception as e:
        logging.error(f"Webhook error: {e}")
        return False


def extract_command_info(message_content: str, prefix: str = "!") -> tuple[str, List[str]]:
    """
    Extract command name and arguments from a Discord message.

    Args:
        message_content: Full message content
        prefix: Command prefix

    Returns:
        Tuple of (command_name, arguments)
    """
    if not message_content.startswith(prefix):
        return "", []

    # Remove prefix and split
    parts = message_content[len(prefix):].strip().split()
    if not parts:
        return "", []

    command = parts[0].lower()
    args = parts[1:] if len(parts) > 1 else []

    return command, args


def create_embed(title: str, description: str = "", color: int = 0x00ff00, **kwargs) -> Dict[str, Any]:
    """
    Create a Discord embed dictionary.

    Args:
        title: Embed title
        description: Embed description
        color: Embed color (hex)
        **kwargs: Additional embed fields

    Returns:
        Embed dictionary
    """
    embed = {
        "title": title,
        "description": description,
        "color": color,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    # Add additional fields
    allowed_fields = ["fields", "footer", "thumbnail", "image", "author"]
    for field in allowed_fields:
        if field in kwargs:
            embed[field] = kwargs[field]

    return embed


def log_admin_action(user_id: int, username: str, action: str, details: str = ""):
    """
    Log an admin action for audit purposes.

    Args:
        user_id: Discord user ID
        username: Discord username
        action: Action performed
        details: Additional details
    """
    logger = logging.getLogger("admin_audit")
    logger.info(f"Admin Action - User: {username} ({user_id}), Action: {action}, Details: {details}")


def handle_exception(exc: Exception, context: str = "") -> str:
    """
    Handle an exception and return a user-friendly error message.

    Args:
        exc: Exception to handle
        context: Additional context about where the error occurred

    Returns:
        User-friendly error message
    """
    # Log the full exception for debugging
    logger = logging.getLogger(__name__)
    logger.error(f"Exception in {context}: {exc}")
    logger.error(traceback.format_exc())

    # Return user-friendly message
    return "An unexpected error occurred. Please try again later."


async def hot_reload_command(bot, command_name: str) -> tuple[bool, str]:
    """
    Dynamically reload a command cog without bot restart.
    
    This allows commands to be updated or created and become immediately
    available without restarting the entire bot.
    
    Args:
        bot: Discord bot instance
        command_name: Name of the command to reload
    
    Returns:
        Tuple of (success: bool, message: str)
    """
    cog_path = f"cogs.{command_name}"
    logger = logging.getLogger(__name__)
    
    try:
        # Check if cog file exists
        cog_file = Path("cogs") / f"{command_name}.py"
        if not cog_file.exists():
            return False, f"Command file not found: {cog_file}"
        
        # Unload if already loaded
        if cog_path in bot.extensions:
            await bot.unload_extension(cog_path)
            logger.info(f"Unloaded extension: {cog_path}")
        
        # Load the cog
        await bot.load_extension(cog_path)
        logger.info(f"Loaded extension: {cog_path}")
        
        # Sync slash commands with Discord (if using application commands)
        try:
            await bot.tree.sync()
            logger.info("Synced command tree with Discord")
        except Exception as e:
            logger.warning(f"Could not sync command tree: {e}")
        
        return True, f"Successfully reloaded command: {command_name}"
        
    except Exception as e:
        logger.error(f"Failed to reload command {command_name}: {e}")
        logger.error(traceback.format_exc())
        return False, f"Failed to reload: {str(e)}"


async def hot_reload_all_commands(bot) -> tuple[int, int, List[str]]:
    """
    Reload all custom command cogs without bot restart.
    
    Args:
        bot: Discord bot instance
    
    Returns:
        Tuple of (success_count, fail_count, failed_commands)
    """
    cogs_dir = Path("cogs")
    success_count = 0
    fail_count = 0
    failed_commands = []
    
    # Skip built-in cogs
    built_in_cogs = {"admin", "help", "examples", "analytics", "permissions", 
                     "interactive_builder", "n8n_setup"}
    
    for cog_file in cogs_dir.glob("*.py"):
        if cog_file.stem.startswith("__") or cog_file.stem in built_in_cogs:
            continue
        
        success, msg = await hot_reload_command(bot, cog_file.stem)
        if success:
            success_count += 1
        else:
            fail_count += 1
            failed_commands.append(cog_file.stem)
    
    return success_count, fail_count, failed_commands


class RateLimiter:
    """Simple rate limiter for command usage."""

    def __init__(self):
        self._limits: Dict[int, List[float]] = {}

    def is_allowed(self, user_id: int, max_calls: int, time_window: int) -> bool:
        """
        Check if a user is allowed to perform an action.

        Args:
            user_id: Discord user ID
            max_calls: Maximum allowed calls
            time_window: Time window in seconds

        Returns:
            True if allowed, False otherwise
        """
        now = datetime.now(timezone.utc).timestamp()

        if user_id not in self._limits:
            self._limits[user_id] = []

        # Remove old entries
        self._limits[user_id] = [
            timestamp for timestamp in self._limits[user_id]
            if now - timestamp < time_window
        ]

        # Check if under limit
        if len(self._limits[user_id]) >= max_calls:
            return False

        # Add new entry
        self._limits[user_id].append(now)
        return True

    def cleanup(self, max_age: int = 3600):
        """
        Clean up old rate limit entries.

        Args:
            max_age: Maximum age of entries in seconds
        """
        now = datetime.now(timezone.utc).timestamp()
        cutoff = now - max_age

        for user_id in list(self._limits.keys()):
            self._limits[user_id] = [
                timestamp for timestamp in self._limits[user_id]
                if timestamp > cutoff
            ]

            if not self._limits[user_id]:
                del self._limits[user_id]