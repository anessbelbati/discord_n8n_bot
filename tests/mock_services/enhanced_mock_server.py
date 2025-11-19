"""
Enhanced mock services for testing webhook functionality
"""

import json
import asyncio
import threading
from typing import Dict, List, Any
from unittest.mock import Mock, AsyncMock
import pytest
import aiohttp
from flask import Flask, request, jsonify


class MockWebhookServer:
    """Mock webhook server for testing webhook functionality."""
    
    def __init__(self, host='localhost', port=5678):
        self.host = host
        self.port = port
        self.app = Flask(__name__)
        self.received_webhooks: List[Dict[str, Any]] = []
        self.server_thread = None
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup Flask routes for webhook testing."""
        
        @self.app.route('/health', methods=['GET'])
        def health():
            """Health check endpoint."""
            return jsonify({"status": "healthy", "server": "mock_webhook"}), 200
        
        @self.app.route('/webhook/<path:webhook_path>', methods=['POST', 'GET', 'PUT', 'DELETE'])
        def webhook(webhook_path):
            """Mock webhook endpoint that accepts all webhooks."""
            
            # Get request data
            if request.method == 'POST':
                try:
                    data = request.get_json() or {}
                except:
                    data = {}
            else:
                data = dict(request.args)
            
            # Store webhook for testing
            webhook_data = {
                "path": webhook_path,
                "method": request.method,
                "data": data,
                "headers": dict(request.headers),
                "args": dict(request.args),
                "form": dict(request.form),
                "timestamp": request.args.get('timestamp', 'unknown')
            }
            
            self.received_webhooks.append(webhook_data)
            
            # Simulate successful response
            return jsonify({
                "success": True,
                "message": "Webhook received successfully",
                "path": webhook_path,
                "method": request.method,
                "received_data": data,
                "webhook_id": len(self.received_webhooks)
            }), 200
        
        @self.app.route('/webhook-async/<path:webhook_path>', methods=['POST'])
        def webhook_async(webhook_path):
            """Mock async webhook that returns a job ID."""
            try:
                data = request.get_json() or {}
            except:
                data = {}
            
            # Store webhook for testing
            webhook_data = {
                "path": webhook_path,
                "method": "POST",
                "data": data,
                "headers": dict(request.headers),
                "async": True,
                "timestamp": request.args.get('timestamp', 'unknown')
            }
            
            self.received_webhooks.append(webhook_data)
            
            # Return job ID for async processing
            return jsonify({
                "success": True,
                "job_id": f"test-job-{len(self.received_webhooks):05d}",
                "message": "Job started successfully",
                "status": "processing"
            }), 202
        
        @self.app.route('/webhook-error/<path:webhook_path>', methods=['POST'])
        def webhook_error(webhook_path):
            """Mock webhook that returns an error."""
            return jsonify({
                "error": "Simulated webhook error",
                "message": "This is a test error for error handling",
                "path": webhook_path,
                "error_code": "TEST_ERROR"
            }), 500
        
        @self.app.route('/webhook-timeout/<path:webhook_path>', methods=['POST'])
        def webhook_timeout(webhook_path):
            """Mock webhook that simulates timeout."""
            import time
            time.sleep(5)  # Simulate slow response
            return jsonify({
                "success": True,
                "message": "Delayed response"
            }), 200
        
        @self.app.route('/test/received', methods=['GET'])
        def get_received():
            """Get all received webhooks (for testing)."""
            return jsonify({
                "count": len(self.received_webhooks),
                "webhooks": self.received_webhooks
            }), 200
        
        @self.app.route('/test/clear', methods=['POST'])
        def clear_received():
            """Clear received webhooks (for testing)."""
            self.received_webhooks.clear()
            return jsonify({
                "message": "Webhooks cleared",
                "count": 0
            }), 200
        
        @self.app.route('/test/count', methods=['GET'])
        def get_count():
            """Get count of received webhooks."""
            return jsonify({
                "count": len(self.received_webhooks)
            }), 200
    
    def start(self):
        """Start the mock server in a separate thread."""
        def run_server():
            self.app.run(host=self.host, port=self.port, debug=False, use_reloader=False)
        
        self.server_thread = threading.Thread(target=run_server, daemon=True)
        self.server_thread.start()
        
        # Give server time to start
        import time
        time.sleep(0.1)
    
    def stop(self):
        """Stop the mock server."""
        if self.server_thread:
            # Flask doesn't have a clean way to stop from outside
            # In practice, the thread will end when the test session ends
            pass
    
    def get_webhooks(self) -> List[Dict[str, Any]]:
        """Get all received webhooks."""
        return self.received_webhooks.copy()
    
    def clear_webhooks(self):
        """Clear all received webhooks."""
        self.received_webhooks.clear()
    
    def get_webhook_by_path(self, path: str) -> List[Dict[str, Any]]:
        """Get webhooks received at a specific path."""
        return [w for w in self.received_webhooks if w['path'] == path]


class MockAiohttpSession:
    """Mock aiohttp session for testing webhook calls."""
    
    def __init__(self):
        self.requests = []
        self.responses = {}
        self.should_fail = False
        self.failure_exception = Exception("Mock network error")
    
    def set_response(self, url: str, response_data: dict, status: int = 200):
        """Set a custom response for a URL."""
        self.responses[url] = {
            'data': response_data,
            'status': status
        }
    
    def set_failure(self, should_fail: bool, exception: Exception = None):
        """Configure whether requests should fail."""
        self.should_fail = should_fail
        if exception:
            self.failure_exception = exception
    
    async def request(self, method: str, url: str, **kwargs):
        """Mock request method."""
        request_data = {
            'method': method,
            'url': url,
            'kwargs': kwargs
        }
        self.requests.append(request_data)
        
        if self.should_fail:
            raise self.failure_exception
        
        # Return default or custom response
        if url in self.responses:
            response_data = self.responses[url]
            return MockResponse(response_data['data'], response_data['status'])
        
        # Default success response
        return MockResponse({
            'success': True,
            'message': 'Mock webhook response',
            'url': url,
            'method': method
        }, 200)
    
    async def post(self, url: str, **kwargs):
        """Mock POST method."""
        return await self.request('POST', url, **kwargs)
    
    async def get(self, url: str, **kwargs):
        """Mock GET method."""
        return await self.request('GET', url, **kwargs)
    
    def clear_requests(self):
        """Clear request history."""
        self.requests.clear()
    
    def get_requests(self) -> List[Dict[str, Any]]:
        """Get all made requests."""
        return self.requests.copy()


class MockResponse:
    """Mock response object for aiohttp."""
    
    def __init__(self, data: dict, status: int = 200):
        self._data = data
        self.status = status
    
    async def json(self):
        """Return JSON data."""
        return self._data
    
    async def text(self):
        """Return text data."""
        return json.dumps(self._data)


# Global instances for testing
mock_server = MockWebhookServer()
mock_session = MockAiohttpSession()


def start_mock_server():
    """Start the global mock server."""
    mock_server.start()
    return mock_server


def stop_mock_server():
    """Stop the global mock server."""
    mock_server.stop()


def get_mock_server() -> MockWebhookServer:
    """Get the global mock server instance."""
    return mock_server


def get_mock_session() -> MockAiohttpSession:
    """Get the global mock session instance."""
    return mock_session


# pytest fixtures
@pytest.fixture
def mock_webhook_server():
    """Pytest fixture for mock webhook server."""
    server = MockWebhookServer()
    server.start()
    yield server
    server.stop()


@pytest.fixture
def mock_aiohttp_session():
    """Pytest fixture for mock aiohttp session."""
    session = MockAiohttpSession()
    yield session


@pytest.fixture
def mock_webhook_responses():
    """Pytest fixture for setting up mock webhook responses."""
    responses = {}
    
    def set_response(url: str, data: dict, status: int = 200):
        responses[url] = {'data': data, 'status': status}
    
    def get_response(url: str):
        return responses.get(url)
    
    yield set_response
    
    responses.clear()