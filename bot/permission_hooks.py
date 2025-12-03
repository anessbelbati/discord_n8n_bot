"""
Permission Decorators and Hooks
Automatic permission checking for commands with correlation ID tracking
"""

import functools
import logging
from discord.ext import commands

from bot.permissions import PermissionsManager
from bot.logging_config import set_correlation_id, get_correlation_id
from bot.metrics import metrics_collector


# Global permissions manager instance
_permissions_manager = None


def get_permissions_manager():
    """Get or create global permissions manager instance."""
    global _permissions_manager
    if _permissions_manager is None:
        _permissions_manager = PermissionsManager()
    return _permissions_manager


def check_command_permissions():
    """
    Decorator to check command permissions.
    
    Usage:
        @commands.command()
        @check_command_permissions()
        async def mycommand(self, ctx):
            ...
    """
    async def predicate(ctx):
        permissions_manager = get_permissions_manager()
        command_name = ctx.command.name
        
        # Skip permission check for admin commands
        admin_commands = [
            "setpermission", "removepermission", "clearpermissions",
            "showpermissions", "exportpermissions", "importpermissions",
            "resetpermissions"
        ]
        if command_name in admin_commands:
            return True
        
        # Check permissions
        has_permission, reason = permissions_manager.check_permission(
            command_name,
            ctx.author,
            ctx.channel
        )
        
        if not has_permission:
            await ctx.send(f"🔒 Permission denied: {reason}")
            return False
        
        return True
    
    return commands.check(predicate)


async def setup_permission_hooks(bot):
    """
    Set up global permission checking hooks for all commands.
    
    This should be called in bot initialization to enable
    automatic permission checking for all commands.
    """
    permissions_manager = get_permissions_manager()
    logger = logging.getLogger(__name__)
    
    @bot.check
    async def global_permission_check(ctx):
        """Global check that runs for all commands."""
        # Set correlation ID for this command interaction
        correlation_id = set_correlation_id()
        
        command_name = ctx.command.name if ctx.command else None
        
        if not command_name:
            return True
        
        logger.info(
            f"Processing command '{command_name}' from user {ctx.author} (ID: {ctx.author.id}) "
            f"in channel {ctx.channel.id}"
        )
        
        # Skip permission check for admin commands
        admin_commands = [
            "setpermission", "removepermission", "clearpermissions",
            "showpermissions", "exportpermissions", "importpermissions",
            "resetpermissions"
        ]
        if command_name in admin_commands:
            return True
        
        # Check permissions
        has_permission, reason = permissions_manager.check_permission(
            command_name,
            ctx.author,
            ctx.channel
        )
        
        if not has_permission:
            await ctx.send(f"🔒 Permission denied: {reason}")
            logger.info(
                f"Permission denied for {ctx.author} (ID: {ctx.author.id}) "
                f"to use command '{command_name}': {reason}"
            )
            return False
        
        return True
    
    logger.info("Permission hooks set up successfully")
