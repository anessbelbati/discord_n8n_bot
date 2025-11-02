"""
Modal Forms for Interactive Command Builder
Provides Discord UI modals for command creation
"""

import discord
from typing import Optional, List


class SimpleCommandModal(discord.ui.Modal, title="Create Simple Command"):
    """Modal for creating a simple command with no parameters."""

    command_name = discord.ui.TextInput(
        label="Command Name",
        placeholder="e.g., ping, status, hello",
        required=True,
        min_length=2,
        max_length=32,
        style=discord.TextStyle.short
    )

    description = discord.ui.TextInput(
        label="Command Description",
        placeholder="What does this command do?",
        required=True,
        min_length=5,
        max_length=100,
        style=discord.TextStyle.short
    )

    webhook_endpoint = discord.ui.TextInput(
        label="n8n Webhook Endpoint",
        placeholder="e.g., my-webhook or https://n8n.example.com/webhook/abc123",
        required=True,
        min_length=3,
        max_length=200,
        style=discord.TextStyle.short
    )

    http_method = discord.ui.TextInput(
        label="HTTP Method",
        placeholder="GET, POST, PUT, DELETE, or PATCH (default: POST)",
        required=False,
        default="POST",
        min_length=3,
        max_length=10,
        style=discord.TextStyle.short
    )

    async def on_submit(self, interaction: discord.Interaction):
        """Handle form submission."""
        await interaction.response.defer()
        # The actual command creation will be handled by the view


class SingleParamCommandModal(discord.ui.Modal, title="Create Single Parameter Command"):
    """Modal for creating a command with one parameter."""

    command_name = discord.ui.TextInput(
        label="Command Name",
        placeholder="e.g., weather, translate, search",
        required=True,
        min_length=2,
        max_length=32,
        style=discord.TextStyle.short
    )

    description = discord.ui.TextInput(
        label="Command Description",
        placeholder="What does this command do?",
        required=True,
        min_length=5,
        max_length=100,
        style=discord.TextStyle.short
    )

    webhook_endpoint = discord.ui.TextInput(
        label="n8n Webhook Endpoint",
        placeholder="e.g., my-webhook or https://n8n.example.com/webhook/abc123",
        required=True,
        min_length=3,
        max_length=200,
        style=discord.TextStyle.short
    )

    param_name = discord.ui.TextInput(
        label="Parameter Name",
        placeholder="e.g., city, text, query",
        required=True,
        min_length=1,
        max_length=32,
        style=discord.TextStyle.short
    )

    param_description = discord.ui.TextInput(
        label="Parameter Description",
        placeholder="What is this parameter for?",
        required=True,
        min_length=3,
        max_length=100,
        style=discord.TextStyle.short
    )

    async def on_submit(self, interaction: discord.Interaction):
        """Handle form submission."""
        await interaction.response.defer()


class MultiParamCommandModal(discord.ui.Modal, title="Create Multi-Parameter Command"):
    """Modal for creating a command with multiple parameters."""

    command_name = discord.ui.TextInput(
        label="Command Name",
        placeholder="e.g., create, update, send",
        required=True,
        min_length=2,
        max_length=32,
        style=discord.TextStyle.short
    )

    description = discord.ui.TextInput(
        label="Command Description",
        placeholder="What does this command do?",
        required=True,
        min_length=5,
        max_length=100,
        style=discord.TextStyle.short
    )

    webhook_endpoint = discord.ui.TextInput(
        label="n8n Webhook Endpoint",
        placeholder="e.g., my-webhook or https://n8n.example.com/webhook/abc123",
        required=True,
        min_length=3,
        max_length=200,
        style=discord.TextStyle.short
    )

    parameters = discord.ui.TextInput(
        label="Parameters (comma-separated)",
        placeholder="name:Name, email:Email address, message:Your message",
        required=True,
        min_length=3,
        max_length=500,
        style=discord.TextStyle.paragraph
    )

    async def on_submit(self, interaction: discord.Interaction):
        """Handle form submission."""
        await interaction.response.defer()


class FileUploadCommandModal(discord.ui.Modal, title="Create File Upload Command"):
    """Modal for creating a command that accepts file uploads."""

    command_name = discord.ui.TextInput(
        label="Command Name",
        placeholder="e.g., upload, submit, attach",
        required=True,
        min_length=2,
        max_length=32,
        style=discord.TextStyle.short
    )

    description = discord.ui.TextInput(
        label="Command Description",
        placeholder="What does this command do?",
        required=True,
        min_length=5,
        max_length=100,
        style=discord.TextStyle.short
    )

    webhook_endpoint = discord.ui.TextInput(
        label="n8n Webhook Endpoint",
        placeholder="e.g., file-upload or https://n8n.example.com/webhook/abc123",
        required=True,
        min_length=3,
        max_length=200,
        style=discord.TextStyle.short
    )

    http_method = discord.ui.TextInput(
        label="HTTP Method",
        placeholder="POST, PUT, or PATCH (default: POST)",
        required=False,
        default="POST",
        min_length=3,
        max_length=10,
        style=discord.TextStyle.short
    )

    parameters = discord.ui.TextInput(
        label="Additional Parameters (optional)",
        placeholder="name:Name, category:File category (comma-separated)",
        required=False,
        max_length=500,
        style=discord.TextStyle.paragraph
    )

    async def on_submit(self, interaction: discord.Interaction):
        """Handle form submission."""
        await interaction.response.defer()


