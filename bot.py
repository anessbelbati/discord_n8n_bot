"""
Discord n8n Bot - Main Entry Point
Launch script for the modular Discord bot with dynamic command creation.
"""

import os
import sys
from pathlib import Path

# Add the bot directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "bot"))

# Import and run the bot
from bot.bot import main

if __name__ == "__main__":
    main()
