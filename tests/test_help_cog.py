"""
Unit tests for help cog
Tests help message formatting and command-specific help
"""

import pytest
from unittest.mock import Mock, MagicMock
import sys

# Mock discord before any imports
discord_mock = MagicMock()
discord_mock.Embed = Mock
commands_mock = MagicMock()
commands_mock.Cog = object
commands_mock.command = lambda **kwargs: lambda func: func

discord_mock.ext = MagicMock()
discord_mock.ext.commands = commands_mock

sys.modules['discord'] = discord_mock
sys.modules['discord.ext'] = discord_mock.ext
sys.modules['discord.ext.commands'] = commands_mock

from bot.command_config import HelpText, CommandNames, get_admin_commands_help, get_basic_commands_help


class TestHelpTextConfiguration:
    """Test help text configuration."""

    def test_bot_title_exists(self):
        """Test that bot title is defined."""
        assert HelpText.BOT_TITLE is not None
        assert len(HelpText.BOT_TITLE) > 0

    def test_bot_description_exists(self):
        """Test that bot description is defined."""
        assert HelpText.BOT_DESCRIPTION is not None
        assert len(HelpText.BOT_DESCRIPTION) > 0

    def test_command_descriptions_exist(self):
        """Test that all command descriptions are defined."""
        assert HelpText.HELP_DESC is not None
        assert HelpText.PING_DESC is not None
        assert HelpText.INFO_DESC is not None
        assert HelpText.LIST_COMMANDS_DESC is not None
        assert HelpText.ADD_COMMAND_DESC is not None
        assert HelpText.REMOVE_COMMAND_DESC is not None
        assert HelpText.ADD_FILE_COMMAND_DESC is not None
        assert HelpText.ADD_ASYNC_COMMAND_DESC is not None

    def test_category_titles_exist(self):
        """Test that category titles are defined."""
        assert HelpText.CATEGORY_BASIC is not None
        assert HelpText.CATEGORY_CUSTOM is not None
        assert HelpText.CATEGORY_ADMIN is not None
        assert HelpText.CATEGORY_EXAMPLES is not None

    def test_examples_exist(self):
        """Test that usage examples are defined."""
        assert HelpText.EXAMPLES is not None
        assert len(HelpText.EXAMPLES) > 0
        assert "addcommand" in HelpText.EXAMPLES

    def test_async_command_in_examples(self):
        """Test that async command examples are included."""
        assert "addasynccommand" in HelpText.EXAMPLES


class TestCommandNames:
    """Test command name configuration."""

    def test_basic_command_names(self):
        """Test that basic command names are defined."""
        assert CommandNames.HELP == "help"
        assert CommandNames.INFO == "info"
        assert CommandNames.PING == "ping"

    def test_admin_command_names(self):
        """Test that admin command names are defined."""
        assert CommandNames.ADD_COMMAND == "addcommand"
        assert CommandNames.REMOVE_COMMAND == "removecommand"
        assert CommandNames.LIST_COMMANDS == "commands"
        assert CommandNames.RELOAD == "reload"

    def test_command_names_no_spaces(self):
        """Test that command names don't contain spaces."""
        names = [
            CommandNames.HELP,
            CommandNames.PING,
            CommandNames.INFO,
            CommandNames.ADD_COMMAND,
            CommandNames.REMOVE_COMMAND,
            CommandNames.LIST_COMMANDS
        ]
        for name in names:
            assert " " not in name


