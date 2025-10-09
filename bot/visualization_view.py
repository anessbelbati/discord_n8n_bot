"""
Interactive UI components for workflow visualization
"""

import discord
from discord import ui
from typing import Dict, List, Optional
import os
import logging

logger = logging.getLogger(__name__)


class VisualizationView(ui.View):
    """
    Interactive view for workflow visualization with buttons for different display modes.
    """
    
    def __init__(
        self, 
        workflow_id: str,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
        active: bool,
        timeout: float = 300
    ):
        super().__init__(timeout=timeout)
        self.workflow_id = workflow_id
        self.workflow_name = workflow_name
        self.nodes = nodes
        self.connections = connections
        self.active = active
        self.current_view = "mermaid"
        self.html_path = None
    
    @ui.button(label="Mermaid Diagram", style=discord.ButtonStyle.primary, emoji="📊", row=0)
    async def mermaid_button(self, interaction: discord.Interaction, button: ui.Button):
        """Show Mermaid diagram visualization."""
        await interaction.response.defer()
        
        try:
            from bot.visualizer import visualizer
            
            # Generate Mermaid diagram
            mermaid = visualizer.generate_mermaid_diagram(
                self.workflow_name,
                self.nodes,
                self.connections,
                style="LR"
            )
            
            # Create embed
            embed = discord.Embed(
                title=f"📊 {self.workflow_name}",
                description="*Mermaid flowchart visualization*",
                color=0x667eea
            )
            
            # Add status
            status_emoji = "🟢" if self.active else "🔴"
            status_text = "ACTIVE" if self.active else "INACTIVE"
            embed.add_field(
                name=f"{status_emoji} Status",
                value=f"```{status_text}```",
                inline=True
            )
            
            # Add metrics
            total_conn = sum(
                len(visualizer._extract_connections(outputs))
                for outputs in self.connections.values()
            )
            embed.add_field(
                name="📦 Nodes",
                value=f"```{len(self.nodes)}```",
                inline=True
            )
            embed.add_field(
                name="🔗 Links",
                value=f"```{total_conn}```",
                inline=True
            )
            
            # Add Mermaid diagram
            # Discord doesn't render Mermaid in embeds, so we'll provide it as code
            chunks = self._chunk_text(mermaid, 1000)
            for i, chunk in enumerate(chunks):
                field_name = "🎨 Diagram Code" if i == 0 else f"Continued ({i+1})"
                embed.add_field(
                    name=field_name,
                    value=chunk,
                    inline=False
                )
            
            embed.add_field(
                name="💡 How to View",
                value=(
                    "Copy the Mermaid code above and paste it into:\n"
                    "• [Mermaid Live Editor](https://mermaid.live)\n"
                    "• Or click **Interactive HTML** button for full experience!"
                ),
                inline=False
            )
            
            embed.set_footer(text=f"Workflow ID: {self.workflow_id}")
            
            await interaction.followup.send(embed=embed, view=self, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error generating Mermaid diagram: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ Error generating diagram: {str(e)}",
                ephemeral=True
            )
    
    @ui.button(label="Interactive HTML", style=discord.ButtonStyle.success, emoji="🌐", row=0)
    async def html_button(self, interaction: discord.Interaction, button: ui.Button):
        """Generate and provide interactive HTML visualization."""
        await interaction.response.defer()
        
        try:
            from bot.visualizer import visualizer
            
            # Generate HTML file
            html_path = visualizer.generate_html_visualization(
                self.workflow_id,
                self.workflow_name,
                self.nodes,
                self.connections,
                self.active
            )
            self.html_path = html_path
            
            # Create file to send
            file = discord.File(html_path, filename=f"{self.workflow_name}_visualization.html")
            
            # Create embed
            embed = discord.Embed(
                title="🌐 Interactive HTML Generated!",
                description=(
                    f"**{self.workflow_name}** visualization is ready!\n\n"
                    "✨ **Features:**\n"
                    "• 🖱️ Interactive node graph\n"
                    "• 🔍 Zoom & Pan controls\n"
                    "• 💾 Export to SVG\n"
                    "• 📊 Detailed statistics\n"
                    "• 🎨 Beautiful n8n-inspired design\n\n"
                    "📥 Download the file and open it in your browser!"
                ),
                color=0x00d166
            )
            
            embed.set_footer(text="Open the HTML file in any modern web browser")
            
            await interaction.followup.send(
                embed=embed,
                file=file,
                view=self,
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error generating HTML: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ Error generating HTML: {str(e)}",
                ephemeral=True
            )
    
    @ui.button(label="Quick Summary", style=discord.ButtonStyle.secondary, emoji="📝", row=0)
    async def summary_button(self, interaction: discord.Interaction, button: ui.Button):
        """Show quick text summary."""
        await interaction.response.defer()
        
        try:
            from bot.visualizer import visualizer
            
            # Generate compact summary
            summary = visualizer.generate_compact_summary(
                self.workflow_name,
                self.nodes,
                self.connections
            )
            
            # Create embed
            embed = discord.Embed(
                title=f"📝 {self.workflow_name}",
                description="*Quick workflow summary*",
                color=0x95a5a6
            )
            
            # Split summary into chunks
            chunks = self._chunk_text(summary, 1000)
            for i, chunk in enumerate(chunks):
                field_name = "🔄 Flow" if i == 0 else f"Flow Continued ({i+1})"
                embed.add_field(
                    name=field_name,
                    value=f"```\n{chunk}\n```",
                    inline=False
                )
            
            # Add status
            status_emoji = "🟢" if self.active else "🔴"
            status_text = "ACTIVE" if self.active else "INACTIVE"
            embed.add_field(
                name="Status",
                value=f"{status_emoji} {status_text}",
                inline=True
            )
            
            embed.set_footer(text=f"Workflow ID: {self.workflow_id}")
            
            await interaction.followup.send(embed=embed, view=self, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ Error generating summary: {str(e)}",
                ephemeral=True
            )
    
    @ui.button(label="Statistics", style=discord.ButtonStyle.secondary, emoji="📈", row=1)
    async def stats_button(self, interaction: discord.Interaction, button: ui.Button):
        """Show detailed statistics."""
        await interaction.response.defer()
        
        try:
            from bot.visualizer import visualizer
            
            # Calculate statistics
            total_nodes = len(self.nodes)
            active_nodes = sum(1 for n in self.nodes if not n.get('disabled', False))
            disabled_nodes = total_nodes - active_nodes
            
            # Node types
            node_types = {}
            for node in self.nodes:
                node_type = node.get('type', 'Unknown').split('.')[-1]
                node_types[node_type] = node_types.get(node_type, 0) + 1
            
            # Connections
            total_conn = sum(
                len(visualizer._extract_connections(outputs))
                for outputs in self.connections.values()
            )
            
            # Max depth
            max_depth = visualizer._calculate_max_depth(self.nodes, self.connections)
            
            # Create embed
            embed = discord.Embed(
                title=f"📈 {self.workflow_name} - Statistics",
                description="*Detailed workflow analysis*",
                color=0x3498db
            )
            
            # Overview
            embed.add_field(
                name="📊 Overview",
                value=f"```yaml\n"
                      f"Total Nodes:     {total_nodes}\n"
                      f"Active:          {active_nodes}\n"
                      f"Disabled:        {disabled_nodes}\n"
                      f"Connections:     {total_conn}\n"
                      f"Max Depth:       {max_depth}\n"
                      f"```",
                inline=False
            )
            
            # Node types breakdown
            types_text = "\n".join([
                f"{visualizer._get_node_icon(t.lower())} {t}: {c}"
                for t, c in sorted(node_types.items(), key=lambda x: x[1], reverse=True)
            ])
            embed.add_field(
                name="📦 Node Types",
                value=types_text[:1024],
                inline=False
            )
            
            # Health check
            health_issues = []
            if disabled_nodes > 0:
                health_issues.append(f"⚠️ {disabled_nodes} disabled node(s)")
            if not self.active:
                health_issues.append("⏸️ Workflow is inactive")
            
            # Check for orphaned nodes
            all_sources = set(self.connections.keys())
            all_targets = set()
            for outputs in self.connections.values():
                all_targets.update(visualizer._extract_connections(outputs))
            
            all_connected = all_sources | all_targets
            orphaned = [n['name'] for n in self.nodes if n['name'] not in all_connected]
            
            if orphaned:
                health_issues.append(f"⚠️ {len(orphaned)} disconnected node(s)")
            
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
            
            embed.set_footer(text=f"Workflow ID: {self.workflow_id}")
            
            await interaction.followup.send(embed=embed, view=self, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error generating statistics: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ Error generating statistics: {str(e)}",
                ephemeral=True
            )
    
    @ui.button(label="Refresh", style=discord.ButtonStyle.primary, emoji="🔄", row=1)
    async def refresh_button(self, interaction: discord.Interaction, button: ui.Button):
        """Refresh workflow data."""
        await interaction.response.defer()
        
        try:
            # Get updated workflow data
            n8n_client = interaction.client.n8n_client
            workflow_data = await n8n_client.get_workflow(self.workflow_id)
            
            if workflow_data:
                self.nodes = workflow_data.get('nodes', [])
                self.connections = workflow_data.get('connections', {})
                self.active = workflow_data.get('active', False)
                self.workflow_name = workflow_data.get('name', self.workflow_name)
                
                embed = discord.Embed(
                    title="🔄 Refreshed!",
                    description=f"**{self.workflow_name}** data has been updated.",
                    color=0x00d166
                )
                
                await interaction.followup.send(embed=embed, view=self, ephemeral=True)
            else:
                await interaction.followup.send(
                    "❌ Could not refresh workflow data.",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"Error refreshing: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ Error refreshing: {str(e)}",
                ephemeral=True
            )
    
    def _chunk_text(self, text: str, max_length: int) -> List[str]:
        """Split text into chunks that fit in Discord fields."""
        chunks = []
        current = ""
        
        for line in text.split('\n'):
            if len(current) + len(line) + 1 > max_length:
                if current:
                    chunks.append(current)
                current = line
            else:
                current += ("\n" if current else "") + line
        
        if current:
            chunks.append(current)
        
        return chunks if chunks else [""]
