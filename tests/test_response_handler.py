"""
Tests for Response Handler
Tests rich embed creation, file handling, and multiple message types
"""

import pytest
import discord
from unittest.mock import AsyncMock, Mock, patch
from bot.response_handler import ResponseHandler
from bot.command_config import BotEmoji


class TestResponseHandler:
    """Test the ResponseHandler class."""

    @pytest.fixture
    def handler(self):
        """Create a response handler instance."""
        return ResponseHandler()

    @pytest.fixture
    def mock_ctx(self):
        """Create a mock Discord context."""
        ctx = AsyncMock()
        ctx.send = AsyncMock()
        return ctx

    # ===== Simple Text Response Tests =====

    @pytest.mark.asyncio
    async def test_handle_string_response(self, handler, mock_ctx):
        """Test handling simple string response."""
        await handler.handle_response(mock_ctx, "Hello world")
        mock_ctx.send.assert_called_once_with("Hello world")

    @pytest.mark.asyncio
    async def test_handle_dict_with_response_field(self, handler, mock_ctx):
        """Test handling dict with 'response' field."""
        response_data = {"response": "Test message"}
        await handler.handle_response(mock_ctx, response_data)
        mock_ctx.send.assert_called_once_with("Test message")

    @pytest.mark.asyncio
    async def test_handle_long_text_splits_messages(self, handler, mock_ctx):
        """Test that long text is split into multiple messages."""
        long_text = "A" * 2500  # Exceeds 2000 char limit
        await handler._send_text(mock_ctx, long_text)
        assert mock_ctx.send.call_count >= 2

    # ===== Embed Response Tests =====

    @pytest.mark.asyncio
    async def test_handle_embed_response(self, handler, mock_ctx):
        """Test handling embed response."""
        response_data = {
            "embed": {
                "title": "Test Title",
                "description": "Test Description",
                "color": 0x00FF00
            }
        }
        await handler.handle_response(mock_ctx, response_data)
        
        # Check that an embed was sent
        assert mock_ctx.send.called
        call_args = mock_ctx.send.call_args
        assert "embed" in call_args.kwargs

    @pytest.mark.asyncio
    async def test_create_embed_with_all_fields(self, handler, mock_ctx):
        """Test creating embed with all possible fields."""
        embed_data = {
            "title": "Full Embed",
            "description": "Complete embed test",
            "color": "#FF5733",  # Hex color string
            "fields": [
                {"name": "Field 1", "value": "Value 1", "inline": True},
                {"name": "Field 2", "value": "Value 2", "inline": False}
            ],
            "image": "https://example.com/image.png",
            "thumbnail": "https://example.com/thumb.png",
            "footer": "Footer text",
            "author": {
                "name": "Author Name",
                "icon_url": "https://example.com/icon.png",
                "url": "https://example.com"
            }
        }
        
        await handler._send_embed(mock_ctx, embed_data)
        
        # Verify embed was sent
        assert mock_ctx.send.called
        sent_embed = mock_ctx.send.call_args.kwargs["embed"]
        
        assert sent_embed.title == "Full Embed"
        assert sent_embed.description == "Complete embed test"
        assert len(sent_embed.fields) == 2

    @pytest.mark.asyncio
    async def test_embed_color_conversion(self, handler, mock_ctx):
        """Test that hex color strings are converted to integers."""
        embed_data = {
            "title": "Color Test",
            "color": "#FF0000"  # Red in hex
        }
        
        await handler._send_embed(mock_ctx, embed_data)
        
        sent_embed = mock_ctx.send.call_args.kwargs["embed"]
        assert isinstance(sent_embed.color, int)

    @pytest.mark.asyncio
    async def test_embed_with_timestamp(self, handler, mock_ctx):
        """Test embed with ISO timestamp."""
        embed_data = {
            "title": "Timestamp Test",
            "timestamp": "2025-01-07T10:00:00Z"
        }
        
        await handler._send_embed(mock_ctx, embed_data)
        
        sent_embed = mock_ctx.send.call_args.kwargs["embed"]
        assert sent_embed.timestamp is not None

    @pytest.mark.asyncio
    async def test_embed_error_handling(self, handler, mock_ctx):
        """Test that embed errors are handled gracefully."""
        invalid_embed = {
            "color": "invalid_color"  # Invalid color format
        }
        
        # Should not raise exception, should send error message
        await handler._send_embed(mock_ctx, invalid_embed)
        assert mock_ctx.send.called

    # ===== Multiple Messages Tests =====

    @pytest.mark.asyncio
    async def test_handle_multiple_messages(self, handler, mock_ctx):
        """Test handling multiple messages in sequence."""
        response_data = {
            "messages": [
                {"response": "Message 1"},
                {"response": "Message 2"},
                {"embed": {"title": "Embed Message"}}
            ]
        }
        
        await handler.handle_response(mock_ctx, response_data)
        
        # Should have sent 3 messages
        assert mock_ctx.send.call_count == 3

    # ===== File Response Tests =====

    @pytest.mark.asyncio
    async def test_handle_file_response(self, handler, mock_ctx):
        """Test handling file attachment response."""
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.content = b"file content"
            mock_response.raise_for_status = Mock()
            mock_get.return_value = mock_response
            
            response_data = {
                "file": {
                    "url": "https://example.com/file.txt",
                    "filename": "test.txt",
                    "description": "Test file"
                }
            }
            
            await handler.handle_response(mock_ctx, response_data)
            
            # Verify file was sent
            assert mock_ctx.send.called
            call_args = mock_ctx.send.call_args
            assert "file" in call_args.kwargs

    @pytest.mark.asyncio
    async def test_file_download_error_handling(self, handler, mock_ctx):
        """Test that file download errors are handled."""
        with patch('requests.get', side_effect=Exception("Download failed")):
            file_data = {
                "url": "https://example.com/file.txt",
                "filename": "test.txt"
            }
            
            await handler._send_file(mock_ctx, file_data)
            
            # Should send error message
            assert mock_ctx.send.called
            error_msg = mock_ctx.send.call_args[0][0]
            assert BotEmoji.ERROR in error_msg

    @pytest.mark.asyncio
    async def test_file_missing_url(self, handler, mock_ctx):
        """Test handling file response with missing URL."""
        file_data = {"filename": "test.txt"}  # No URL
        
        await handler._send_file(mock_ctx, file_data)
        
        # Should send error about missing URL
        assert mock_ctx.send.called
        error_msg = mock_ctx.send.call_args[0][0]
        assert "No file URL" in error_msg

    # ===== JSON Parsing Tests =====

    def test_parse_json_response_valid(self, handler):
        """Test parsing valid JSON response."""
        json_string = '{"key": "value"}'
        result = handler.parse_json_response(json_string)
        assert isinstance(result, dict)
        assert result["key"] == "value"

    def test_parse_json_response_invalid(self, handler):
        """Test parsing invalid JSON returns original string."""
        invalid_json = "not json"
        result = handler.parse_json_response(invalid_json)
        assert result == "not json"

    # ===== Error Response Tests =====

    @pytest.mark.asyncio
    async def test_send_timeout_error(self, handler, mock_ctx):
        """Test sending timeout error message."""
        await handler.send_error_response(
            mock_ctx,
            "timeout",
            command_name="testcommand"
        )
        
        assert mock_ctx.send.called
        error_msg = mock_ctx.send.call_args[0][0]
        assert BotEmoji.TIMEOUT in error_msg
        assert "timeout" in error_msg.lower()

    @pytest.mark.asyncio
    async def test_send_connection_error(self, handler, mock_ctx):
        """Test sending connection error message."""
        await handler.send_error_response(
            mock_ctx,
            "connection",
            command_name="testcommand"
        )
        
        assert mock_ctx.send.called
        error_msg = mock_ctx.send.call_args[0][0]
        assert BotEmoji.DISCONNECT in error_msg

    @pytest.mark.asyncio
    async def test_send_validation_error(self, handler, mock_ctx):
        """Test sending validation error message."""
        await handler.send_error_response(
            mock_ctx,
            "validation",
            error_message="Invalid parameter",
            command_name="testcommand"
        )
        
        assert mock_ctx.send.called
        error_msg = mock_ctx.send.call_args[0][0]
        assert BotEmoji.ERROR in error_msg
        assert "Invalid parameter" in error_msg

    @pytest.mark.asyncio
    async def test_send_unknown_error_type(self, handler, mock_ctx):
        """Test sending error with unknown type falls back to generic."""
        await handler.send_error_response(
            mock_ctx,
            "nonexistent_error_type"
        )
        
        assert mock_ctx.send.called
        error_msg = mock_ctx.send.call_args[0][0]
        assert BotEmoji.ERROR in error_msg

    # ===== Success Response Tests =====

    @pytest.mark.asyncio
    async def test_send_simple_success(self, handler, mock_ctx):
        """Test sending simple success message."""
        await handler.send_success_response(
            mock_ctx,
            "Operation completed!"
        )
        
        assert mock_ctx.send.called
        msg = mock_ctx.send.call_args[0][0]
        assert "Operation completed!" in msg

    @pytest.mark.asyncio
    async def test_send_success_with_details(self, handler, mock_ctx):
        """Test sending success message with details embed."""
        await handler.send_success_response(
            mock_ctx,
            "Data processed",
            details={"Records": 100, "Duration": "5 seconds"}
        )
        
        assert mock_ctx.send.called
        # Should send an embed
        call_args = mock_ctx.send.call_args
        assert "embed" in call_args.kwargs

    # ===== Fallback Behavior Tests =====

    @pytest.mark.asyncio
    async def test_handle_unknown_dict_format(self, handler, mock_ctx):
        """Test handling dict with no recognized fields."""
        unknown_data = {"unknown_field": "value"}
        
        await handler.handle_response(mock_ctx, unknown_data)
        
        # Should send formatted as JSON
        assert mock_ctx.send.called
        msg = mock_ctx.send.call_args[0][0]
        assert "```json" in msg

    @pytest.mark.asyncio
    async def test_handle_none_response(self, handler, mock_ctx):
        """Test handling None as response."""
        await handler.handle_response(mock_ctx, None)
        
        # Should send string representation
        assert mock_ctx.send.called

    @pytest.mark.asyncio
    async def test_handle_list_response(self, handler, mock_ctx):
        """Test handling list response."""
        list_data = ["item1", "item2", "item3"]
        
        await handler.handle_response(mock_ctx, list_data)
        
        # Should convert to string and send
        assert mock_ctx.send.called


