"""
Health Check Module for Discord Bot
Provides lightweight HTTP health endpoints and readiness probes.
"""

import asyncio
import json
import time
from datetime import datetime, timezone
from typing import Optional

import aiohttp
import discord
from aiohttp import ClientTimeout, web


class HealthCheckServer:
    """Lightweight aiohttp server for health checks and readiness probes."""

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8080,
        bot_instance: Optional["DiscordN8nBot"] = None,
    ):
        self.host = host
        self.port = port
        self.bot_instance = bot_instance
        self.app = None
        self.runner = None
        self.site = None
        self.start_time = time.time()
        self.last_discord_ping = None
        self.is_ready = False

    async def setup_routes(self):
        """Set up HTTP routes for health checks."""
        self.app = web.Application()

        # Health check endpoint
        self.app.router.add_get("/health", self.health_check)
        self.app.router.add_get("/healthz", self.health_check)

        # Readiness probe
        self.app.router.add_get("/ready", self.readiness_check)
        self.app.router.add_get("/readyz", self.readiness_check)

        # Detailed status endpoint
        self.app.router.add_get("/status", self.detailed_status)

        # Metrics endpoint (basic)
        self.app.router.add_get("/metrics", self.metrics)

    async def health_check(self, request):
        """Basic health check - always returns 200 if server is running."""
        return web.json_response(
            {
                "status": "healthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "uptime": time.time() - self.start_time,
            }
        )

    async def readiness_check(self, request):
        """Readiness probe - checks if bot is ready to handle commands."""
        if not self.is_ready:
            return web.json_response(
                {
                    "status": "not_ready",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "reason": "Bot is still starting up",
                },
                status=503,
            )

        # Check Discord connection
        if not self.bot_instance:
            return web.json_response(
                {
                    "status": "not_ready",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "reason": "Bot instance not available",
                },
                status=503,
            )

        try:
            # Check if bot is connected to Discord
            if not self.bot_instance.is_ready():
                return web.json_response(
                    {
                        "status": "not_ready",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "reason": "Bot not connected to Discord",
                    },
                    status=503,
                )

            # Test Discord API ping
            start_time = time.time()
            latency = self.bot_instance.latency
            ping_time = time.time() - start_time

            if latency > 10.0:  # Very high latency
                return web.json_response(
                    {
                        "status": "degraded",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "reason": f"High Discord latency: {latency:.2f}s",
                        "latency": latency,
                    },
                    status=200,  # Still 200 but indicates degraded state
                )

            self.last_discord_ping = ping_time

            return web.json_response(
                {
                    "status": "ready",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "discord_latency": latency,
                    "ping_time": ping_time,
                }
            )

        except Exception as e:
            return web.json_response(
                {
                    "status": "error",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "reason": f"Health check failed: {str(e)}",
                },
                status=503,
            )

    async def detailed_status(self, request):
        """Detailed status information for monitoring."""
        status = {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "uptime": time.time() - self.start_time,
            "bot": {
                "is_ready": self.is_ready,
                "connected": False,
                "latency": None,
                "guilds": 0,
                "user_count": 0,
            },
            "server": {
                "host": self.host,
                "port": self.port,
                "last_discord_ping": self.last_discord_ping,
            },
        }

        if self.bot_instance and self.bot_instance.is_ready():
            try:
                status["bot"]["connected"] = True
                status["bot"]["latency"] = self.bot_instance.latency
                status["bot"]["guilds"] = len(self.bot_instance.guilds)

                # Count total users across all guilds
                total_users = 0
                for guild in self.bot_instance.guilds:
                    total_users += guild.member_count if guild.member_count else 0
                status["bot"]["user_count"] = total_users

                status["bot"]["user"] = {
                    "id": str(self.bot_instance.user.id),
                    "username": str(self.bot_instance.user.name),
                    "discriminator": str(self.bot_instance.user.discriminator),
                }

            except Exception as e:
                status["status"] = "error"
                status["error"] = str(e)

        return web.json_response(status)

    async def metrics(self, request):
        """Basic metrics endpoint for monitoring systems."""
        metrics_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "uptime_seconds": time.time() - self.start_time,
            "bot_ready": int(self.is_ready),
        }

        if self.bot_instance and self.bot_instance.is_ready():
            metrics_data.update(
                {
                    "discord_latency_ms": (
                        int(self.bot_instance.latency * 1000)
                        if self.bot_instance.latency
                        else 0
                    ),
                    "guild_count": len(self.bot_instance.guilds),
                    "last_ping_ms": (
                        int(self.last_discord_ping * 1000)
                        if self.last_discord_ping
                        else 0
                    ),
                }
            )

        # Format for Prometheus if requested
        if request.query.get("format") == "prometheus":
            prometheus_metrics = []
            prometheus_metrics.append(
                "# HELP bot_uptime_seconds Bot uptime in seconds"
            )
            prometheus_metrics.append("# TYPE bot_uptime_seconds gauge")
            prometheus_metrics.append(
                f"bot_uptime_seconds {metrics_data['uptime_seconds']}"
            )

            prometheus_metrics.append("# HELP bot_ready Bot readiness status")
            prometheus_metrics.append("# TYPE bot_ready gauge")
            prometheus_metrics.append(f"bot_ready {metrics_data['bot_ready']}")

            if "discord_latency_ms" in metrics_data:
                prometheus_metrics.append(
                    "# HELP bot_discord_latency_ms Discord API latency in milliseconds"
                )
                prometheus_metrics.append("# TYPE bot_discord_latency_ms gauge")
                prometheus_metrics.append(
                    f"bot_discord_latency_ms {metrics_data['discord_latency_ms']}"
                )

            return web.Response(
                text="\n".join(prometheus_metrics), content_type="text/plain"
            )

        return web.json_response(metrics_data)

    async def start(self):
        """Start the health check server."""
        await self.setup_routes()

        # Create and configure runner
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()

        # Create site
        self.site = web.TCPSite(self.runner, self.host, self.port)
        await self.site.start()

        print(f"Health check server started on {self.host}:{self.port}")
        print("Health endpoints:")
        print("  - http://{}:{}/health".format(self.host, self.port))
        print("  - http://{}:{}/ready".format(self.host, self.port))
        print("  - http://{}:{}/status".format(self.host, self.port))
        print("  - http://{}:{}/metrics".format(self.host, self.port))

    async def stop(self):
        """Stop the health check server."""
        if self.site:
            await self.site.stop()
        if self.runner:
            await self.runner.cleanup()
        print("Health check server stopped")

    def set_ready(self, ready: bool = True):
        """Set the bot readiness status."""
        self.is_ready = ready


