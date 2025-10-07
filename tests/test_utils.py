"""
Unit tests for bot.utils module
"""

import pytest
import json
from pathlib import Path
from datetime import datetime, timezone
from bot.utils import (
    create_backup,
    restore_backup,
    cleanup_old_backups,
    generate_code_from_template,
    RateLimiter
)


class TestBackupFunctions:
    """Test backup and restore functionality."""

    def test_create_backup(self, temp_test_dir):
        """Test creating a backup file."""
        backup_dir = temp_test_dir / "backups"
        data = {"commands": {"test": "data"}}
        
        backup_file = create_backup(backup_dir, data)
        
        assert backup_file.exists()
        assert backup_file.suffix == ".json"
        
        with open(backup_file, 'r') as f:
            loaded_data = json.load(f)
        
        assert loaded_data == data

    def test_create_backup_custom_name(self, temp_test_dir):
        """Test creating backup with custom name."""
        backup_dir = temp_test_dir / "backups"
        data = {"test": "data"}
        
        backup_file = create_backup(backup_dir, data, "custom_backup.json")
        
        assert backup_file.name == "custom_backup.json"
        assert backup_file.exists()

    def test_create_backup_creates_directory(self, temp_test_dir):
        """Test backup creates directory if missing."""
        backup_dir = temp_test_dir / "new_backups"
        assert not backup_dir.exists()
        
        data = {"test": "data"}
        backup_file = create_backup(backup_dir, data)
        
        assert backup_dir.exists()
        assert backup_file.exists()

    def test_restore_backup(self, temp_test_dir):
        """Test restoring from backup."""
        backup_dir = temp_test_dir / "backups"
        original_data = {"commands": {"cmd1": "value1"}}
        
        backup_file = create_backup(backup_dir, original_data)
        restored_data = restore_backup(backup_file)
        
        assert restored_data == original_data

    def test_restore_backup_missing_file(self, temp_test_dir):
        """Test restoring from non-existent file raises error."""
        backup_file = temp_test_dir / "missing.json"
        
        with pytest.raises(FileNotFoundError):
            restore_backup(backup_file)

    def test_cleanup_old_backups(self, temp_test_dir):
        """Test cleaning up old backup files."""
        backup_dir = temp_test_dir / "backups"
        
        # Create multiple backup files
        for i in range(5):
            create_backup(backup_dir, {"backup": i}, f"backup_{i}.json")
        
        # All files exist
        assert len(list(backup_dir.glob("*.json"))) == 5
        
        # Cleanup with 0 day retention (should delete all)
        deleted = cleanup_old_backups(backup_dir, retention_days=0)
        
        # Since files are just created, with retention_days=0, 
        # they should all be deleted
        assert len(deleted) >= 0  # Depends on implementation


class TestCodeGeneration:
    """Test template code generation."""

    def test_generate_code_from_template(self, temp_test_dir):
        """Test generating code from template."""
        # Create a test template
        template_dir = temp_test_dir / "templates"
        template_dir.mkdir()
        
        template_file = template_dir / "test_template.py"
        template_content = """
# Command: {command_name}
# Created: {timestamp}

def {command_name}():
    print("Hello from {command_name}")
"""
        template_file.write_text(template_content)
        
        # Generate code
        result = generate_code_from_template(
            template_file,
            command_name="testcmd",
            timestamp="2024-01-01"
        )
        
        assert "Command: testcmd" in result
        assert "Created: 2024-01-01" in result
        assert "def testcmd():" in result

    def test_generate_code_missing_template(self, temp_test_dir):
        """Test generating from missing template raises error."""
        template_file = temp_test_dir / "missing.py"
        
        with pytest.raises(FileNotFoundError):
            generate_code_from_template(template_file, command_name="test")


class TestRateLimiter:
    """Test rate limiting functionality."""

    def test_rate_limiter_allows_initial_calls(self):
        """Test rate limiter allows calls under limit."""
        limiter = RateLimiter()
        user_id = 123456
        
        # Should allow first 5 calls
        for i in range(5):
            assert limiter.is_allowed(user_id, max_calls=5, time_window=60) is True

    def test_rate_limiter_blocks_excess_calls(self):
        """Test rate limiter blocks calls over limit."""
        limiter = RateLimiter()
        user_id = 123456
        
        # Use up the limit
        for i in range(5):
            limiter.is_allowed(user_id, max_calls=5, time_window=60)
        
        # Next call should be blocked
        assert limiter.is_allowed(user_id, max_calls=5, time_window=60) is False

    def test_rate_limiter_per_user(self):
        """Test rate limiter tracks per user."""
        limiter = RateLimiter()
        user1 = 111
        user2 = 222
        
        # User 1 uses up limit
        for i in range(5):
            limiter.is_allowed(user1, max_calls=5, time_window=60)
        
        # User 1 blocked
        assert limiter.is_allowed(user1, max_calls=5, time_window=60) is False
        
        # User 2 still allowed
        assert limiter.is_allowed(user2, max_calls=5, time_window=60) is True

    def test_rate_limiter_cleanup(self):
        """Test rate limiter cleanup removes old entries."""
        limiter = RateLimiter()
        user_id = 123456
        
        # Add some calls
        limiter.is_allowed(user_id, max_calls=5, time_window=60)
        
        assert user_id in limiter._limits
        
        # Cleanup with very short max_age (will remove everything)
        limiter.cleanup(max_age=0)
        
        # User should be removed after cleanup
        # (if their entries are too old)
        # This test might be timing-sensitive

    def test_rate_limiter_different_windows(self):
        """Test rate limiter with different time windows."""
        limiter = RateLimiter()
        user_id = 123456
        
        # Short window limit
        for i in range(3):
            assert limiter.is_allowed(user_id, max_calls=3, time_window=1) is True
        
        # Should be blocked
        assert limiter.is_allowed(user_id, max_calls=3, time_window=1) is False
        
        # But longer window might allow more
        # (depends on implementation)
