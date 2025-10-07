"""
Simple startup script for Discord n8n Bot
"""
import sys
import asyncio
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
env_file = project_root / ".env"
if env_file.exists():
    print(f"📄 Loading configuration from: {env_file}")
    load_dotenv(env_file)
else:
    print(f"⚠️  Warning: .env file not found at {env_file}")
    print("   Bot will use system environment variables")

# Import and run bot
from bot.bot import main

if __name__ == "__main__":
    print("🤖 Starting Discord n8n Bot...")
    print("📁 Project root:", project_root)
    print("=" * 50)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting bot: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
