# Discord N8N Bot Monitoring

This directory contains the monitoring configuration for the Discord N8N Bot using Prometheus and Grafana.

## Components

- **Prometheus**: Metrics collection and storage
- **Grafana**: Visualization and dashboards
- **Alert Rules**: Automated alerting for critical issues

## Quick Start

1. **Start the monitoring stack:**
   ```bash
   cd monitoring
   docker-compose -f docker-compose.monitoring.yml up -d
   ```

2. **Access the services:**
   - Grafana: http://localhost:3000 (admin/admin)
   - Prometheus: http://localhost:9090

3. **Configure Grafana:**
   - Add Prometheus as a data source: http://prometheus:9090
   - Import the dashboard from `grafana-dashboard.json`

## Metrics Collected

### Bot Metrics
- `discord_bot_commands_total`: Total number of commands executed
- `discord_bot_command_duration_seconds`: Command execution time
- `discord_bot_errors_total`: Total number of errors
- `discord_bot_uptime_seconds`: Bot uptime in seconds
- `discord_bot_active_connections`: Number of active guild connections

### N8N API Metrics
- `n8n_api_request_duration_seconds`: API request latency
- `n8n_workflow_operations_total`: Workflow operations count
- `n8n_workflow_executions_total`: Workflow executions count

### System Metrics
- `process_resident_memory_bytes`: Memory usage
- `process_cpu_seconds_total`: CPU usage

## Alerts

The following alerts are configured:

- **BotDown**: Triggers when the bot is unreachable
- **HighErrorRate**: Triggers when error rate exceeds 0.1/sec
- **HighCommandLatency**: Triggers when 95th percentile latency > 5s
- **N8nAPIHighLatency**: Triggers when N8N API latency > 10s
- **N8nAPIErrors**: Triggers when N8N API error rate > 0.05/sec
- **BotMemoryUsage**: Triggers when memory usage > 500MB

## Configuration

### Environment Variables

The bot exposes metrics on port 8000 by default. Configure these environment variables:

```env
METRICS_ENABLED=true
METRICS_PORT=8000
```

### Prometheus Configuration

Edit `prometheus.yml` to adjust:
- Scrape intervals
- Target endpoints
- Alert rule files

### Grafana Dashboard

The dashboard includes panels for:
- Bot status and uptime
- Command metrics and latency
- Error rates
- N8N API performance
- System resource usage

## Troubleshooting

1. **Metrics not appearing**: Ensure the bot is running with `METRICS_ENABLED=true`
2. **Connection issues**: Check that the bot container is accessible on port 8000
3. **Dashboard not loading**: Verify Prometheus data source configuration in Grafana

## Development

To add new metrics:

1. Define the metric in `bot/metrics.py`
2. Instrument the code using the `MetricsCollector` class
3. Update the Grafana dashboard to visualize the new metric
4. Add relevant alert rules if needed