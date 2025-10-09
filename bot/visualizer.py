"""
Modern workflow visualization engine for n8n workflows.
Generates beautiful Mermaid diagrams and interactive HTML visualizations.
"""

import json
import os
from typing import Dict, List, Tuple, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class WorkflowVisualizer:
    """
    Advanced workflow visualizer that creates stunning visual representations
    of n8n workflows using Mermaid syntax and interactive HTML.
    """
    
    # Node type to emoji/icon mapping (n8n style)
    NODE_ICONS = {
        'trigger': '🎯',
        'webhook': '🔗',
        'discord': '💬',
        'slack': '💬',
        'telegram': '💬',
        'http': '🌐',
        'httpRequest': '🌐',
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
        'sendEmail': '📧',
        'database': '💾',
        'mysql': '🐬',
        'postgres': '🐘',
        'postgresql': '🐘',
        'mongodb': '🍃',
        'redis': '🔴',
        'schedule': '⏰',
        'cron': '📅',
        'wait': '⏸️',
        'start': '🚀',
        'end': '🏁',
        'default': '📦'
    }
    
    # Mermaid node styling based on node type
    MERMAID_STYLES = {
        'trigger': 'fill:#ff6b6b,stroke:#c92a2a,color:#fff',
        'webhook': 'fill:#4ecdc4,stroke:#0b7285,color:#fff',
        'http': 'fill:#45b7d1,stroke:#1864ab,color:#fff',
        'code': 'fill:#ffa07a,stroke:#d9480f,color:#fff',
        'function': 'fill:#ff8e53,stroke:#e8590c,color:#fff',
        'if': 'fill:#ffd93d,stroke:#f08c00,color:#333',
        'switch': 'fill:#6bcf7f,stroke:#2b8a3e,color:#fff',
        'set': 'fill:#95e1d3,stroke:#0ca678,color:#333',
        'filter': 'fill:#a8e6cf,stroke:#087f5b,color:#333',
        'error': 'fill:#ff6b6b,stroke:#c92a2a,color:#fff',
        'default': 'fill:#667eea,stroke:#5f3dc4,color:#fff'
    }
    
    def __init__(self):
        self.template_path = Path(__file__).parent.parent / "templates" / "workflow_visualizer.html"
    
    def generate_mermaid_diagram(
        self, 
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
        style: str = "LR"
    ) -> str:
        """
        Generate a Mermaid.js flowchart diagram from workflow data.
        
        Args:
            workflow_name: Name of the workflow
            nodes: List of node objects from n8n
            connections: Connection mapping from n8n
            style: Diagram direction (LR=left-right, TB=top-bottom)
            
        Returns:
            Mermaid diagram syntax string
        """
        # Build node lookup
        node_map = {node['name']: node for node in nodes}
        
        # Start Mermaid diagram
        lines = [f"```mermaid", f"graph {style}"]
        
        # Add nodes with styled boxes
        node_ids = {}
        for idx, node in enumerate(nodes):
            node_id = f"N{idx}"
            node_ids[node['name']] = node_id
            
            # Get node info
            node_name = node['name']
            node_type = node.get('type', 'default').lower()
            disabled = node.get('disabled', False)
            
            # Get icon
            icon = self._get_node_icon(node_type)
            
            # Determine node shape based on type
            if 'trigger' in node_type or 'webhook' in node_type:
                shape_start, shape_end = "([", "])"  # Stadium shape
            elif 'if' in node_type or 'switch' in node_type:
                shape_start, shape_end = "{", "}"  # Diamond shape
            elif disabled:
                shape_start, shape_end = "[[", "]]"  # Subroutine shape (disabled)
            else:
                shape_start, shape_end = "[", "]"  # Rectangle shape
            
            # Create node with icon and name
            status = "🔴" if disabled else "🟢"
            label = f"{icon} {status} {node_name}"
            lines.append(f"    {node_id}{shape_start}\"{label}\"{shape_end}")
        
        # Add connections
        for source_name, outputs in connections.items():
            if source_name not in node_ids:
                continue
                
            source_id = node_ids[source_name]
            
            for output_name, output_arrays in outputs.items():
                if not isinstance(output_arrays, list):
                    continue
                    
                for output_array in output_arrays:
                    if not isinstance(output_array, list):
                        continue
                        
                    for idx, conn in enumerate(output_array):
                        if not isinstance(conn, dict):
                            continue
                            
                        target_name = conn.get('node')
                        if not target_name or target_name not in node_ids:
                            continue
                        
                        target_id = node_ids[target_name]
                        
                        # Style connection based on type
                        if 'error' in output_name.lower():
                            arrow = "-.->|❌ error|"
                        elif output_name != 'main':
                            arrow = f"-.->|{output_name}|"
                        elif idx > 0:
                            arrow = f"-->|branch {idx}|"
                        else:
                            arrow = "-->"
                        
                        lines.append(f"    {source_id} {arrow} {target_id}")
        
        # Add styling
        lines.append("")
        lines.append("    %% Styling")
        for node_name, node_id in node_ids.items():
            node = node_map.get(node_name, {})
            node_type = node.get('type', 'default').lower()
            style = self._get_mermaid_style(node_type)
            lines.append(f"    style {node_id} {style}")
        
        lines.append("```")
        return "\n".join(lines)
    
    def generate_html_visualization(
        self,
        workflow_id: str,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
        active: bool,
        output_path: Optional[str] = None
    ) -> str:
        """
        Generate an interactive HTML visualization file.
        
        Args:
            workflow_id: Workflow ID
            workflow_name: Name of the workflow
            nodes: List of node objects
            connections: Connection mapping
            active: Whether workflow is active
            output_path: Optional path to save HTML file
            
        Returns:
            Path to generated HTML file
        """
        # Load template
        if not self.template_path.exists():
            raise FileNotFoundError(f"Template not found: {self.template_path}")
        
        with open(self.template_path, 'r', encoding='utf-8') as f:
            template = f.read()
        
        # Calculate statistics
        total_nodes = len(nodes)
        total_connections = sum(
            len(self._extract_connections(outputs)) 
            for outputs in connections.values()
        )
        active_nodes = sum(1 for n in nodes if not n.get('disabled', False))
        max_depth = self._calculate_max_depth(nodes, connections)
        
        # Generate node legend
        node_types = {}
        for node in nodes:
            node_type = node.get('type', 'Unknown').split('.')[-1]
            icon = self._get_node_icon(node_type.lower())
            node_types[node_type] = icon
        
        legend_items = "".join([
            f'<div class="legend-item">{icon} {node_type}</div>'
            for node_type, icon in sorted(node_types.items())
        ])
        
        # Prepare workflow data for JavaScript
        workflow_data = {
            'nodes': nodes,
            'connections': connections,
            'id': workflow_id,
            'name': workflow_name,
            'active': active
        }
        
        # Replace template placeholders
        html = template.replace('{{WORKFLOW_NAME}}', workflow_name)
        html = html.replace('{{WORKFLOW_DATA}}', json.dumps(workflow_data, indent=2))
        html = html.replace('{{STATUS_CLASS}}', 'active' if active else 'inactive')
        html = html.replace('{{STATUS_ICON}}', '🟢' if active else '🔴')
        html = html.replace('{{STATUS_TEXT}}', 'ACTIVE' if active else 'INACTIVE')
        html = html.replace('{{TOTAL_NODES}}', str(total_nodes))
        html = html.replace('{{TOTAL_CONNECTIONS}}', str(total_connections))
        html = html.replace('{{ACTIVE_NODES}}', str(active_nodes))
        html = html.replace('{{MAX_DEPTH}}', str(max_depth))
        html = html.replace('{{NODE_LEGEND}}', legend_items)
        
        # Save file
        if output_path is None:
            output_dir = Path(__file__).parent.parent / "exports"
            output_dir.mkdir(exist_ok=True)
            safe_name = "".join(c for c in workflow_name if c.isalnum() or c in (' ', '-', '_'))
            output_path = output_dir / f"{safe_name}_visualization.html"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        logger.info(f"Generated HTML visualization: {output_path}")
        return str(output_path)
    
    def _get_node_icon(self, node_type: str) -> str:
        """Get emoji icon for node type."""
        node_type_lower = node_type.lower()
        for key, icon in self.NODE_ICONS.items():
            if key in node_type_lower:
                return icon
        return self.NODE_ICONS['default']
    
    def _get_mermaid_style(self, node_type: str) -> str:
        """Get Mermaid styling for node type."""
        node_type_lower = node_type.lower()
        for key, style in self.MERMAID_STYLES.items():
            if key in node_type_lower:
                return style
        return self.MERMAID_STYLES['default']
    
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
    
    def _calculate_max_depth(self, nodes: List[Dict], connections: Dict) -> int:
        """Calculate maximum depth of workflow."""
        # Build graph
        graph = {}
        for source, outputs in connections.items():
            graph[source] = self._extract_connections(outputs)
        
        # Find start nodes
        all_targets = set()
        for targets in graph.values():
            all_targets.update(targets)
        start_nodes = [n['name'] for n in nodes if n['name'] not in all_targets]
        
        if not start_nodes:
            return 0
        
        # BFS to find max depth
        max_depth = 0
        visited = set()
        
        def dfs(node_name: str, depth: int):
            nonlocal max_depth
            if node_name in visited:
                return
            visited.add(node_name)
            max_depth = max(max_depth, depth)
            
            for target in graph.get(node_name, []):
                dfs(target, depth + 1)
        
        for start in start_nodes:
            dfs(start, 0)
        
        return max_depth
    
    def generate_compact_summary(
        self,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict
    ) -> str:
        """
        Generate a compact text summary with visual elements.
        
        Args:
            workflow_name: Name of the workflow
            nodes: List of node objects
            connections: Connection mapping
            
        Returns:
            Formatted text summary
        """
        lines = []
        
        # Header
        lines.append("╔" + "═" * 50 + "╗")
        lines.append(f"║  🎨 {workflow_name[:44]}")
        lines.append("╠" + "═" * 50 + "╣")
        
        # Quick stats
        node_map = {n['name']: n for n in nodes}
        graph = {}
        for source, outputs in connections.items():
            graph[source] = self._extract_connections(outputs)
        
        # Find start nodes
        all_targets = set()
        for targets in graph.values():
            all_targets.update(targets)
        start_nodes = [n['name'] for n in nodes if n['name'] not in all_targets]
        
        lines.append(f"║  📦 Nodes: {len(nodes)}")
        lines.append(f"║  🔗 Connections: {sum(len(t) for t in graph.values())}")
        lines.append(f"║  🚀 Entry Points: {len(start_nodes)}")
        lines.append("╚" + "═" * 50 + "╝")
        lines.append("")
        
        # Flow visualization (simplified)
        visited = set()
        
        def show_flow(node_name: str, prefix: str = "", depth: int = 0):
            if depth > 5 or node_name in visited:  # Limit depth for compact view
                if node_name in visited:
                    lines.append(f"{prefix}└─→ {node_name} ↻")
                return
            
            visited.add(node_name)
            node = node_map.get(node_name, {})
            icon = self._get_node_icon(node.get('type', '').lower())
            status = "🟢" if not node.get('disabled') else "🔴"
            
            lines.append(f"{prefix}{icon} {status} {node_name}")
            
            targets = graph.get(node_name, [])
            for i, target in enumerate(targets):
                is_last = (i == len(targets) - 1)
                connector = "└─→" if is_last else "├─→"
                extension = "   " if is_last else "│  "
                lines.append(f"{prefix}{connector} {target}")
                show_flow(target, prefix + extension, depth + 1)
        
        for start in start_nodes[:3]:  # Show up to 3 start nodes
            show_flow(start)
            lines.append("")
        
        if len(start_nodes) > 3:
            lines.append(f"... and {len(start_nodes) - 3} more entry point(s)")
        
        return "\n".join(lines)


# Singleton instance
visualizer = WorkflowVisualizer()
