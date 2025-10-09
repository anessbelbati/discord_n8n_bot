"""
Beautiful workflow diagram image generator.
Creates n8n-style workflow diagrams as images for Discord.
"""

import io
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, ConnectionPatch
import numpy as np
from typing import Dict, List, Tuple, Optional
import networkx as nx
from PIL import Image, ImageDraw, ImageFont
import math
import logging

logger = logging.getLogger(__name__)


class WorkflowDiagramGenerator:
    """
    Generates beautiful workflow diagram images that look like n8n.
    Creates professional node-based diagrams with proper styling.
    """

    # n8n-inspired color scheme
    COLORS = {
        'background': '#2D3748',  # Dark blue-gray
        'node_bg': '#4A5568',     # Medium gray
        'node_border': '#718096',  # Light gray
        'text': '#E2E8F0',        # Light gray text
        'connection': '#A0AEC0',   # Medium gray connections
        'trigger': '#ED8936',     # Orange for triggers
        'action': '#48BB78',      # Green for actions
        'condition': '#9F7AEA',   # Purple for conditions
        'transform': '#4299E1',   # Blue for transformations
        'error': '#F56565',       # Red for errors
        'success': '#48BB78'      # Green for success
    }

    # Node icons (simplified text representations)
    NODE_ICONS = {
        'trigger': '▶',
        'webhook': '🔗',
        'http': '🌐',
        'schedule': '⏰',
        'discord': '💬',
        'slack': '💬',
        'email': '📧',
        'database': '💾',
        'code': '⚙️',
        'function': '🔧',
        'if': '❓',
        'switch': '🔀',
        'set': '📝',
        'filter': '🔍',
        'merge': '🔄',
        'split': '✂️',
        'default': '📦'
    }

    def __init__(self):
        """Initialize the diagram generator."""
        self.figure_size = (16, 12)
        self.dpi = 150
        self.node_width = 140
        self.node_height = 60
        self.node_spacing_x = 200
        self.node_spacing_y = 120

    def generate_workflow_diagram(
        self,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
        active: bool = True
    ) -> io.BytesIO:
        """
        Generate a beautiful workflow diagram image.

        Args:
            workflow_name: Name of the workflow
            nodes: List of node dictionaries
            connections: Connection dictionary
            active: Whether workflow is active

        Returns:
            BytesIO object containing the PNG image
        """
        try:
            # Calculate layout
            node_positions = self._calculate_node_layout(nodes, connections)

            # Create figure
            fig, ax = plt.subplots(figsize=self.figure_size, facecolor=self.COLORS['background'])
            ax.set_facecolor(self.COLORS['background'])
            ax.set_xlim(-50, max(pos[0] for pos in node_positions.values()) + 200)
            ax.set_ylim(-50, max(pos[1] for pos in node_positions.values()) + 150)
            ax.set_aspect('equal')
            ax.axis('off')

            # Add title
            status_color = self.COLORS['success'] if active else self.COLORS['error']
            status_text = "ACTIVE" if active else "INACTIVE"
            ax.text(
                max(pos[0] for pos in node_positions.values()) / 2,
                max(pos[1] for pos in node_positions.values()) + 100,
                f"{workflow_name} - {status_text}",
                fontsize=16,
                fontweight='bold',
                color=status_color,
                ha='center',
                va='center'
            )

            # Draw connections first (so they appear behind nodes)
            self._draw_connections(ax, node_positions, connections)

            # Draw nodes
            self._draw_nodes(ax, nodes, node_positions)

            # Add legend
            self._add_legend(ax, nodes)

            # Save to BytesIO
            img_buffer = io.BytesIO()
            plt.savefig(
                img_buffer,
                format='PNG',
                dpi=self.dpi,
                bbox_inches='tight',
                facecolor=self.COLORS['background'],
                edgecolor='none'
            )
            img_buffer.seek(0)
            plt.close(fig)

            return img_buffer

        except Exception as e:
            logger.error(f"Error generating workflow diagram: {e}")
            # Return error image
            return self._create_error_image(workflow_name, str(e))

    def _calculate_node_layout(self, nodes: List[Dict], connections: Dict) -> Dict[str, Tuple[int, int]]:
        """
        Calculate node positions using a hierarchical layout algorithm.
        """
        if not nodes:
            return {}

        # Build graph
        G = nx.DiGraph()

        # Add all nodes
        for node in nodes:
            G.add_node(node['name'])

        # Add connections
        for source, outputs in connections.items():
            for output_type, output_arrays in outputs.items():
                if isinstance(output_arrays, list):
                    for output_array in output_arrays:
                        if isinstance(output_array, list):
                            for conn in output_array:
                                if isinstance(conn, dict) and 'node' in conn:
                                    G.add_edge(source, conn['node'])

        try:
            # Use networkx for layout calculation
            # Try hierarchical layout first
            if nx.is_directed_acyclic_graph(G):
                pos = nx.drawing.nx_agraph.graphviz_layout(G, prog='dot')
                # Scale positions
                max_x = max(p[0] for p in pos.values()) if pos else 1
                max_y = max(p[1] for p in pos.values()) if pos else 1
                scaled_pos = {}
                for node, (x, y) in pos.items():
                    scaled_pos[node] = (
                        (x / max_x) * 800 + 100,
                        (y / max_y) * 600 + 100
                    )
                return scaled_pos
            else:
                # Fallback to spring layout
                pos = nx.spring_layout(G, k=3, iterations=50)
                scaled_pos = {}
                for node, (x, y) in pos.items():
                    scaled_pos[node] = (
                        (x + 1) * 400 + 100,
                        (y + 1) * 300 + 100
                    )
                return scaled_pos
        except Exception:
            # Final fallback - simple grid layout
            return self._fallback_grid_layout(nodes, connections)

    def _fallback_grid_layout(self, nodes: List[Dict], connections: Dict) -> Dict[str, Tuple[int, int]]:
        """Simple grid layout fallback."""
        positions = {}

        # Find start nodes (no incoming connections)
        all_targets = set()
        for outputs in connections.values():
            for output_type, output_arrays in outputs.items():
                if isinstance(output_arrays, list):
                    for output_array in output_arrays:
                        if isinstance(output_array, list):
                            for conn in output_array:
                                if isinstance(conn, dict) and 'node' in conn:
                                    all_targets.add(conn['node'])

        start_nodes = [node for node in nodes if node['name'] not in all_targets]
        if not start_nodes:
            start_nodes = nodes[:1]

        # Simple grid positioning
        row, col = 0, 0
        max_cols = 4

        for node in nodes:
            positions[node['name']] = (col * 250 + 100, row * 150 + 100)
            col += 1
            if col >= max_cols:
                col = 0
                row += 1

        return positions

    def _draw_nodes(self, ax, nodes: List[Dict], positions: Dict[str, Tuple[int, int]]):
        """Draw nodes on the diagram."""
        for node in nodes:
            node_name = node['name']
            if node_name not in positions:
                continue

            x, y = positions[node_name]
            node_type = node.get('type', '').lower()
            disabled = node.get('disabled', False)

            # Determine node color based on type
            color = self._get_node_color(node_type)
            if disabled:
                color = self.COLORS['error']

            # Draw node rectangle with rounded corners
            rect = FancyBboxPatch(
                (x - self.node_width/2, y - self.node_height/2),
                self.node_width, self.node_height,
                boxstyle="round,pad=10",
                facecolor=color,
                edgecolor=self.COLORS['node_border'],
                linewidth=2,
                alpha=0.9
            )
            ax.add_patch(rect)

            # Add node icon
            icon = self._get_node_icon(node_type)
            ax.text(
                x, y + 10,
                icon,
                fontsize=20,
                ha='center',
                va='center'
            )

            # Add node name (truncated if too long)
            display_name = node_name[:15] + "..." if len(node_name) > 15 else node_name
            ax.text(
                x, y - 15,
                display_name,
                fontsize=10,
                color=self.COLORS['text'],
                ha='center',
                va='center',
                fontweight='bold'
            )

            # Add node type
            type_name = node.get('type', '').split('.')[-1][:10]
            ax.text(
                x, y - 30,
                type_name,
                fontsize=8,
                color=self.COLORS['text'],
                ha='center',
                va='center',
                alpha=0.7
            )

    def _draw_connections(self, ax, positions: Dict[str, Tuple[int, int]], connections: Dict):
        """Draw connections between nodes."""
        for source, outputs in connections.items():
            if source not in positions:
                continue

            source_x, source_y = positions[source]

            for output_type, output_arrays in outputs.items():
                if isinstance(output_arrays, list):
                    for output_array in output_arrays:
                        if isinstance(output_array, list):
                            for conn in output_array:
                                if isinstance(conn, dict) and 'node' in conn:
                                    target = conn['node']
                                    if target not in positions:
                                        continue

                                    target_x, target_y = positions[target]

                                    # Draw connection line
                                    ax.annotate(
                                        '',
                                        xy=(target_x - self.node_width/2, target_y),
                                        xytext=(source_x + self.node_width/2, source_y),
                                        arrowprops=dict(
                                            arrowstyle='->',
                                            color=self.COLORS['connection'],
                                            lw=2,
                                            alpha=0.7
                                        )
                                    )

                                    # Add connection label if it's not the main output
                                    if output_type != 'main':
                                        mid_x = (source_x + target_x) / 2
                                        mid_y = (source_y + target_y) / 2 + 20
                                        ax.text(
                                            mid_x, mid_y,
                                            output_type,
                                            fontsize=8,
                                            color=self.COLORS['text'],
                                            ha='center',
                                            va='center',
                                            bbox=dict(
                                                boxstyle="round,pad=2",
                                                facecolor=self.COLORS['background'],
                                                alpha=0.8
                                            )
                                        )

    def _add_legend(self, ax, nodes: List[Dict]):
        """Add a legend showing node types."""
        # Count node types
        node_types = {}
        for node in nodes:
            node_type = node.get('type', '').split('.')[-1].lower()
            if node_type not in node_types:
                node_types[node_type] = 0
            node_types[node_type] += 1

        # Create legend
        legend_y = max(pos[1] for pos in self._get_all_node_positions(nodes)) + 50
        legend_x = 50

        ax.text(
            legend_x, legend_y,
            "Node Types:",
            fontsize=12,
            color=self.COLORS['text'],
            fontweight='bold'
        )

        for i, (node_type, count) in enumerate(sorted(node_types.items())[:10]):
            color = self._get_node_color(node_type)
            icon = self._get_node_icon(node_type)

            # Draw sample node
            rect = FancyBboxPatch(
                (legend_x + i * 120, legend_y - 25),
                100, 20,
                boxstyle="round,pad=2",
                facecolor=color,
                edgecolor=self.COLORS['node_border'],
                linewidth=1,
                alpha=0.9
            )
            ax.add_patch(rect)

            # Add icon and count
            ax.text(
                legend_x + i * 120 + 50, legend_y - 15,
                f"{icon} {node_type} ({count})",
                fontsize=8,
                color=self.COLORS['text'],
                ha='center',
                va='center'
            )

    def _get_all_node_positions(self, nodes: List[Dict]) -> List[Tuple[int, int]]:
        """Get all node positions for layout calculations."""
        # This would need to be calculated based on the actual layout
        # For now, return estimated positions
        return [(i * 200, 100) for i in range(len(nodes))]

    def _get_node_color(self, node_type: str) -> str:
        """Get color for a node type."""
        node_type_lower = node_type.lower()

        if any(trigger in node_type_lower for trigger in ['trigger', 'webhook', 'schedule']):
            return self.COLORS['trigger']
        elif any(action in node_type_lower for action in ['http', 'request', 'email', 'discord', 'slack']):
            return self.COLORS['action']
        elif any(condition in node_type_lower for condition in ['if', 'switch', 'filter']):
            return self.COLORS['condition']
        elif any(transform in node_type_lower for transform in ['set', 'code', 'function', 'merge', 'split']):
            return self.COLORS['transform']
        else:
            return self.COLORS['node_bg']

    def _get_node_icon(self, node_type: str) -> str:
        """Get icon for a node type."""
        node_type_lower = node_type.lower()

        for key, icon in self.NODE_ICONS.items():
            if key in node_type_lower:
                return icon

        return self.NODE_ICONS['default']

    def _create_error_image(self, workflow_name: str, error_message: str) -> io.BytesIO:
        """Create an error image when diagram generation fails."""
        fig, ax = plt.subplots(figsize=(8, 6), facecolor=self.COLORS['background'])
        ax.set_facecolor(self.COLORS['background'])
        ax.axis('off')

        ax.text(
            4, 4,
            f"Error generating diagram for:\n{workflow_name}",
            fontsize=16,
            color=self.COLORS['error'],
            ha='center',
            va='center',
            fontweight='bold'
        )

        ax.text(
            4, 2,
            f"Error: {error_message[:100]}...",
            fontsize=12,
            color=self.COLORS['text'],
            ha='center',
            va='center'
        )

        img_buffer = io.BytesIO()
        plt.savefig(
            img_buffer,
            format='PNG',
            dpi=100,
            bbox_inches='tight',
            facecolor=self.COLORS['background']
        )
        img_buffer.seek(0)
        plt.close(fig)

        return img_buffer


# Singleton instance
diagram_generator = WorkflowDiagramGenerator()