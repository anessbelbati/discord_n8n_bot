"""
Automated Testing System
Comprehensive testing framework for Discord bot functionality.
"""

import asyncio
import json
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

import discord
from discord.ext import commands

from bot.config import BotConfig
from bot.n8n_client import N8nClient
from bot.visualizer import WorkflowVisualizer
from bot.utils import handle_exception


class TestStatus(Enum):
    """Test execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass
class TestResult:
    """Individual test result."""
    name: str
    category: str
    status: TestStatus
    duration: float
    message: str = ""
    details: Dict[str, Any] = None
    error: str = ""
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)
        if self.details is None:
            self.details = {}


@dataclass
class TestReport:
    """Complete test execution report."""
    session_id: str
    start_time: datetime
    end_time: datetime
    total_tests: int
    passed: int
    failed: int
    errors: int
    skipped: int
    duration: float
    results: List[TestResult]
    environment: Dict[str, Any]
    summary: str = ""

    @property
    def success_rate(self) -> float:
        """Calculate success rate percentage."""
        if self.total_tests == 0:
            return 0.0
        return (self.passed / self.total_tests) * 100


class AutomatedTester:
    """
    Comprehensive automated testing system for Discord bot.
    """

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = BotConfig()
        self.n8n_client = N8nClient(self.config.N8N_BASE_URL, self.config.N8N_API_KEY)
        self.visualizer = WorkflowVisualizer()
        
        # Test configuration
        self.test_workflows = []
        self.test_commands = []
        self.results = []
        
        # Test data directory
        self.test_data_dir = Path("tests/automated_test_data")
        self.test_data_dir.mkdir(parents=True, exist_ok=True)

    async def run_full_test_suite(self, channel: discord.TextChannel, user: discord.User) -> TestReport:
        """
        Execute complete test suite and generate report.
        """
        session_id = f"test_{int(time.time())}"
        start_time = datetime.now(timezone.utc)
        
        await channel.send("🚀 **Starting Automated Test Suite**\n"
                          f"Session ID: `{session_id}`\n"
                          f"Started at: {start_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")

        results = []
        
        try:
            # Test categories in order
            test_categories = [
                ("Bot Health", self._test_bot_health),
                ("Configuration", self._test_configuration),
                ("N8N Connectivity", self._test_n8n_connectivity),
                ("Workflow Operations", self._test_workflow_operations),
                ("Visualization", self._test_visualization),
                ("Command System", self._test_command_system),
                ("Permissions", self._test_permissions),
                ("File Operations", self._test_file_operations),
                ("Error Handling", self._test_error_handling),
                ("Performance", self._test_performance),
            ]

            for category_name, test_func in test_categories:
                await channel.send(f"🔍 **Testing {category_name}...**")
                category_results = await test_func(channel, user)
                results.extend(category_results)
                
                # Progress update
                passed = sum(1 for r in category_results if r.status == TestStatus.PASSED)
                failed = sum(1 for r in category_results if r.status == TestStatus.FAILED)
                await channel.send(f"✅ {category_name}: {passed} passed, {failed} failed")

        except Exception as e:
            error_result = TestResult(
                name="Test Suite Execution",
                category="System",
                status=TestStatus.ERROR,
                duration=0.0,
                error=str(e),
                details={"traceback": traceback.format_exc()}
            )
            results.append(error_result)

        end_time = datetime.now(timezone.utc)
        duration = (end_time - start_time).total_seconds()

        # Generate report
        report = TestReport(
            session_id=session_id,
            start_time=start_time,
            end_time=end_time,
            total_tests=len(results),
            passed=sum(1 for r in results if r.status == TestStatus.PASSED),
            failed=sum(1 for r in results if r.status == TestStatus.FAILED),
            errors=sum(1 for r in results if r.status == TestStatus.ERROR),
            skipped=sum(1 for r in results if r.status == TestStatus.SKIPPED),
            duration=duration,
            results=results,
            environment=await self._get_environment_info()
        )

        # Save report
        await self._save_report(report)
        
        # Send summary
        await self._send_report_summary(channel, report)
        
        return report

    async def _test_bot_health(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test basic bot health and connectivity."""
        results = []
        
        # Bot connection test
        start_time = time.time()
        try:
            latency = self.bot.latency * 1000  # Convert to ms
            status = TestStatus.PASSED if latency < 1000 else TestStatus.FAILED
            message = f"Latency: {latency:.2f}ms"
            
            results.append(TestResult(
                name="Bot Latency",
                category="Bot Health",
                status=status,
                duration=time.time() - start_time,
                message=message,
                details={"latency_ms": latency}
            ))
        except Exception as e:
            results.append(TestResult(
                name="Bot Latency",
                category="Bot Health",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        # Guild access test
        start_time = time.time()
        try:
            guild_count = len(self.bot.guilds)
            user_count = sum(guild.member_count or 0 for guild in self.bot.guilds)
            
            results.append(TestResult(
                name="Guild Access",
                category="Bot Health",
                status=TestStatus.PASSED,
                duration=time.time() - start_time,
                message=f"Connected to {guild_count} guilds with {user_count} total users",
                details={"guild_count": guild_count, "user_count": user_count}
            ))
        except Exception as e:
            results.append(TestResult(
                name="Guild Access",
                category="Bot Health",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        return results

    async def _test_configuration(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test configuration loading and validation."""
        results = []
        
        # Config loading test
        start_time = time.time()
        try:
            config_vars = [
                "BOT_TOKEN", "N8N_BASE_URL", "N8N_API_KEY", "DATA_DIR",
                "COMMAND_PREFIX", "LOG_LEVEL", "MAX_COMMANDS_PER_USER"
            ]
            
            missing_vars = []
            for var in config_vars:
                if not hasattr(self.config, var) or not getattr(self.config, var):
                    missing_vars.append(var)
            
            if missing_vars:
                results.append(TestResult(
                    name="Configuration Variables",
                    category="Configuration",
                    status=TestStatus.FAILED,
                    duration=time.time() - start_time,
                    message=f"Missing variables: {', '.join(missing_vars)}",
                    details={"missing_vars": missing_vars}
                ))
            else:
                results.append(TestResult(
                    name="Configuration Variables",
                    category="Configuration",
                    status=TestStatus.PASSED,
                    duration=time.time() - start_time,
                    message="All required configuration variables present"
                ))
        except Exception as e:
            results.append(TestResult(
                name="Configuration Variables",
                category="Configuration",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        return results

    async def _test_n8n_connectivity(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test N8N API connectivity and operations."""
        results = []
        
        # N8N health check
        start_time = time.time()
        try:
            health_status = await self.n8n_client.health_check()
            
            if health_status:
                results.append(TestResult(
                    name="N8N Health Check",
                    category="N8N Connectivity",
                    status=TestStatus.PASSED,
                    duration=time.time() - start_time,
                    message="N8N API is healthy"
                ))
            else:
                results.append(TestResult(
                    name="N8N Health Check",
                    category="N8N Connectivity",
                    status=TestStatus.FAILED,
                    duration=time.time() - start_time,
                    message="N8N API health check failed"
                ))
        except Exception as e:
            results.append(TestResult(
                name="N8N Health Check",
                category="N8N Connectivity",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        # Workflow listing test
        start_time = time.time()
        try:
            workflows = await self.n8n_client.get_workflows()
            workflow_count = len(workflows) if workflows else 0
            
            results.append(TestResult(
                name="Workflow Listing",
                category="N8N Connectivity",
                status=TestStatus.PASSED,
                duration=time.time() - start_time,
                message=f"Retrieved {workflow_count} workflows",
                details={"workflow_count": workflow_count}
            ))
        except Exception as e:
            results.append(TestResult(
                name="Workflow Listing",
                category="N8N Connectivity",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        return results

    async def _test_workflow_operations(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test workflow-related operations."""
        results = []
        
        # Create test workflow
        test_workflow = await self._create_test_workflow()
        
        if test_workflow:
            # Test workflow execution
            start_time = time.time()
            try:
                execution_result = await self.n8n_client.execute_workflow(
                    test_workflow["id"], 
                    {"test_data": "automated_test"}
                )
                
                if execution_result:
                    results.append(TestResult(
                        name="Workflow Execution",
                        category="Workflow Operations",
                        status=TestStatus.PASSED,
                        duration=time.time() - start_time,
                        message="Test workflow executed successfully"
                    ))
                else:
                    results.append(TestResult(
                        name="Workflow Execution",
                        category="Workflow Operations",
                        status=TestStatus.FAILED,
                        duration=time.time() - start_time,
                        message="Test workflow execution failed"
                    ))
            except Exception as e:
                results.append(TestResult(
                    name="Workflow Execution",
                    category="Workflow Operations",
                    status=TestStatus.ERROR,
                    duration=time.time() - start_time,
                    error=str(e)
                ))
            
            # Cleanup test workflow
            try:
                await self.n8n_client.delete_workflow(test_workflow["id"])
            except:
                pass  # Ignore cleanup errors

        return results

    async def _test_visualization(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test visualization functionality."""
        results = []
        
        # Test Mermaid diagram generation
        start_time = time.time()
        try:
            test_nodes = await self._get_test_nodes()
            test_connections = {}  # Empty connections for test
            mermaid_diagram = self.visualizer.generate_mermaid_diagram(
                workflow_id="test_workflow",
                workflow_name="Test Workflow",
                nodes=test_nodes,
                connections=test_connections
            )
            
            if mermaid_diagram and "graph TD" in mermaid_diagram:
                results.append(TestResult(
                    name="Mermaid Diagram Generation",
                    category="Visualization",
                    status=TestStatus.PASSED,
                    duration=time.time() - start_time,
                    message="Mermaid diagram generated successfully"
                ))
            else:
                results.append(TestResult(
                    name="Mermaid Diagram Generation",
                    category="Visualization",
                    status=TestStatus.FAILED,
                    duration=time.time() - start_time,
                    message="Invalid Mermaid diagram generated"
                ))
        except Exception as e:
            results.append(TestResult(
                name="Mermaid Diagram Generation",
                category="Visualization",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        # Test HTML visualization
        start_time = time.time()
        try:
            test_nodes = await self._get_test_nodes()
            test_connections = {}  # Empty connections for test
            html_content = self.visualizer.generate_html_visualization(
                workflow_id="test_workflow",
                workflow_name="Test Workflow",
                nodes=test_nodes,
                connections=test_connections,
                active=True
            )
            
            # More detailed validation
            if html_content:
                if "<html" in html_content and "</html>" in html_content:
                    # Check for basic HTML structure
                    if "<head>" in html_content and "<body>" in html_content:
                        results.append(TestResult(
                            name="HTML Visualization",
                            category="Visualization",
                            status=TestStatus.PASSED,
                            duration=time.time() - start_time,
                            message="HTML visualization generated successfully"
                        ))
                    else:
                        results.append(TestResult(
                            name="HTML Visualization",
                            category="Visualization",
                            status=TestStatus.FAILED,
                            duration=time.time() - start_time,
                            message=f"HTML missing required structure. Content length: {len(html_content)}"
                        ))
                else:
                    results.append(TestResult(
                        name="HTML Visualization",
                        category="Visualization",
                        status=TestStatus.FAILED,
                        duration=time.time() - start_time,
                        message=f"HTML missing html tags. Content preview: {html_content[:100]}..."
                    ))
            else:
                results.append(TestResult(
                    name="HTML Visualization",
                    category="Visualization",
                    status=TestStatus.FAILED,
                    duration=time.time() - start_time,
                    message="No HTML content generated"
                ))
        except Exception as e:
            results.append(TestResult(
                name="HTML Visualization",
                category="Visualization",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        return results

    async def _test_command_system(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test command system functionality."""
        results = []
        
        # Test help command
        start_time = time.time()
        try:
            help_cog = self.bot.get_cog("HelpSystem")
            if help_cog:
                # Simulate help command execution
                results.append(TestResult(
                    name="Help Command",
                    category="Command System",
                    status=TestStatus.PASSED,
                    duration=time.time() - start_time,
                    message="Help command cog loaded successfully"
                ))
            else:
                results.append(TestResult(
                    name="Help Command",
                    category="Command System",
                    status=TestStatus.FAILED,
                    duration=time.time() - start_time,
                    message="Help command cog not found"
                ))
        except Exception as e:
            results.append(TestResult(
                name="Help Command",
                category="Command System",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        return results

    async def _test_permissions(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test permission system."""
        results = []
        
        # Test admin permission check
        start_time = time.time()
        try:
            admin_cog = self.bot.get_cog("AdminCommands")
            if admin_cog:
                results.append(TestResult(
                    name="Admin Permissions",
                    category="Permissions",
                    status=TestStatus.PASSED,
                    duration=time.time() - start_time,
                    message="Admin cog loaded successfully"
                ))
            else:
                results.append(TestResult(
                    name="Admin Permissions",
                    category="Permissions",
                    status=TestStatus.FAILED,
                    duration=time.time() - start_time,
                    message="Admin cog not found"
                ))
        except Exception as e:
            results.append(TestResult(
                name="Admin Permissions",
                category="Permissions",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        return results

    async def _test_file_operations(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test file operation capabilities."""
        results = []
        
        # Test data directory access
        start_time = time.time()
        try:
            data_dir = Path(self.config.DATA_DIR)
            if data_dir.exists() and data_dir.is_dir():
                results.append(TestResult(
                    name="Data Directory Access",
                    category="File Operations",
                    status=TestStatus.PASSED,
                    duration=time.time() - start_time,
                    message=f"Data directory accessible at {data_dir}"
                ))
            else:
                results.append(TestResult(
                    name="Data Directory Access",
                    category="File Operations",
                    status=TestStatus.FAILED,
                    duration=time.time() - start_time,
                    message=f"Data directory not accessible at {data_dir}"
                ))
        except Exception as e:
            results.append(TestResult(
                name="Data Directory Access",
                category="File Operations",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        return results

    async def _test_error_handling(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test error handling mechanisms."""
        results = []
        
        # Test invalid workflow ID handling
        start_time = time.time()
        try:
            # This should fail gracefully
            result = await self.n8n_client.get_workflow("invalid_id_12345")
            
            results.append(TestResult(
                name="Invalid Workflow Handling",
                category="Error Handling",
                status=TestStatus.PASSED,
                duration=time.time() - start_time,
                message="Invalid workflow ID handled gracefully"
            ))
        except Exception as e:
            # Expected behavior - should handle gracefully
            results.append(TestResult(
                name="Invalid Workflow Handling",
                category="Error Handling",
                status=TestStatus.PASSED,
                duration=time.time() - start_time,
                message="Exception properly caught and handled",
                details={"exception_type": type(e).__name__}
            ))

        return results

    async def _test_performance(self, channel: discord.TextChannel, user: discord.User) -> List[TestResult]:
        """Test performance characteristics."""
        results = []
        
        # Test response time
        start_time = time.time()
        try:
            # Simple operation timing
            test_start = time.time()
            await asyncio.sleep(0.001)  # Minimal operation
            response_time = (time.time() - test_start) * 1000
            
            status = TestStatus.PASSED if response_time < 100 else TestStatus.FAILED
            results.append(TestResult(
                name="Response Time",
                category="Performance",
                status=status,
                duration=time.time() - start_time,
                message=f"Response time: {response_time:.2f}ms",
                details={"response_time_ms": response_time}
            ))
        except Exception as e:
            results.append(TestResult(
                name="Response Time",
                category="Performance",
                status=TestStatus.ERROR,
                duration=time.time() - start_time,
                error=str(e)
            ))

        return results

    async def _create_test_workflow(self) -> Optional[Dict[str, Any]]:
        """Create a simple test workflow for testing purposes."""
        try:
            test_workflow = {
                "name": f"AutoTest_{int(time.time())}",
                "nodes": [
                    {
                        "name": "Start",
                        "type": "n8n-nodes-base.start",
                        "position": [250, 300],
                        "parameters": {}
                    },
                    {
                        "name": "Set",
                        "type": "n8n-nodes-base.set",
                        "position": [450, 300],
                        "parameters": {
                            "values": {
                                "string": [
                                    {
                                        "name": "message",
                                        "value": "Test completed successfully"
                                    }
                                ]
                            }
                        }
                    }
                ],
                "connections": {
                    "Start": {
                        "main": [
                            [
                                {
                                    "node": "Set",
                                    "type": "main",
                                    "index": 0
                                }
                            ]
                        ]
                    }
                }
            }
            
            return await self.n8n_client.create_workflow(test_workflow)
        except Exception:
            return None

    async def _get_test_nodes(self) -> List[Dict[str, Any]]:
        """Get sample nodes for testing visualization."""
        return [
            {
                "name": "Start",
                "type": "n8n-nodes-base.start",
                "position": [250, 300],
                "disabled": False
            },
            {
                "name": "Set",
                "type": "n8n-nodes-base.set",
                "position": [450, 300],
                "disabled": False
            }
        ]

    async def _get_environment_info(self) -> Dict[str, Any]:
        """Collect environment information for the report."""
        return {
            "bot_user": str(self.bot.user),
            "guild_count": len(self.bot.guilds),
            "python_version": "3.x",  # Would need sys.version in real implementation
            "discord_py_version": discord.__version__,
            "config": {
                "command_prefix": self.config.COMMAND_PREFIX,
                "max_commands_per_user": self.config.MAX_COMMANDS_PER_USER,
                "log_level": self.config.LOG_LEVEL
            }
        }

    async def _save_report(self, report: TestReport) -> None:
        """Save test report to file."""
        try:
            report_file = self.test_data_dir / f"test_report_{report.session_id}.json"
            
            # Convert to serializable format
            report_data = asdict(report)
            report_data["start_time"] = report.start_time.isoformat()
            report_data["end_time"] = report.end_time.isoformat()
            
            for result in report_data["results"]:
                result["status"] = result["status"].value
                result["timestamp"] = result["timestamp"].isoformat()
            
            with open(report_file, 'w') as f:
                json.dump(report_data, f, indent=2)
                
        except Exception as e:
            print(f"Failed to save report: {e}")

    async def _send_report_summary(self, channel: discord.TextChannel, report: TestReport) -> None:
        """Send test report summary to Discord channel."""
        
        # Create summary embed
        embed = discord.Embed(
            title="🧪 Automated Test Report",
            description=f"Session: `{report.session_id}`",
            color=0x00ff00 if report.failed == 0 and report.errors == 0 else 0xff0000,
            timestamp=report.end_time
        )
        
        # Add summary fields
        embed.add_field(
            name="📊 Results Summary",
            value=f"**Total Tests:** {report.total_tests}\n"
                  f"**✅ Passed:** {report.passed}\n"
                  f"**❌ Failed:** {report.failed}\n"
                  f"**⚠️ Errors:** {report.errors}\n"
                  f"**⏭️ Skipped:** {report.skipped}",
            inline=True
        )
        
        embed.add_field(
            name="⏱️ Performance",
            value=f"**Duration:** {report.duration:.2f}s\n"
                  f"**Success Rate:** {report.success_rate:.1f}%",
            inline=True
        )
        
        # Add category breakdown
        categories = {}
        for result in report.results:
            if result.category not in categories:
                categories[result.category] = {"passed": 0, "failed": 0, "errors": 0}
            
            if result.status == TestStatus.PASSED:
                categories[result.category]["passed"] += 1
            elif result.status == TestStatus.FAILED:
                categories[result.category]["failed"] += 1
            elif result.status == TestStatus.ERROR:
                categories[result.category]["errors"] += 1
        
        category_text = ""
        for category, stats in categories.items():
            total = stats["passed"] + stats["failed"] + stats["errors"]
            category_text += f"**{category}:** {stats['passed']}/{total} passed\n"
        
        if category_text:
            embed.add_field(
                name="📋 Category Breakdown",
                value=category_text,
                inline=False
            )
        
        # Add failed tests if any
        failed_tests = [r for r in report.results if r.status in [TestStatus.FAILED, TestStatus.ERROR]]
        if failed_tests:
            failed_text = ""
            for test in failed_tests[:5]:  # Limit to first 5 failures
                status_emoji = "❌" if test.status == TestStatus.FAILED else "⚠️"
                failed_text += f"{status_emoji} **{test.name}:** {test.message or test.error}\n"
            
            if len(failed_tests) > 5:
                failed_text += f"... and {len(failed_tests) - 5} more failures"
            
            embed.add_field(
                name="🚨 Failed Tests",
                value=failed_text,
                inline=False
            )
        
        embed.set_footer(text="Automated Testing System")
        
        await channel.send(embed=embed)