"""
Response Handler for n8n Webhook Responses
Handles rich Discord embeds, buttons, files, and structured responses
"""

import discord
from typing import Dict, Any, List, Optional, Union
import logging
from pathlib import Path
import requests


class ResponseHandler:
    """Handle various response types from n8n webhooks."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    async def handle_response(
        self,
        ctx,
        response_data: Union[Dict, str],
        command_name: str = "command"
    ):
        """
        Handle and send response based on n8n webhook data.

        Args:
            ctx: Discord context
            response_data: Response from n8n (dict or string)
            command_name: Name of the command for context

        Response formats supported:
            1. Simple text: {"response": "Hello world"}
            2. Rich embed: {"embed": {embed_dict}}
            3. Multiple messages: {"messages": [{...}, {...}]}
            4. File attachment: {"file": {"url": "...", "filename": "..."}}
            5. Plain string: "Hello world"
        """
        try:
            # Handle string responses
            if isinstance(response_data, str):
                await self._send_text(ctx, response_data)
                return

            # Handle dictionary responses
            if isinstance(response_data, dict):
                # Check for multiple messages
                if "messages" in response_data:
                    await self._send_multiple_messages(ctx, response_data["messages"])
                    return

                # Check for embed
                if "embed" in response_data:
                    await self._send_embed(ctx, response_data["embed"])
                    return

                # Check for file
                if "file" in response_data:
                    await self._send_file(ctx, response_data["file"])
                    return

                # Check for simple response
                if "response" in response_data:
                    await self._send_text(ctx, response_data["response"])
                    return

                # Fallback: send the whole dict as formatted text
                await self._send_text(ctx, f"```json\n{str(response_data)}\n```")
                return

            # Fallback for unknown types
            await self._send_text(ctx, str(response_data))

        except Exception as e:
            self.logger.error(f"Error handling response: {e}", exc_info=True)
            await ctx.send("❌ Failed to process webhook response.")

    async def _send_text(self, ctx, text: str):
        """Send simple text message."""
        # Discord has a 2000 character limit
        if len(text) > 2000:
            # Split into chunks
            chunks = [text[i:i+1900] for i in range(0, len(text), 1900)]
            for chunk in chunks:
                await ctx.send(chunk)
        else:
            await ctx.send(text)

    async def _send_embed(self, ctx, embed_data: Dict[str, Any]):
        """
        Send rich embed message.

        Embed format:
        {
            "title": "Title text",
            "description": "Description text",
            "color": 0x00ff00,  # Hex color
            "fields": [
                {"name": "Field 1", "value": "Value 1", "inline": true},
                {"name": "Field 2", "value": "Value 2", "inline": false}
            ],
            "image": "https://example.com/image.png",
            "thumbnail": "https://example.com/thumb.png",
            "footer": "Footer text",
            "timestamp": "2025-10-07T10:00:00Z"
        }
        """
        try:
            embed = discord.Embed()

            # Set title
            if "title" in embed_data:
                embed.title = embed_data["title"]

            # Set description
            if "description" in embed_data:
                embed.description = embed_data["description"]

            # Set color
            if "color" in embed_data:
                # Handle both int and hex string
                color = embed_data["color"]
                if isinstance(color, str):
                    color = int(color.replace("#", ""), 16)
                embed.color = color

            # Add fields
            if "fields" in embed_data:
                for field in embed_data["fields"]:
                    embed.add_field(
                        name=field.get("name", "Field"),
                        value=field.get("value", "No value"),
                        inline=field.get("inline", False)
                    )

            # Set image
            if "image" in embed_data:
                embed.set_image(url=embed_data["image"])

            # Set thumbnail
            if "thumbnail" in embed_data:
                embed.set_thumbnail(url=embed_data["thumbnail"])

            # Set footer
            if "footer" in embed_data:
                embed.set_footer(text=embed_data["footer"])

            # Set author
            if "author" in embed_data:
                author = embed_data["author"]
                embed.set_author(
                    name=author.get("name", "Author"),
                    icon_url=author.get("icon_url"),
                    url=author.get("url")
                )

            # Set timestamp
            if "timestamp" in embed_data:
                # Discord.py handles ISO format timestamps
                from datetime import datetime
                if isinstance(embed_data["timestamp"], str):
                    embed.timestamp = datetime.fromisoformat(embed_data["timestamp"].replace("Z", "+00:00"))

            await ctx.send(embed=embed)

        except Exception as e:
            self.logger.error(f"Error creating embed: {e}", exc_info=True)
            await ctx.send("❌ Failed to create rich embed message.")

    async def _send_multiple_messages(self, ctx, messages: List[Dict[str, Any]]):
        """Send multiple messages in sequence."""
        for message in messages:
            if "embed" in message:
                await self._send_embed(ctx, message["embed"])
            elif "response" in message:
                await self._send_text(ctx, message["response"])
            elif "file" in message:
                await self._send_file(ctx, message["file"])
            else:
                await self._send_text(ctx, str(message))

    async def _send_file(self, ctx, file_data: Dict[str, Any]):
        """
        Send file attachment.

        File format:
        {
            "url": "https://example.com/file.pdf",
            "filename": "report.pdf",
            "description": "Optional description"
        }
        """
        try:
            url = file_data.get("url")
            filename = file_data.get("filename", "file")
            description = file_data.get("description", "")

            if not url:
                await ctx.send("❌ No file URL provided.")
                return

            # Download the file
            response = requests.get(url, timeout=30)
            response.raise_for_status()

            # Create Discord file
            file = discord.File(
                fp=response.content,
                filename=filename
            )

            await ctx.send(content=description if description else None, file=file)

        except requests.RequestException as e:
            self.logger.error(f"Error downloading file: {e}")
            await ctx.send(f"❌ Failed to download file from webhook.")
        except Exception as e:
            self.logger.error(f"Error sending file: {e}", exc_info=True)
            await ctx.send("❌ Failed to send file attachment.")

    def parse_json_response(self, response_text: str) -> Union[Dict, str]:
        """
        Parse JSON response from webhook.

        Args:
            response_text: Raw response text from webhook

        Returns:
            Parsed JSON dict or original string if not JSON
        """
        import json
        try:
            return json.loads(response_text)
        except json.JSONDecodeError:
            return response_text

    async def send_error_response(
        self,
        ctx,
        error_type: str,
        error_message: str = None,
        command_name: str = None
    ):
        """
        Send formatted error message.

        Args:
            ctx: Discord context
            error_type: Type of error (timeout, connection, validation, etc.)
            error_message: Optional detailed error message
            command_name: Command that caused the error
        """
        error_messages = {
            "timeout": "⏰ Request timed out. The operation took too long to complete.",
            "connection": "🔌 Unable to connect to the service. Please try again later.",
            "validation": "❌ Invalid input. Please check your parameters.",
            "not_found": "🔍 Resource not found. Please check your request.",
            "server_error": "🔥 Server error occurred. Please try again later.",
            "unknown": "❌ An unexpected error occurred."
        }

        message = error_messages.get(error_type, error_messages["unknown"])
        
        if error_message:
            message += f"\n**Details:** {error_message}"

        if command_name:
            message = f"**Command:** `{command_name}`\n{message}"

        await ctx.send(message)

    async def send_success_response(
        self,
        ctx,
        message: str = "✅ Command executed successfully!",
        details: Dict[str, Any] = None
    ):
        """
        Send formatted success message.

        Args:
            ctx: Discord context
            message: Success message
            details: Optional additional details to display
        """
        if details:
            embed = discord.Embed(
                title="✅ Success",
                description=message,
                color=0x00ff00
            )
            
            for key, value in details.items():
                embed.add_field(
                    name=key,
                    value=str(value),
                    inline=False
                )
            
            await ctx.send(embed=embed)
        else:
            await ctx.send(message)