class AsyncCommandModal(discord.ui.Modal, title="Create Async Command"):
    """Modal for creating a long-running async command."""

    command_name = discord.ui.TextInput(
        label="Command Name",
        placeholder="e.g., process, analyze, generate",
        required=True,
        min_length=2,
        max_length=32,
        style=discord.TextStyle.short
    )

    description = discord.ui.TextInput(
        label="Command Description",
        placeholder="What does this long-running task do?",
        required=True,
        min_length=5,
        max_length=100,
        style=discord.TextStyle.short
    )

    webhook_endpoint = discord.ui.TextInput(
        label="n8n Webhook Endpoint",
        placeholder="e.g., async-task or https://n8n.example.com/webhook/abc123",
        required=True,
        min_length=3,
        max_length=200,
        style=discord.TextStyle.short
    )

    parameters = discord.ui.TextInput(
        label="Parameters (comma-separated)",
        placeholder="name:Name, data:Data to process (comma-separated)",
        required=False,
        max_length=500,
        style=discord.TextStyle.paragraph
    )

    async def on_submit(self, interaction: discord.Interaction):
        """Handle form submission."""
        await interaction.response.defer()


COMMAND_TYPE_VIEW_TIMEOUT = 180
COMMAND_TYPE_BUTTON_LABELS = [
    "Simple Command",
    "Single Parameter",
    "Multiple Parameters",
    "File Upload",
    "Async Command",
    "Cancel",
]


class CommandTypeSelectView(discord.ui.View):
    """View with buttons for selecting command type."""

    DEFAULT_TIMEOUT = COMMAND_TYPE_VIEW_TIMEOUT
    BUTTON_LABELS = COMMAND_TYPE_BUTTON_LABELS

    def __init__(self, timeout=DEFAULT_TIMEOUT):
        super().__init__(timeout=timeout)
        self.selected_type = None
        self.modal_data = None

    @discord.ui.button(label="Simple Command", style=discord.ButtonStyle.primary, emoji="⚡")
    async def simple_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show modal for simple command creation."""
        modal = SimpleCommandModal()
        await interaction.response.send_modal(modal)
        await modal.wait()
        self.selected_type = "simple"
        self.modal_data = {
            "command_name": modal.command_name.value,
            "description": modal.description.value,
            "webhook_endpoint": modal.webhook_endpoint.value,
            "http_method": modal.http_method.value or "POST"
        }
        self.stop()

    @discord.ui.button(label="Single Parameter", style=discord.ButtonStyle.primary, emoji="1️⃣")
    async def single_param_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show modal for single parameter command creation."""
        modal = SingleParamCommandModal()
        await interaction.response.send_modal(modal)
        await modal.wait()
        self.selected_type = "single_param"
        self.modal_data = {
            "command_name": modal.command_name.value,
            "description": modal.description.value,
            "webhook_endpoint": modal.webhook_endpoint.value,
            "param_name": modal.param_name.value,
            "param_description": modal.param_description.value
        }
        self.stop()

    @discord.ui.button(label="Multiple Parameters", style=discord.ButtonStyle.primary, emoji="🔢")
    async def multi_param_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show modal for multi-parameter command creation."""
        modal = MultiParamCommandModal()
        await interaction.response.send_modal(modal)
        await modal.wait()
        self.selected_type = "multi_param"
        self.modal_data = {
            "command_name": modal.command_name.value,
            "description": modal.description.value,
            "webhook_endpoint": modal.webhook_endpoint.value,
            "parameters": modal.parameters.value
        }
        self.stop()

    @discord.ui.button(label="File Upload", style=discord.ButtonStyle.success, emoji="📎")
    async def file_upload_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show modal for file upload command creation."""
        modal = FileUploadCommandModal()
        await interaction.response.send_modal(modal)
        await modal.wait()
        self.selected_type = "file_upload"
        self.modal_data = {
            "command_name": modal.command_name.value,
            "description": modal.description.value,
            "webhook_endpoint": modal.webhook_endpoint.value,
            "http_method": modal.http_method.value or "POST",
            "parameters": modal.parameters.value or ""
        }
        self.stop()

    @discord.ui.button(label="Async Command", style=discord.ButtonStyle.danger, emoji="⏳")
    async def async_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show modal for async command creation."""
        modal = AsyncCommandModal()
        await interaction.response.send_modal(modal)
        await modal.wait()
        self.selected_type = "async_command"
        self.modal_data = {
            "command_name": modal.command_name.value,
            "description": modal.description.value,
            "webhook_endpoint": modal.webhook_endpoint.value,
            "parameters": modal.parameters.value or ""
        }
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary, emoji="❌", row=1)
    async def cancel_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Cancel command creation."""
        await interaction.response.send_message("❌ Command creation cancelled.", ephemeral=True)
        self.selected_type = None
        self.stop()
