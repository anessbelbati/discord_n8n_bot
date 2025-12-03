"""
Prometheus Metrics Module
Provides instrumentation for Discord bot commands, errors, and n8n API performance.
"""

import time
import logging
import functools
from typing import Optional, Dict, Any
from contextlib import contextmanager
from prometheus_client import Counter, Histogram, Gauge, Info, start_http_server
from bot.logging_config import get_correlation_id


# Command metrics
command_total = Counter(
    'discord_bot_commands_total',
    'Total number of Discord commands processed',
    ['command_name', 'user_id', 'channel_type', 'status']
)

command_duration = Histogram(
    'discord_bot_command_duration_seconds',
    'Time spent processing Discord commands',
    ['command_name', 'status'],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]
)

# n8n API metrics
n8n_api_requests_total = Counter(
    'n8n_api_requests_total',
    'Total number of n8n API requests',
    ['method', 'endpoint', 'status_code']
)

n8n_api_duration = Histogram(
    'n8n_api_request_duration_seconds',
    'Time spent on n8n API requests',
    ['method', 'endpoint', 'status_code'],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
)

# Error metrics
bot_errors_total = Counter(
    'discord_bot_errors_total',
    'Total number of bot errors',
    ['error_type', 'command_name', 'severity']
)

# Bot health metrics
bot_uptime_seconds = Gauge(
    'discord_bot_uptime_seconds',
    'Bot uptime in seconds'
)

active_connections = Gauge(
    'discord_bot_active_connections',
    'Number of active Discord connections'
)

# Bot info
bot_info = Info(
    'discord_bot_info',
    'Bot version and configuration information'
)

# Workflow metrics
workflow_operations_total = Counter(
    'n8n_workflow_operations_total',
    'Total number of workflow operations',
    ['operation', 'workflow_id', 'status']
)

workflow_executions_total = Counter(
    'n8n_workflow_executions_total',
    'Total number of workflow executions',
    ['workflow_id', 'status']
)


