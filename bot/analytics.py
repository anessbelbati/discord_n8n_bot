"""
Analytics tracking system for bot commands
Tracks usage statistics, performance metrics, and user patterns
"""

import json
import time
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from collections import defaultdict
import logging


class Analytics:
    """Track and analyze command usage statistics."""

    def __init__(self, data_dir: Path = None):
        """
        Initialize analytics system.

        Args:
            data_dir: Directory to store analytics data
        """
        self.data_dir = data_dir or Path("data")
        self.analytics_file = self.data_dir / "analytics.json"
        self.data = self._load_analytics()
        self.logger = logging.getLogger(__name__)

    def _load_analytics(self) -> Dict[str, Any]:
        """Load analytics data from file."""
        if self.analytics_file.exists():
            try:
                with open(self.analytics_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"Failed to load analytics: {e}")
                return self._init_analytics_structure()
        return self._init_analytics_structure()

    def _init_analytics_structure(self) -> Dict[str, Any]:
        """Initialize empty analytics structure."""
        return {
            "commands": {},
            "users": {},
            "global": {
                "total_calls": 0,
                "total_errors": 0,
                "start_date": datetime.now(timezone.utc).isoformat()
            }
        }

    def _save_analytics(self):
        """Save analytics data to file."""
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with open(self.analytics_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to save analytics: {e}")

    def track_command(
        self,
        command_name: str,
        user_id: int,
        success: bool = True,
        response_time_ms: float = 0,
        error_type: Optional[str] = None
    ):
        """
        Track a command execution.

        Args:
            command_name: Name of the command executed
            user_id: ID of the user who executed the command
            success: Whether the command succeeded
            response_time_ms: Response time in milliseconds
            error_type: Type of error if command failed
        """
        now = datetime.now(timezone.utc)
        today = now.date().isoformat()

        # Initialize command data if needed
        if command_name not in self.data["commands"]:
            self.data["commands"][command_name] = {
                "total_calls": 0,
                "success_count": 0,
                "error_count": 0,
                "total_response_time_ms": 0,
                "avg_response_time_ms": 0,
                "last_called": None,
                "first_called": now.isoformat(),
                "top_users": {},
                "daily_usage": {},
                "errors_by_type": {}
            }

        cmd_data = self.data["commands"][command_name]

        # Update command statistics
        cmd_data["total_calls"] += 1
        cmd_data["last_called"] = now.isoformat()

        if success:
            cmd_data["success_count"] += 1
        else:
            cmd_data["error_count"] += 1
            if error_type:
                cmd_data["errors_by_type"][error_type] = cmd_data["errors_by_type"].get(error_type, 0) + 1

        # Update response time
        cmd_data["total_response_time_ms"] += response_time_ms
        cmd_data["avg_response_time_ms"] = cmd_data["total_response_time_ms"] / cmd_data["total_calls"]

        # Update daily usage
        cmd_data["daily_usage"][today] = cmd_data["daily_usage"].get(today, 0) + 1

        # Update top users
        user_id_str = str(user_id)
        cmd_data["top_users"][user_id_str] = cmd_data["top_users"].get(user_id_str, 0) + 1

        # Update user statistics
        if user_id_str not in self.data["users"]:
            self.data["users"][user_id_str] = {
                "total_calls": 0,
                "commands_used": {},
                "first_seen": now.isoformat(),
                "last_seen": now.isoformat()
            }

        user_data = self.data["users"][user_id_str]
        user_data["total_calls"] += 1
        user_data["last_seen"] = now.isoformat()
        user_data["commands_used"][command_name] = user_data["commands_used"].get(command_name, 0) + 1

        # Update global statistics
        self.data["global"]["total_calls"] += 1
        if not success:
            self.data["global"]["total_errors"] += 1

        # Save to disk
        self._save_analytics()

    def get_command_stats(self, command_name: str) -> Optional[Dict[str, Any]]:
        """
        Get statistics for a specific command.

        Args:
            command_name: Name of the command

        Returns:
            Command statistics or None if not found
        """
        return self.data["commands"].get(command_name)

    def get_user_stats(self, user_id: int) -> Optional[Dict[str, Any]]:
        """
        Get statistics for a specific user.

        Args:
            user_id: User ID

        Returns:
            User statistics or None if not found
        """
        return self.data["users"].get(str(user_id))

    def get_top_commands(self, limit: int = 10) -> List[tuple]:
        """
        Get most used commands.

        Args:
            limit: Maximum number of commands to return

        Returns:
            List of (command_name, call_count) tuples
        """
        commands = [
            (name, data["total_calls"])
            for name, data in self.data["commands"].items()
        ]
        return sorted(commands, key=lambda x: x[1], reverse=True)[:limit]

    def get_top_users(self, limit: int = 10) -> List[tuple]:
        """
        Get most active users.

        Args:
            limit: Maximum number of users to return

        Returns:
            List of (user_id, call_count) tuples
        """
        users = [
            (user_id, data["total_calls"])
            for user_id, data in self.data["users"].items()
        ]
        return sorted(users, key=lambda x: x[1], reverse=True)[:limit]

    def get_global_stats(self) -> Dict[str, Any]:
        """
        Get global statistics.

        Returns:
            Global statistics dictionary
        """
        return self.data["global"]

    def get_daily_usage(self, days: int = 7) -> Dict[str, int]:
        """
        Get daily usage for the last N days.

        Args:
            days: Number of days to include

        Returns:
            Dictionary of date -> total calls
        """
        today = datetime.now(timezone.utc).date()
        daily_totals = defaultdict(int)

        for cmd_data in self.data["commands"].values():
            for date_str, count in cmd_data["daily_usage"].items():
                date = datetime.fromisoformat(date_str).date()
                if (today - date).days <= days:
                    daily_totals[date_str] += count

        return dict(daily_totals)

    def get_error_summary(self) -> Dict[str, int]:
        """
        Get summary of errors by type across all commands.

        Returns:
            Dictionary of error_type -> count
        """
        error_summary = defaultdict(int)

        for cmd_data in self.data["commands"].values():
            for error_type, count in cmd_data.get("errors_by_type", {}).items():
                error_summary[error_type] += count

        return dict(error_summary)

    def get_success_rate(self, command_name: Optional[str] = None) -> float:
        """
        Get success rate for a command or globally.

        Args:
            command_name: Command name, or None for global rate

        Returns:
            Success rate as percentage (0-100)
        """
        if command_name:
            cmd_data = self.data["commands"].get(command_name)
            if not cmd_data or cmd_data["total_calls"] == 0:
                return 0.0
            return (cmd_data["success_count"] / cmd_data["total_calls"]) * 100
        else:
            total = self.data["global"]["total_calls"]
            if total == 0:
                return 0.0
            errors = self.data["global"]["total_errors"]
            return ((total - errors) / total) * 100

    def clear_old_data(self, days: int = 30):
        """
        Clear analytics data older than specified days.

        Args:
            days: Number of days to retain
        """
        cutoff_date = (datetime.now(timezone.utc).date() - timedelta(days=days)).isoformat()

        for cmd_data in self.data["commands"].values():
            daily_usage = cmd_data.get("daily_usage", {})
            cmd_data["daily_usage"] = {
                date: count
                for date, count in daily_usage.items()
                if date >= cutoff_date
            }

        self._save_analytics()
        self.logger.info(f"Cleared analytics data older than {days} days")

    def export_analytics(self, output_file: Path):
        """
        Export analytics data to a file.

        Args:
            output_file: Path to output file
        """
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            self.logger.info(f"Analytics exported to {output_file}")
        except Exception as e:
            self.logger.error(f"Failed to export analytics: {e}")
            raise
