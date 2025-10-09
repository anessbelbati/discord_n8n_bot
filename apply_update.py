"""
Final update script - replaces old visualize with new implementation
"""

NEW_VISUALIZE_METHOD = '''    async def visualize_workflow_slash(
        self,
        interaction: discord.Interaction,
        workflow: str
    ):
        """
        🎨 Visualize workflow with interactive node-based diagrams.
        
        Args:
            workflow: The workflow ID (from autocomplete)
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
            active = workflow_data.get('active', False)
            
            if not nodes:
                await interaction.followup.send(
                    f"❌ Workflow **{workflow_name}** has no nodes to visualize.",
                    ephemeral=True
                )
                return
            
            # Import the visualization view
            from bot.visualization_view import VisualizationView
            
            # Create interactive view
            view = VisualizationView(
                workflow_id=workflow,
                workflow_name=workflow_name,
                nodes=nodes,
                connections=connections,
                active=active
            )
            
            # Create initial embed
            embed = discord.Embed(
                title=f"🎨 {workflow_name}",
                description=(
                    "**Choose a visualization mode:**\\n\\n"
                    "📊 **Mermaid Diagram** - Flowchart syntax for external tools\\n"
                    "🌐 **Interactive HTML** - Full-featured visualization (download & open)\\n"
                    "📝 **Quick Summary** - Text-based flow overview\\n"
                    "📈 **Statistics** - Detailed workflow analysis\\n\\n"
                    "✨ *Click any button below to generate your preferred view!*"
                ),
                color=0x667eea
            )
            
            # Add quick stats
            status_emoji = "🟢" if active else "🔴"
            status_text = "ACTIVE" if active else "INACTIVE"
            
            total_connections = sum(
                len(visualizer._extract_connections(outputs))
                for outputs in connections.values()
            )
            
            embed.add_field(
                name="📊 Quick Stats",
                value=f"```yaml\\n"
                      f"Status:      {status_emoji} {status_text}\\n"
                      f"Nodes:       {len(nodes)}\\n"
                      f"Connections: {total_connections}\\n"
                      f"```",
                inline=False
            )
            
            embed.add_field(
                name="💡 Pro Tip",
                value=(
                    "For the best experience, try the **Interactive HTML** mode!\\n"
                    "It features zoom, pan, and n8n-inspired design. 🚀"
                ),
                inline=False
            )
            
            embed.set_footer(
                text=f"Workflow ID: {workflow} | Interactive Visualization",
                icon_url="https://n8n.io/favicon.ico"
            )
            embed.timestamp = discord.utils.utcnow()
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error visualizing workflow: {e}", exc_info=True)
            await interaction.followup.send(
                f"❌ Error visualizing workflow: {str(e)}",
                ephemeral=True
            )
'''

# Read the file
with open('cogs/n8n_setup.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Replace lines 715-863 (visualize_workflow_slash)
# and delete lines 864-1119 (_build_workflow_visualization)
new_lines = lines[:715] + [NEW_VISUALIZE_METHOD + '\n'] + lines[1119:]

# Write back
with open('cogs/n8n_setup.py', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("✅ Updated n8n_setup.py successfully!")
print(f"✅ Replaced lines 715-863 with new visualize_workflow_slash")
print(f"✅ Removed old _build_workflow_visualization (lines 864-1119)")
print(f"✅ New file has {len(new_lines)} lines (was {len(lines)})")