class MetricsCollector:
    """Centralized metrics collection and management."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.start_time = time.time()
        self._metrics_server_port: Optional[int] = None
    
    def start_metrics_server(self, port: int = 8000) -> bool:
        """
        Start Prometheus metrics HTTP server.
        
        Args:
            port: Port to serve metrics on
            
        Returns:
            True if server started successfully
        """
        try:
            start_http_server(port)
            self._metrics_server_port = port
            self.logger.info(f"Prometheus metrics server started on port {port}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to start metrics server on port {port}: {e}")
            return False
    
    def set_bot_info(self, version: str, environment: str, **kwargs):
        """Set bot information metrics."""
        info_dict = {
            'version': version,
            'environment': environment,
            **kwargs
        }
        bot_info.info(info_dict)
        self.logger.info(f"Bot info metrics set: {info_dict}")
    
    def update_uptime(self):
        """Update bot uptime metric."""
        uptime = time.time() - self.start_time
        bot_uptime_seconds.set(uptime)
    
    def set_active_connections(self, count: int):
        """Set number of active Discord connections."""
        active_connections.set(count)
    
    @contextmanager
    def track_command(self, command_name: str, user_id: str, channel_type: str):
        """
        Context manager to track command execution metrics.
        
        Args:
            command_name: Name of the Discord command
            user_id: User ID executing the command
            channel_type: Type of channel (guild, dm, etc.)
        """
        start_time = time.time()
        status = 'success'
        correlation_id = get_correlation_id()
        
        try:
            self.logger.info(
                f"Starting command tracking: {command_name} for user {user_id}",
                extra={'correlation_id': correlation_id}
            )
            yield
        except Exception as e:
            status = 'error'
            self.record_error('command_execution', command_name, 'error', str(e))
            raise
        finally:
            duration = time.time() - start_time
            
            # Record metrics
            command_total.labels(
                command_name=command_name,
                user_id=user_id,
                channel_type=channel_type,
                status=status
            ).inc()
            
            command_duration.labels(
                command_name=command_name,
                status=status
            ).observe(duration)
            
            self.logger.info(
                f"Command {command_name} completed with status {status} in {duration:.3f}s",
                extra={'correlation_id': correlation_id}
            )
    
    @contextmanager
    def track_n8n_request(self, method: str, endpoint: str):
        """
        Context manager to track n8n API request metrics.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
        """
        start_time = time.time()
        status_code = 'unknown'
        correlation_id = get_correlation_id()
        
        try:
            self.logger.debug(
                f"Starting n8n API request: {method} {endpoint}",
                extra={'correlation_id': correlation_id}
            )
            yield
            status_code = '200'  # Default success
        except Exception as e:
            # Try to extract status code from exception
            if hasattr(e, 'status_code'):
                status_code = str(e.status_code)
            else:
                status_code = 'error'
            
            self.record_error('n8n_api', endpoint, 'error', str(e))
            raise
        finally:
            duration = time.time() - start_time
            
            # Record metrics
            n8n_api_requests_total.labels(
                method=method,
                endpoint=endpoint,
                status_code=status_code
            ).inc()
            
            n8n_api_duration.labels(
                method=method,
                endpoint=endpoint,
                status_code=status_code
            ).observe(duration)
            
            self.logger.debug(
                f"n8n API request {method} {endpoint} completed with status {status_code} in {duration:.3f}s",
                extra={'correlation_id': correlation_id}
            )
    
    def record_error(self, error_type: str, command_name: str, severity: str, details: str):
        """
        Record an error metric.
        
        Args:
            error_type: Type of error (command_execution, n8n_api, etc.)
            command_name: Command or operation name
            severity: Error severity (warning, error, critical)
            details: Error details for logging
        """
        correlation_id = get_correlation_id()
        
        bot_errors_total.labels(
            error_type=error_type,
            command_name=command_name,
            severity=severity
        ).inc()
        
        self.logger.error(
            f"Error recorded: {error_type} in {command_name} ({severity}): {details}",
            extra={'correlation_id': correlation_id}
        )
    
    def record_workflow_operation(self, operation: str, workflow_id: str, status: str):
        """
        Record workflow operation metric.
        
        Args:
            operation: Type of operation (create, update, delete, etc.)
            workflow_id: Workflow identifier
            status: Operation status (success, error)
        """
        workflow_operations_total.labels(
            operation=operation,
            workflow_id=workflow_id,
            status=status
        ).inc()
        
        correlation_id = get_correlation_id()
        self.logger.info(
            f"Workflow operation recorded: {operation} on {workflow_id} with status {status}",
            extra={'correlation_id': correlation_id}
        )
    
    def record_workflow_execution(self, workflow_id: str, status: str):
        """
        Record workflow execution metric.
        
        Args:
            workflow_id: Workflow identifier
            status: Execution status (success, error, timeout)
        """
        workflow_executions_total.labels(
            workflow_id=workflow_id,
            status=status
        ).inc()
        
        correlation_id = get_correlation_id()
        self.logger.info(
            f"Workflow execution recorded: {workflow_id} with status {status}",
            extra={'correlation_id': correlation_id}
        )
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get a summary of current metrics for health checks."""
        return {
            'uptime_seconds': time.time() - self.start_time,
            'metrics_server_port': self._metrics_server_port,
            'active_connections': active_connections._value.get() if active_connections._value else 0
        }


# Global metrics collector instance
metrics_collector = MetricsCollector()


def track_discord_command(func):
    """
    Decorator to track Discord command execution metrics.
    
    Usage:
        @track_discord_command
        async def my_command(self, interaction: discord.Interaction):
            ...
    """
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        # Extract interaction from args (typically args[1] for cog methods)
        interaction = None
        for arg in args:
            if hasattr(arg, 'command') and hasattr(arg, 'user'):
                interaction = arg
                break
        
        if not interaction:
            # Fallback to original function if no interaction found
            return await func(*args, **kwargs)
        
        command_name = interaction.command.name if interaction.command else func.__name__
        user_id = str(interaction.user.id)
        channel_type = 'guild' if interaction.guild else 'dm'
        
        with metrics_collector.track_command(command_name, user_id, channel_type):
            return await func(*args, **kwargs)
    
    return wrapper