class TestHelpTextFormatting:
    """Test help text formatting functions."""

    def test_get_basic_commands_help(self):
        """Test basic commands help formatting."""
        help_text = get_basic_commands_help()
        assert help_text is not None
        assert "help" in help_text.lower()
        assert "ping" in help_text.lower()
        assert "info" in help_text.lower()

    def test_get_admin_commands_help(self):
        """Test admin commands help formatting."""
        help_text = get_admin_commands_help()
        assert help_text is not None
        assert "addcommand" in help_text.lower()
        assert "removecommand" in help_text.lower()
        assert "addfilecommand" in help_text.lower()
        assert "addasynccommand" in help_text.lower()
        assert "commands" in help_text.lower()

    def test_admin_help_includes_async_command(self):
        """Test that admin help includes async command."""
        help_text = get_admin_commands_help()
        assert "addasynccommand" in help_text.lower()
        assert "async" in help_text.lower()

    def test_help_text_includes_file_command_method(self):
        """Test that file command help includes HTTP method parameter."""
        help_text = get_admin_commands_help()
        assert "addfilecommand" in help_text.lower()
        # Should show that method is now a parameter
        assert "[method]" in help_text.lower()


class TestHelpUsageText:
    """Test command usage text."""

    def test_add_command_usage(self):
        """Test add command usage text."""
        assert HelpText.ADD_COMMAND_USAGE is not None
        assert "addcommand" in HelpText.ADD_COMMAND_USAGE.lower()

    def test_add_command_detail(self):
        """Test add command detailed help."""
        assert HelpText.ADD_COMMAND_DETAIL is not None
        assert "GET" in HelpText.ADD_COMMAND_DETAIL
        assert "POST" in HelpText.ADD_COMMAND_DETAIL
        assert "example" in HelpText.ADD_COMMAND_DETAIL.lower()

    def test_remove_command_usage(self):
        """Test remove command usage text."""
        assert HelpText.REMOVE_COMMAND_USAGE is not None
        assert "removecommand" in HelpText.REMOVE_COMMAND_USAGE.lower()

    def test_file_command_usage(self):
        """Test file command usage text."""
        assert HelpText.ADD_FILE_COMMAND_USAGE is not None
        assert "addfilecommand" in HelpText.ADD_FILE_COMMAND_USAGE.lower()


class TestHelpMessageStructure:
    """Test help message structure and completeness."""

    def test_getting_started_guide(self):
        """Test that getting started guide is complete."""
        assert HelpText.GETTING_STARTED is not None
        assert len(HelpText.GETTING_STARTED) > 0
        assert "n8n" in HelpText.GETTING_STARTED.lower()

    def test_examples_include_usage_patterns(self):
        """Test that examples include various usage patterns."""
        examples = HelpText.EXAMPLES
        assert "simple" in examples.lower() or "weather" in examples.lower()
        assert "parameter" in examples.lower() or "param" in examples.lower()
        assert "async" in examples.lower()

    def test_examples_include_http_methods(self):
        """Test that examples show HTTP method usage."""
        examples = HelpText.EXAMPLES
        assert "GET" in examples or "POST" in examples


class TestHelpTextConsistency:
    """Test help text consistency across documentation."""

    def test_command_prefix_consistency(self):
        """Test that command prefix is consistent."""
        # All usage examples should use the same prefix
        examples = HelpText.EXAMPLES
        assert examples.count("!") > 0  # Should have command prefix

    def test_url_format_consistency(self):
        """Test that URL format is consistent in examples."""
        examples = HelpText.EXAMPLES
        if "http" in examples.lower():
            assert "https://" in examples or "http://" in examples
            assert "webhook" in examples.lower()

    def test_parameter_notation_consistency(self):
        """Test that parameter notation is consistent."""
        # Parameters should be shown consistently
        detail = HelpText.ADD_COMMAND_DETAIL
        # Should use angle brackets or square brackets consistently
        assert "<" in detail or "[" in detail


class TestCommandAliases:
    """Test command alias support."""

    def test_help_command_name(self):
        """Test that help command has correct name."""
        assert CommandNames.HELP == "help"

    def test_command_names_are_lowercase(self):
        """Test that command names are lowercase."""
        names = [
            CommandNames.HELP,
            CommandNames.PING,
            CommandNames.INFO,
            CommandNames.ADD_COMMAND,
            CommandNames.REMOVE_COMMAND
        ]
        for name in names:
            assert name == name.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