class HealthCheckManager:
    """Manages health check lifecycle with the bot."""

    def __init__(self, bot_instance: "DiscordN8nBot"):
        self.bot = bot_instance
        self.health_server = None
        self._health_check_task = None

    async def start_health_server(self, host: str = "0.0.0.0", port: int = 8080):
        """Start the health check server."""
        self.health_server = HealthCheckServer(host, port, self.bot)
        await self.health_server.start()

        # Start periodic health check task
        self._health_check_task = asyncio.create_task(self._periodic_health_check())

    async def stop_health_server(self):
        """Stop the health check server."""
        if self._health_check_task:
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass

        if self.health_server:
            await self.health_server.stop()

    async def _periodic_health_check(self):
        """Periodic health check task."""
        while True:
            try:
                if self.health_server and self.bot:
                    # Update readiness status based on bot state
                    self.health_server.set_ready(self.bot.is_ready())

                await asyncio.sleep(30)  # Check every 30 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                # Log error but continue the task
                print(f"Health check error: {e}")
                await asyncio.sleep(30)


async def check_discord_connectivity(bot_token: str, timeout: int = 10) -> bool:
    """
    Check if Discord API is reachable by making a simple API call.

    Args:
        bot_token: Discord bot token
        timeout: Request timeout in seconds

    Returns:
        True if Discord API is reachable, False otherwise
    """
    try:
        headers = {"Authorization": f"Bot {bot_token}"}
        timeout_obj = ClientTimeout(total=timeout)

        async with aiohttp.ClientSession(timeout=timeout_obj) as session:
            async with session.get(
                "https://discord.com/api/v10/users/@me", headers=headers
            ) as response:
                return response.status == 200
    except Exception:
        return False


def create_healthcheck_command(host: str = "0.0.0.0", port: int = 8080) -> str:
    """
    Create a health check command for Docker.

    Args:
        host: Health check server host
        port: Health check server port

    Returns:
        Docker health check command string
    """
    return f"curl -f http://{host}:{port}/health || exit 1"
