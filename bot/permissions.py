"""
Permissions System for Command Access Control
Provides role-based, user-based, and channel-based permissions
"""

import json
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
import discord


class PermissionsManager:
    """Manage command permissions."""

    def __init__(self, permissions_file: str = "data/permissions.json"):
        self.permissions_file = Path(permissions_file)
        self.logger = logging.getLogger(__name__)
        self.permissions = self._load_permissions()

    def _load_permissions(self) -> Dict[str, Any]:
        """Load permissions from file."""
        if not self.permissions_file.exists():
            self.permissions_file.parent.mkdir(parents=True, exist_ok=True)
            default_permissions = {
                "version": "1.0",
                "global": {
                    "admin_only": False,
                    "allowed_roles": [],
                    "denied_roles": [],
                    "allowed_users": [],
                    "denied_users": [],
                    "allowed_channels": [],
                    "denied_channels": []
                },
                "commands": {}
            }
            self._save_permissions(default_permissions)
            return default_permissions

        try:
            with open(self.permissions_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Error loading permissions: {e}")
            return {"version": "1.0", "global": {}, "commands": {}}

    def _save_permissions(self, permissions: Dict = None):
        """Save permissions to file."""
        if permissions is None:
            permissions = self.permissions

        try:
            with open(self.permissions_file, 'w', encoding='utf-8') as f:
                json.dump(permissions, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving permissions: {e}")

    def check_permission(
        self,
        command_name: str,
        user: discord.abc.User,
        channel: discord.abc.Messageable
    ) -> tuple[bool, Optional[str]]:
        """
        Check if user has permission to use command.

        Args:
            command_name: Name of the command
            user: Discord member (guild) or user (DM)
            channel: Discord channel or DM

        Returns:
            Tuple of (has_permission, reason)
        """
        # Debug logging
        self.logger.info(f"Checking permission for command '{command_name}' for user {user.id}")
        
        # Check command-specific permissions first
        cmd_perms = self.permissions.get("commands", {}).get(command_name)
        self.logger.info(f"Command-specific permissions for '{command_name}': {cmd_perms}")
        if cmd_perms is not None:
            has_perm, reason, explicit_allow = self._check_permissions_dict(cmd_perms, user, channel)
            self.logger.info(f"Command-specific check result: has_perm={has_perm}, reason={reason}, explicit_allow={explicit_allow}")
            if not has_perm:
                return False, reason
            if explicit_allow:
                return True, None

        # Check global permissions
        global_perms = self.permissions.get("global", {})
        self.logger.info(f"Global permissions: {global_perms}")
        has_perm, reason, _ = self._check_permissions_dict(global_perms, user, channel)
        self.logger.info(f"Global check result: has_perm={has_perm}, reason={reason}")
        if not has_perm:
            return False, reason

        return True, None

    def _check_permissions_dict(
        self,
        perms: Dict,
        user: discord.abc.User,
        channel: discord.abc.Messageable
    ) -> tuple[bool, Optional[str], bool]:
        """Check permissions from a permissions dictionary.

        Returns:
            Tuple of (has_permission, reason, explicit_allow) where explicit_allow
            indicates the user matched an allow rule that should override global
            restrictions.
        """
        explicit_allow = False

        # Admin only check
        if perms.get("admin_only", False):
            if not getattr(user, "guild_permissions", None):
                return False, "This command is admin-only", False
            if not user.guild_permissions.administrator:
                return False, "This command is admin-only", False

        # Denied users check (highest priority)
        denied_users = perms.get("denied_users", [])
        if str(user.id) in denied_users:
            return False, "You are denied access to this command", False

        # Denied roles check
        denied_roles = perms.get("denied_roles", [])
        if hasattr(user, "roles"):
            user_role_ids = [str(role.id) for role in user.roles]
        else:
            user_role_ids = []
        if any(role_id in denied_roles for role_id in user_role_ids):
            return False, "Your role is denied access to this command", False

        # Denied channels check
        denied_channels = perms.get("denied_channels", [])
        if str(getattr(channel, "id", "")) in denied_channels:
            return False, "This command cannot be used in this channel", False

        # Allowed users check
        allowed_users = perms.get("allowed_users", [])
        if allowed_users and str(user.id) not in allowed_users:
            return False, "You don't have permission to use this command", False
        if allowed_users and str(user.id) in allowed_users:
            explicit_allow = True

        # Allowed roles check
        allowed_roles = perms.get("allowed_roles", [])
        if allowed_roles and not any(role_id in allowed_roles for role_id in user_role_ids):
            return False, "Your role doesn't have permission to use this command", False
        if allowed_roles and any(role_id in allowed_roles for role_id in user_role_ids):
            explicit_allow = True

        # Allowed channels check
        allowed_channels = perms.get("allowed_channels", [])
        channel_id = str(getattr(channel, "id", ""))
        if allowed_channels and channel_id not in allowed_channels:
            return False, "This command can only be used in specific channels", False
        if allowed_channels and channel_id in allowed_channels:
            explicit_allow = True

        return True, None, explicit_allow

    def set_command_permission(
        self,
        command_name: str,
        permission_type: str,
        value: Any,
        action: str = "set"
    ):
        """
        Set permission for a command.

        Args:
            command_name: Name of the command (or "global" for global permissions)
            permission_type: Type of permission (admin_only, allowed_roles, etc.)
            value: Value to set (role ID, user ID, channel ID, etc.)
            action: "set", "add", or "remove"
        """
        if command_name == "global":
            perms_dict = self.permissions.setdefault("global", {})
        else:
            perms_dict = self.permissions.setdefault("commands", {}).setdefault(command_name, {})

        if permission_type == "admin_only":
            perms_dict["admin_only"] = bool(value)
        
        elif permission_type in ["allowed_roles", "denied_roles", "allowed_users", "denied_users", "allowed_channels", "denied_channels"]:
            if action == "set":
                perms_dict[permission_type] = value if isinstance(value, list) else [value]
            elif action == "add":
                current = perms_dict.setdefault(permission_type, [])
                if value not in current:
                    current.append(value)
            elif action == "remove":
                current = perms_dict.get(permission_type, [])
                if value in current:
                    current.remove(value)

        self._save_permissions()

    def remove_command_permissions(self, command_name: str):
        """Remove all permissions for a command."""
        if command_name in self.permissions.get("commands", {}):
            del self.permissions["commands"][command_name]
            self._save_permissions()

    def get_command_permissions(self, command_name: str) -> Optional[Dict]:
        """Get permissions for a command."""
        if command_name == "global":
            return self.permissions.get("global", {})
        return self.permissions.get("commands", {}).get(command_name)

    def get_all_command_permissions(self) -> Dict[str, Dict]:
        """Get all command permissions."""
        return self.permissions.get("commands", {})

    def reset_permissions(self):
        """Reset all permissions to default."""
        self.permissions = {
            "version": "1.0",
            "global": {
                "admin_only": False,
                "allowed_roles": [],
                "denied_roles": [],
                "allowed_users": [],
                "denied_users": [],
                "allowed_channels": [],
                "denied_channels": []
            },
            "commands": {}
        }
        self._save_permissions()

    def export_permissions(self) -> str:
        """Export permissions as JSON string."""
        return json.dumps(self.permissions, indent=2)

    def import_permissions(self, permissions_json: str):
        """Import permissions from JSON string."""
        try:
            imported = json.loads(permissions_json)
            self.permissions = imported
            self._save_permissions()
            return True
        except Exception as e:
            self.logger.error(f"Error importing permissions: {e}")
            return False

    def get_permissions_summary(self, command_name: str = None) -> str:
        """Get a human-readable summary of permissions."""
        if command_name:
            perms = self.get_command_permissions(command_name)
            if not perms:
                return f"No specific permissions set for `{command_name}`"

            summary = [f"**Permissions for `{command_name}`:**"]
        else:
            perms = self.permissions.get("global", {})
            summary = ["**Global Permissions:**"]

        if perms.get("admin_only"):
            summary.append("✅ Admin only: Yes")

        allowed_roles = perms.get("allowed_roles", [])
        if allowed_roles:
            summary.append(f"✅ Allowed roles: {len(allowed_roles)}")

        denied_roles = perms.get("denied_roles", [])
        if denied_roles:
            summary.append(f"❌ Denied roles: {len(denied_roles)}")

        allowed_users = perms.get("allowed_users", [])
        if allowed_users:
            summary.append(f"✅ Allowed users: {len(allowed_users)}")

        denied_users = perms.get("denied_users", [])
        if denied_users:
            summary.append(f"❌ Denied users: {len(denied_users)}")

        allowed_channels = perms.get("allowed_channels", [])
        if allowed_channels:
            summary.append(f"✅ Allowed channels: {len(allowed_channels)}")

        denied_channels = perms.get("denied_channels", [])
        if denied_channels:
            summary.append(f"❌ Denied channels: {len(denied_channels)}")

        if len(summary) == 1:
            summary.append("No restrictions set")

        return "\n".join(summary)
