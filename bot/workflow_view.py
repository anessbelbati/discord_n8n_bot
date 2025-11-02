"""
Revolutionary Discord-native workflow visualization system.
Brings n8n-style workflow interaction entirely within Discord using embeds, buttons, and modals.
"""

import discord
from discord import ui, SelectOption
from discord.ui import Button, Select
from typing import Dict, List, Optional, Tuple, Any
import asyncio
import json
import logging
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class ViewMode(Enum):
    """Different visualization modes for workflows."""
    OVERVIEW = "overview"
    GRID = "grid"
    FLOW = "flow"
    EXECUTION = "execution"
    EDIT = "edit"
    FULL_WORKFLOW = "full_workflow"


class NodeState(Enum):
    """Node states for visualization."""
    ACTIVE = "active"
    DISABLED = "disabled"
    RUNNING = "running"
    ERROR = "error"
    SUCCESS = "success"


class WorkflowView(ui.View):
    """
    Revolutionary Discord-native workflow visualization view.
    Provides n8n-like experience entirely within Discord.
    """

    def __init__(
        self,
        workflow_id: str,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
        active: bool,
        n8n_client,
        timeout: float = 600
    ):
        super().__init__(timeout=timeout)
        self.workflow_id = workflow_id
        self.workflow_name = workflow_name
        self.nodes = nodes
        self.connections = connections
        self.active = active
        self.n8n_client = n8n_client
        self.current_mode = ViewMode.OVERVIEW
        self.selected_node = None
        self.execution_history = []
        self.node_positions = self._calculate_node_positions()

        # Add dynamic components
        self._add_mode_select()
        self._add_navigation_buttons()
        self._add_action_buttons()

    def _calculate_node_positions(self) -> Dict[str, Tuple[int, int]]:
        """Calculate grid positions for nodes based on workflow structure."""
        positions = {}
        node_map = {node['name']: node for node in self.nodes}

        # Find start nodes (nodes with no incoming connections)
        all_targets = set()
        for outputs in self.connections.values():
            for output_array in outputs.values():
                if isinstance(output_array, list):
                    for conn in output_array:
                        if isinstance(conn, list):
                            for c in conn:
                                if isinstance(c, dict) and 'node' in c:
                                    all_targets.add(c['node'])

        start_nodes = [node for node in self.nodes if node['name'] not in all_targets]

        # Position nodes in a grid layout
        current_row = 0
        current_col = 0
        max_cols = 4

        def position_node_and_children(node_name: str, row: int, col: int, visited: set = None):
            if visited is None:
                visited = set()

            if node_name in visited or node_name in positions:
                return

            visited.add(node_name)
            positions[node_name] = (row, col)

            # Position connected nodes
            if node_name in self.connections:
                outputs = self.connections[node_name]
                child_col = col

                for output_type, output_arrays in outputs.items():
                    if isinstance(output_arrays, list):
                        for output_array in output_arrays:
                            if isinstance(output_array, list):
                                for conn in output_array:
                                    if isinstance(conn, dict) and 'node' in conn:
                                        child_name = conn['node']
                                        if child_name not in positions:
                                            child_col += 1
                                            if child_col > max_cols:
                                                child_col = 0
                                                child_row = row + 1
                                            else:
                                                child_row = row
                                            position_node_and_children(child_name, child_row, child_col, visited)

        # Position starting nodes and their children
        for i, start_node in enumerate(start_nodes[:3]):  # Limit to 3 start nodes for readability
            position_node_and_children(start_node['name'], i, 0)

        return positions

    def _add_mode_select(self):
        """Add view mode selector."""
        select = Select(
            placeholder="🎨 View Mode",
            custom_id="view_mode_select"
        )

        select.add_option(
            label="📊 Overview",
            description="High-level workflow summary",
            value=ViewMode.OVERVIEW.value
        )
        select.add_option(
            label="⚡ Node Grid",
            description="Interactive grid of all nodes",
            value=ViewMode.GRID.value
        )
        select.add_option(
            label="🌊 Flow View",
            description="Trace execution paths",
            value=ViewMode.FLOW.value
        )
        select.add_option(
            label="▶️ Execution",
            description="Run and monitor workflow",
            value=ViewMode.EXECUTION.value
        )
        select.add_option(
            label="🎨 Plotly Diagram",
            description="🖼️ Generate STUNNING workflow diagram!",
            value=ViewMode.FULL_WORKFLOW.value
        )

        async def select_callback(interaction: discord.Interaction):
            self.current_mode = ViewMode(select.values[0])
            await self._update_view(interaction)

        select.callback = select_callback
        self.add_item(select)

    def _add_navigation_buttons(self):
        """Add navigation control buttons."""
        # Refresh button
        refresh_btn = Button(
            style=discord.ButtonStyle.primary,
            emoji="🔄",
            custom_id="refresh_btn"
        )

        async def refresh_callback(interaction: discord.Interaction):
            await self._refresh_workflow_data(interaction)

        refresh_btn.callback = refresh_callback
        self.add_item(refresh_btn)

        # Status toggle button
        status_btn = Button(
            style=discord.ButtonStyle.success if self.active else discord.ButtonStyle.danger,
            emoji="🟢" if self.active else "🔴",
            label="Active" if self.active else "Inactive",
            custom_id="status_toggle"
        )

        async def status_callback(interaction: discord.Interaction):
            await self._toggle_workflow_status(interaction)

        status_btn.callback = status_callback
        self.add_item(status_btn)

    def _add_action_buttons(self):
        """Add action buttons based on current mode."""
        # Help button
        help_btn = Button(
            style=discord.ButtonStyle.secondary,
            emoji="❓",
            label="Help",
            custom_id="help_btn"
        )

        async def help_callback(interaction: discord.Interaction):
            await self._show_help(interaction)

        help_btn.callback = help_callback
        self.add_item(help_btn)

    async def _update_view(self, interaction: discord.Interaction):
        """Update the view based on current mode with loading feedback."""
        await interaction.response.defer()

        # Send loading message for better UX
        loading_embed = discord.Embed(
            title="⚡ **Loading View**",
            description=f"🎨 **Switching to {self.current_mode.value.replace('_', ' ').title()} view...**\n\n"
                      f"📊 **Preparing beautiful visualization...**\n"
                      f"✨ **Almost ready!**",
            color=0x667eea,
            timestamp=discord.utils.utcnow()
        ).set_footer(
            text="Powered by Plotly • Revolutionary Visualizer v2.0",
            icon_url="https://n8n.io/favicon.ico"
        )

        loading_msg = await interaction.followup.send(embed=loading_embed, ephemeral=True)

        try:
            if self.current_mode == ViewMode.OVERVIEW:
                embed = await self._create_overview_embed()
                file = None
            elif self.current_mode == ViewMode.GRID:
                embed = await self._create_grid_embed()
                file = None
            elif self.current_mode == ViewMode.FLOW:
                embed = await self._create_flow_embed()
                file = None
            elif self.current_mode == ViewMode.EXECUTION:
                embed = await self._create_execution_embed()
                file = None
            elif self.current_mode == ViewMode.FULL_WORKFLOW:
                embed, file = await self._create_full_workflow_embed()
            else:
                embed = await self._create_overview_embed()
                file = None

            # Update view components based on mode
            self._update_components()

            # Delete loading message
            try:
                await loading_msg.delete()
            except Exception as e:
                logger.debug(f"Failed to delete loading message (may have been already deleted): {e}")
                # Continue execution as this is not critical

            # Send with file if available
            if file:
                await interaction.followup.edit_message(
                    message_id=interaction.message.id,
                    embed=embed,
                    view=self,
                    attachments=[]  # Clear previous attachments
                )
                # Send new message with file
                await interaction.followup.send(
                    embed=embed,
                    file=file,
                    view=self,
                    ephemeral=True
                )
            else:
                await interaction.followup.edit_message(
                    message_id=interaction.message.id,
                    embed=embed,
                    view=self
                )

        except Exception as e:
            logger.error(f"Error updating view: {e}")
            try:
                await loading_msg.edit(
                    embed=discord.Embed(
                        title="❌ **View Loading Failed**",
                        description=f"⚠️ **Something went wrong loading the {self.current_mode.value} view**\n\n"
                                    f"**Error:** {str(e)}\n\n"
                                    f"💡 **Please try again or select a different view**",
                        color=0xff6b6b,
                        timestamp=discord.utils.utcnow()
                    ).set_footer(
                        text="Revolutionary Visualizer v2.0",
                        icon_url="https://n8n.io/favicon.ico"
                    )
                )
            except:
                await interaction.followup.send(
                    f"❌ Error loading view: {str(e)}",
                    ephemeral=True
                )

    def _update_components(self):
        """Update view components based on current mode."""
        # Clear existing mode-specific items
        items_to_remove = []
        for item in self.children:
            if hasattr(item, 'custom_id') and item.custom_id and item.custom_id.startswith('mode_'):
                items_to_remove.append(item)

        for item in items_to_remove:
            self.remove_item(item)

        # Add mode-specific components
        if self.current_mode == ViewMode.GRID:
            self._add_grid_navigation()
        elif self.current_mode == ViewMode.EXECUTION:
            self._add_execution_controls()
        elif self.current_mode == ViewMode.FLOW:
            self._add_flow_controls()
        elif self.current_mode == ViewMode.FULL_WORKFLOW:
            self._add_full_workflow_controls()

    def _add_grid_navigation(self):
        """Add grid navigation controls."""
        # Node selector dropdown
        if self.nodes:
            select = Select(
                placeholder="🎯 Select Node",
                custom_id="node_select"
            )

            for node in self.nodes[:25]:  # Discord limit
                node_type = node.get('type', 'unknown').split('.')[-1]
                icon = self._get_node_icon(node_type.lower())
                status = "🟢" if not node.get('disabled') else "🔴"

                select.add_option(
                    label=f"{icon} {status} {node['name']}",
                    value=node['name'],
                    description=f"{node_type} node"
                )

            async def node_select_callback(interaction: discord.Interaction):
                self.selected_node = select.values[0]
                await self._show_node_details(interaction)

            select.callback = node_select_callback
            self.add_item(select)

    def _add_execution_controls(self):
        """Add execution control buttons."""
        # Execute workflow button
        execute_btn = Button(
            style=discord.ButtonStyle.success,
            emoji="▶️",
            label="Execute Now",
            custom_id="execute_btn"
        )

        async def execute_callback(interaction: discord.Interaction):
            await self._execute_workflow(interaction)

        execute_btn.callback = execute_callback
        self.add_item(execute_btn)

        # View history button
        history_btn = Button(
            style=discord.ButtonStyle.secondary,
            emoji="📜",
            label="History",
            custom_id="history_btn"
        )

        async def history_callback(interaction: discord.Interaction):
            await self._show_execution_history(interaction)

        history_btn.callback = history_callback
        self.add_item(history_btn)

    def _add_flow_controls(self):
        """Add flow tracing controls."""
        # Path selector
        select = Select(
            placeholder="🛤️ Select Path",
            custom_id="path_select"
        )

        # Find execution paths
        paths = self._find_execution_paths()
        for i, path in enumerate(paths[:5]):
            select.add_option(
                label=f"Path {i+1}: {path[0]} → {path[-1]}",
                value=f"path_{i}",
                description=f"Through {len(path)} nodes"
            )

        async def path_select_callback(interaction: discord.Interaction):
            path_index = int(select.values[0].split('_')[1])
            await self._show_path_details(interaction, paths[path_index])

        select.callback = path_select_callback
        self.add_item(select)

    async def _create_overview_embed(self) -> discord.Embed:
        """Create overview embed with key metrics."""
        embed = discord.Embed(
            title=f"🎨 {self.workflow_name}",
            description=f"*Interactive Workflow Overview*",
            color=0x667eea
        )

        # Status
        status_emoji = "🟢" if self.active else "🔴"
        status_text = "ACTIVE" if self.active else "INACTIVE"

        embed.add_field(
            name=f"{status_emoji} Status",
            value=f"```{status_text}```",
            inline=True
        )

        # Metrics
        total_conn = sum(
            len(self._extract_connections(outputs))
            for outputs in self.connections.values()
        )

        embed.add_field(
            name="📊 Metrics",
            value=f"```yaml\n"
                  f"Nodes: {len(self.nodes)}\n"
                  f"Links: {total_conn}\n"
                  f"Depth: {self._calculate_depth()}\n"
                  f"```",
            inline=True
        )

        # Node breakdown
        node_types = {}
        for node in self.nodes:
            node_type = node.get('type', 'Unknown').split('.')[-1]
            node_types[node_type] = node_types.get(node_type, 0) + 1

        top_types = sorted(node_types.items(), key=lambda x: x[1], reverse=True)[:3]
        types_text = "\n".join([
            f"{self._get_node_icon(t.lower())} {t}: {c}"
            for t, c in top_types
        ])

        embed.add_field(
            name="📦 Top Node Types",
            value=types_text[:1024],
            inline=True
        )

        # Quick actions
        embed.add_field(
            name="⚡ Quick Actions",
            value=(
                "📊 **Overview** - Current view\n"
                "⚡ **Node Grid** - Interactive node browser\n"
                "🌊 **Flow View** - Trace execution paths\n"
                "▶️ **Execution** - Run & monitor workflow\n\n"
                "💡 *Use the dropdown menu to switch modes!*"
            ),
            inline=False
        )

        # Health check
        issues = self._check_workflow_health()
        if issues:
            embed.add_field(
                name="⚠️ Health Issues",
                value="\n".join(issues[:3]),
                inline=False
            )

        embed.set_footer(
            text=f"Workflow ID: {self.workflow_id} | Mode: Overview",
            icon_url="https://n8n.io/favicon.ico"
        )
        embed.timestamp = datetime.utcnow()

        return embed

    async def _create_grid_embed(self) -> discord.Embed:
        """Create interactive grid visualization."""
        embed = discord.Embed(
            title=f"⚡ {self.workflow_name} - Node Grid",
            description=f"*Interactive node grid visualization*",
            color=0x00d166
        )

        # Create visual grid representation
        grid_rows = self._generate_grid_visualization()

        embed.add_field(
            name="🗺️ Node Grid",
            value=f"```\n{grid_rows[:1020]}\n```",
            inline=False
        )

        # Node legend
        embed.add_field(
            name="🎨 Legend",
            value=(
                "🟢 Active Node  🔴 Disabled Node\n"
                "🎯 Trigger Node  ⚙️ Action Node\n"
                "❓ Decision Node  🔀 Router Node\n"
                "📧 Service Node  💾 Data Node\n\n"
                "💡 *Select a node from the dropdown to see details!*"
            ),
            inline=False
        )

        # Grid navigation hint
        embed.add_field(
            name="🧭 Navigation",
            value="Use the **Select Node** dropdown to inspect individual nodes and their configurations.",
            inline=False
        )

        embed.set_footer(
            text=f"Workflow ID: {self.workflow_id} | Mode: Grid",
            icon_url="https://n8n.io/favicon.ico"
        )
        embed.timestamp = datetime.utcnow()

        return embed

    async def _create_flow_embed(self) -> discord.Embed:
        """Create flow visualization embed."""
        embed = discord.Embed(
            title=f"🌊 {self.workflow_name} - Flow View",
            description=f"*Execution flow visualization*",
            color=0x45b7d1
        )

        # Show main execution paths
        paths = self._find_execution_paths()

        if paths:
            flow_text = ""
            for i, path in enumerate(paths[:3]):
                path_str = " → ".join(path[:5])  # Limit path length
                if len(path) > 5:
                    path_str += f" → ... ({len(path)-5} more)"
                flow_text += f"🛤️ **Path {i+1}:** {path_str}\n\n"

            embed.add_field(
                name="🛤️ Execution Paths",
                value=flow_text[:1024],
                inline=False
            )

        # Connection analysis
        conn_analysis = self._analyze_connections()
        embed.add_field(
            name="🔗 Connection Analysis",
            value=conn_analysis,
            inline=True
        )

        # Critical nodes
        critical_nodes = self._find_critical_nodes()
        if critical_nodes:
            critical_text = "\n".join([
                f"🎯 {node}" for node in critical_nodes[:5]
            ])
            embed.add_field(
                name="⚡ Critical Nodes",
                value=critical_text,
                inline=True
            )

        embed.add_field(
            name="💡 Flow Controls",
            value="Select a path from the dropdown to see detailed node-by-node breakdown.",
            inline=False
        )

        embed.set_footer(
            text=f"Workflow ID: {self.workflow_id} | Mode: Flow",
            icon_url="https://n8n.io/favicon.ico"
        )
        embed.timestamp = datetime.utcnow()

        return embed

    async def _create_execution_embed(self) -> discord.Embed:
        """Create execution control embed."""
        embed = discord.Embed(
            title=f"▶️ {self.workflow_name} - Execution",
            description=f"*Workflow execution & monitoring*",
            color=0xff6b6b if not self.active else 0x00d166
        )

        # Execution status
        if self.active:
            embed.add_field(
                name="🟢 Ready to Execute",
                value=(
                    "This workflow is active and ready to execute.\n\n"
                    "▶️ **Execute Now** - Run workflow immediately\n"
                    "📜 **View History** - See past executions\n"
                    "📊 **Monitor** - Real-time execution stats"
                ),
                inline=False
            )
        else:
            embed.add_field(
                name="⚠️ Workflow Inactive",
                value=(
                    "This workflow is currently inactive.\n\n"
                    "🔄 **Activate** workflow first to enable execution.\n"
                    "Once active, you can execute and monitor runs."
                ),
                inline=False
            )

        # Recent executions (mock for now)
        if self.execution_history:
            history_text = ""
            for exec_data in self.execution_history[:3]:
                status_emoji = "✅" if exec_data.get('success') else "❌"
                history_text += f"{status_emoji} {exec_data.get('time', 'Unknown')}\n"

            embed.add_field(
                name="📜 Recent Executions",
                value=history_text,
                inline=True
            )

        # Execution settings
        embed.add_field(
            name="⚙️ Execution Settings",
            value=(
                "• **Retry on Failure**: 3 attempts\n"
                "• **Timeout**: 5 minutes\n"
                "• **Error Handling**: Stop on error\n"
                "• **Data Format**: JSON"
            ),
            inline=True
        )

        embed.set_footer(
            text=f"Workflow ID: {self.workflow_id} | Mode: Execution",
            icon_url="https://n8n.io/favicon.ico"
        )
        embed.timestamp = datetime.utcnow()

        return embed

    async def _create_full_workflow_embed(self) -> Tuple[discord.Embed, Optional[discord.File]]:
        """Create COMPLETE workflow visualization with beautiful diagram image!"""
        embed = discord.Embed(
            title=f"🎨 {self.workflow_name} - Workflow Diagram",
            description=(
                f"***🖼️ Beautiful n8n-Style Workflow Diagram***\n\n"
                f"🎨 **Generating stunning diagram with Plotly...**\n\n"
                f"📊 Total Nodes: **{len(self.nodes)}**\n"
                f"🔗 Total Connections: **{sum(len(self._extract_connections(v)) for v in self.connections.values())}**\n"
                f"🎯 Current Status: {'🟢 ACTIVE' if self.active else '🔴 INACTIVE'}\n\n"
                f"✨ **Beautiful horizontal layout with professional styling!**"
            ),
            color=0x4299e1
        )

        # Generate beautiful workflow diagram image
        try:
            from bot.plotly_workflow_generator import plotly_generator

            # Generate the diagram with Plotly
            img_buffer = plotly_generator.generate_workflow_diagram(
                self.workflow_name,
                self.nodes,
                self.connections,
                self.active,
                style="modern"
            )

            # Create Discord file
            file = discord.File(
                img_buffer,
                filename=f"{self.workflow_name}_workflow_diagram.png"
            )

            # Add the image to embed
            embed.set_image(url=f"attachment://{self.workflow_name}_workflow_diagram.png")

            # Add workflow analytics
            embed.add_field(
                name="📊 **Workflow Analytics**",
                value=self._generate_workflow_analytics(),
                inline=True
            )

            # Add critical path analysis
            embed.add_field(
                name="⚡ **Critical Paths**",
                value=self._generate_critical_paths(),
                inline=True
            )

            embed.set_footer(
                text=f"🎨 Workflow Diagram | {self.workflow_id} | Generated: {datetime.utcnow().strftime('%H:%M:%S')}",
                icon_url="https://n8n.io/favicon.ico"
            )

            return embed, file

        except Exception as e:
            logger.error(f"Error generating workflow diagram: {e}")
            embed.add_field(
                name="❌ **Diagram Generation Failed**",
                value=f"Could not generate diagram image. Error: {str(e)}",
                inline=False
            )
            return embed, None

    def _generate_simple_workflow_summary(self) -> str:
        """Generate simple workflow summary for image caption."""
        if not self.nodes:
            return "No nodes found in workflow"

        # Count node types
        node_types = {}
        for node in self.nodes:
            node_type = node.get('type', 'Unknown').split('.')[-1]
            node_types[node_type] = node_types.get(node_type, 0) + 1

        # Create summary
        summary = f"📊 **Workflow Summary:**\n"
        summary += f"• Total Nodes: {len(self.nodes)}\n"
        summary += f"• Node Types: {len(node_types)}\n"

        # Add top node types
        top_types = sorted(node_types.items(), key=lambda x: x[1], reverse=True)[:5]
        for node_type, count in top_types:
            icon = self._get_node_icon(node_type.lower())
            summary += f"• {icon} {node_type}: {count}\n"

        return summary

    def _generate_workflow_analytics(self) -> str:
        """Generate detailed workflow analytics."""
        total_nodes = len(self.nodes)
        active_nodes = sum(1 for n in self.nodes if not n.get('disabled'))
        disabled_nodes = total_nodes - active_nodes

        total_connections = sum(len(self._extract_connections(v)) for v in self.connections.values())

        # Node type distribution
        node_types = {}
        for node in self.nodes:
            node_type = node.get('type', 'Unknown').split('.')[-1]
            node_types[node_type] = node_types.get(node_type, 0) + 1

        most_common_type = max(node_types.items(), key=lambda x: x[1]) if node_types else ("Unknown", 0)

        return (
            f"📊 **Nodes:** {total_nodes} total\n"
            f"🟢 **Active:** {active_nodes}\n"
            f"🔴 **Disabled:** {disabled_nodes}\n"
            f"🔗 **Connections:** {total_connections}\n"
            f"🏆 **Most Used:** {most_common_type[0]} ({most_common_type[1]})\n"
            f"🎯 **Complexity:** {total_connections / max(total_nodes, 1):.1f} avg connections/node"
        )

    def _generate_critical_paths(self) -> str:
        """Generate critical path analysis."""
        # Find nodes with most connections
        connection_counts = {}

        for source, outputs in self.connections.items():
            targets = self._extract_connections(outputs)
            connection_counts[source] = connection_counts.get(source, 0) + len(targets)
            for target in targets:
                connection_counts[target] = connection_counts.get(target, 0) + 1

        # Sort by importance (number of connections)
        critical_nodes = sorted(connection_counts.items(), key=lambda x: x[1], reverse=True)[:5]

        if not critical_nodes:
            return "No critical nodes identified"

        lines = ["⚡ **Most Critical Nodes:**"]
        for node_name, count in critical_nodes:
            node = next((n for n in self.nodes if n['name'] == node_name), None)
            if node:
                node_type = node.get('type', 'Unknown').split('.')[-1]
                icon = self._get_node_icon(node_type.lower())
                status = "🟢" if not node.get('disabled') else "🔴"
                lines.append(f"{icon} {status} {node_name} ({count} connections)")

        return "\n".join(lines)

    def _add_full_workflow_controls(self):
        """Add controls for full workflow diagram view."""
        # Regenerate diagram button
        regenerate_btn = Button(
            style=discord.ButtonStyle.primary,
            emoji="🔄",
            label="Regenerate Diagram",
            custom_id="regenerate_diagram"
        )

        async def regenerate_callback(interaction: discord.Interaction):
            await self._regenerate_workflow_diagram(interaction)

        regenerate_btn.callback = regenerate_callback
        self.add_item(regenerate_btn)

        # Export button
        export_btn = Button(
            style=discord.ButtonStyle.secondary,
            emoji="📄",
            label="Export Details",
            custom_id="export_full_workflow"
        )

        async def export_callback(interaction: discord.Interaction):
            await self._export_full_workflow_details(interaction)

        export_btn.callback = export_callback
        self.add_item(export_btn)

        # Save image button
        save_btn = Button(
            style=discord.ButtonStyle.success,
            emoji="💾",
            label="Save Image",
            custom_id="save_diagram"
        )

        async def save_callback(interaction: discord.Interaction):
            await self._save_workflow_diagram(interaction)

        save_btn.callback = save_callback
        self.add_item(save_btn)

    async def _regenerate_workflow_diagram(self, interaction: discord.Interaction):
        """Regenerate the workflow diagram with fresh data."""
        await interaction.response.defer()

        try:
            # Refresh workflow data
            workflow_data = await self.n8n_client.get_workflow(self.workflow_id)

            if workflow_data:
                self.nodes = workflow_data.get('nodes', [])
                self.connections = workflow_data.get('connections', {})
                self.active = workflow_data.get('active', False)
                self.workflow_name = workflow_data.get('name', self.workflow_name)

            # Generate new diagram
            embed, file = await self._create_full_workflow_embed()

            if file:
                await interaction.followup.send(
                    embed=embed,
                    file=file,
                    view=self,
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    embed=embed,
                    view=self,
                    ephemeral=True
                )

        except Exception as e:
            logger.error(f"Error regenerating diagram: {e}")
            await interaction.followup.send(
                f"❌ Error regenerating diagram: {str(e)}",
                ephemeral=True
            )

    async def _save_workflow_diagram(self, interaction: discord.Interaction):
        """Save the workflow diagram for the user."""
        await interaction.response.defer(ephemeral=True)

        try:
            from bot.plotly_workflow_generator import plotly_generator

            # Generate high-quality diagram with Plotly
            img_buffer = plotly_generator.generate_workflow_diagram(
                self.workflow_name,
                self.nodes,
                self.connections,
                self.active,
                style="modern"
            )

            # Create Discord file
            file = discord.File(
                img_buffer,
                filename=f"{self.workflow_name}_workflow_diagram.png"
            )

            await interaction.followup.send(
                f"📄 **Here's your workflow diagram!**\n\n"
                f"💾 **Workflow:** {self.workflow_name}\n"
                f"📊 **Nodes:** {len(self.nodes)}\n"
                f"🔗 **Connections:** {sum(len(self._extract_connections(v)) for v in self.connections.values())}\n\n"
                f"🎨 **Right-click and save the image!**",
                file=file,
                ephemeral=True
            )

        except Exception as e:
            logger.error(f"Error saving diagram: {e}")
            await interaction.followup.send(
                f"❌ Error saving diagram: {str(e)}",
                ephemeral=True
            )

    async def _export_full_workflow_details(self, interaction: discord.Interaction):
        """Export complete workflow details."""
        await interaction.response.defer(ephemeral=True)

        # Create comprehensive export
        export_data = {
            "workflow_name": self.workflow_name,
            "workflow_id": self.workflow_id,
            "active": self.active,
            "total_nodes": len(self.nodes),
            "total_connections": sum(len(self._extract_connections(v)) for v in self.connections.values()),
            "nodes": self.nodes,
            "connections": self.connections,
            "generated_at": datetime.utcnow().isoformat()
        }

        # Create text representation
        export_text = json.dumps(export_data, indent=2)

        # Split into chunks if needed
        chunks = [export_text[i:i:1900] for i in range(0, len(export_text), 1900)]

        for i, chunk in enumerate(chunks):
            await interaction.followup.send(
                f"📄 **Export Part {i+1}/{len(chunks)}:**\n```json\n{chunk}\n```",
                ephemeral=True
            )

    def _generate_grid_visualization(self) -> str:
        """Generate ASCII grid visualization of nodes."""
        if not self.node_positions:
            return "No node positions calculated"

        # Create grid
        max_row = max(pos[0] for pos in self.node_positions.values()) + 1
        max_col = max(pos[1] for pos in self.node_positions.values()) + 1

        grid = [["   " for _ in range(max_col)] for _ in range(max_row)]

        # Place nodes in grid
        for node_name, (row, col) in self.node_positions.items():
            if row < max_row and col < max_col:
                node = next((n for n in self.nodes if n['name'] == node_name), None)
                if node:
                    node_type = node.get('type', '').lower()
                    icon = self._get_node_icon(node_type)
                    status = "🟢" if not node.get('disabled') else "🔴"
                    grid[row][col] = f"{icon}{status}"

        # Build grid string
        grid_lines = []
        for row in grid:
            grid_lines.append("│".join(row))
            grid_lines.append("─┼─".join(["───" for _ in row]))

        # Remove last separator line
        if grid_lines:
            grid_lines.pop()

        return "\n".join(grid_lines)

    def _get_node_icon(self, node_type: str) -> str:
        """Get emoji icon for node type."""
        icons = {
            'trigger': '🎯',
            'webhook': '🔗',
            'discord': '💬',
            'slack': '💬',
            'http': '🌐',
            'httprequest': '🌐',
            'code': '⚙️',
            'function': '🔧',
            'if': '❓',
            'switch': '🔀',
            'set': '📝',
            'filter': '🔍',
            'email': '📧',
            'database': '💾',
            'mysql': '🐬',
            'postgres': '🐘',
            'mongodb': '🍃',
            'schedule': '⏰',
            'wait': '⏸️',
        }

        for key, icon in icons.items():
            if key in node_type:
                return icon

        return '📦'

    def _extract_connections(self, outputs: Dict) -> List[str]:
        """Extract target nodes from connection outputs."""
        targets = []
        for output_arrays in outputs.values():
            if isinstance(output_arrays, list):
                for output_array in output_arrays:
                    if isinstance(output_array, list):
                        for conn in output_array:
                            if isinstance(conn, dict) and 'node' in conn:
                                targets.append(conn['node'])
        return targets

    def _calculate_depth(self) -> int:
        """Calculate maximum workflow depth."""
        if not self.node_positions:
            return 0
        return max(pos[0] for pos in self.node_positions.values()) + 1

    def _check_workflow_health(self) -> List[str]:
        """Check workflow for health issues."""
        issues = []

        # Check for disabled nodes
        disabled_count = sum(1 for node in self.nodes if node.get('disabled'))
        if disabled_count > 0:
            issues.append(f"⚠️ {disabled_count} disabled node(s)")

        # Check for disconnected nodes
        all_connected = set()
        for outputs in self.connections.values():
            targets = self._extract_connections(outputs)
            all_connected.update(targets)
            all_connected.update(outputs.keys())

        disconnected = [node['name'] for node in self.nodes if node['name'] not in all_connected]
        if disconnected:
            issues.append(f"⚠️ {len(disconnected)} disconnected node(s)")

        # Check if workflow is inactive
        if not self.active:
            issues.append("⏸️ Workflow is inactive")

        return issues

    def _find_execution_paths(self) -> List[List[str]]:
        """Find all execution paths from start to end nodes."""
        # Simplified path finding - just find main flows
        paths = []

        # Find start nodes
        all_targets = set()
        for outputs in self.connections.values():
            targets = self._extract_connections(outputs)
            all_targets.update(targets)

        start_nodes = [node['name'] for node in self.nodes if node['name'] not in all_targets]

        # For each start node, trace a path
        for start in start_nodes[:3]:  # Limit to 3 paths
            path = [start]
            current = start

            # Follow connections for up to 10 nodes
            for _ in range(10):
                if current in self.connections:
                    outputs = self.connections[current]
                    targets = self._extract_connections(outputs)
                    if targets:
                        current = targets[0]  # Take first target
                        path.append(current)
                    else:
                        break
                else:
                    break

            if len(path) > 1:
                paths.append(path)

        return paths

    def _analyze_connections(self) -> str:
        """Analyze workflow connections."""
        total_conn = sum(
            len(self._extract_connections(outputs))
            for outputs in self.connections.values()
        )

        avg_conn = total_conn / len(self.nodes) if self.nodes else 0

        return (
            f"**Total:** {total_conn} connections\n"
            f"**Average:** {avg_conn:.1f} per node\n"
            f"**Density:** {(total_conn / (len(self.nodes) * (len(self.nodes)-1))) * 100:.1f}%"
        )

    def _find_critical_nodes(self) -> List[str]:
        """Find critical nodes in the workflow."""
        # Find nodes with most connections
        connection_counts = {}

        # Count outgoing connections
        for source, outputs in self.connections.items():
            targets = self._extract_connections(outputs)
            connection_counts[source] = connection_counts.get(source, 0) + len(targets)

        # Count incoming connections
        all_targets = set()
        for outputs in self.connections.values():
            targets = self._extract_connections(outputs)
            for target in targets:
                connection_counts[target] = connection_counts.get(target, 0) + 1

        # Sort by connection count
        sorted_nodes = sorted(connection_counts.items(), key=lambda x: x[1], reverse=True)

        return [node for node, count in sorted_nodes[:5] if count > 1]

    async def _show_node_details(self, interaction: discord.Interaction):
        """Show detailed information about selected node."""
        if not self.selected_node:
            await interaction.response.send_message(
                "No node selected",
                ephemeral=True
            )
            return

        node = next((n for n in self.nodes if n['name'] == self.selected_node), None)
        if not node:
            await interaction.response.send_message(
                "Node not found",
                ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        embed = discord.Embed(
            title=f"🎯 {node['name']}",
            description=f"*Node Configuration Details*",
            color=0x667eea
        )

        # Node type and status
        node_type = node.get('type', 'Unknown').split('.')[-1]
        status = "🟢 Active" if not node.get('disabled') else "🔴 Disabled"

        embed.add_field(
            name="📦 Node Type",
            value=f"{self._get_node_icon(node_type.lower())} **{node_type}**",
            inline=True
        )

        embed.add_field(
            name="⚡ Status",
            value=status,
            inline=True
        )

        # Position in workflow
        if node['name'] in self.node_positions:
            row, col = self.node_positions[node['name']]
            embed.add_field(
                name="📍 Position",
                value=f"Row {row+1}, Column {col+1}",
                inline=True
            )

        # Connections
        incoming = []
        outgoing = self._extract_connections(self.connections.get(node['name'], {}))

        # Find incoming connections
        for source, outputs in self.connections.items():
            targets = self._extract_connections(outputs)
            if node['name'] in targets:
                incoming.append(source)

        if incoming:
            embed.add_field(
                name="📥 Incoming From",
                value="\n".join([f"• {source}" for source in incoming[:5]]),
                inline=True
            )

        if outgoing:
            embed.add_field(
                name="📤 Going To",
                value="\n".join([f"• {target}" for target in outgoing[:5]]),
                inline=True
            )

        # Parameters (if any)
        parameters = node.get('parameters', {})
        if parameters:
            param_text = "\n".join([
                f"• **{k}**: {str(v)[:50]}"
                for k, v in list(parameters.items())[:5]
            ])
            embed.add_field(
                name="⚙️ Parameters",
                value=param_text[:1024],
                inline=False
            )

        embed.set_footer(text=f"Node ID: {node.get('id', 'Unknown')}")
        embed.timestamp = datetime.utcnow()

        await interaction.followup.send(embed=embed, ephemeral=True)

    async def _refresh_workflow_data(self, interaction: discord.Interaction):
        """Refresh workflow data from n8n."""
        await interaction.response.defer()

        try:
            workflow_data = await self.n8n_client.get_workflow(self.workflow_id)

            if workflow_data:
                self.nodes = workflow_data.get('nodes', [])
                self.connections = workflow_data.get('connections', {})
                self.active = workflow_data.get('active', False)
                self.workflow_name = workflow_data.get('name', self.workflow_name)
                self.node_positions = self._calculate_node_positions()

                await self._update_view(interaction)
            else:
                await interaction.followup.send(
                    "❌ Failed to refresh workflow data",
                    ephemeral=True
                )
        except Exception as e:
            logger.error(f"Error refreshing workflow: {e}")
            await interaction.followup.send(
                f"❌ Error refreshing workflow: {str(e)}",
                ephemeral=True
            )

    async def _toggle_workflow_status(self, interaction: discord.Interaction):
        """Toggle workflow active status."""
        await interaction.response.defer()

        try:
            new_status = not self.active

            # Make API call to toggle status
            success = await self.n8n_client.update_workflow_status(
                self.workflow_id,
                new_status
            )

            if success:
                self.active = new_status

                # Update button appearance
                for item in self.children:
                    if hasattr(item, 'custom_id') and item.custom_id == 'status_toggle':
                        item.style = discord.ButtonStyle.success if new_status else discord.ButtonStyle.danger
                        item.emoji = "🟢" if new_status else "🔴"
                        item.label = "Active" if new_status else "Inactive"
                        break

                status_text = "activated" if new_status else "deactivated"
                await interaction.followup.send(
                    f"✅ Workflow **{status_text}** successfully!",
                    ephemeral=True
                )

                await self._update_view(interaction)
            else:
                await interaction.followup.send(
                    "❌ Failed to toggle workflow status",
                    ephemeral=True
                )
        except Exception as e:
            logger.error(f"Error toggling workflow status: {e}")
            await interaction.followup.send(
                f"❌ Error toggling status: {str(e)}",
                ephemeral=True
            )

    async def _execute_workflow(self, interaction: discord.Interaction):
        """Execute the workflow."""
        if not self.active:
            await interaction.response.send_message(
                "❌ Workflow must be active to execute",
                ephemeral=True
            )
            return

        try:
            # Create execution modal for test data
            modal = ExecutionModal(self.n8n_client, self.workflow_id)
            await interaction.response.send_modal(modal)

        except Exception as e:
            logger.error(f"Error executing workflow: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    f"❌ Error executing workflow: {str(e)}",
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    f"❌ Error executing workflow: {str(e)}",
                    ephemeral=True
                )

    async def _show_execution_history(self, interaction: discord.Interaction):
        """Show execution history."""
        await interaction.response.defer(ephemeral=True)

        embed = discord.Embed(
            title="📜 Execution History",
            description=f"*Past executions of {self.workflow_name}*",
            color=0x95a5a6
        )

        if self.execution_history:
            for exec_data in self.execution_history[:10]:
                status_emoji = "✅" if exec_data.get('success') else "❌"
                time = exec_data.get('time', 'Unknown')
                duration = exec_data.get('duration', 'N/A')

                embed.add_field(
                    name=f"{status_emoji} {time}",
                    value=f"Duration: {duration}\nStatus: {exec_data.get('status', 'Unknown')}",
                    inline=False
                )
        else:
            embed.add_field(
                name="No History",
                value="No executions recorded yet. Be the first to run this workflow!",
                inline=False
            )

        await interaction.followup.send(embed=embed, ephemeral=True)

    async def _show_path_details(self, interaction: discord.Interaction, path: List[str]):
        """Show details for a specific execution path."""
        await interaction.response.defer(ephemeral=True)

        embed = discord.Embed(
            title="🛤️ Execution Path Details",
            description=f"*Step-by-step breakdown of execution flow*",
            color=0x45b7d1
        )

        path_text = ""
        for i, node_name in enumerate(path):
            node = next((n for n in self.nodes if n['name'] == node_name), None)
            if node:
                node_type = node.get('type', 'Unknown').split('.')[-1]
                icon = self._get_node_icon(node_type.lower())
                status = "🟢" if not node.get('disabled') else "🔴"

                arrow = "→" if i < len(path) - 1 else "🏁"
                path_text += f"**{i+1}.** {icon} {status} **{node_name}** {arrow}\n"

        embed.add_field(
            name="🔄 Execution Flow",
            value=path_text[:1024],
            inline=False
        )

        embed.set_footer(text=f"Path length: {len(path)} nodes")
        await interaction.followup.send(embed=embed, ephemeral=True)

    async def _show_help(self, interaction: discord.Interaction):
        """Show help information."""
        await interaction.response.defer(ephemeral=True)

        embed = discord.Embed(
            title="❓ Workflow Visualization Help",
            description="*Guide to using the interactive workflow visualizer*",
            color=0x667eea
        )

        embed.add_field(
            name="🎨 View Modes",
            value=(
                "📊 **Overview** - High-level summary with metrics\n"
                "⚡ **Node Grid** - Interactive grid of all nodes\n"
                "🌊 **Flow View** - Trace execution paths\n"
                "▶️ **Execution** - Run and monitor workflow"
            ),
            inline=False
        )

        embed.add_field(
            name="🎮 Controls",
            value=(
                "🔄 **Refresh** - Update workflow data from n8n\n"
                "🟢/🔴 **Status** - Toggle workflow active/inactive\n"
                "📋 **Dropdowns** - Select nodes, paths, and modes\n"
                "▶️ **Execute** - Run workflow with test data"
            ),
            inline=False
        )

        embed.add_field(
            name="💡 Tips",
            value=(
                "• Click the dropdown menu to switch between view modes\n"
                "• In Grid mode, select nodes to see detailed configuration\n"
                "• In Flow mode, trace data paths through the workflow\n"
                "• In Execution mode, run workflows and view history\n"
                "• All interactions stay within Discord - no external tools needed!"
            ),
            inline=False
        )

        await interaction.followup.send(embed=embed, ephemeral=True)


class ExecutionModal(ui.Modal):
    """Modal for workflow execution with test data input."""

    def __init__(self, n8n_client, workflow_id):
        super().__init__(title="Execute Workflow")
        self.n8n_client = n8n_client
        self.workflow_id = workflow_id

        # Add text input for test data
        self.add_item(
            ui.TextInput(
                label="Test Data (JSON)",
                placeholder='{"key": "value"}',
                style=discord.TextStyle.paragraph,
                required=False,
                max_length=1000
            )
        )

    async def on_submit(self, interaction: discord.Interaction):
        """Handle workflow execution."""
        await interaction.response.defer()

        try:
            # Parse test data
            test_data = {}
            if self.children[0].value:
                test_data = json.loads(self.children[0].value)

            # Execute workflow
            result = await self.n8n_client.execute_workflow(
                self.workflow_id,
                data=test_data
            )

            if result:
                await interaction.followup.send(
                    f"✅ Workflow executed successfully!\n"
                    f"Execution ID: `{result.get('id', 'Unknown')}`",
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    "❌ Workflow execution failed",
                    ephemeral=True
                )

        except json.JSONDecodeError:
            await interaction.followup.send(
                "❌ Invalid JSON in test data",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error executing workflow: {e}")
            await interaction.followup.send(
                f"❌ Error executing workflow: {str(e)}",
                ephemeral=True
            )