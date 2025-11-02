"""
Tests for Permissions System
"""

import pytest
import json
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from pathlib import Path
import discord

from bot.permissions import PermissionsManager


class TestPermissionsManager:
    """Test the permissions manager."""

    @pytest.fixture
    def temp_permissions_file(self, tmp_path):
        """Create a temporary permissions file."""
        return tmp_path / "permissions.json"

    @pytest.fixture
    def permissions_manager(self, temp_permissions_file):
        """Create a permissions manager with temp file."""
        return PermissionsManager(str(temp_permissions_file))

    @pytest.fixture
    def mock_user(self):
        """Create a mock Discord user."""
        member_spec = getattr(discord, "Member", None)
        if member_spec is None or isinstance(member_spec, Mock):
            member_spec = type("MemberStub", (), {})
        user = MagicMock(spec=member_spec)
        user.id = 12345
        user.guild_permissions = MagicMock()
        user.guild_permissions.administrator = False
        
        # Mock roles
        role1 = MagicMock()
        role1.id = 11111
        role2 = MagicMock()
        role2.id = 22222
        user.roles = [role1, role2]
        
        return user

    @pytest.fixture
    def mock_channel(self):
        """Create a mock Discord channel."""
        channel_spec = getattr(discord, "TextChannel", None)
        if channel_spec is None or isinstance(channel_spec, Mock):
            channel_spec = type("TextChannelStub", (), {})
        channel = MagicMock(spec=channel_spec)
        channel.id = 99999
        return channel

    def test_load_permissions_creates_default(self, permissions_manager, temp_permissions_file):
        """Test that loading creates default permissions file."""
        assert temp_permissions_file.exists()
        
        with open(temp_permissions_file, 'r') as f:
            data = json.load(f)
        
        assert "version" in data
        assert "global" in data
        assert "commands" in data

    def test_check_permission_no_restrictions(self, permissions_manager, mock_user, mock_channel):
        """Test permission check with no restrictions."""
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        
        assert has_perm is True
        assert reason is None

    def test_check_permission_admin_only(self, permissions_manager, mock_user, mock_channel):
        """Test admin-only permission."""
        permissions_manager.set_command_permission("test_cmd", "admin_only", True)
        
        # Non-admin user
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        assert has_perm is False
        assert "admin-only" in reason.lower()
        
        # Admin user
        mock_user.guild_permissions.administrator = True
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        assert has_perm is True
        assert reason is None

    def test_check_permission_denied_user(self, permissions_manager, mock_user, mock_channel):
        """Test denied user permission."""
        permissions_manager.set_command_permission("test_cmd", "denied_users", str(mock_user.id), "add")
        
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        
        assert has_perm is False
        assert "denied access" in reason.lower()

    def test_check_permission_allowed_user(self, permissions_manager, mock_user, mock_channel):
        """Test allowed user permission."""
        permissions_manager.set_command_permission("test_cmd", "allowed_users", str(mock_user.id), "add")
        
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        
        assert has_perm is True

    def test_check_permission_denied_role(self, permissions_manager, mock_user, mock_channel):
        """Test denied role permission."""
        permissions_manager.set_command_permission("test_cmd", "denied_roles", "11111", "add")
        
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        
        assert has_perm is False
        assert "role" in reason.lower()

    def test_check_permission_allowed_role(self, permissions_manager, mock_user, mock_channel):
        """Test allowed role permission."""
        permissions_manager.set_command_permission("test_cmd", "allowed_roles", "11111", "add")
        
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        
        assert has_perm is True

    def test_check_permission_denied_channel(self, permissions_manager, mock_user, mock_channel):
        """Test denied channel permission."""
        permissions_manager.set_command_permission("test_cmd", "denied_channels", str(mock_channel.id), "add")
        
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        
        assert has_perm is False
        assert "channel" in reason.lower()

    def test_check_permission_allowed_channel(self, permissions_manager, mock_user, mock_channel):
        """Test allowed channel permission."""
        permissions_manager.set_command_permission("test_cmd", "allowed_channels", str(mock_channel.id), "add")
        
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        
        assert has_perm is True

    def test_set_permission_add(self, permissions_manager):
        """Test adding permission."""
        permissions_manager.set_command_permission("test_cmd", "allowed_users", "12345", "add")
        
        perms = permissions_manager.get_command_permissions("test_cmd")
        assert "12345" in perms["allowed_users"]

    def test_set_permission_remove(self, permissions_manager):
        """Test removing permission."""
        permissions_manager.set_command_permission("test_cmd", "allowed_users", "12345", "add")
        permissions_manager.set_command_permission("test_cmd", "allowed_users", "12345", "remove")
        
        perms = permissions_manager.get_command_permissions("test_cmd")
        assert "12345" not in perms.get("allowed_users", [])

    def test_set_permission_set(self, permissions_manager):
        """Test setting permission (replace)."""
        permissions_manager.set_command_permission("test_cmd", "allowed_users", ["11111", "22222"], "set")
        
        perms = permissions_manager.get_command_permissions("test_cmd")
        assert perms["allowed_users"] == ["11111", "22222"]

    def test_global_permissions(self, permissions_manager, mock_user, mock_channel):
        """Test global permissions apply to all commands."""
        permissions_manager.set_command_permission("global", "admin_only", True)
        
        # Should apply to any command
        has_perm, reason = permissions_manager.check_permission("any_command", mock_user, mock_channel)
        assert has_perm is False

    def test_command_permissions_override_global(self, permissions_manager, mock_user, mock_channel):
        """Test command-specific permissions are checked first."""
        # Set global restriction
        permissions_manager.set_command_permission("global", "admin_only", True)
        
        # Allow specific user for specific command
        permissions_manager.set_command_permission("special_cmd", "allowed_users", str(mock_user.id), "add")
        
        # User should have access to special_cmd despite global restriction
        mock_user.guild_permissions.administrator = False
        has_perm, reason = permissions_manager.check_permission("special_cmd", mock_user, mock_channel)
        assert has_perm is True

    def test_remove_command_permissions(self, permissions_manager):
        """Test removing all permissions for a command."""
        permissions_manager.set_command_permission("test_cmd", "admin_only", True)
        permissions_manager.remove_command_permissions("test_cmd")
        
        perms = permissions_manager.get_command_permissions("test_cmd")
        assert perms is None

    def test_export_permissions(self, permissions_manager):
        """Test exporting permissions."""
        permissions_manager.set_command_permission("test_cmd", "admin_only", True)
        
        exported = permissions_manager.export_permissions()
        data = json.loads(exported)
        
        assert "commands" in data
        assert "test_cmd" in data["commands"]
        assert data["commands"]["test_cmd"]["admin_only"] is True

    def test_import_permissions(self, permissions_manager):
        """Test importing permissions."""
        import_data = {
            "version": "1.0",
            "global": {},
            "commands": {
                "imported_cmd": {
                    "admin_only": True
                }
            }
        }
        
        success = permissions_manager.import_permissions(json.dumps(import_data))
        
        assert success is True
        perms = permissions_manager.get_command_permissions("imported_cmd")
        assert perms["admin_only"] is True

    def test_reset_permissions(self, permissions_manager):
        """Test resetting all permissions."""
        permissions_manager.set_command_permission("test_cmd", "admin_only", True)
        permissions_manager.reset_permissions()
        
        all_perms = permissions_manager.get_all_command_permissions()
        assert len(all_perms) == 0

    def test_get_permissions_summary(self, permissions_manager):
        """Test getting permissions summary."""
        permissions_manager.set_command_permission("test_cmd", "admin_only", True)
        permissions_manager.set_command_permission("test_cmd", "allowed_roles", ["11111"], "add")
        
        summary = permissions_manager.get_permissions_summary("test_cmd")
        
        assert "test_cmd" in summary
        assert "Admin only" in summary
        assert "Allowed roles" in summary

    def test_denied_priority_over_allowed(self, permissions_manager, mock_user, mock_channel):
        """Test that denied permissions have higher priority than allowed."""
        # Allow user
        permissions_manager.set_command_permission("test_cmd", "allowed_users", str(mock_user.id), "add")
        
        # But also deny the same user
        permissions_manager.set_command_permission("test_cmd", "denied_users", str(mock_user.id), "add")
        
        # Denied should take precedence
        has_perm, reason = permissions_manager.check_permission("test_cmd", mock_user, mock_channel)
        assert has_perm is False
        assert "denied" in reason.lower()
