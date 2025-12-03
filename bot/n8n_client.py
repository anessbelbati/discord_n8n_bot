"""
n8n API Client Module
Provides async client for interacting with n8n REST API with correlation ID tracking.
"""

import aiohttp
import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path

from bot.logging_config import get_correlation_id
from bot.metrics import metrics_collector


class N8nAPIError(Exception):
    """Exception raised for n8n API errors."""
    
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(f"n8n API Error {status_code}: {message}")


class N8nClient:
    """
    Async client for n8n REST API.
    
    Handles workflow management, execution, and configuration.
    """
    
    def __init__(self, base_url: str, api_key: str):
        """
        Initialize n8n client.
        
        Args:
            base_url: n8n instance URL (e.g., https://n8n.example.com)
            api_key: n8n API key
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.headers = {
            'X-N8N-API-KEY': api_key,
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        self.logger = logging.getLogger(__name__)
    
    def _get_headers_with_correlation_id(self) -> Dict[str, str]:
        """Get headers with correlation ID if available."""
        headers = self.headers.copy()
        correlation_id = get_correlation_id()
        if correlation_id:
            headers['X-Correlation-ID'] = correlation_id
        return headers
    
    async def test_connection(self) -> bool:
        """
        Test connectivity to n8n API.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            headers = self._get_headers_with_correlation_id()
            self.logger.info("Testing n8n API connection")
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/api/v1/workflows",
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    success = response.status == 200
                    if success:
                        self.logger.info("n8n API connection test successful")
                    else:
                        self.logger.warning(f"n8n API connection test failed with status {response.status}")
                    return success
        except Exception as e:
            self.logger.error(f"n8n connection test failed: {e}")
            return False
    
    async def get_workflows(self) -> List[Dict[str, Any]]:
        """
        Get all workflows from n8n.
        
        Returns:
            List of workflow dictionaries
        
        Raises:
            N8nAPIError: If API request fails
        """
        with metrics_collector.track_n8n_request("GET", "/api/v1/workflows"):
            try:
                headers = self._get_headers_with_correlation_id()
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        f"{self.base_url}/api/v1/workflows",
                        headers=headers,
                        timeout=aiohttp.ClientTimeout(total=30)
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            return data.get('data', [])
                        else:
                            text = await response.text()
                            raise N8nAPIError(response.status, text)
            except aiohttp.ClientError as e:
                raise N8nAPIError(500, f"Connection error: {str(e)}")
    
    async def get_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific workflow by ID.
        
        Args:
            workflow_id: n8n workflow ID
        
        Returns:
            Workflow dictionary or None if not found
        
        Raises:
            N8nAPIError: If API request fails
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/api/v1/workflows/{workflow_id}",
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status == 404:
                        return None
                    else:
                        text = await response.text()
                        raise N8nAPIError(response.status, text)
        except aiohttp.ClientError as e:
            raise N8nAPIError(500, f"Connection error: {str(e)}")
    
    async def create_workflow(self, workflow_data: Dict[str, Any]) -> str:
        """
        Create a new workflow in n8n.
        
        Args:
            workflow_data: Workflow configuration dictionary
        
        Returns:
            Created workflow ID
        
        Raises:
            N8nAPIError: If workflow creation fails
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/v1/workflows",
                    headers=self.headers,
                    json=workflow_data,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    # Accept both 200 OK and 201 Created as success
                    if response.status in [200, 201]:
                        data = await response.json()
                        workflow_id = data.get('id')
                        self.logger.info(f"Created workflow: {workflow_id}")
                        return workflow_id
                    else:
                        text = await response.text()
                        raise N8nAPIError(response.status, text)
        except aiohttp.ClientError as e:
            raise N8nAPIError(500, f"Connection error: {str(e)}")
    
    async def update_workflow(self, workflow_id: str, workflow_data: Dict[str, Any]) -> bool:
        """
        Update an existing workflow.

        Args:
            workflow_id: n8n workflow ID
            workflow_data: Updated workflow configuration

        Returns:
            True if update successful

        Raises:
            N8nAPIError: If update fails
        """
        try:
            async with aiohttp.ClientSession() as session:
                # n8n API uses PUT for workflow updates, not PATCH
                async with session.put(
                    f"{self.base_url}/api/v1/workflows/{workflow_id}",
                    headers=self.headers,
                    json=workflow_data,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        self.logger.info(f"Updated workflow: {workflow_id}")
                        return True
                    else:
                        text = await response.text()
                        raise N8nAPIError(response.status, text)
        except aiohttp.ClientError as e:
            raise N8nAPIError(500, f"Connection error: {str(e)}")

    async def update_workflow_status(self, workflow_id: str, active: bool) -> bool:
        """
        Update workflow active/inactive status.

        Args:
            workflow_id: n8n workflow ID
            active: True to activate, False to deactivate

        Returns:
            True if status update successful

        Raises:
            N8nAPIError: If status update fails
        """
        try:
            # Use n8n's specific activation/deactivation endpoints
            endpoint = f"{self.base_url}/api/v1/workflows/{workflow_id}/{'activate' if active else 'deactivate'}"

            async with aiohttp.ClientSession() as session:
                async with session.post(
                    endpoint,
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status in [200, 204]:
                        self.logger.info(f"{'Activated' if active else 'Deactivated'} workflow: {workflow_id}")
                        return True
                    else:
                        text = await response.text()
                        raise N8nAPIError(response.status, text)
        except aiohttp.ClientError as e:
            raise N8nAPIError(500, f"Connection error: {str(e)}")
    
    async def delete_workflow(self, workflow_id: str) -> bool:
        """
        Delete a workflow from n8n.
        
        Args:
            workflow_id: n8n workflow ID
        
        Returns:
            True if deletion successful
        
        Raises:
            N8nAPIError: If deletion fails
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.delete(
                    f"{self.base_url}/api/v1/workflows/{workflow_id}",
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        self.logger.info(f"Deleted workflow: {workflow_id}")
                        return True
                    else:
                        text = await response.text()
                        raise N8nAPIError(response.status, text)
        except aiohttp.ClientError as e:
            raise N8nAPIError(500, f"Connection error: {str(e)}")
    
    async def activate_workflow(self, workflow_id: str) -> bool:
        """
        Activate a workflow in n8n using the dedicated activation endpoint.
        
        Args:
            workflow_id: n8n workflow ID
        
        Returns:
            True if activation successful
        
        Raises:
            N8nAPIError: If activation fails
        """
        try:
            async with aiohttp.ClientSession() as session:
                # Use dedicated activation endpoint (POST /workflows/:id/activate)
                async with session.post(
                    f"{self.base_url}/api/v1/workflows/{workflow_id}/activate",
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        self.logger.info(f"Activated workflow: {workflow_id}")
                        return True
                    else:
                        text = await response.text()
                        raise N8nAPIError(response.status, text)
        except aiohttp.ClientError as e:
            raise N8nAPIError(500, f"Connection error: {str(e)}")
    
    async def deactivate_workflow(self, workflow_id: str) -> bool:
        """
        Deactivate a workflow in n8n using the dedicated deactivation endpoint.
        
        Args:
            workflow_id: n8n workflow ID
        
        Returns:
            True if deactivation successful
        
        Raises:
            N8nAPIError: If deactivation fails
        """
        try:
            async with aiohttp.ClientSession() as session:
                # Use dedicated deactivation endpoint (POST /workflows/:id/deactivate)
                async with session.post(
                    f"{self.base_url}/api/v1/workflows/{workflow_id}/deactivate",
                    headers=self.headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        self.logger.info(f"Deactivated workflow: {workflow_id}")
                        return True
                    else:
                        text = await response.text()
                        raise N8nAPIError(response.status, text)
        except aiohttp.ClientError as e:
            raise N8nAPIError(500, f"Connection error: {str(e)}")
    
    async def import_workflow(self, workflow_json: Dict[str, Any], activate: bool = True) -> str:
        """
        Import a workflow from JSON and optionally activate it.
        
        Args:
            workflow_json: Workflow JSON data
            activate: Whether to activate after import
        
        Returns:
            Imported workflow ID
        
        Raises:
            N8nAPIError: If import fails
        """
        workflow_id = await self.create_workflow(workflow_json)
        
        if activate:
            await self.activate_workflow(workflow_id)
        
        return workflow_id
    
    async def import_workflow_from_file(self, file_path: Path, activate: bool = True) -> str:
        """
        Import a workflow from a JSON file.
        
        Args:
            file_path: Path to workflow JSON file
            activate: Whether to activate after import
        
        Returns:
            Imported workflow ID
        
        Raises:
            FileNotFoundError: If file doesn't exist
            N8nAPIError: If import fails
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Workflow file not found: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            workflow_json = json.load(f)
        
        return await self.import_workflow(workflow_json, activate)
    
    async def export_workflow(self, workflow_id: str, output_path: Path) -> bool:
        """
        Export a workflow to a JSON file.
        
        Args:
            workflow_id: n8n workflow ID
            output_path: Path to save workflow JSON
        
        Returns:
            True if export successful
        
        Raises:
            N8nAPIError: If export fails
        """
        workflow = await self.get_workflow(workflow_id)
        
        if not workflow:
            raise N8nAPIError(404, f"Workflow not found: {workflow_id}")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2)
        
        self.logger.info(f"Exported workflow {workflow_id} to {output_path}")
        return True
    
    async def execute_workflow(self, workflow_id: str, input_data: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Manually execute a workflow.
        
        Args:
            workflow_id: n8n workflow ID
            input_data: Optional input data for workflow
        
        Returns:
            Execution result
        
        Raises:
            N8nAPIError: If execution fails
        """
        try:
            payload = {"workflowId": workflow_id}
            if input_data:
                payload["data"] = input_data
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/v1/workflows/run",
                    headers=self.headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=60)
                ) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        text = await response.text()
                        raise N8nAPIError(response.status, text)
        except aiohttp.ClientError as e:
            raise N8nAPIError(500, f"Connection error: {str(e)}")

    async def get_workflow_stats(self, workflow_id: str) -> Dict[str, Any]:
        """
        Get detailed statistics for a workflow.

        Args:
            workflow_id: n8n workflow ID

        Returns:
            Dictionary containing workflow statistics

        Raises:
            N8nAPIError: If request fails
        """
        try:
            # Get executions for stats
            executions = await self.get_executions(workflow_id, limit=100)

            # Calculate stats
            total_executions = len(executions)
            successful_executions = sum(1 for e in executions if e.get('finished') and not e.get('stoppedAt'))
            failed_executions = total_executions - successful_executions

            # Get workflow data
            workflow = await self.get_workflow(workflow_id)

            return {
                'total_executions': total_executions,
                'successful_executions': successful_executions,
                'failed_executions': failed_executions,
                'success_rate': (successful_executions / total_executions * 100) if total_executions > 0 else 0,
                'nodes_count': len(workflow.get('nodes', [])) if workflow else 0,
                'connections_count': sum(
                    len(self._extract_connections(v))
                    for v in workflow.get('connections', {}).values()
                ) if workflow else 0,
                'active': workflow.get('active', False) if workflow else False,
                'last_execution': executions[0].get('startedAt') if executions else None,
                'recent_executions': executions[:10]
            }
        except Exception as e:
            self.logger.error(f"Error getting workflow stats: {e}")
            return {}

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

    async def get_executions(self, workflow_id: Optional[str] = None, limit: int = 10) -> List[Dict]:
        """
        Get workflow execution history.
        
        Args:
            workflow_id: Optional workflow ID to filter by
            limit: Maximum number of executions to return
        
        Returns:
            List of execution dictionaries
        
        Raises:
            N8nAPIError: If request fails
        """
        try:
            params = {"limit": limit}
            if workflow_id:
                params["workflowId"] = workflow_id
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/api/v1/executions",
                    headers=self.headers,
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('data', [])
                    else:
                        text = await response.text()
                        raise N8nAPIError(response.status, text)
        except aiohttp.ClientError as e:
            raise N8nAPIError(500, f"Connection error: {str(e)}")
    
    async def create_workflow_from_template(
        self, 
        command_name: str, 
        template_path: str = "templates/workflow_simple.json",
        activate: bool = True
    ) -> tuple[str, str]:
        """
        Create a new workflow from a template for a Discord command.
        
        This automatically:
        1. Loads the workflow template
        2. Sets the workflow name
        3. Creates it in n8n
        4. Activates it
        5. Extracts the webhook URL
        
        Args:
            command_name: Name of the Discord command
            template_path: Path to workflow template JSON
            activate: Whether to activate the workflow immediately
        
        Returns:
            Tuple of (workflow_id, webhook_url)
        
        Raises:
            N8nAPIError: If workflow creation fails
            FileNotFoundError: If template doesn't exist
        """
        # Load template
        template_file = Path(template_path)
        if not template_file.exists():
            raise FileNotFoundError(f"Workflow template not found: {template_path}")
        
        with open(template_file, 'r', encoding='utf-8') as f:
            template_content = f.read()
        
        # Replace placeholders in template
        webhook_path = f"discord/{command_name}"
        template_content = template_content.replace("{{WEBHOOK_PATH}}", webhook_path)
        
        # Parse JSON after replacements
        workflow_data = json.loads(template_content)
        
        # Customize workflow name
        workflow_data['name'] = f"Discord: {command_name}"
        
        # Clean workflow data - remove read-only/auto-generated fields (including active)
        workflow_data = self._clean_workflow_data(workflow_data)
        
        # Import workflow (will activate via dedicated endpoint if activate=True)
        workflow_id = await self.import_workflow(workflow_data, activate=activate)
        
        # Get the webhook URL
        webhook_url = await self.get_workflow_webhook_url(workflow_id)
        
        if not webhook_url:
            raise N8nAPIError(500, "Failed to extract webhook URL from created workflow")
        
        self.logger.info(f"Created workflow '{command_name}' with webhook: {webhook_url}")
        
        return workflow_id, webhook_url
    
    def _clean_workflow_data(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Clean workflow data by removing read-only/auto-generated fields.
        
        n8n API rejects workflows with these auto-generated/read-only fields:
        - id, createdAt, updatedAt, versionId, triggerCount (workflow level)
        - active (read-only - use activation endpoints instead)
        - tags (read-only array - managed by n8n)
        - meta (read-only metadata)
        - id, webhookId (node level)
        
        But REQUIRES these fields:
        - name, nodes, connections (essential structure)
        - settings (object, can be minimal like {"executionOrder": "v1"})
        - staticData (can be null)
        
        Args:
            workflow_data: Raw workflow data
        
        Returns:
            Cleaned workflow data safe for API
        """
        # Fields to remove at workflow level (auto-generated + read-only)
        # Based on n8n API docs: active, tags, id, versionId, timestamps, meta, etc.
        readonly_fields = [
            'id', 'createdAt', 'updatedAt', 'versionId', 'triggerCount', 
            'tags', 'active', 'meta', 'webhookId', 'isArchived', 'pinData'
        ]
        
        # Remove read-only fields but keep required ones (settings, staticData)
        cleaned = {k: v for k, v in workflow_data.items() if k not in readonly_fields}
        
        # Ensure required fields exist with defaults if missing
        if 'settings' not in cleaned:
            cleaned['settings'] = {"executionOrder": "v1"}
        if 'staticData' not in cleaned:
            cleaned['staticData'] = None
        
        # Clean nodes - remove id and webhookId (auto-generated)
        if 'nodes' in cleaned:
            for node in cleaned['nodes']:
                node.pop('id', None)
                node.pop('webhookId', None)
        
        return cleaned
    
    async def get_workflow_webhook_url(self, workflow_id: str) -> Optional[str]:
        """
        Extract the webhook URL from a workflow.
        
        Args:
            workflow_id: n8n workflow ID
        
        Returns:
            Webhook URL if found, None otherwise
        """
        try:
            workflow = await self.get_workflow(workflow_id)
            if not workflow:
                return None
            
            # Search for webhook node in the workflow
            nodes = workflow.get('nodes', [])
            for node in nodes:
                if node.get('type') == 'n8n-nodes-base.webhook':
                    # Try to get webhookId first (assigned by n8n after activation)
                    webhook_id = node.get('webhookId')
                    if webhook_id:
                        # Use the webhookId assigned by n8n
                        return f"{self.base_url}/webhook/{webhook_id}"
                    
                    # Fallback: Try to get configured path from parameters
                    webhook_path = node.get('parameters', {}).get('path', '')
                    if webhook_path:
                        # Remove leading slash if present
                        webhook_path = webhook_path.lstrip('/')
                        # Ensure webhook path has proper format
                        if not webhook_path.startswith('webhook/'):
                            webhook_path = f"webhook/{webhook_path}"
                        return f"{self.base_url}/{webhook_path}"
                    
                    # Last resort: use workflow ID as webhook path
                    return f"{self.base_url}/webhook/{workflow_id}"
            
            return None
        except Exception as e:
            self.logger.error(f"Failed to extract webhook URL: {e}")
            return None
    
    def get_test_webhook_url(self, workflow_id: str) -> str:
        """
        Get the test webhook URL for a workflow.
        
        Args:
            workflow_id: n8n workflow ID
        
        Returns:
            Test webhook URL
        """
        return f"{self.base_url}/webhook-test/{workflow_id}"
    
    async def health_check(self) -> bool:
        """
        Check n8n API health status.
        
        Returns:
            True if n8n API is healthy, False otherwise
        """
        return await self.test_connection()