class TestResponseHandlerEdgeCases:
    """Test edge cases and error conditions."""

    @pytest.fixture
    def handler(self):
        return ResponseHandler()

    @pytest.fixture
    def mock_ctx(self):
        ctx = AsyncMock()
        ctx.send = AsyncMock()
        return ctx

    @pytest.mark.asyncio
    async def test_embed_with_empty_fields(self, handler, mock_ctx):
        """Test embed with empty fields list."""
        embed_data = {
            "title": "Test",
            "fields": []
        }
        
        await handler._send_embed(mock_ctx, embed_data)
        assert mock_ctx.send.called

    @pytest.mark.asyncio
    async def test_embed_field_without_name(self, handler, mock_ctx):
        """Test embed field with missing name uses default."""
        embed_data = {
            "title": "Test",
            "fields": [
                {"value": "Value only"}
            ]
        }
        
        await handler._send_embed(mock_ctx, embed_data)
        sent_embed = mock_ctx.send.call_args.kwargs["embed"]
        assert len(sent_embed.fields) == 1
        assert sent_embed.fields[0].name == "Field"

    @pytest.mark.asyncio
    async def test_very_long_embed_description(self, handler, mock_ctx):
        """Test embed with very long description."""
        embed_data = {
            "title": "Test",
            "description": "A" * 5000  # Exceeds Discord limit
        }
        
        # Should not crash, Discord will truncate
        await handler._send_embed(mock_ctx, embed_data)
        assert mock_ctx.send.called

    @pytest.mark.asyncio
    async def test_multiple_messages_with_errors(self, handler, mock_ctx):
        """Test multiple messages where some fail."""
        # Make the second send fail
        mock_ctx.send.side_effect = [None, Exception("Send failed"), None]
        
        response_data = {
            "messages": [
                {"response": "Message 1"},
                {"response": "Message 2"},  # This will fail
                {"response": "Message 3"}
            ]
        }
        
        # Should not crash
        await handler.handle_response(mock_ctx, response_data)

    @pytest.mark.asyncio
    async def test_file_with_very_large_download(self, handler, mock_ctx):
        """Test handling very large file download."""
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.content = b"x" * (10 * 1024 * 1024)  # 10 MB
            mock_response.raise_for_status = Mock()
            mock_get.return_value = mock_response
            
            file_data = {
                "url": "https://example.com/large.bin",
                "filename": "large.bin"
            }
            
            await handler._send_file(mock_ctx, file_data)
            assert mock_ctx.send.called
