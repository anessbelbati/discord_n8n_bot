"""
Quick Discord User ID Checker
Run this to get your Discord User ID for admin setup
"""

import os

import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

# Create a simple bot to get user info
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"\n✅ Bot is ready!")
    print(f"Bot Username: {bot.user.name}")
    print(f"Bot ID: {bot.user.id}")
    print(f"\n📋 To get YOUR user ID:")
    print(f"1. Open Discord")
    print(f'2. Go to Settings → Advanced → Enable "Developer Mode"')
    print(f"3. Right-click your username → Copy User ID")
    print(f"\n🔗 Bot Invite Link (Administrator):")
    print(
        f"https://discord.com/api/oauth2/authorize?client_id={bot.user.id}&permissions=8&scope=bot"
    )
    print(f"\n💡 Once you have your User ID, add it to .env as ADMIN_USER_IDS")
    print(f"\nPress Ctrl+C to stop the bot")


@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    # Show user IDs of people who message the bot
    if bot.user.mentioned_in(message):
        print(f"\n📨 Message from: {message.author.name}")
        print(f"   User ID: {message.author.id}")
        await message.channel.send(
            f"Hi {message.author.mention}! Your User ID is: `{message.author.id}`"
        )

    await bot.process_commands(message)


if __name__ == "__main__":
    token = os.getenv("BOT_TOKEN")
    if not token:
        print("❌ Error: BOT_TOKEN not found in .env file")
        exit(1)

    print("🚀 Starting bot to get user information...")
    print("Mention the bot in Discord to see your User ID\n")

    try:
        bot.run(token)
    except discord.LoginFailure:
        print("\n❌ Error: Invalid bot token. Please check your BOT_TOKEN in .env")
    except Exception as e:
        print(f"\n❌ Error: {e}")
