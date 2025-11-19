"""
Tests for admin quotas, feature flags, and rate limiter behavior.
"""

import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

# ---------------------------------------------------------------------------
# Provide lightweight discord stubs so cogs/admin.py and bot/bot.py can import
# ---------------------------------------------------------------------------
if "discord" not in sys.modules:

    class DummyIntents:
        def __init__(self):
            self.message_content = False
            self.guilds = False

        @staticmethod
        def default():
            return DummyIntents()

    class DummyLoop:
        def __init__(self, func):
            self.func = func

        def start(self):
            pass

        def cancel(self):
            pass

        def before_loop(self, coro):
            return coro

    def loop(*args, **kwargs):
        def decorator(func):
            return DummyLoop(func)

        return decorator

    discord_stub = SimpleNamespace(
        Intents=DummyIntents,
        Activity=lambda *args, **kwargs: None,
        ActivityType=SimpleNamespace(watching="watching"),
        errors=SimpleNamespace(LoginFailure=Exception),
        Embed=Mock,
        Member=object,
    )

    commands_stub = SimpleNamespace()
    commands_stub.Cog = object
    commands_stub.Bot = object
    commands_stub.MissingPermissions = Exception
    commands_stub.Context = object
    commands_stub.command = lambda **kwargs: (lambda func: func)
    commands_stub.errors = SimpleNamespace(
        MissingPermissions=Exception,
        CommandNotFound=Exception,
        MissingRequiredArgument=Exception,
        CheckFailure=Exception,
    )

    tasks_stub = SimpleNamespace(loop=loop)

    discord_stub.ext = SimpleNamespace(commands=commands_stub, tasks=tasks_stub)

    sys.modules["discord"] = discord_stub
    sys.modules["discord.ext"] = discord_stub.ext
    sys.modules["discord.ext.commands"] = commands_stub
    sys.modules["discord.ext.tasks"] = tasks_stub

from bot.bot import DiscordN8nBot
from bot.utils import RateLimiter
from bot.validators import InputValidator
from cogs.admin import AdminCommands


@pytest.mark.asyncio
async def test_add_command_enforces_user_quota(tmp_path):
    """add_command should reject users who reach MAX_COMMANDS_PER_USER."""
    admin = AdminCommands.__new__(AdminCommands)

    # Minimal bot mock
    admin.bot = Mock()
    admin.bot.is_admin = Mock(return_value=True)
    admin.bot.load_extension = AsyncMock()
    admin.bot.logger = Mock()

    # Config with max 1 command per user
    admin.config = SimpleNamespace(
        RATE_LIMIT_COMMAND_CREATION_PER_DAY=10,
        MAX_COMMANDS_PER_USER=1,
        ALLOW_LOCAL_WEBHOOKS=True,
        AUTO_BACKUP_ENABLED=False,
        ENABLE_FILE_UPLOADS=True,
        BACKUP_RETENTION_DAYS=30,
    )

    admin.validator = InputValidator()
    admin.rate_limiter = RateLimiter()

    # Existing command owned by the invoking user
    admin.custom_commands = {
        "existing": {
            "created_by": 111,
            "created_by_name": "Tester",
            "parameters": [],
            "template_type": "simple_command",
            "webhook_url": "https://example.com",
            "webhook_endpoint": "endpoint",
            "created_at": "2024-01-01T00:00:00Z",
            "enabled": True,
        }
    }

    admin.custom_commands_file = tmp_path / "data.json"
    admin.custom_commands_dir = tmp_path
    admin.backups_dir = tmp_path

    ctx = AsyncMock()
    ctx.author = SimpleNamespace(id=111, name="Tester")
    ctx.send = AsyncMock()

    await AdminCommands.add_command(
        admin, ctx, "newcmd", "https://n8n.example.com/webhook/test"
    )

    ctx.send.assert_awaited()
    assert "maximum limit" in ctx.send.call_args[0][0]


@pytest.mark.asyncio
async def test_add_file_command_blocked_when_uploads_disabled(tmp_path):
    """add_file_command should respect ENABLE_FILE_UPLOADS flag."""
    admin = AdminCommands.__new__(AdminCommands)

    admin.bot = Mock()
    admin.bot.is_admin = Mock(return_value=True)
    admin.bot.load_extension = AsyncMock()
    admin.bot.logger = Mock()

    admin.config = SimpleNamespace(
        RATE_LIMIT_COMMAND_CREATION_PER_DAY=10,
        MAX_COMMANDS_PER_USER=5,
        ALLOW_LOCAL_WEBHOOKS=True,
        AUTO_BACKUP_ENABLED=False,
        ENABLE_FILE_UPLOADS=False,
        BACKUP_RETENTION_DAYS=30,
    )

    admin.validator = InputValidator()
    admin.rate_limiter = RateLimiter()
    admin.custom_commands = {}
    admin.custom_commands_file = tmp_path / "data.json"
    admin.custom_commands_dir = tmp_path
    admin.backups_dir = tmp_path

    ctx = AsyncMock()
    ctx.author = SimpleNamespace(id=123, name="Tester")
    ctx.send = AsyncMock()

    await AdminCommands.add_file_command(
        admin, ctx, "filecmd", "https://n8n.example.com/file"
    )

    ctx.send.assert_awaited()
    assert "disabled" in ctx.send.call_args[0][0]


@pytest.mark.asyncio
async def test_global_rate_limiter_blocks_after_limit(monkeypatch):
    """Global rate limiter should raise after exceeding hourly quota."""

    class DummyCheckFailure(Exception):
        pass

    import bot.bot as bot_module

    monkeypatch.setattr(
        bot_module.commands, "CheckFailure", DummyCheckFailure, raising=False
    )

    bot_instance = DiscordN8nBot.__new__(DiscordN8nBot)
    bot_instance.command_rate_limiter = RateLimiter()
    bot_instance.config = SimpleNamespace(RATE_LIMIT_COMMANDS_PER_HOUR=2)
    bot_instance.is_admin = lambda user: False

    ctx = AsyncMock()
    ctx.author.id = 999
    ctx.author.bot = False

    assert await bot_instance._global_rate_limit_check(ctx) is True
    assert await bot_instance._global_rate_limit_check(ctx) is True

    with pytest.raises(DummyCheckFailure):
        await bot_instance._global_rate_limit_check(ctx)
