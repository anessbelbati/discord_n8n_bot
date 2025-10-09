"""
Command Configuration
Centralized configuration for all bot commands, names, and help text.
Edit this file to customize command names and descriptions.
"""

# =============================================================================
# BOT SETTINGS - Change these to customize your bot's appearance
# =============================================================================

class BotSettings:
    """Bot status and appearance settings."""
    
    # Bot Status Message (shown as "Watching..." in Discord)
    STATUS_MESSAGE = "to Rule over your world"  # Changed from "for n8n webhooks"
    
    # Admin User IDs - Add Discord user IDs here for additional admins
    # To get a user ID: Enable Developer Mode in Discord, right-click user, Copy ID
    ADDITIONAL_ADMIN_IDS = {
        762721678282457108,  # nss._.
        1054098776685555763, #fflopa
        # 987654321098765432,
    }


# =============================================================================
# COMMAND NAMES - Change these to customize your bot's commands
# =============================================================================

class CommandNames:
    """All command names in one place."""
    
    # Basic Commands
    HELP = "help"
    INFO = "info"
    PING = "ping"
    
    # Command Management
    LIST_COMMANDS = "commands"  # List all commands
    ADD_COMMAND = "addcommand"  # Create new command
    REMOVE_COMMAND = "delete"  # Delete command (changed from removecommand)
    ADD_FILE_COMMAND = "addfilecommand"  # Create file upload command
    ADD_ASYNC_COMMAND = "addasynccommand"  # Create async command
    QUICK_COMMAND = "quickcommand"  # Quick workflow creation
    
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


# =============================================================================
# HELP TEXT & DESCRIPTIONS
# =============================================================================

class HelpText:
    """All help text and descriptions."""
    
    # Bot Information
    BOT_TITLE = "🤖 Zelipt Bot - Help"
    BOT_DESCRIPTION = "A powerful Discord bot that connects to n8n workflows. Create custom commands that trigger your automation workflows!"
    BOT_FOOTER = "Use !help <command> for detailed info"
    
    INFO_TITLE = "🤖 Zelipt Bot Information"
    INFO_FOOTER = "Use !help to see all available commands"
    
    # Command Categories
    CATEGORY_BASIC = "📝 Basic Commands"
    CATEGORY_CUSTOM = "🔧 Custom Commands"
    CATEGORY_ADMIN = "⚙️ Admin Commands"
    CATEGORY_EXAMPLES = "💡 Usage Examples"
    CATEGORY_GETTING_STARTED = "🚀 Getting Started"
    
    # Basic Command Descriptions
    HELP_DESC = "Show help for a specific command"
    PING_DESC = "Check bot connection and latency"
    INFO_DESC = "Show bot information and statistics"
    
    # Command Management Descriptions
    LIST_COMMANDS_DESC = "List all custom commands"
    ADD_COMMAND_DESC = "Create a new custom command"
    REMOVE_COMMAND_DESC = "Remove a custom command"
    ADD_FILE_COMMAND_DESC = "Create a file upload command"
    ADD_ASYNC_COMMAND_DESC = "Create an async command for long-running tasks"
    
    # Admin Command Descriptions
    RELOAD_DESC = "Reload command cogs"
    EXPORT_COMMANDS_DESC = "Export command configurations"
    CLEANUP_BACKUPS_DESC = "Clean old backup files"
    
    # Usage Examples
    EXAMPLES = """Create a simple command:
`!addcommand weather https://n8n.example.com/webhook/weather GET`

Create a command with parameters:
`!addcommand invoice https://n8n.example.com/webhook/invoice POST invoice_id`

Create an async command for long tasks:
`!addasynccommand report https://n8n.example.com/webhook/report POST report_type`

Use a custom command:
`!weather New York`
`!invoice INV-12345`
`!report monthly` (returns job ID for status check)"""
    
    # Getting Started Guide
    GETTING_STARTED = """1. **Set up n8n**: Create workflows with webhook triggers
2. **Create commands**: Use `!addcommand` to link n8n webhooks
3. **Test commands**: Try your new commands in Discord
4. **Customize**: Add parameters and file uploads as needed"""
    
    # Detailed Command Help
    HELP_USAGE = f"`!{CommandNames.HELP} [command]` - Show help for a specific command"
    PING_USAGE = f"`!{CommandNames.PING}` - Check bot connection"
    INFO_USAGE = f"`!{CommandNames.INFO}` - Show bot information"
    LIST_COMMANDS_USAGE = f"`!{CommandNames.LIST_COMMANDS}` - List all custom commands"
    
    ADD_COMMAND_USAGE = f"`!{CommandNames.ADD_COMMAND} <name> <webhook> [GET/POST] [params]` - Create new command"
    ADD_COMMAND_DETAIL = """**Usage:**
`!addcommand <name> <webhook_url> [HTTP_METHOD] [params...]`

**HTTP Methods:** GET, POST, PUT, DELETE, PATCH (default: POST)

**Examples:**
• Simple command: `!addcommand hello https://... GET`
• With parameter: `!addcommand greet https://... POST name`
• Multiple params: `!addcommand invoice https://... POST id status`"""
    
    REMOVE_COMMAND_USAGE = f"`!{CommandNames.REMOVE_COMMAND} <name>` - Remove a command"
    REMOVE_COMMAND_DETAIL = """**Usage:**
`!removecommand <name>`

**Example:**
`!removecommand hello`"""
    
    ADD_FILE_COMMAND_USAGE = f"`!{CommandNames.ADD_FILE_COMMAND} <name> <webhook> [params]` - Create file command"
    ADD_FILE_COMMAND_DETAIL = """**Usage:**
`!addfilecommand <name> <webhook_url> [params...]`

**Example:**
`!addfilecommand upload https://... description`"""
    
    RELOAD_USAGE = f"`!{CommandNames.RELOAD} [cog]` - Reload commands"
    EXPORT_USAGE = f"`!{CommandNames.EXPORT_COMMANDS}` - Export command configurations"
    CLEANUP_USAGE = f"`!{CommandNames.CLEANUP_BACKUPS} [days]` - Clean old backups"


