"""
Centralised configuration for command names, help text, and bot styling.
"""

from __future__ import annotations


class BotSettings:
    """Bot status and appearance settings."""

    STATUS_MESSAGE = "to rule over your world"

    ADDITIONAL_ADMIN_IDS = {
        762721678282457108,  # nss._.
        1054098776685555763,  # fflopa
    }


class CommandNames:
    """All command names in one place."""

    # Basic Commands
    HELP = "help"
    INFO = "info"
    PING = "ping"

    # Command Management
    LIST_COMMANDS = "commands"
    ADD_COMMAND = "addcommand"
    REMOVE_COMMAND = "delete"
    ADD_FILE_COMMAND = "addfilecommand"
    ADD_ASYNC_COMMAND = "addasynccommand"
    QUICK_COMMAND = "quickcommand"

    # Admin Commands
    RELOAD = "reload"
    EXPORT_COMMANDS = "exportcommands"
    CLEANUP_BACKUPS = "cleanupbackups"

    # n8n Setup Commands
    SETUP_N8N = "setup_n8n"
    N8N_STATUS = "n8n_status"
    N8N_WORKFLOWS = "n8n_workflows"

    # Permission Commands
    SET_PERMISSION = "setpermission"
    REMOVE_PERMISSION = "removepermission"
    CLEAR_PERMISSIONS = "clearpermissions"
    SHOW_PERMISSIONS = "showpermissions"
    EXPORT_PERMISSIONS = "exportpermissions"
    IMPORT_PERMISSIONS = "importpermissions"
    RESET_PERMISSIONS = "resetpermissions"

    # Interactive Builder
    BUILD_COMMAND = "buildcommand"


class HelpText:
    """All help text and descriptions."""

    BOT_TITLE = "Zelipt Bot - Help"
    BOT_DESCRIPTION = (
        "A powerful Discord bot that connects directly to n8n workflows. "
        "Create rich commands that trigger your automations without writing code."
    )
    BOT_FOOTER = "Use /help <command> for detailed info"

    INFO_TITLE = "Zelipt Bot Information"
    INFO_FOOTER = "Use /help to see all available commands"

    CATEGORY_BASIC = "Basic Commands"
    CATEGORY_CUSTOM = "Custom Commands"
    CATEGORY_ADMIN = "Admin Commands"
    CATEGORY_EXAMPLES = "Usage Examples"
    CATEGORY_GETTING_STARTED = "Getting Started"

    HELP_DESC = "Show help for a specific command"
    PING_DESC = "Check bot connection and latency"
    INFO_DESC = "Show bot information and statistics"

    LIST_COMMANDS_DESC = "List all custom commands"
    ADD_COMMAND_DESC = "Create a new custom command"
    REMOVE_COMMAND_DESC = "Remove a custom command"
    ADD_FILE_COMMAND_DESC = "Create a file upload command"
    ADD_ASYNC_COMMAND_DESC = "Create an async command for long-running tasks"

    RELOAD_DESC = "Reload command cogs"
    EXPORT_COMMANDS_DESC = "Export command configurations"
    CLEANUP_BACKUPS_DESC = "Clean old backup files"

    EXAMPLES = f"""Create a simple command:
`/commands {CommandNames.ADD_COMMAND} weather https://n8n.example.com/webhook/weather GET`

Create a command with parameters:
`/commands {CommandNames.ADD_COMMAND} invoice https://n8n.example.com/webhook/invoice POST invoice_id`

Create an async command for long tasks:
`/commands {CommandNames.ADD_ASYNC_COMMAND} report https://n8n.example.com/webhook/report POST report_type`

Use a custom command:
`!weather New York`
`!invoice INV-12345`
`!report monthly` (returns job ID for status check)"""

    GETTING_STARTED = f"""1. **Set up n8n**: Create workflows with webhook triggers
2. **Create commands**: Use `/commands {CommandNames.ADD_COMMAND}` to link n8n webhooks
3. **Test commands**: Run your new commands in Discord
4. **Customise**: Add parameters and file uploads as needed"""

    HELP_USAGE = f"`/help [command]` - Show help for a specific command"
    PING_USAGE = f"`/ping` - Check bot connection"
    INFO_USAGE = f"`/info` - Show bot information"
    LIST_COMMANDS_USAGE = f"`/commands {CommandNames.LIST_COMMANDS}` - List all custom commands"

    ADD_COMMAND_USAGE = (
        f"`/commands {CommandNames.ADD_COMMAND} <name> <webhook> [GET/POST] [params]` - Create a new command"
    )
    ADD_COMMAND_DETAIL = f"""**Usage:**
`/commands {CommandNames.ADD_COMMAND} <name> <webhook_url> [HTTP_METHOD] [params...]`

**HTTP Methods:** GET, POST, PUT, DELETE, PATCH (default: POST)

**Examples:**
- Simple command: `/commands {CommandNames.ADD_COMMAND} hello https://... GET`
- With parameter: `/commands {CommandNames.ADD_COMMAND} greet https://... POST name`
- Multiple params: `/commands {CommandNames.ADD_COMMAND} invoice https://... POST id status`"""

    REMOVE_COMMAND_USAGE = f"`/commands {CommandNames.REMOVE_COMMAND} <name>` - Remove a command"
    REMOVE_COMMAND_DETAIL = f"""**Usage:**
`/commands {CommandNames.REMOVE_COMMAND} <name>`

**Example:**
`/commands {CommandNames.REMOVE_COMMAND} hello`"""

    ADD_FILE_COMMAND_USAGE = (
        f"`/commands {CommandNames.ADD_FILE_COMMAND} <name> <webhook> [params]` - Create a file command"
    )
    ADD_FILE_COMMAND_DETAIL = f"""**Usage:**
`/commands {CommandNames.ADD_FILE_COMMAND} <name> <webhook_url> [params...]`

**Example:**
`/commands {CommandNames.ADD_FILE_COMMAND} upload https://... description`"""

    RELOAD_USAGE = f"`/commands {CommandNames.RELOAD} [cog]` - Reload commands"
    EXPORT_USAGE = f"`/commands {CommandNames.EXPORT_COMMANDS}` - Export command configurations"
    CLEANUP_USAGE = f"`/commands {CommandNames.CLEANUP_BACKUPS} [days]` - Clean old backups"


