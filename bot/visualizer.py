"""
Workflow visualization utilities for n8n workflows.

This module generates Mermaid diagrams, HTML visualisations, and compact text
summaries while keeping the output human-friendly and emoji-safe.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

from bot.command_config import BotEmoji

logger = logging.getLogger(__name__)


class WorkflowVisualizer:
    """Create visual representations of n8n workflows."""

    # Node type to emoji/icon mapping (n8n style)
    NODE_ICONS: Dict[str, str] = {
        "trigger": "[TRG]",
        "webhook": "[WEB]",
        "discord": "[DSC]",
        "slack": "[SLK]",
        "telegram": "[TEL]",
        "http": "[HTTP]",
        "httprequest": "[HTTP]",
        "code": "[CODE]",
        "function": "[FUNC]",
        "if": "[IF]",
        "switch": "[SW]",
        "merge": "[MRG]",
        "set": "[SET]",
        "filter": "[FLT]",
        "split": "[SPL]",
        "aggregate": "[AGG]",
        "loop": "[LOOP]",
        "error": "[ERR]",
        "email": "[MAIL]",
        "sendemail": "[MAIL]",
        "database": "[DB]",
        "mysql": "[SQL]",
        "postgres": "[PG]",
        "postgresql": "[PG]",
        "mongodb": "[MDB]",
        "redis": "[RED]",
        "schedule": "[SCH]",
        "cron": "[CRON]",
        "wait": "[WAIT]",
        "start": "[START]",
        "end": "[END]",
        "default": "[NODE]",
    }

    # Mermaid node styling based on node type
    MERMAID_STYLES: Dict[str, str] = {
        "trigger": "fill:#ff6b6b,stroke:#c92a2a,color:#fff",
        "webhook": "fill:#4ecdc4,stroke:#0b7285,color:#fff",
        "http": "fill:#45b7d1,stroke:#1864ab,color:#fff",
        "code": "fill:#ffa07a,stroke:#d9480f,color:#fff",
        "function": "fill:#ff8e53,stroke:#e8590c,color:#fff",
        "if": "fill:#ffd93d,stroke:#f08c00,color:#333",
        "switch": "fill:#ffd93d,stroke:#f08c00,color:#333",
        "set": "fill:#95e1d3,stroke:#0ca678,color:#333",
        "filter": "fill:#a8e6cf,stroke:#087f5b,color:#333",
        "error": "fill:#ff6b6b,stroke:#c92a2a,color:#fff",
        "default": "fill:#667eea,stroke:#5f3dc4,color:#fff",
    }

    def __init__(self) -> None:
        self.template_path = Path(__file__).parent.parent / "templates" / "workflow_visualizer.html"

    def generate_mermaid_diagram(
        self,
        workflow_id: str,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
        style: str = "TD",
    ) -> str:
        """Generate a Mermaid.js flowchart diagram from workflow data."""
        if not nodes:
            lines = ["```mermaid", f"graph {style}"]
            empty_id = workflow_name.replace(" ", "").replace("-", "")
            lines.append(f'    {empty_id}["No nodes found"]')
            lines.append("```")
            return "\n".join(lines)
            
        node_map = {node["name"]: node for node in nodes}
        lines = ["```mermaid", f"graph {style}"]

        node_ids: Dict[str, str] = {}
        for idx, node in enumerate(nodes):
            node_name = node["name"]
            # Create clean node ID from name
            node_id = node_name.replace(" ", "").replace("-", "")
            node_ids[node_name] = node_id

            node_type = node.get("type", "default").lower()
            disabled = node.get("disabled", False)

            icon = self._get_node_icon(node_type)

            if "trigger" in node_type or "webhook" in node_type:
                shape_start, shape_end = "([", "])"  # Stadium shape
            else:
                shape_start, shape_end = "[", "]"  # Rectangle shape

            status_icon = BotEmoji.ERROR if disabled else BotEmoji.SUCCESS
            label = f"{icon} {node_name}"
            lines.append(f'    {node_id}{shape_start}"{label}"{shape_end}')

        for source_name, outputs in connections.items():
            source_id = node_ids.get(source_name)
            if not source_id:
                continue

            for output_name, output_arrays in outputs.items():
                if not isinstance(output_arrays, list):
                    continue

                for output_array in output_arrays:
                    if not isinstance(output_array, list):
                        continue

                    for idx, conn in enumerate(output_array):
                        if not isinstance(conn, dict):
                            continue

                        target_name = conn.get("node")
                        target_id = node_ids.get(target_name, "")
                        if not target_id:
                            continue

                        if "error" in output_name.lower():
                            arrow = "-.->|⚠️ error|"
                        elif output_name != "main":
                            arrow = f"-.->|{output_name}|"
                        elif idx > 0:
                            arrow = f"-->|branch {idx}|"
                        else:
                            arrow = "-->"

                        lines.append(f"    {source_id} {arrow} {target_id}")

        lines.append("")
        lines.append("    %% Styling")
        for node_name, node_id in node_ids.items():
            node = node_map.get(node_name, {})
            node_type = node.get("type", "default").lower()
            disabled = node.get("disabled", False)
            style_def = self._get_mermaid_style(node_type)
            lines.append(f"    style {node_id} {style_def}")
            
        # Add disabled class styling
        disabled_nodes = [node_ids[node["name"]] for node in nodes if node.get("disabled", False)]
        if disabled_nodes:
            lines.append("    classDef disabled fill:#f9f9f9,stroke:#999,stroke-dasharray: 5 5")
            for node_id in disabled_nodes:
                lines.append(f"    class {node_id} disabled")

        lines.append("```")
        return "\n".join(lines)

    def generate_html_visualization(
        self,
        workflow_id: str,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
        active: bool,
        output_path: Optional[str] = None,
    ) -> str:
        """Generate an interactive HTML visualisation file."""
        if not self.template_path.exists():
            raise FileNotFoundError(f"Template not found: {self.template_path}")

        template = self.template_path.read_text(encoding="utf-8")

        total_nodes = len(nodes)
        total_connections = sum(len(self._extract_connections(outputs)) for outputs in connections.values())
        active_nodes = sum(1 for node in nodes if not node.get("disabled"))
        max_depth = self._calculate_max_depth(nodes, connections)

        node_types: Dict[str, str] = {}
        for node in nodes:
            node_type = node.get("type", "Unknown").split(".")[-1]
            icon = self._get_node_icon(node_type.lower())
            node_types[node_type] = icon

        legend_items = "".join(
            f'<div class="legend-item">{icon} {node_type}</div>' for node_type, icon in sorted(node_types.items())
        )

        workflow_data = {
            "nodes": nodes,
            "connections": connections,
            "id": workflow_id,
            "name": workflow_name,
            "active": active,
        }

        html = template.replace("{{WORKFLOW_NAME}}", workflow_name)
        html = html.replace("{{WORKFLOW_DATA}}", json.dumps(workflow_data, indent=2))
        html = html.replace("{{STATUS_CLASS}}", "active" if active else "inactive")
        html = html.replace("{{STATUS_ICON}}", BotEmoji.SUCCESS if active else BotEmoji.ERROR)
        html = html.replace("{{STATUS_TEXT}}", "ACTIVE" if active else "INACTIVE")
        html = html.replace("{{TOTAL_NODES}}", str(total_nodes))
        html = html.replace("{{TOTAL_CONNECTIONS}}", str(total_connections))
        html = html.replace("{{ACTIVE_NODES}}", str(active_nodes))
        html = html.replace("{{MAX_DEPTH}}", str(max_depth))
        html = html.replace("{{NODE_LEGEND}}", legend_items)
        html = html.replace("{{LEGEND_ITEMS}}", legend_items)

        if output_path is None:
            return html
        else:
            Path(output_path).write_text(html, encoding="utf-8")
            logger.info("Generated HTML visualization: %s", output_path)
            return str(output_path)

    def _get_node_icon(self, node_type: str) -> str:
        if not node_type:
            return self.NODE_ICONS["default"]
        node_type_lower = node_type.lower()
        for key, icon in self.NODE_ICONS.items():
            if key in node_type_lower:
                return icon
        return self.NODE_ICONS["default"]

    def _get_mermaid_style(self, node_type: str) -> str:
        node_type_lower = node_type.lower()
        for key, style in self.MERMAID_STYLES.items():
            if key in node_type_lower:
                return style
        return self.MERMAID_STYLES["default"]

    def _extract_connections(self, outputs: Dict) -> List[str]:
        if not outputs or not isinstance(outputs, dict):
            return []
        targets: List[str] = []
        for output_arrays in outputs.values():
            if isinstance(output_arrays, list):
                for output_array in output_arrays:
                    if isinstance(output_array, list):
                        for conn in output_array:
                            if isinstance(conn, dict) and "node" in conn:
                                targets.append(conn["node"])
        return targets

    def _calculate_max_depth(self, nodes: List[Dict], connections: Dict) -> int:
        if not nodes:
            return 0
            
        graph: Dict[str, List[str]] = {}
        for source, outputs in connections.items():
            graph[source] = self._extract_connections(outputs)

        all_targets = {target for targets in graph.values() for target in targets}
        start_nodes = [node["name"] for node in nodes if node["name"] not in all_targets]
        
        if not start_nodes:
            # If no start nodes found, all nodes are part of cycles or isolated
            return 0 if not connections else 1

        max_depth = 0
        
        def dfs(node_name: str, depth: int, visited: set[str]) -> int:
            if node_name in visited:
                return depth  # Stop at cycles
            
            visited.add(node_name)
            current_max = depth
            
            for target in graph.get(node_name, []):
                target_depth = dfs(target, depth + 1, visited.copy())
                current_max = max(current_max, target_depth)
            
            return current_max

        for start in start_nodes:
            depth = dfs(start, 1, set())  # Start counting from 1
            max_depth = max(max_depth, depth)

        return max_depth

    def generate_compact_summary(
        self,
        workflow_name: str,
        nodes: List[Dict],
        connections: Dict,
    ) -> str:
        """Produce an ASCII-friendly summary of a workflow."""
        graph: Dict[str, List[str]] = {}
        for source, outputs in connections.items():
            graph[source] = self._extract_connections(outputs)

        node_lookup = {node["name"]: node for node in nodes}
        all_targets = {target for targets in graph.values() for target in targets}
        start_nodes = [node["name"] for node in nodes if node["name"] not in all_targets]

        divider = "=" * 60
        lines = [
            divider,
            f"Workflow: {workflow_name[:60]}",
            divider,
            f"Nodes: {len(nodes)}",
            f"Connections: {sum(len(targets) for targets in graph.values())}",
            f"Entry points: {len(start_nodes)}",
            divider,
            "",
        ]

        visited: set[str] = set()

        def show_flow(node_name: str, prefix: str = "", depth: int = 0) -> None:
            if depth > 5:
                lines.append(f"{prefix}... (max depth reached)")
                return
            
            if node_name in visited:
                lines.append(f"{prefix}...{node_name} (cycle)")
                return

            visited.add(node_name)
            node = node_lookup.get(node_name, {})
            icon = self._get_node_icon(node.get("type", "").lower())
            status = " (disabled)" if node.get("disabled") else ""
            lines.append(f"{prefix}{icon} {node_name}{status}")

            targets = graph.get(node_name, [])
            for idx, target in enumerate(targets):
                connector = "`- " if idx == len(targets) - 1 else "|- "
                child_prefix = prefix + ("   " if idx == len(targets) - 1 else "|  ")
                show_flow(target, f"{prefix}{connector}", depth + 1)

        for start in start_nodes[:3]:
            show_flow(start)
            lines.append("")

        if len(start_nodes) > 3:
            lines.append(f"... and {len(start_nodes) - 3} more entry point(s)")
        elif len(start_nodes) == 0 and nodes:
            # Handle case where all nodes are in cycles (no entry points)
            lines.append("Detected circular workflow:")
            # Pick the first node to start traversal and detect cycles
            first_node = nodes[0]["name"]
            show_flow(first_node)

        return "\n".join(lines).strip()


visualizer = WorkflowVisualizer()

