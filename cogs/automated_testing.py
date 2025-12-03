"""
Automated Testing Cog
Provides commands for comprehensive bot testing and reporting.
"""

import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from bot.config import BotConfig
from bot.command_config import BotEmoji
from bot.automated_tester import AutomatedTester, TestReport
from bot.utils import handle_exception


class AutomatedTestingCommands(commands.Cog):
    """
    Commands for automated testing and bug hunting.
    """

    def __init__(self, bot):
        self.bot = bot
        self.config = BotConfig()
        self.tester = AutomatedTester(bot)
        
        # Test reports directory
        self.reports_dir = Path("data/test_reports")
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def _check_admin(self, ctx_or_interaction) -> bool:
        """Check if user has admin permissions."""
        user = ctx_or_interaction.user if hasattr(ctx_or_interaction, 'user') else ctx_or_interaction.author
        
        # Check if user is bot owner
        if self.config.BOT_OWNER_ID and user.id == self.config.BOT_OWNER_ID:
            return True
        
        # Check if user has admin role
        if hasattr(ctx_or_interaction, 'guild') and ctx_or_interaction.guild:
            member = ctx_or_interaction.guild.get_member(user.id)
            if member:
                user_role_ids = [role.id for role in member.roles]
                if any(role_id in user_role_ids for role_id in self.config.ADMIN_ROLE_IDS):
                    return True
        
        return False

    @commands.command(name="autotest", help="Run comprehensive automated test suite")
    async def run_automated_tests(self, ctx, test_type: str = "full"):
        """
        Run automated test suite with comprehensive reporting.
        
        Args:
            test_type: Type of test to run (full, quick, specific category)
        """
        if not self._check_admin(ctx):
            await ctx.send(f"{BotEmoji.ERROR} This command requires admin permissions.")
            return

        try:
            # Send initial message
            initial_msg = await ctx.send(f"{BotEmoji.LOADING} **Initializing Automated Test Suite...**\n"
                                       f"Test Type: `{test_type}`\n"
                                       f"This may take several minutes...")

            # Run the test suite
            if test_type.lower() == "quick":
                report = await self._run_quick_tests(ctx.channel, ctx.author)
            elif test_type.lower() == "full":
                report = await self.tester.run_full_test_suite(ctx.channel, ctx.author)
            else:
                # Try to run specific category
                report = await self._run_category_tests(ctx.channel, ctx.author, test_type)

            # Update initial message
            await initial_msg.edit(content=f"{BotEmoji.SUCCESS} **Automated Test Suite Completed!**\n"
                                          f"Session ID: `{report.session_id}`\n"
                                          f"Results: {report.passed}/{report.total_tests} passed")

            # Send detailed report file if there are failures
            if report.failed > 0 or report.errors > 0:
                await self._send_detailed_report(ctx.channel, report)

        except Exception as e:
            error_msg = handle_exception(e, "Failed to run automated tests")
            await ctx.send(f"❌ {error_msg}")

    @commands.command(name="testhistory", help="View recent test execution history")
    async def test_history(self, ctx, limit: int = 5):
        """
        Show recent test execution history.
        
        Args:
            limit: Number of recent reports to show (default: 5)
        """
        if not self._check_admin(ctx):
            await ctx.send(f"{BotEmoji.ERROR} This command requires admin permissions.")
            return

        try:
            # Get recent test reports
            report_files = sorted(
                self.reports_dir.glob("test_report_*.json"),
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )[:limit]

            if not report_files:
                await ctx.send(f"{BotEmoji.INFO} No test reports found.")
                return

            embed = discord.Embed(
                title="📊 Recent Test History",
                color=0x3498db,
                timestamp=datetime.now(timezone.utc)
            )

            for i, report_file in enumerate(report_files, 1):
                try:
                    with open(report_file, 'r') as f:
                        report_data = json.load(f)
                    
                    session_id = report_data.get('session_id', 'Unknown')
                    total_tests = report_data.get('total_tests', 0)
                    passed = report_data.get('passed', 0)
                    failed = report_data.get('failed', 0)
                    errors = report_data.get('errors', 0)
                    duration = report_data.get('duration', 0)
                    start_time = report_data.get('start_time', '')
                    
                    success_rate = (passed / total_tests * 100) if total_tests > 0 else 0
                    status_emoji = "✅" if failed == 0 and errors == 0 else "❌"
                    
                    embed.add_field(
                        name=f"{status_emoji} Test #{i} - {session_id}",
                        value=f"**Time:** {start_time[:19] if start_time else 'Unknown'}\n"
                              f"**Results:** {passed}/{total_tests} passed ({success_rate:.1f}%)\n"
                              f"**Duration:** {duration:.1f}s\n"
                              f"**Failures:** {failed} failed, {errors} errors",
                        inline=False
                    )
                except Exception as e:
                    embed.add_field(
                        name=f"❌ Test #{i} - Error",
                        value=f"Failed to load report: {str(e)[:100]}",
                        inline=False
                    )

            await ctx.send(embed=embed)

        except Exception as e:
            error_msg = handle_exception(e, "Failed to retrieve test history")
            await ctx.send(f"❌ {error_msg}")

    @commands.command(name="testcleanup", help="Clean up old test reports and data")
    async def cleanup_test_data(self, ctx, days: int = 7):
        """
        Clean up old test reports and temporary test data.
        
        Args:
            days: Delete reports older than this many days (default: 7)
        """
        if not self._check_admin(ctx):
            await ctx.send(f"{BotEmoji.ERROR} This command requires admin permissions.")
            return

        try:
            cutoff_time = datetime.now().timestamp() - (days * 24 * 60 * 60)
            
            # Clean up test reports
            report_files = list(self.reports_dir.glob("test_report_*.json"))
            deleted_reports = 0
            
            for report_file in report_files:
                if report_file.stat().st_mtime < cutoff_time:
                    report_file.unlink()
                    deleted_reports += 1
            
            # Clean up temporary test workflows (if any exist in n8n)
            # This would require additional n8n API calls to identify and remove test workflows
            
            embed = discord.Embed(
                title="🧹 Test Data Cleanup Complete",
                color=0x2ecc71,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="Cleanup Results",
                value=f"**Reports Deleted:** {deleted_reports}\n"
                      f"**Cutoff Date:** {days} days ago\n"
                      f"**Remaining Reports:** {len(report_files) - deleted_reports}",
                inline=False
            )
            
            await ctx.send(embed=embed)

        except Exception as e:
            error_msg = handle_exception(e, "Failed to cleanup test data")
            await ctx.send(f"❌ {error_msg}")

    # Slash command versions
    @app_commands.command(
        name="autotest",
        description="Run comprehensive automated test suite for bug hunting"
    )
    @app_commands.describe(
        test_type="Type of test to run: full, quick, or specific category"
    )
    @app_commands.choices(
        test_type=[
            app_commands.Choice(name="Full Test Suite", value="full"),
            app_commands.Choice(name="Quick Test", value="quick"),
            app_commands.Choice(name="Bot Health", value="health"),
            app_commands.Choice(name="N8N Connectivity", value="n8n"),
            app_commands.Choice(name="Visualization", value="visualization"),
            app_commands.Choice(name="Commands", value="commands"),
            app_commands.Choice(name="Permissions", value="permissions"),
        ]
    )
    async def autotest_slash(self, interaction: discord.Interaction, test_type: str = "full"):
        """Slash command version of autotest."""
        if not self._check_admin(interaction):
            await interaction.response.send_message(
                f"{BotEmoji.ERROR} This command requires admin permissions.",
                ephemeral=True
            )
            return

        await interaction.response.defer()
        
        try:
            # Send initial message
            await interaction.followup.send(
                f"{BotEmoji.LOADING} **Initializing Automated Test Suite...**\n"
                f"Test Type: `{test_type}`\n"
                f"This may take several minutes..."
            )

            # Run the test suite
            if test_type.lower() == "quick":
                report = await self._run_quick_tests(interaction.channel, interaction.user)
            elif test_type.lower() == "full":
                report = await self.tester.run_full_test_suite(interaction.channel, interaction.user)
            else:
                # Try to run specific category
                report = await self._run_category_tests(interaction.channel, interaction.user, test_type)

            # Send completion message
            await interaction.followup.send(
                f"{BotEmoji.SUCCESS} **Automated Test Suite Completed!**\n"
                f"Session ID: `{report.session_id}`\n"
                f"Results: {report.passed}/{report.total_tests} passed"
            )

            # Send detailed report file if there are failures
            if report.failed > 0 or report.errors > 0:
                await self._send_detailed_report(interaction.channel, report)

        except Exception as e:
            await interaction.followup.send(
                f"{BotEmoji.ERROR} **Test execution failed:** {str(e)}"
            )

    @app_commands.command(
        name="testhistory",
        description="View recent automated test execution history"
    )
    @app_commands.describe(limit="Number of recent reports to show (1-10)")
    async def testhistory_slash(self, interaction: discord.Interaction, limit: int = 5):
        """Slash command version of testhistory."""
        if not self._check_admin(interaction):
            await interaction.response.send_message(
                f"{BotEmoji.ERROR} This command requires admin permissions.",
                ephemeral=True
            )
            return

        if limit < 1 or limit > 10:
            await interaction.response.send_message(
                f"{BotEmoji.ERROR} Limit must be between 1 and 10.",
                ephemeral=True
            )
            return

        await interaction.response.defer()

        try:
            # Get recent test reports
            report_files = sorted(
                self.reports_dir.glob("test_report_*.json"),
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )[:limit]

            if not report_files:
                await interaction.followup.send(f"{BotEmoji.INFO} No test reports found.")
                return

            embed = discord.Embed(
                title="📊 Recent Test History",
                color=0x3498db,
                timestamp=datetime.now(timezone.utc)
            )

            for i, report_file in enumerate(report_files, 1):
                try:
                    with open(report_file, 'r') as f:
                        report_data = json.load(f)
                    
                    session_id = report_data.get('session_id', 'Unknown')
                    total_tests = report_data.get('total_tests', 0)
                    passed = report_data.get('passed', 0)
                    failed = report_data.get('failed', 0)
                    errors = report_data.get('errors', 0)
                    duration = report_data.get('duration', 0)
                    start_time = report_data.get('start_time', '')
                    
                    success_rate = (passed / total_tests * 100) if total_tests > 0 else 0
                    status_emoji = "✅" if failed == 0 and errors == 0 else "❌"
                    
                    embed.add_field(
                        name=f"{status_emoji} Test #{i} - {session_id}",
                        value=f"**Time:** {start_time[:19] if start_time else 'Unknown'}\n"
                              f"**Results:** {passed}/{total_tests} passed ({success_rate:.1f}%)\n"
                              f"**Duration:** {duration:.1f}s\n"
                              f"**Failures:** {failed} failed, {errors} errors",
                        inline=False
                    )
                except Exception as e:
                    embed.add_field(
                        name=f"❌ Test #{i} - Error",
                        value=f"Failed to load report: {str(e)[:100]}",
                        inline=False
                    )

            await interaction.followup.send(embed=embed)

        except Exception as e:
            await interaction.followup.send(
                f"{BotEmoji.ERROR} **Failed to retrieve test history:** {str(e)}"
            )

    async def _run_quick_tests(self, channel: discord.TextChannel, user: discord.User) -> TestReport:
        """Run a quick subset of tests for faster feedback."""
        # This would run only essential tests
        quick_tests = [
            ("Bot Health", self.tester._test_bot_health),
            ("Configuration", self.tester._test_configuration),
            ("N8N Connectivity", self.tester._test_n8n_connectivity),
        ]
        
        session_id = f"quick_test_{int(datetime.now().timestamp())}"
        start_time = datetime.now(timezone.utc)
        results = []
        
        await channel.send("🚀 **Running Quick Test Suite...**")
        
        for category_name, test_func in quick_tests:
            await channel.send(f"🔍 Testing {category_name}...")
            category_results = await test_func(channel, user)
            results.extend(category_results)
        
        end_time = datetime.now(timezone.utc)
        duration = (end_time - start_time).total_seconds()
        
        report = TestReport(
            session_id=session_id,
            start_time=start_time,
            end_time=end_time,
            total_tests=len(results),
            passed=sum(1 for r in results if r.status.value == "passed"),
            failed=sum(1 for r in results if r.status.value == "failed"),
            errors=sum(1 for r in results if r.status.value == "error"),
            skipped=sum(1 for r in results if r.status.value == "skipped"),
            duration=duration,
            results=results,
            environment=await self.tester._get_environment_info()
        )
        
        await self.tester._save_report(report)
        await self.tester._send_report_summary(channel, report)
        
        return report

    async def _run_category_tests(self, channel: discord.TextChannel, user: discord.User, category: str) -> TestReport:
        """Run tests for a specific category."""
        category_map = {
            "health": ("Bot Health", self.tester._test_bot_health),
            "n8n": ("N8N Connectivity", self.tester._test_n8n_connectivity),
            "visualization": ("Visualization", self.tester._test_visualization),
            "commands": ("Command System", self.tester._test_command_system),
            "permissions": ("Permissions", self.tester._test_permissions),
        }
        
        if category.lower() not in category_map:
            # Default to quick test
            return await self._run_quick_tests(channel, user)
        
        category_name, test_func = category_map[category.lower()]
        
        session_id = f"{category}_test_{int(datetime.now().timestamp())}"
        start_time = datetime.now(timezone.utc)
        
        await channel.send(f"🚀 **Running {category_name} Tests...**")
        results = await test_func(channel, user)
        
        end_time = datetime.now(timezone.utc)
        duration = (end_time - start_time).total_seconds()
        
        report = TestReport(
            session_id=session_id,
            start_time=start_time,
            end_time=end_time,
            total_tests=len(results),
            passed=sum(1 for r in results if r.status.value == "passed"),
            failed=sum(1 for r in results if r.status.value == "failed"),
            errors=sum(1 for r in results if r.status.value == "error"),
            skipped=sum(1 for r in results if r.status.value == "skipped"),
            duration=duration,
            results=results,
            environment=await self.tester._get_environment_info()
        )
        
        await self.tester._save_report(report)
        await self.tester._send_report_summary(channel, report)
        
        return report

    async def _send_detailed_report(self, channel: discord.TextChannel, report: TestReport):
        """Send detailed report as a file attachment."""
        try:
            # Create detailed report content
            report_content = self._generate_detailed_report_text(report)
            
            # Save to temporary file
            temp_file = self.reports_dir / f"detailed_report_{report.session_id}.txt"
            with open(temp_file, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            # Send as attachment
            with open(temp_file, 'rb') as f:
                file = discord.File(f, filename=f"test_report_{report.session_id}.txt")
                await channel.send(
                    f"📄 **Detailed Test Report** (Session: `{report.session_id}`)",
                    file=file
                )
            
            # Clean up temporary file
            temp_file.unlink()
            
        except Exception as e:
            await channel.send(f"{BotEmoji.ERROR} Failed to generate detailed report: {str(e)}")

    def _generate_detailed_report_text(self, report: TestReport) -> str:
        """Generate detailed text report."""
        lines = [
            f"AUTOMATED TEST REPORT",
            f"=" * 50,
            f"Session ID: {report.session_id}",
            f"Start Time: {report.start_time.strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"End Time: {report.end_time.strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"Duration: {report.duration:.2f} seconds",
            f"",
            f"SUMMARY",
            f"-" * 20,
            f"Total Tests: {report.total_tests}",
            f"Passed: {report.passed}",
            f"Failed: {report.failed}",
            f"Errors: {report.errors}",
            f"Skipped: {report.skipped}",
            f"Success Rate: {report.success_rate:.1f}%",
            f"",
            f"DETAILED RESULTS",
            f"-" * 30,
        ]
        
        # Group results by category
        categories = {}
        for result in report.results:
            if result.category not in categories:
                categories[result.category] = []
            categories[result.category].append(result)
        
        for category, results in categories.items():
            lines.append(f"\n{category.upper()}")
            lines.append("-" * len(category))
            
            for result in results:
                status_symbol = {
                    "passed": "✓",
                    "failed": "✗",
                    "error": "⚠",
                    "skipped": "○"
                }.get(result.status.value, "?")
                
                lines.append(f"{status_symbol} {result.name} ({result.duration:.3f}s)")
                if result.message:
                    lines.append(f"    Message: {result.message}")
                if result.error:
                    lines.append(f"    Error: {result.error}")
                if result.details:
                    for key, value in result.details.items():
                        lines.append(f"    {key}: {value}")
                lines.append("")
        
        # Add environment info
        lines.extend([
            f"ENVIRONMENT",
            f"-" * 20,
        ])
        
        for key, value in report.environment.items():
            if isinstance(value, dict):
                lines.append(f"{key}:")
                for sub_key, sub_value in value.items():
                    lines.append(f"  {sub_key}: {sub_value}")
            else:
                lines.append(f"{key}: {value}")
        
        return "\n".join(lines)


async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(AutomatedTestingCommands(bot))