class CommandAliases:
    """Optional command aliases."""

    HELP_ALIASES = ["help", "h", "?"]
    LIST_ALIASES = ["commands", "list", "ls"]
    INFO_ALIASES = ["info", "about", "stats"]


class BotEmoji:
    """Emoji used throughout the bot."""

    SUCCESS = '\u2705'
    ERROR = '\u274C'
    WARNING = '\u26A0\uFE0F'
    INFO = '\u2139\uFE0F'
    LOADING = '\u23F3'
    TIMEOUT = '\u231B'
    DISCONNECT = '\U0001F4F4'
    ADMIN = '\U0001F6E1\uFE0F'
    FILE = '\U0001F4C1'
    BACKUP = '\U0001F4BE'
    DELETE = '\U0001F5D1\uFE0F'
    RELOAD = '\U0001F504'
    EXPORT = '\U0001F4E4'



def get_basic_commands_help() -> str:
    """Return formatted help for basic commands."""
    return "\n".join(
        [
            HelpText.HELP_USAGE,
            HelpText.PING_USAGE,
            HelpText.INFO_USAGE,
        ]
    )


def get_admin_commands_help() -> str:
    """Return formatted help for administrator commands."""
    return "\n".join(
        [
            f"`/commands {CommandNames.ADD_COMMAND} <name> <webhook> [method] [params]` - Create a new command",
            f"`/commands {CommandNames.ADD_FILE_COMMAND} <name> <webhook> [method] [params]` - Create a file command",
            f"`/commands {CommandNames.ADD_ASYNC_COMMAND} <name> <webhook> [method] [params]` - Create an async command",
            f"`/commands {CommandNames.LIST_COMMANDS}` - List all custom commands",
            f"`/commands {CommandNames.REMOVE_COMMAND} <name>` - Remove a command",
            f"`/commands {CommandNames.RELOAD} [cog]` - Reload command modules",
            f"`/commands {CommandNames.EXPORT_COMMANDS}` - Export command configurations",
            f"`/commands {CommandNames.CLEANUP_BACKUPS} [days]` - Clean old backups",
        ]
    )


def get_command_usage(command_name: str) -> str:
    """Return detailed usage information for a specific command."""
    usage_map = {
        CommandNames.HELP: HelpText.HELP_USAGE,
        CommandNames.ADD_COMMAND: HelpText.ADD_COMMAND_DETAIL,
        CommandNames.REMOVE_COMMAND: HelpText.REMOVE_COMMAND_DETAIL,
        CommandNames.ADD_FILE_COMMAND: HelpText.ADD_FILE_COMMAND_DETAIL,
        CommandNames.PING: HelpText.PING_USAGE,
        CommandNames.INFO: HelpText.INFO_USAGE,
        CommandNames.LIST_COMMANDS: HelpText.LIST_COMMANDS_USAGE,
        CommandNames.RELOAD: HelpText.RELOAD_USAGE,
        CommandNames.EXPORT_COMMANDS: HelpText.EXPORT_USAGE,
        CommandNames.CLEANUP_BACKUPS: HelpText.CLEANUP_USAGE,
    }
    return usage_map.get(command_name, f"No detailed help available for `{command_name}`")
