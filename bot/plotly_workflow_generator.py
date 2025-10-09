"""
Beautiful Plotly-based workflow diagram generator.
Creates stunning, professional workflow diagrams with modern web styling.
"""

import io
import plotly.graph_objects as go
from typing import Dict, List, Tuple, Optional
import logging
from datetime import datetime
import math

logger = logging.getLogger(__name__)


class PlotlyWorkflowGenerator:
    """
    Generates stunning workflow diagrams using Plotly.
    Creates professional, modern visualizations with beautiful styling.
    """

    # Modern color palette inspired by n8n and modern web design
    COLORS = {
        'background': '#0F172A',      # Dark slate
        'surface': '#1E293B',         # Dark surface
        'text': '#F1F5F9',           # Light text
        'text_secondary': '#94A3B8',  # Muted text
        'border': '#334155',          # Border color
        'grid': '#1E293B',            # Grid lines
        'trigger': '#F59E0B',         # Amber
        'webhook': '#3B82F6',         # Blue
        'http': '#06B6D4',            # Cyan
        'action': '#10B981',          # Emerald
        'condition': '#8B5CF6',       # Violet
        'transform': '#F97316',       # Orange
        'data': '#6366F1',            # Indigo
        'error': '#EF4444',           # Red
        'success': '#22C55E',         # Green
        'warning': '#F59E0B',         # Amber
        'connection': '#64748B',      # Muted
        'highlight': '#FBBF24'        # Yellow
    }

    # Node styling
    NODE_STYLES = {
        'trigger': {
            'color': COLORS['trigger'],
            'symbol': 'diamond',
            'size': 25,
            'line_color': COLORS['warning'],
            'line_width': 3
        },
        'webhook': {
            'color': COLORS['webhook'],
            'symbol': 'circle',
            'size': 20,
            'line_color': COLORS['border'],
            'line_width': 2
        },
        'http': {
            'color': COLORS['http'],
            'symbol': 'square',
            'size': 18,
            'line_color': COLORS['border'],
            'line_width': 2
        },
        'action': {
            'color': COLORS['action'],
            'symbol': 'square',
            'size': 18,
            'line_color': COLORS['border'],
            'line_width': 2
        },
        'condition': {
            'color': COLORS['condition'],
            'symbol': 'diamond',
            'size': 20,
            'line_color': COLORS['border'],
            'line_width': 2
        },
        'transform': {
            'color': COLORS['transform'],
            'symbol': 'triangle-up',
            'size': 18,
            'line_color': COLORS['border'],
            'line_width': 2
        },
        'data': {
            'color': COLORS['data'],
            'symbol': 'triangle-up',
            'size': 18,
            'line_color': COLORS['border'],
            'line_width': 2
        },
        'default': {
            'color': COLORS['surface'],
            'symbol': 'circle',
            'size': 16,
            'line_color': COLORS['border'],
            'line_width': 2
        }
    }

    def __init__(self):
        """Initialize the Plotly workflow generator."""
        self.figure_size = (1400, 700)  # Wider for horizontal layout
        self.node_spacing = 250  # More horizontal spacing

    def generate_workflow_diagram(
        self,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
        active: bool = True,
        style: str = "modern"
    ) -> io.BytesIO:
        """
        Generate a beautiful workflow diagram using Plotly.

        Args:
            workflow_name: Name of the workflow
            nodes: List of node dictionaries
            connections: Connection dictionary
            active: Whether workflow is active
            style: Diagram style ('modern', 'minimal', 'colorful')

        Returns:
            BytesIO object containing the PNG image
        """
        try:
            # Calculate node positions
            positions = self._calculate_layout(nodes, connections)

            # Create the figure
            fig = self._create_workflow_figure(
                workflow_name, nodes, connections, positions, active, style
            )

            # Convert to image
            img_buffer = io.BytesIO()
            fig.write_image(
                img_buffer,
                format='png',
                width=1400,  # Wider for horizontal layout
                height=700,   # Slightly shorter for horizontal flow
                scale=2,
                engine='kaleido'
            )
            img_buffer.seek(0)

            return img_buffer

        except Exception as e:
            logger.error(f"Error generating Plotly workflow diagram: {e}")
            # Check if it's a kaleido error
            if "kaleido" in str(e).lower():
                return self._create_kaleido_error_image(workflow_name, str(e))
            else:
                return self._create_error_image(workflow_name, str(e))

    def _calculate_layout(self, nodes: List[Dict], connections: Dict) -> Dict[str, Tuple[float, float]]:
        """Calculate node positions using beautiful horizontal flow layout."""
        if not nodes:
            return {}

        # Build graph structure
        graph = {}
        for node in nodes:
            graph[node['name']] = {'children': [], 'parents': [], 'x': 0, 'y': 0, 'visited': False}

        # Add connections
        for source, outputs in connections.items():
            for output_type, output_arrays in outputs.items():
                if isinstance(output_arrays, list):
                    for output_array in output_arrays:
                        if isinstance(output_array, list):
                            for conn in output_array:
                                if isinstance(conn, dict) and 'node' in conn:
                                    target = conn['node']
                                    if source in graph and target in graph:
                                        graph[source]['children'].append(target)
                                        graph[target]['parents'].append(source)

        # Find root nodes (start points)
        root_nodes = [name for name, data in graph.items() if not data['parents']]
        if not root_nodes:
            root_nodes = [nodes[0]['name']] if nodes else []

        # Beautiful horizontal layout algorithm
        positions = {}
        current_x = 100
        current_y = 400  # Center vertically
        lane_height = 120

        # Assign nodes to horizontal lanes
        self._assign_horizontal_positions(graph, root_nodes, positions, current_x, current_y, lane_height)

        # Optimize positions to reduce overlaps
        self._optimize_horizontal_positions(positions, graph)

        return positions

    def _assign_horizontal_positions(self, graph: Dict, root_nodes: List[str], positions: Dict,
                                    start_x: float, start_y: float, lane_height: float):
        """Assign nodes to horizontal lanes with smart positioning."""

        def position_node(node_name: str, x: float, y: float, lane_index: int):
            if node_name not in graph or graph[node_name]['visited']:
                return

            graph[node_name]['visited'] = True
            graph[node_name]['x'] = x
            graph[node_name]['y'] = y + (lane_index * lane_height)
            positions[node_name] = (x, graph[node_name]['y'])

            # Position children
            children = graph[node_name]['children']
            if children:
                child_x = x + 250  # Horizontal spacing
                num_children = len(children)

                # Distribute children vertically
                start_lane = lane_index - (num_children - 1) // 2
                for i, child in enumerate(children):
                    child_y = start_y + (i * lane_height)
                    position_node(child, child_x, child_y, start_lane + i)

        # Position all root nodes
        for i, root in enumerate(root_nodes):
            root_x = start_x + i * 300  # Space out multiple root nodes
            position_node(root, root_x, start_y, 0)

    def _optimize_horizontal_positions(self, positions: Dict, graph: Dict):
        """Optimize positions to reduce overlaps and improve visual flow."""

        # Collect all positions
        all_positions = list(positions.values())
        if len(all_positions) <= 1:
            return

        # Calculate bounds
        min_x = min(pos[0] for pos in all_positions)
        max_x = max(pos[0] for pos in all_positions)
        min_y = min(pos[1] for pos in all_positions)
        max_y = max(pos[1] for pos in all_positions)

        # Calculate center and scale to fit nicely
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2

        # Scale to fit within reasonable bounds
        target_width = 1000
        target_height = 600

        current_width = max_x - min_x
        current_height = max_y - min_y

        scale_x = min(1.0, target_width / max(current_width, 1))
        scale_y = min(1.0, target_height / max(current_height, 1))
        scale = min(scale_x, scale_y)

        # Apply scaling and centering
        for node_name, (x, y) in positions.items():
            new_x = center_x + (x - center_x) * scale
            new_y = center_y + (y - center_y) * scale
            positions[node_name] = (new_x, new_y)

    def _fallback_layout(self, nodes: List[Dict]) -> Dict[str, Tuple[float, float]]:
        """Simple grid layout as fallback."""
        positions = {}
        cols = 4
        for i, node in enumerate(nodes):
            row = i // cols
            col = i % cols
            x = col * 250 + 150
            y = row * 150 + 150
            positions[node['name']] = (x, y)
        return positions

    def _create_workflow_figure(
        self,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
        positions: Dict[str, Tuple[float, float]],
        active: bool,
        style: str
    ) -> go.Figure:
        """Create the main workflow figure using Plotly."""

        # Create figure with dark theme
        fig = go.Figure()

        # Set layout template - horizontal focus
        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor=self.COLORS['background'],
            plot_bgcolor=self.COLORS['surface'],
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5,
                bgcolor=self.COLORS['surface'],
                bordercolor=self.COLORS['border'],
                borderwidth=1,
                font=dict(size=12, color=self.COLORS['text'])
            ),
            margin=dict(l=100, r=100, t=120, b=80),
            width=1400,  # Wider for horizontal layout
            height=700,   # Slightly shorter for horizontal flow
            title=dict(
                text=f"<b>{workflow_name}</b><br><span style='font-size:16px; color:{self.COLORS['text_secondary']}'>{'🟢 Active' if active else '🔴 Inactive'} • {len(nodes)} nodes • {self._count_connections(connections)} connections</span>",
                x=0.5,
                y=0.95,
                xanchor='center',
                yanchor='top',
                font=dict(size=22, color=self.COLORS['text'])
            ),
            xaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False,
                showspikes=False,
                visible=False,
                range=[0, 1200]  # Wider x-axis for horizontal layout
            ),
            yaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False,
                showspikes=False,
                visible=False,
                range=[0, 700]   # Adjusted y-axis
            )
        )

        # Add connections first (so they appear behind nodes)
        self._add_connections(fig, connections, positions)

        # Add nodes
        self._add_nodes(fig, nodes, positions, style)

        # Add annotations for labels
        self._add_annotations(fig, nodes, positions)

        return fig

    def _add_nodes(self, fig: go.Figure, nodes: List[Dict], positions: Dict[str, Tuple[float, float]], style: str):
        """Add nodes to the figure."""
        node_names = []
        node_x = []
        node_y = []
        node_colors = []
        node_symbols = []
        node_sizes = []
        node_text = []
        hover_text = []

        for node in nodes:
            node_name = node['name']
            if node_name not in positions:
                continue

            x, y = positions[node_name]
            node_type = node.get('type', '').lower()
            disabled = node.get('disabled', False)

            # Determine node style
            node_style = self._get_node_style(node_type, disabled)

            node_names.append(node_name)
            node_x.append(x)
            node_y.append(y)
            node_colors.append(node_style['color'])
            node_symbols.append(node_style['symbol'])
            node_sizes.append(node_style['size'])

            # Create hover text
            status = "🟢 Active" if not disabled else "🔴 Disabled"
            node_type_display = node.get('type', 'Unknown').split('.')[-1]
            hover_text.append(
                f"<b>{node_name}</b><br>"
                f"Type: {node_type_display}<br>"
                f"Status: {status}<br>"
                f"ID: {node.get('id', 'N/A')}"
            )

        # Add scatter trace for nodes (no overlapping text)
        fig.add_trace(go.Scatter(
            x=node_x,
            y=node_y,
            mode='markers',
            marker=dict(
                size=node_sizes,
                color=node_colors,
                symbol=node_symbols,
                line=dict(width=2, color=self.COLORS['border']),
                opacity=0.9
            ),
            hovertemplate=hover_text,
            hoverlabel=dict(
                bgcolor=self.COLORS['surface'],
                bordercolor=self.COLORS['border'],
                font=dict(color=self.COLORS['text'])
            ),
            name="Nodes"
        ))

    def _add_connections(self, fig: go.Figure, connections: Dict, positions: Dict[str, Tuple[float, float]]):
        """Add connection lines to the figure."""
        connection_x = []
        connection_y = []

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

                                    # Create curved connection path for horizontal flow
                                    control_x = (source_x + target_x) / 2
                                    control_y = (source_y + target_y) / 2 - 20  # Subtle upward curve

                                    # Add curve points
                                    curve_points = self._create_bezier_curve(
                                        source_x, source_y,
                                        control_x, control_y,
                                        target_x, target_y,
                                        num_points=20
                                    )

                                    connection_x.extend([p[0] for p in curve_points] + [None])
                                    connection_y.extend([p[1] for p in curve_points] + [None])

        # Add connections as scatter trace
        if connection_x:
            fig.add_trace(go.Scatter(
                x=connection_x,
                y=connection_y,
                mode='lines',
                line=dict(
                    color=self.COLORS['highlight'],  # Use highlight color for better visibility
                    width=3,  # Thicker lines for horizontal flow
                    shape='spline'
                ),
                hoverinfo='skip',
                name="Connections"
            ))

    def _create_bezier_curve(self, x0, y0, x1, y1, x2, y2, num_points=20):
        """Create a smooth Bezier curve between points."""
        points = []
        for i in range(num_points):
            t = i / (num_points - 1)

            # Quadratic Bezier curve
            x = (1-t)**2 * x0 + 2*(1-t)*t * x1 + t**2 * x2
            y = (1-t)**2 * y0 + 2*(1-t)*t * y1 + t**2 * y2

            points.append((x, y))

        return points

    def _add_annotations(self, fig: go.Figure, nodes: List[Dict], positions: Dict[str, Tuple[float, float]]):
        """Add beautiful annotations and labels to the figure."""
        # Add node titles and type annotations
        for node in nodes:
            node_name = node['name']
            if node_name not in positions:
                continue

            x, y = positions[node_name]
            node_type = node.get('type', '').split('.')[-1]
            disabled = node.get('disabled', False)

            # Add node name above the node
            fig.add_annotation(
                x=x,
                y=y + 35,  # Position above node
                text=f"<b>{node_name[:15]}</b>",  # Truncate long names
                showarrow=False,
                font=dict(
                    size=11,
                    color=self.COLORS['text'] if not disabled else self.COLORS['error']
                ),
                align='center',
                bgcolor=self.COLORS['surface'],
                bordercolor=self.COLORS['border'],
                borderwidth=1,
                borderpad=3,
                opacity=0.9
            )

            # Add type label below node
            fig.add_annotation(
                x=x,
                y=y - 30,
                text=f"<span style='font-size:9px; color:{self.COLORS['text_secondary']}'>{node_type[:12]}</span>",
                showarrow=False,
                font=dict(size=9),
                align='center'
            )

    def _count_connections(self, connections: Dict) -> int:
        """Count the total number of connections in the workflow."""
        count = 0
        for source, outputs in connections.items():
            if isinstance(outputs, dict):
                for output_type, output_arrays in outputs.items():
                    if isinstance(output_arrays, list):
                        for output_array in output_arrays:
                            if isinstance(output_array, list):
                                for conn in output_array:
                                    if isinstance(conn, dict) and 'node' in conn:
                                        count += 1
                            elif isinstance(output_array, dict) and 'node' in output_array:
                                count += 1
        return count

    def _get_node_style(self, node_type: str, disabled: bool = False):
        """Get styling configuration for a node type."""
        node_type_lower = node_type.lower()

        # Check for specific node types
        if any(trigger in node_type_lower for trigger in ['trigger', 'webhook', 'schedule']):
            style = self.NODE_STYLES['trigger']
        elif any(webhook in node_type_lower for webhook in ['webhook']):
            style = self.NODE_STYLES['webhook']
        elif any(http in node_type_lower for http in ['http', 'request']):
            style = self.NODE_STYLES['http']
        elif any(action in node_type_lower for action in ['email', 'discord', 'slack', 'send']):
            style = self.NODE_STYLES['action']
        elif any(condition in node_type_lower for condition in ['if', 'switch', 'filter']):
            style = self.NODE_STYLES['condition']
        elif any(transform in node_type_lower for transform in ['set', 'code', 'function', 'merge', 'split']):
            style = self.NODE_STYLES['transform']
        elif any(data in node_type_lower for data in ['database', 'mysql', 'postgres', 'mongo']):
            style = self.NODE_STYLES['data']
        else:
            style = self.NODE_STYLES['default']

        # Apply disabled styling
        if disabled:
            style = style.copy()
            style['color'] = self.COLORS['error']
            style['opacity'] = 0.5

        return style

    def _create_error_image(self, workflow_name: str, error_message: str) -> io.BytesIO:
        """Create an error image when diagram generation fails."""
        fig = go.Figure()

        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor=self.COLORS['background'],
            plot_bgcolor=self.COLORS['surface'],
            width=800,
            height=600,
            title=dict(
                text=f"<b>Error generating diagram for: {workflow_name}</b>",
                x=0.5,
                y=0.5,
                xanchor='center',
                yanchor='middle',
                font=dict(size=18, color=self.COLORS['error'])
            )
        )

        fig.add_annotation(
            x=0.5,
            y=0.4,
            text=f"<span style='color:{self.COLORS['text']}'>Error: {error_message[:100]}...</span>",
            showarrow=False,
            font=dict(size=14),
            align='center',
            xanchor='center'
        )

        img_buffer = io.BytesIO()
        fig.write_image(
            img_buffer,
            format='png',
            width=800,
            height=600,
            scale=2,
            engine='kaleido'
        )
        img_buffer.seek(0)

        return img_buffer

    def _create_kaleido_error_image(self, workflow_name: str, error_message: str) -> io.BytesIO:
        """Create a helpful error image when kaleido is missing."""
        fig = go.Figure()

        fig.update_layout(
            template='plotly_dark',
            paper_bgcolor=self.COLORS['background'],
            plot_bgcolor=self.COLORS['surface'],
            width=900,
            height=600,
            title=dict(
                text=f"<b>Kaleido Missing - Cannot Generate Diagram</b>",
                x=0.5,
                y=0.6,
                xanchor='center',
                yanchor='middle',
                font=dict(size=18, color=self.COLORS['warning'])
            )
        )

        fig.add_annotation(
            x=0.5,
            y=0.4,
            text=(
                f"<span style='color:{self.COLORS['text']}'>"
                f"To generate workflow diagrams, you need to install kaleido:<br><br>"
                f"<b>pip install -U kaleido</b><br><br>"
                f"Then restart your bot and try again!"
                f"</span>"
            ),
            showarrow=False,
            font=dict(size=14),
            align='center',
            xanchor='center'
        )

        fig.add_annotation(
            x=0.5,
            y=0.2,
            text=(
                f"<span style='color:{self.COLORS['text_secondary']}; font-size:12px'>"
                f"Workflow: {workflow_name}"
                f"</span>"
            ),
            showarrow=False,
            font=dict(size=12),
            align='center',
            xanchor='center'
        )

        # Create a simple fallback without kaleido
        try:
            img_buffer = io.BytesIO()
            fig.write_image(
                img_buffer,
                format='png',
                width=900,
                height=600,
                scale=2,
                engine='kaleido'
            )
            img_buffer.seek(0)
            return img_buffer
        except:
            # If even this fails, return a text-based fallback
            return self._create_text_fallback(workflow_name, "Please install kaleido: pip install -U kaleido")

    def _create_text_fallback(self, workflow_name: str, message: str) -> io.BytesIO:
        """Create a simple text-based fallback when image generation fails."""
        # Create a simple text image using basic drawing
        from PIL import Image, ImageDraw, ImageFont

        # Create image
        img = Image.new('RGB', (800, 400), color=(15, 23, 42))  # Dark background
        draw = ImageDraw.Draw(img)

        # Try to use a font, fall back to default if not available
        try:
            font_large = ImageFont.truetype("arial.ttf", 24)
            font_medium = ImageFont.truetype("arial.ttf", 16)
        except:
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()

        # Draw title
        draw.text((400, 50), f"Workflow: {workflow_name}", fill=(241, 245, 249), font=font_large, anchor="mm")

        # Draw message
        lines = message.split('\n')
        y_offset = 150
        for line in lines:
            draw.text((400, y_offset), line, fill=(148, 163, 184), font=font_medium, anchor="mm")
            y_offset += 30

        # Draw instructions
        draw.text((400, 350), "Run: pip install -U kaleido", fill=(245, 158, 11), font=font_medium, anchor="mm")

        # Convert to BytesIO
        img_buffer = io.BytesIO()
        img.save(img_buffer, format='PNG')
        img_buffer.seek(0)

        return img_buffer


# Singleton instance
plotly_generator = PlotlyWorkflowGenerator()