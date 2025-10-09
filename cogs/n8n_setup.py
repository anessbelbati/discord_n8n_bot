"""
n8n Setup and Configuration Cog
Handles n8n instance connection and configuration
"""

import discord
from discord.ext import commands
from typing import Optional
import logging
import asyncio

from bot.n8n_client import N8nClient, N8nAPIError
from bot.config import BotConfig
from bot.command_config import CommandNames

logger = logging.getLogger(__name__)

class N8nSetupCog(commands.Cog):
    """n8n configuration and management commands."""
    
    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()
        
        # Cache for workflow autocomplete (TTL: 30 seconds)
        self._workflow_cache = []
        self._workflow_cache_time = 0
        self._workflow_cache_ttl = 30  # seconds
        
        # Initialize n8n client from environment variables if available
        self._init_n8n_client()
        
        # Register slash commands to the shared group (created in bot.py)
        bot.n8n_command_group.command(name="setup", description="Check n8n connection status")(self.setup_n8n_slash)
        bot.n8n_command_group.command(name="status", description="Show n8n instance status")(self.n8n_status_slash)
        bot.n8n_command_group.command(name="workflows", description="List n8n workflows")(self.n8n_workflows_slash)
        bot.n8n_command_group.command(name="importworkflow", description="Import n8n workflow from JSON file")(self.import_workflow_slash)
        
        # Register exportworkflow with autocomplete
        export_cmd = bot.n8n_command_group.command(name="exportworkflow", description="Export n8n workflow to JSON file")(self.export_workflow_slash)
        export_cmd.autocomplete('workflow')(self.workflow_autocomplete)
        
        # Register visualize with autocomplete and view parameter
        visualize_cmd = bot.n8n_command_group.command(
            name="visualize", 
            description="🎨 Interactive workflow visualizer with multiple view modes"
        )(self.visualize_workflow_slash)
        visualize_cmd.autocomplete('workflow')(self.workflow_autocomplete)
    
    def _check_permissions(self, interaction: discord.Interaction) -> bool:
        """
        Check if user has admin permissions.
        Works for both guild and DM contexts.
        
        Args:
            interaction: Discord interaction
        
        Returns:
            True if user has permissions, False otherwise
        """
        # In DMs, check if user is bot owner or has admin role in any mutual guild
        if not interaction.guild:
            # For DM, you could check bot owner or implement custom logic
            # For now, allow all users in DM (you can restrict this later)
            return True
        
        # In guild, check for administrator permission
        return interaction.user.guild_permissions.administrator
    
    def _init_n8n_client(self):
        """Initialize n8n client from environment variables."""
        if self.config.N8N_BASE_URL and self.config.N8N_API_KEY:
            try:
                self.bot.n8n_client = N8nClient(
                    self.config.N8N_BASE_URL,
                    self.config.N8N_API_KEY
                )
                self.bot.logger.info(f"✅ n8n client initialized: {self.config.N8N_BASE_URL}")
            except Exception as e:
                self.bot.logger.error(f"Failed to initialize n8n client: {e}")
        else:
            self.bot.logger.warning("⚠️ N8N_BASE_URL or N8N_API_KEY not set in environment")
    
    # @commands.command(name=CommandNames.SETUP_N8N)
    @commands.has_permissions(administrator=True)
    async def setup_n8n(self, ctx):
        """
        🔧 Check n8n connection status
        
        Shows the current n8n configuration loaded from environment variables.
        
        **Configuration:**
        - Set `N8N_BASE_URL` in your .env file (e.g., https://n8n.example.com)
        - Set `N8N_API_KEY` in your .env file (create in n8n Settings → API)
        
        Usage:
            !setup_n8n
        
        Example:
            !setup_n8n
            → Shows connection status
        """
        embed = discord.Embed(
            title="🔧 n8n Configuration Status",
            color=0x00ff00 if hasattr(self.bot, 'n8n_client') else 0xff0000
        )
        
        # Check configuration
        base_url = self.config.N8N_BASE_URL
        api_key = self.config.N8N_API_KEY
        
        if base_url and api_key:
            embed.add_field(
                name="✅ Status",
                value="n8n is configured and ready!",
                inline=False
            )
            embed.add_field(
                name="📍 Base URL",
                value=f"`{base_url}`",
                inline=False
            )
            embed.add_field(
                name="🔑 API Key",
                value=f"`{'*' * 20}` (hidden)",
                inline=False
            )
            
            # Test connection
            if hasattr(self.bot, 'n8n_client'):
                try:
                    workflows = await self.bot.n8n_client.get_workflows()
                    embed.add_field(
                        name="📊 Connection Test",
                        value=f"✅ Connected! Found {len(workflows)} workflows.",
                        inline=False
                    )
                except Exception as e:
                    embed.add_field(
                        name="⚠️ Connection Test",
                        value=f"Failed: {str(e)}",
                        inline=False
                    )
        else:
            embed.description = "⚠️ n8n is not configured"
            embed.add_field(
                name="� Setup Instructions",
                value="Add these to your `.env` file:\n"
                      "```\n"
                      "N8N_BASE_URL=https://n8n.zelipt.me\n"
                      "N8N_API_KEY=your_api_key_here\n"
                      "```\n"
                      "Then restart the bot.",
                inline=False
            )
            
            missing = []
            if not base_url:
                missing.append("❌ N8N_BASE_URL not set")
            if not api_key:
                missing.append("❌ N8N_API_KEY not set")
            
            embed.add_field(
                name="Missing Configuration",
                value="\n".join(missing),
                inline=False
            )
        
        await ctx.send(embed=embed)
    
    # @commands.command(name=CommandNames.N8N_STATUS)
    @commands.has_permissions(administrator=True)
    async def n8n_status(self, ctx):
        """
        📊 Check n8n connection status
        
        Shows whether the bot is connected to n8n and basic statistics.
        
        Usage:
            !n8n_status
        """
        if not hasattr(self.bot, 'n8n_client'):
            embed = discord.Embed(
                title="❌ n8n Not Configured",
                description="n8n has not been set up yet.",
                color=0xff0000
            )
            
            embed.add_field(
                name="🔧 Setup Required",
                value="Run `!setup_n8n` to configure your n8n connection.",
                inline=False
            )
            
            await ctx.send(embed=embed)
            return
        
        # Test connection
        status_msg = await ctx.send("⏳ Checking n8n connection...")
        
        try:
            is_connected = await self.bot.n8n_client.test_connection()
            
            if is_connected:
                # Get workflows
                workflows = await self.bot.n8n_client.get_workflows()
                active_workflows = [w for w in workflows if w.get('active', False)]
                
                embed = discord.Embed(
                    title="✅ n8n Status: Connected",
                    description="Connection is healthy and operational.",
                    color=0x00ff00
                )
                
                embed.add_field(
                    name="🌐 URL",
                    value=f"`{self.bot.n8n_client.base_url}`",
                    inline=False
                )
                
                embed.add_field(
                    name="📊 Total Workflows",
                    value=str(len(workflows)),
                    inline=True
                )
                
                embed.add_field(
                    name="✅ Active Workflows",
                    value=str(len(active_workflows)),
                    inline=True
                )
                
                embed.set_footer(text=f"Requested by {ctx.author.name}")
                
                await status_msg.delete()
                await ctx.send(embed=embed)
            else:
                await status_msg.delete()
                
                embed = discord.Embed(
                    title="❌ n8n Status: Disconnected",
                    description="Connection test failed.",
                    color=0xff0000
                )
                
                embed.add_field(
                    name="🔄 Troubleshooting",
                    value="• Run `!setup_n8n` to reconfigure\n"
                          "• Check n8n server is running\n"
                          "• Verify API key is still valid",
                    inline=False
                )
                
                await ctx.send(embed=embed)
                
        except N8nAPIError as e:
            await status_msg.delete()
            await ctx.send(f"❌ n8n API Error: {e.message} (Status: {e.status_code})")
        except Exception as e:
            await status_msg.delete()
            await ctx.send(f"❌ Error checking n8n status: {str(e)}")
    
    # @commands.command(name=CommandNames.N8N_WORKFLOWS)
    @commands.has_permissions(administrator=True)
    async def n8n_workflows(self, ctx, page: int = 1):
        """
        📋 List n8n workflows
        
        Shows all workflows from your n8n instance.
        
        Usage:
            !n8n_workflows [page]
        
        Example:
            !n8n_workflows        → Show page 1
            !n8n_workflows 2      → Show page 2
        """
        if not hasattr(self.bot, 'n8n_client'):
            await ctx.send("❌ n8n not configured. Run `!setup_n8n` first.")
            return
        
        try:
            workflows = await self.bot.n8n_client.get_workflows()
            
            if not workflows:
                embed = discord.Embed(
                    title="📋 n8n Workflows",
                    description="No workflows found in your n8n instance.",
                    color=0x3498db
                )
                await ctx.send(embed=embed)
                return
            
            # Pagination
            per_page = 10
            total_pages = (len(workflows) + per_page - 1) // per_page
            page = max(1, min(page, total_pages))
            
            start_idx = (page - 1) * per_page
            end_idx = start_idx + per_page
            page_workflows = workflows[start_idx:end_idx]
            
            embed = discord.Embed(
                title="📋 n8n Workflows",
                description=f"Showing {len(page_workflows)} of {len(workflows)} workflows",
                color=0x3498db
            )
            
            for workflow in page_workflows:
                status = "✅ Active" if workflow.get('active', False) else "⏸️ Inactive"
                nodes = len(workflow.get('nodes', []))
                
                embed.add_field(
                    name=f"{workflow.get('name', 'Unnamed')}",
                    value=f"**ID:** `{workflow.get('id')}`\n"
                          f"**Status:** {status}\n"
                          f"**Nodes:** {nodes}",
                    inline=False
                )
            
            embed.set_footer(text=f"Page {page}/{total_pages} • Use !n8n_workflows [page] to navigate")
            
            await ctx.send(embed=embed)
            
        except N8nAPIError as e:
            await ctx.send(f"❌ n8n API Error: {e.message}")
        except Exception as e:
            await ctx.send(f"❌ Error listing workflows: {str(e)}")

    # =========================================================================
    # SLASH COMMAND WRAPPERS
    # =========================================================================
    
    async def setup_n8n_slash(self, interaction: discord.Interaction):
        """Check n8n connection status (slash command)."""
        # Check admin permissions
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        embed = discord.Embed(
            title="🔧 n8n Configuration Status",
            color=0x00ff00 if hasattr(self.bot, 'n8n_client') else 0xff0000
        )
        
        if hasattr(self.bot, 'n8n_client'):
            embed.add_field(name="Status", value="✅ Connected", inline=False)
            embed.add_field(name="Base URL", value=self.config.N8N_BASE_URL, inline=False)
            embed.add_field(name="API Key", value="✅ Configured (hidden)", inline=False)
        else:
            embed.add_field(name="Status", value="❌ Not Connected", inline=False)
            embed.add_field(
                name="Setup Instructions",
                value="1. Set `N8N_BASE_URL` in your .env file\n"
                      "2. Set `N8N_API_KEY` in your .env file\n"
                      "3. Restart the bot",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def n8n_status_slash(self, interaction: discord.Interaction):
        """Show n8n instance status (slash command)."""
        # Check admin permissions
        if not self._check_permissions(interaction):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        if not hasattr(self.bot, 'n8n_client'):
            await interaction.response.send_message(
                "❌ n8n client not initialized. Use `/n8n setup` to configure.",
                ephemeral=True
            )
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            health = await self.bot.n8n_client.get_health()
            
            embed = discord.Embed(
                title="🏥 n8n Instance Health",
                color=0x00ff00 if health.get('status') == 'ok' else 0xff0000
            )
            
            embed.add_field(name="Status", value=health.get('status', 'unknown'), inline=True)
            embed.add_field(name="Base URL", value=self.config.N8N_BASE_URL, inline=False)
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except N8nAPIError as e:
            await interaction.followup.send(f"❌ n8n API Error: {e.message}", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Error checking status: {str(e)}", ephemeral=True)
    
    async def n8n_workflows_slash(self, interaction: discord.Interaction, page: int = 1):
        """List n8n workflows (slash command)."""
        # Check admin permissions
        if not self._check_permissions(interaction):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        if not hasattr(self.bot, 'n8n_client'):
            await interaction.response.send_message(
                "❌ n8n client not initialized. Use `/n8n setup` to configure.",
                ephemeral=True
            )
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            workflows = await self.bot.n8n_client.list_workflows()
            
            if not workflows:
                await interaction.followup.send("📝 No workflows found in n8n instance.", ephemeral=True)
                return
            
            # Pagination
            per_page = 10
            total_pages = (len(workflows) + per_page - 1) // per_page
            page = max(1, min(page, total_pages))
            start_idx = (page - 1) * per_page
            end_idx = start_idx + per_page
            page_workflows = workflows[start_idx:end_idx]
            
            embed = discord.Embed(
                title=f"📋 n8n Workflows ({len(workflows)} total)",
                color=0x00ff00
            )
            
            for workflow in page_workflows:
                status = "✅ Active" if workflow.get('active') else "⏸️ Inactive"
                nodes = len(workflow.get('nodes', []))
                
                embed.add_field(
                    name=f"{workflow.get('name', 'Unnamed')}",
                    value=f"**ID:** `{workflow.get('id')}`\n"
                          f"**Status:** {status}\n"
                          f"**Nodes:** {nodes}",
                    inline=False
                )
            
            embed.set_footer(text=f"Page {page}/{total_pages}")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except N8nAPIError as e:
            await interaction.followup.send(f"❌ n8n API Error: {e.message}", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Error listing workflows: {str(e)}", ephemeral=True)
    
    async def import_workflow_slash(
        self, 
        interaction: discord.Interaction, 
        workflow_file: discord.Attachment,
        activate: bool = True
    ):
        """
        Import n8n workflow from JSON file (slash command).
        
        Args:
            workflow_file: JSON file containing workflow definition
            activate: Whether to activate the workflow after import (default: True)
        """
        # Check admin permissions
        if not self._check_permissions(interaction):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        if not hasattr(self.bot, 'n8n_client'):
            await interaction.response.send_message(
                "❌ n8n client not initialized. Use `/n8n setup` to configure.",
                ephemeral=True
            )
            return
        
        # Verify it's a JSON file
        if not workflow_file.filename.lower().endswith('.json'):
            await interaction.response.send_message(
                "❌ File must be a .json file",
                ephemeral=True
            )
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Download the file content
            file_content = await workflow_file.read()
            
            # Parse JSON
            import json
            try:
                workflow_json = json.loads(file_content.decode('utf-8'))
            except json.JSONDecodeError as e:
                await interaction.followup.send(
                    f"❌ Invalid JSON file: {str(e)}",
                    ephemeral=True
                )
                return
            
            # Import the workflow
            workflow_id = await self.bot.n8n_client.import_workflow(workflow_json, activate=activate)
            
            # Get workflow name
            workflow_name = workflow_json.get('name', 'Unnamed Workflow')
            
            # Success message
            embed = discord.Embed(
                title="✅ Workflow Imported Successfully",
                color=0x00ff00
            )
            
            embed.add_field(name="Workflow Name", value=workflow_name, inline=False)
            embed.add_field(name="Workflow ID", value=f"`{workflow_id}`", inline=False)
            embed.add_field(name="Status", value="✅ Active" if activate else "⏸️ Inactive", inline=False)
            embed.add_field(
                name="📝 Next Steps",
                value=(
                    f"• View in n8n: `{self.config.N8N_BASE_URL}/workflow/{workflow_id}`\n"
                    f"• Test the workflow in n8n\n"
                    f"• Configure any required credentials"
                ),
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except N8nAPIError as e:
            await interaction.followup.send(
                f"❌ n8n API Error: {e.message}\n\n"
                f"Make sure your workflow JSON is valid and compatible with your n8n version.",
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(
                f"❌ Error importing workflow: {str(e)}",
                ephemeral=True
            )
    
    async def workflow_autocomplete(
        self,
        interaction: discord.Interaction,
        current: str
    ) -> list[discord.app_commands.Choice[str]]:
        """
        Autocomplete for workflow selection - shows workflow names and returns IDs.
        Uses caching to avoid slow API calls.
        """
        try:
            # Quick validation
            if not hasattr(self.bot, 'n8n_client'):
                logger.warning("Autocomplete called but n8n_client not initialized")
                return []
            
            logger.debug(f"Autocomplete called with current: '{current}'")
            
            # Check cache first
            import time
            current_time = time.time()
            if current_time - self._workflow_cache_time < self._workflow_cache_ttl and self._workflow_cache:
                workflows = self._workflow_cache
                logger.debug(f"Using cached workflows ({len(workflows)} items)")
            else:
                # Fetch fresh data
                try:
                    workflows = await asyncio.wait_for(
                        self.bot.n8n_client.get_workflows(),
                        timeout=2.0  # Shorter timeout since we have cache fallback
                    )
                    # Update cache
                    self._workflow_cache = workflows
                    self._workflow_cache_time = current_time
                    logger.debug(f"Fetched and cached {len(workflows)} workflows")
                except asyncio.TimeoutError:
                    logger.error("Workflow fetch timed out")
                    # Use stale cache if available
                    if self._workflow_cache:
                        logger.debug("Using stale cache")
                        workflows = self._workflow_cache
                    else:
                        return [discord.app_commands.Choice(name="⚠️ Loading timed out", value="error")]
            
            # Filter workflows based on current input
            if current:
                filtered = []
                current_lower = current.lower()
                for w in workflows:
                    name = w.get('name', '').lower()
                    wf_id = str(w.get('id', ''))
                    if current_lower in name or current in wf_id:
                        filtered.append(w)
                workflows = filtered
                logger.debug(f"Filtered to {len(workflows)} workflows")
            
            # Return up to 25 choices (Discord limit)
            choices = []
            for workflow in workflows[:25]:
                name = workflow.get('name', 'Unnamed')
                wf_id = str(workflow.get('id', ''))
                
                if not wf_id:
                    continue
                    
                active = workflow.get('active', False)
                status = "✅" if active else "⏸️"
                
                # Show name with status, but return the ID as value
                display_name = f"{status} {name}"
                if len(display_name) > 100:
                    display_name = display_name[:97] + "..."
                
                choices.append(
                    discord.app_commands.Choice(
                        name=display_name,
                        value=wf_id[:100]
                    )
                )
            
            logger.debug(f"Returning {len(choices)} choices")
            return choices
            
        except Exception as e:
            logger.error(f"Error in workflow autocomplete: {e}", exc_info=True)
            return []
    
    async def export_workflow_slash(
        self,
        interaction: discord.Interaction,
        workflow: str
    ):
        """
        Export n8n workflow to JSON file (slash command).
        
        Args:
            workflow: The workflow name or ID (autocomplete enabled)
        """
        # Check admin permissions
        if not self._check_permissions(interaction):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        if not hasattr(self.bot, 'n8n_client'):
            await interaction.response.send_message(
                "❌ n8n client not initialized. Use `/n8n setup` to configure.",
                ephemeral=True
            )
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Get the workflow (workflow parameter is the ID from autocomplete)
            workflow_data = await self.bot.n8n_client.get_workflow(workflow)
            
            if not workflow_data:
                await interaction.followup.send(
                    f"❌ Workflow not found: `{workflow}`",
                    ephemeral=True
                )
                return
            
            # Convert to JSON
            import json
            from pathlib import Path
            import tempfile
            
            workflow_name = workflow_data.get('name', 'workflow')
            # Sanitize filename
            safe_name = "".join(c for c in workflow_name if c.isalnum() or c in (' ', '-', '_')).strip()
            filename = f"{safe_name}_{workflow}.json"
            
            # Create temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
                json.dump(workflow_data, f, indent=2)
                temp_path = Path(f.name)
            
            # Send the file
            await interaction.followup.send(
                content=f"📥 Exported workflow: **{workflow_name}**",
                file=discord.File(temp_path, filename=filename),
                ephemeral=True
            )
            
            # Clean up temp file
            temp_path.unlink()
            
        except N8nAPIError as e:
            await interaction.followup.send(
                f"❌ n8n API Error: {e.message}",
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(
                f"❌ Error exporting workflow: {str(e)}",
                ephemeral=True
            )
    
    async def visualize_workflow_slash(
        self,
        interaction: discord.Interaction,
        workflow: str,
        format: str = "compact"
    ):
        """
        Visualize workflow structure with nodes and connections.
        
        Args:
            workflow: The workflow ID (from autocomplete)
            format: Display format - 'compact' or 'detailed' (default: compact)
        """
        # Check permissions
        if not self._check_permissions(interaction):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        if not hasattr(self.bot, 'n8n_client'):
            await interaction.response.send_message(
                "❌ n8n client not initialized. Use `/n8n setup` to configure.",
                ephemeral=True
            )
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Get workflow data
            workflow_data = await self.bot.n8n_client.get_workflow(workflow)
            
            if not workflow_data:
                await interaction.followup.send(
                    f"❌ Workflow not found: `{workflow}`",
                    ephemeral=True
                )
                return
            
            # Parse workflow structure
            workflow_name = workflow_data.get('name', 'Unnamed Workflow')
            nodes = workflow_data.get('nodes', [])
            connections = workflow_data.get('connections', {})
            
            if not nodes:
                await interaction.followup.send(
                    f"❌ Workflow **{workflow_name}** has no nodes to visualize.",
                    ephemeral=True
                )
                return
            
            # Build visualization
            visualization = self._build_workflow_visualization(
                workflow_name, nodes, connections, format
            )
            
            # Create embed with gradient color
            embed = discord.Embed(
                title=f"🎨 Workflow Visualization: {workflow_name}",
                description="*Enhanced visual representation of your n8n workflow*",
                color=0x7289DA  # Discord blurple
            )
            
            # Add workflow info with enhanced formatting
            active = workflow_data.get('active', False)
            status_emoji = "✅ ACTIVE" if active else "⏸️ INACTIVE"
            
            # Count connections
            total_connections = sum(len(v) for k, v in connections.items())
            
            embed.add_field(
                name="� Workflow Metrics",
                value=f"```yaml\n"
                      f"Status:      {status_emoji}\n"
                      f"Nodes:       {len(nodes)} total\n"
                      f"Connections: {total_connections} links\n"
                      f"Format:      {format.upper()}\n"
                      f"```",
                inline=False
            )
            
            # Split visualization into chunks if needed (Discord embed field limit: 1024 chars)
            chunks = self._split_text(visualization, 1024)
            
            for i, chunk in enumerate(chunks):
                if i == 0:
                    field_name = "🎯 Execution Flow"
                else:
                    field_name = f"� Flow Continued ({i+1}/{len(chunks)})"
                    
                embed.add_field(
                    name=field_name,
                    value=f"```\n{chunk}\n```",
                    inline=False
                )
            
            # Enhanced legend with all symbols
            legend = (
                "**🗺️ Symbol Guide:**\n"
                "```\n"
                "═══▶  Main flow path\n"
                "═⚠═▶  Error handler\n"
                "═↻═▶  Fallback path\n"
                "↻     Loop detected\n"
                "🟢    Active node\n"
                "🔴    Disabled node\n"
                "🏁    Flow endpoint\n"
                "🚀    Start node\n"
                "╔═╗   Node container\n"
                "├─╼   Branch point\n"
                "└─╼   Last branch\n"
                "```"
            )
            embed.add_field(name="📖 Visual Legend", value=legend, inline=False)
            
            # Add tips
            tips = (
                "💡 **Pro Tips:**\n"
                "• Use `format: detailed` for boxed node view\n"
                "• Check disconnected nodes for errors\n"
                "• Look for loop symbols (↻) for circular flows\n"
                "• Export workflow for full JSON structure"
            )
            embed.add_field(name="💡 Tips", value=tips, inline=False)
            
            embed.set_footer(
                text=f"Workflow ID: {workflow} | Enhanced Visualization Mode",
                icon_url="https://n8n.io/favicon.ico"
            )
            
            # Add timestamp
            embed.timestamp = discord.utils.utcnow()
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except N8nAPIError as e:
            await interaction.followup.send(
                f"❌ n8n API Error: {e.message}",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error visualizing workflow: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ Error visualizing workflow: {str(e)}",
                ephemeral=True
            )
    
    def _build_workflow_visualization(
        self, 
        workflow_name: str, 
        nodes: list, 
        connections: dict, 
        format_type: str
    ) -> str:
        """
        Build ENHANCED ASCII visualization of workflow structure with crazy visuals!
        
        Args:
            workflow_name: Name of the workflow
            nodes: List of node objects
            connections: Connection mapping
            format_type: 'compact' or 'detailed'
        
        Returns:
            String representation of workflow visualization
        """
        # Node type to emoji mapping
        NODE_ICONS = {
            'trigger': '🎯',
            'webhook': '🔗',
            'discord': '💬',
            'http': '🌐',
            'code': '⚙️',
            'function': '🔧',
            'if': '❓',
            'switch': '🔀',
            'merge': '🔄',
            'set': '📝',
            'filter': '🔍',
            'split': '✂️',
            'aggregate': '📊',
            'loop': '🔁',
            'error': '⚠️',
            'email': '📧',
            'database': '💾',
            'mysql': '🐬',
            'postgres': '🐘',
            'mongodb': '🍃',
            'redis': '🔴',
            'schedule': '⏰',
            'cron': '📅',
            'wait': '⏸️',
            'default': '📦'
        }
        
        # Build node lookup
        node_map = {node['name']: node for node in nodes}
        
        # Build connection graph with connection types
        graph = {}  # {source: [(target, connection_type), ...]}
        
        for source_name, outputs in connections.items():
            if source_name not in graph:
                graph[source_name] = []
            
            # connections structure: {"Node Name": {"main": [[ {"node": "Target", ...} ]]}}
            for output_name, output_arrays in outputs.items():
                # output_arrays is a list of lists (for multiple outputs)
                if isinstance(output_arrays, list):
                    for output_array in output_arrays:
                        if isinstance(output_array, list):
                            for conn in output_array:
                                if isinstance(conn, dict):
                                    target_node = conn.get('node')
                                    conn_type = conn.get('type', 'main')
                                    if target_node:
                                        graph[source_name].append((target_node, conn_type, output_name))
        
        # Find start nodes (nodes with no incoming connections)
        all_targets = set()
        for targets in graph.values():
            all_targets.update([t[0] for t in targets])
        
        start_nodes = [node['name'] for node in nodes if node['name'] not in all_targets]
        
        if not start_nodes:
            # Fallback: use first node if no clear start
            start_nodes = [nodes[0]['name']]
        
        # Build visualization
        lines = []
        visited = set()
        node_depths = {}  # Track depth for each node
        
        def get_node_icon(node_type: str) -> str:
            """Get emoji icon for node type."""
            type_lower = node_type.lower()
            for key, icon in NODE_ICONS.items():
                if key in type_lower:
                    return icon
            return NODE_ICONS['default']
        
        def get_status_indicator(node: dict) -> str:
            """Get status indicator for node."""
            disabled = node.get('disabled', False)
            if disabled:
                return '🔴'
            return '🟢'
        
        def get_node_label(node_name: str, depth: int = 0) -> str:
            """Get beautifully formatted node label with box drawing."""
            node = node_map.get(node_name, {})
            node_type = node.get('type', 'Unknown')
            icon = get_node_icon(node_type)
            status = get_status_indicator(node)
            
            if format_type == 'detailed':
                disabled = node.get('disabled', False)
                type_display = node_type
                
                # Add execution count if available
                notes = node.get('notes', '')
                position = node.get('position', [0, 0])
                
                status_text = "DISABLED" if disabled else "ACTIVE"
                
                # Create boxed node
                box_top = "╔" + "═" * (len(node_name) + 4) + "╗"
                box_mid = f"║ {icon} {status} {node_name} ║"
                box_bot = "╚" + "═" * (len(node_name) + 4) + "╝"
                type_line = f"   └─ Type: {type_display}"
                status_line = f"   └─ Status: {status_text}"
                
                return f"{box_top}\n{box_mid}\n{box_bot}\n{type_line}\n{status_line}"
            else:
                # Compact with emoji and status
                type_short = node_type.split('.')[-1]
                return f"{icon} {status} {node_name} [{type_short}]"
        
        def get_connection_symbol(conn_type: str, output_name: str) -> str:
            """Get symbol for connection type."""
            if output_name == 'main':
                return '═══▶'
            elif 'error' in output_name.lower():
                return '═⚠═▶'
            elif 'fallback' in output_name.lower():
                return '═↻═▶'
            else:
                return '───▶'
        
        def visualize_node(node_name: str, prefix: str = "", is_last: bool = True, depth: int = 0):
            """Recursively visualize node and its connections with enhanced graphics."""
            node_depths[node_name] = depth
            
            if node_name in visited:
                # Loop detected - show with special symbol
                node = node_map.get(node_name, {})
                icon = get_node_icon(node.get('type', ''))
                connector = "└─╼" if is_last else "├─╼"
                lines.append(f"{prefix}{connector} {icon} {node_name} ↻ LOOP BACK")
                return
            
            visited.add(node_name)
            
            # Draw connection line
            if depth == 0:
                # Root node - special header
                lines.append("╭" + "─" * 50 + "╮")
                lines.append(f"│  🚀 START: {node_name}")
                lines.append("╰" + "─" * 50 + "╯")
            else:
                connector = "└─╼" if is_last else "├─╼"
                lines.append(f"{prefix}{connector} {get_node_label(node_name, depth)}")
            
            # Get connections
            targets = graph.get(node_name, [])
            
            if targets:
                extension = "    " if is_last else "│   "
                
                # Show connection count if multiple
                if len(targets) > 1:
                    branch_line = f"{prefix}{extension}╠═══ {len(targets)} branches ═══╣"
                    lines.append(branch_line)
                
                for i, (target, conn_type, output_name) in enumerate(targets):
                    is_last_target = (i == len(targets) - 1)
                    
                    # Draw connection arrow
                    arrow = get_connection_symbol(conn_type, output_name)
                    if not is_last_target:
                        lines.append(f"{prefix}{extension}│")
                        lines.append(f"{prefix}{extension}├─{arrow}")
                    else:
                        lines.append(f"{prefix}{extension}│")
                        lines.append(f"{prefix}{extension}└─{arrow}")
                    
                    visualize_node(target, prefix + extension, is_last_target, depth + 1)
            else:
                # End node - show terminus
                end_extension = "    " if is_last else "│   "
                lines.append(f"{prefix}{end_extension}╰──▶ 🏁 END")
        
        # Header
        lines.append("╔" + "═" * 60 + "╗")
        lines.append(f"║  📊 WORKFLOW: {workflow_name[:48]}")
        lines.append(f"║  🔢 Total Nodes: {len(nodes)}")
        lines.append(f"║  🔗 Total Connections: {sum(len(v) for v in graph.values())}")
        lines.append(f"║  🎯 Entry Points: {len(start_nodes)}")
        lines.append("╚" + "═" * 60 + "╝")
        lines.append("")
        
        # Visualize each start node
        for i, start_node in enumerate(start_nodes):
            if i > 0:
                lines.append("")
                lines.append("─" * 60)
                lines.append("")
            visualize_node(start_node, "", True, 0)
        
        # Add any orphaned nodes (nodes not connected)
        orphaned = [n['name'] for n in nodes if n['name'] not in visited]
        if orphaned:
            lines.append("")
            lines.append("╔" + "═" * 60 + "╗")
            lines.append("║  ⚠️  DISCONNECTED NODES (NOT IN FLOW)")
            lines.append("╚" + "═" * 60 + "╝")
            for node_name in orphaned:
                node = node_map.get(node_name, {})
                icon = get_node_icon(node.get('type', ''))
                status = get_status_indicator(node)
                lines.append(f"  🔸 {icon} {status} {node_name}")
        
        # Add statistics footer
        lines.append("")
        lines.append("╔" + "═" * 60 + "╗")
        lines.append("║  📈 FLOW STATISTICS")
        lines.append("╠" + "═" * 60 + "╣")
        
        # Count node types
        type_counts = {}
        for node in nodes:
            node_type = node.get('type', 'Unknown').split('.')[-1]
            type_counts[node_type] = type_counts.get(node_type, 0) + 1
        
        for node_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
            icon = get_node_icon(node_type)
            lines.append(f"║  {icon} {node_type}: {count}")
        
        # Max depth
        max_depth = max(node_depths.values()) if node_depths else 0
        lines.append(f"║  📏 Max Depth: {max_depth}")
        
        # Active vs disabled
        active = sum(1 for n in nodes if not n.get('disabled', False))
        disabled = len(nodes) - active
        lines.append(f"║  🟢 Active: {active}  🔴 Disabled: {disabled}")
        
        lines.append("╚" + "═" * 60 + "╝")
        
        return "\n".join(lines)
    
    def _create_overview_embed(self, workflow_name: str, workflow_id: str, nodes: list, connections: dict, active: bool, workflow_data: dict) -> discord.Embed:
        """Create a beautiful overview embed with key metrics and quick insights."""
        embed = discord.Embed(
            title=f"📊 {workflow_name}",
            description=f"*Workflow Overview & Key Metrics*",
            color=0x00D166 if active else 0x95A5A6  # Green if active, gray if inactive
        )
        
        # Status banner
        status_emoji = "🟢" if active else "🔴"
        status_text = "ACTIVE" if active else "INACTIVE"
        embed.add_field(
            name=f"{status_emoji} Status",
            value=f"```\n{status_text}\n```",
            inline=True
        )
        
        # Quick stats
        total_connections = sum(len(self._extract_targets_from_connections(v)) for v in connections.values())
        embed.add_field(
            name="📦 Nodes",
            value=f"```\n{len(nodes)}\n```",
            inline=True
        )
        embed.add_field(
            name="🔗 Links",
            value=f"```\n{total_connections}\n```",
            inline=True
        )
        
        # Node type breakdown (top 5)
        type_counts = {}
        for node in nodes:
            node_type = node.get('type', 'Unknown').split('.')[-1]
            type_counts[node_type] = type_counts.get(node_type, 0) + 1
        
        type_breakdown = "\n".join([
            f"{'🎯' if 'trigger' in t.lower() or 'webhook' in t.lower() else '⚙️'} {t}: {c}"
            for t, c in sorted(type_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        ])
        
        embed.add_field(
            name="📋 Node Types",
            value=type_breakdown or "No nodes",
            inline=False
        )
        
        # Workflow health check
        disabled_count = sum(1 for n in nodes if n.get('disabled', False))
        orphaned = self._find_orphaned_nodes(nodes, connections)
        health_issues = []
        
        if disabled_count > 0:
            health_issues.append(f"⚠️ {disabled_count} disabled node(s)")
        if orphaned:
            health_issues.append(f"⚠️ {len(orphaned)} disconnected node(s)")
        if not active:
            health_issues.append("⏸️ Workflow is inactive")
        
        if health_issues:
            embed.add_field(
                name="🔍 Health Check",
                value="\n".join(health_issues),
                inline=False
            )
        else:
            embed.add_field(
                name="✅ Health Check",
                value="All systems operational!",
                inline=False
            )
        
        # Quick actions guide
        embed.add_field(
            name="🎯 Quick Actions",
            value=(
                "📊 `/n8n visualize view:stats` - Detailed statistics\n"
                "🔀 `/n8n visualize view:flow` - See execution flow\n"
                "📦 `/n8n visualize view:nodes` - Browse all nodes\n"
                "📥 `/n8n exportworkflow` - Download JSON"
            ),
            inline=False
        )
        
        embed.set_footer(text=f"ID: {workflow_id} | View: Overview", icon_url="https://n8n.io/favicon.ico")
        embed.timestamp = discord.utils.utcnow()
        
        return embed
    
    def _create_flow_embed(self, workflow_name: str, workflow_id: str, nodes: list, connections: dict, active: bool) -> discord.Embed:
        """Create a flow diagram showing execution paths."""
        embed = discord.Embed(
            title=f"🔀 Flow: {workflow_name}",
            description="*Execution flow visualization*",
            color=0x3498DB
        )
        
        # Build simple flow diagram
        node_map = {node['name']: node for node in nodes}
        graph = {}
        
        for source, outputs in connections.items():
            targets = self._extract_targets_from_connections(outputs)
            if targets:
                graph[source] = targets
        
        # Find start nodes
        all_targets = set()
        for targets in graph.values():
            all_targets.update(targets)
        start_nodes = [n['name'] for n in nodes if n['name'] not in all_targets]
        
        if not start_nodes and nodes:
            start_nodes = [nodes[0]['name']]
        
        # Build compact flow
        flow_lines = []
        visited = set()
        
        def build_flow(node_name, depth=0, prefix=""):
            if depth > 10 or node_name in visited:  # Prevent infinite loops
                return
            visited.add(node_name)
            
            node = node_map.get(node_name, {})
            node_type = node.get('type', '').split('.')[-1]
            icon = self._get_node_icon_simple(node_type)
            disabled = "🔴" if node.get('disabled') else "🟢"
            
            indent = "  " * depth
            flow_lines.append(f"{indent}{icon}{disabled} {node_name}")
            
            targets = graph.get(node_name, [])
            for target in targets:
                flow_lines.append(f"{indent}  ↓")
                build_flow(target, depth + 1, prefix)
        
        # Build for each start node
        for start in start_nodes:
            build_flow(start)
            if len(start_nodes) > 1:
                flow_lines.append("─" * 30)
        
        # Split into chunks
        flow_text = "\n".join(flow_lines)
        chunks = self._split_text(flow_text, 1024)
        
        for i, chunk in enumerate(chunks[:3]):  # Limit to 3 fields
            field_name = "🎯 Execution Path" if i == 0 else f"Continued ({i+1})"
            embed.add_field(
                name=field_name,
                value=f"```\n{chunk}\n```",
                inline=False
            )
        
        # Add legend
        embed.add_field(
            name="📖 Legend",
            value="🟢 Active node\n🔴 Disabled node\n↓ Flow direction",
            inline=False
        )
        
        embed.set_footer(text=f"ID: {workflow_id} | View: Flow", icon_url="https://n8n.io/favicon.ico")
        embed.timestamp = discord.utils.utcnow()
        
        return embed
    
    def _create_nodes_embed(self, workflow_name: str, workflow_id: str, nodes: list, active: bool) -> discord.Embed:
        """Create a detailed node list embed."""
        embed = discord.Embed(
            title=f"📦 Nodes: {workflow_name}",
            description=f"*Complete node inventory ({len(nodes)} total)*",
            color=0x9B59B6
        )
        
        # Group nodes by type
        nodes_by_type = {}
        for node in nodes:
            node_type = node.get('type', 'Unknown').split('.')[-1]
            if node_type not in nodes_by_type:
                nodes_by_type[node_type] = []
            nodes_by_type[node_type].append(node)
        
        # Display nodes grouped by type
        field_count = 0
        for node_type, type_nodes in sorted(nodes_by_type.items())[:8]:  # Limit to 8 types
            icon = self._get_node_icon_simple(node_type)
            node_list = []
            
            for node in type_nodes[:10]:  # Max 10 nodes per type
                name = node.get('name', 'Unnamed')
                disabled = "🔴" if node.get('disabled') else "🟢"
                node_list.append(f"{disabled} {name}")
            
            if len(type_nodes) > 10:
                node_list.append(f"... and {len(type_nodes) - 10} more")
            
            embed.add_field(
                name=f"{icon} {node_type} ({len(type_nodes)})",
                value="\n".join(node_list) or "None",
                inline=True
            )
            field_count += 1
            
            if field_count >= 6:  # Discord embed field limit considerations
                break
        
        if len(nodes_by_type) > 8:
            embed.add_field(
                name="➕ More Types",
                value=f"{len(nodes_by_type) - 8} additional node types not shown",
                inline=False
            )
        
        embed.set_footer(text=f"ID: {workflow_id} | View: Nodes", icon_url="https://n8n.io/favicon.ico")
        embed.timestamp = discord.utils.utcnow()
        
        return embed
    
    def _create_stats_embed(self, workflow_name: str, workflow_id: str, nodes: list, connections: dict, active: bool, workflow_data: dict) -> discord.Embed:
        """Create detailed statistics embed."""
        embed = discord.Embed(
            title=f"📈 Statistics: {workflow_name}",
            description="*Comprehensive workflow analytics*",
            color=0xE74C3C
        )
        
        # General stats
        total_connections = sum(len(self._extract_targets_from_connections(v)) for v in connections.values())
        active_nodes = sum(1 for n in nodes if not n.get('disabled', False))
        disabled_nodes = len(nodes) - active_nodes
        
        embed.add_field(
            name="📊 General",
            value=(
                f"**Status:** {'🟢 Active' if active else '🔴 Inactive'}\n"
                f"**Total Nodes:** {len(nodes)}\n"
                f"**Active Nodes:** {active_nodes}\n"
                f"**Disabled Nodes:** {disabled_nodes}\n"
                f"**Connections:** {total_connections}"
            ),
            inline=True
        )
        
        # Complexity metrics
        orphaned = self._find_orphaned_nodes(nodes, connections)
        start_nodes = self._find_start_nodes(nodes, connections)
        end_nodes = self._find_end_nodes(nodes, connections)
        
        embed.add_field(
            name="🧩 Complexity",
            value=(
                f"**Entry Points:** {len(start_nodes)}\n"
                f"**Exit Points:** {len(end_nodes)}\n"
                f"**Orphaned Nodes:** {len(orphaned)}\n"
                f"**Avg Connections:** {total_connections / len(nodes) if nodes else 0:.1f}"
            ),
            inline=True
        )
        
        # Node type distribution
        type_counts = {}
        for node in nodes:
            node_type = node.get('type', 'Unknown').split('.')[-1]
            type_counts[node_type] = type_counts.get(node_type, 0) + 1
        
        top_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        types_text = "\n".join([f"**{t}:** {c}" for t, c in top_types])
        
        embed.add_field(
            name="📦 Top Node Types",
            value=types_text or "No nodes",
            inline=False
        )
        
        # Connection analysis
        most_connected = max(((k, len(self._extract_targets_from_connections(v))) for k, v in connections.items()), 
                            key=lambda x: x[1], default=("None", 0))
        
        embed.add_field(
            name="🔗 Connection Analysis",
            value=(
                f"**Most Connected Node:** {most_connected[0]}\n"
                f"**Connections from it:** {most_connected[1]}\n"
                f"**Connected Nodes:** {len(connections)}\n"
                f"**Isolated Nodes:** {len(orphaned)}"
            ),
            inline=False
        )
        
        # Workflow metadata
        created_at = workflow_data.get('createdAt', 'Unknown')
        updated_at = workflow_data.get('updatedAt', 'Unknown')
        
        if created_at != 'Unknown':
            created_at = created_at.split('T')[0]  # Just the date
        if updated_at != 'Unknown':
            updated_at = updated_at.split('T')[0]
        
        embed.add_field(
            name="📅 Metadata",
            value=(
                f"**Created:** {created_at}\n"
                f"**Updated:** {updated_at}\n"
                f"**Workflow ID:** `{workflow_id}`"
            ),
            inline=False
        )
        
        embed.set_footer(text=f"ID: {workflow_id} | View: Statistics", icon_url="https://n8n.io/favicon.ico")
        embed.timestamp = discord.utils.utcnow()
        
        return embed
    
    def _extract_targets_from_connections(self, outputs: dict) -> list:
        """Extract target node names from connection structure."""
        targets = []
        for output_name, output_arrays in outputs.items():
            if isinstance(output_arrays, list):
                for output_array in output_arrays:
                    if isinstance(output_array, list):
                        for conn in output_array:
                            if isinstance(conn, dict):
                                target = conn.get('node')
                                if target:
                                    targets.append(target)
        return targets
    
    def _find_orphaned_nodes(self, nodes: list, connections: dict) -> list:
        """Find nodes that aren't connected to the flow."""
        graph = {}
        for source, outputs in connections.items():
            graph[source] = self._extract_targets_from_connections(outputs)
        
        all_targets = set()
        for targets in graph.values():
            all_targets.update(targets)
        
        start_nodes = [n['name'] for n in nodes if n['name'] not in all_targets]
        if not start_nodes and nodes:
            start_nodes = [nodes[0]['name']]
        
        visited = set()
        
        def visit(node_name):
            if node_name in visited:
                return
            visited.add(node_name)
            for target in graph.get(node_name, []):
                visit(target)
        
        for start in start_nodes:
            visit(start)
        
        return [n['name'] for n in nodes if n['name'] not in visited]
    
    def _find_start_nodes(self, nodes: list, connections: dict) -> list:
        """Find entry point nodes."""
        all_targets = set()
        for source, outputs in connections.items():
            targets = self._extract_targets_from_connections(outputs)
            all_targets.update(targets)
        
        start_nodes = [n['name'] for n in nodes if n['name'] not in all_targets]
        return start_nodes if start_nodes else ([nodes[0]['name']] if nodes else [])
    
    def _find_end_nodes(self, nodes: list, connections: dict) -> list:
        """Find exit point nodes (nodes with no outgoing connections)."""
        nodes_with_outputs = set(connections.keys())
        all_node_names = {n['name'] for n in nodes}
        end_nodes = all_node_names - nodes_with_outputs
        return list(end_nodes)
    
    def _get_node_icon_simple(self, node_type: str) -> str:
        """Get simple emoji icon for node type."""
        type_lower = node_type.lower()
        
        icon_map = {
            'trigger': '🎯', 'webhook': '🔗', 'discord': '💬', 'http': '🌐',
            'code': '⚙️', 'function': '🔧', 'if': '❓', 'switch': '🔀',
            'merge': '🔄', 'set': '📝', 'filter': '🔍', 'split': '✂️',
            'email': '📧', 'database': '💾', 'schedule': '⏰', 'wait': '⏸️'
        }
        
        for key, icon in icon_map.items():
            if key in type_lower:
                return icon
        
        return '📦'
    
    def _split_text(self, text: str, max_length: int) -> list:
        """
        Split text into chunks that fit Discord's limits.
        
        Args:
            text: Text to split
            max_length: Maximum length per chunk
        
        Returns:
            List of text chunks
        """
        if len(text) <= max_length:
            return [text]
        
        lines = text.split('\n')
        chunks = []
        current_chunk = []
        current_length = 0
        
        for line in lines:
            line_length = len(line) + 1  # +1 for newline
            
            if current_length + line_length > max_length:
                # Start new chunk
                if current_chunk:
                    chunks.append('\n'.join(current_chunk))
                current_chunk = [line]
                current_length = line_length
            else:
                current_chunk.append(line)
                current_length += line_length
        
        if current_chunk:
            chunks.append('\n'.join(current_chunk))
        
        return chunks



async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(N8nSetupCog(bot))