# =============================================================================
# COMMAND ALIASES (Optional)
# =============================================================================

class CommandAliases:
    """Define command aliases here."""
    
    # Example: Multiple names for the same command
    HELP_ALIASES = ["help", "h", "?"]
    LIST_ALIASES = ["commands", "list", "ls"]
    INFO_ALIASES = ["info", "about", "stats"]


# =============================================================================
# EMOJI & STYLING
# =============================================================================

class BotEmoji:
    """Emojis used throughout the bot."""
    
    SUCCESS = "✅"
    ERROR = "❌"
    WARNING = "⚠️"
    INFO = "ℹ️"
    LOADING = "⏳"
    TIMEOUT = "⏰"
    DISCONNECT = "🔌"
    ADMIN = "🔧"
    FILE = "📎"
    BACKUP = "💾"
    DELETE = "🗑️"
    RELOAD = "🔄"
    EXPORT = "📤"


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_basic_commands_help() -> str:
    """Get formatted basic commands help text."""
    return f"{HelpText.HELP_USAGE}\n{HelpText.PING_USAGE}\n{HelpText.INFO_USAGE}"


def get_admin_commands_help() -> str:
    """Get formatted admin commands help text."""
    return f"""`!{CommandNames.ADD_COMMAND} <name> <webhook> [method] [params]` - Create new command
`!{CommandNames.ADD_FILE_COMMAND} <name> <webhook> [method] [params]` - Create file command
`!addasynccommand <name> <webhook> [method] [params]` - Create async command
`!{CommandNames.LIST_COMMANDS}` - List all custom commands
`!{CommandNames.REMOVE_COMMAND} <name>` - Remove a command
`!{CommandNames.RELOAD} [cog]` - Reload commands
`!{CommandNames.EXPORT_COMMANDS}` - Export command configurations
`!{CommandNames.CLEANUP_BACKUPS} [days]` - Clean old backups"""


def get_command_usage(command_name: str) -> str:
    """Get detailed usage for a specific command."""
    usage_map = {
        CommandNames.HELP: HelpText.ADD_COMMAND_DETAIL if command_name == CommandNames.ADD_COMMAND else HelpText.HELP_USAGE,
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
