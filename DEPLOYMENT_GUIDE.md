# 🚀 Discord n8n Bot - Real Deployment Guide

## Quick Start (Your Setup)

Your bot is **READY TO TEST** with the following configuration:

### ✅ What You Have
- ✅ Discord Bot Token configured
- ✅ n8n Webhook URL configured  
- ✅ Dependencies installed
- ✅ Permissive testing configuration

### 📝 Current Configuration (.env)
```
BOT_TOKEN=MTQyNDM0NTgyNjk0MzMwMzcxMA.Gv89fj...
N8N_BASE_URL=https://n8n.zelipt.me/webhook/...
COMMAND_PREFIX=!
LOG_LEVEL=DEBUG
MAX_COMMANDS_PER_USER=999999
ALLOW_LOCAL_WEBHOOKS=true
ENABLE_FILE_UPLOADS=true
```

## 🎯 Step 1: Get Your Discord User ID

You need your Discord User ID to become an admin. Run this helper:

```powershell
python get_user_id.py
```

This will:
1. Start the bot temporarily
2. Show you the bot invite link
3. Display your User ID when you mention the bot

**Alternative way to get User ID:**
1. Open Discord → Settings → Advanced
2. Enable "Developer Mode"
3. Right-click your username → Copy User ID

## 🔧 Step 2: Add Your User ID to .env

Once you have your User ID (e.g., `123456789012345678`), add it to `.env`:

```properties
ADMIN_USER_IDS=YOUR_USER_ID_HERE
```

Or run this command (replace with your actual ID):
```powershell
(Get-Content .env) -replace 'ADMIN_USER_IDS=', 'ADMIN_USER_IDS=123456789012345678' | Set-Content .env
```

## 🤖 Step 3: Invite Bot to Your Server

Use this invite link (shown when you run `get_user_id.py`):

```
https://discord.com/api/oauth2/authorize?client_id=YOUR_BOT_ID&permissions=8&scope=bot
```

**Permissions included:**
- Administrator (for testing - very permissive as you requested!)

## 🚀 Step 4: Start the Bot

```powershell
python start_bot.py
```

**What you should see:**
```
🤖 Starting Discord n8n Bot...
📁 Project root: D:\ACTIVE-PROJECTS\discord_n8n_bot
==================================================
2025-10-07 16:30:00 [INFO] Bot starting up...
2025-10-07 16:30:01 [INFO] Logged in as YourBotName#1234
2025-10-07 16:30:01 [INFO] Bot is ready!
```

## 🧪 Step 5: Test the Bot

### Basic Commands (Available to Everyone)

In your Discord server, try:

```
!help
```
Shows all available commands

```
!ping
```
Check if bot is responsive

### Admin Commands (Only You)

Create a custom command:
```
!addcommand hello https://n8n.zelipt.me/webhook/cbf630d0-2a9d-4b6f-83de-31a5b383647f
```

Create a command with parameters:
```
!addcommand weather https://n8n.zelipt.me/webhook/cbf630d0-2a9d-4b6f-83de-31a5b383647f location city
```

List all commands:
```
!listcommands
```

Remove a command:
```
!removecommand hello
```

Create a backup:
```
!backup
```

### Test Your Custom Commands

After creating a command, use it:
```
!hello
```

For commands with parameters:
```
!weather London UK
```

## 🐛 Troubleshooting

### Bot doesn't respond
1. Check bot is online in Discord (green dot)
2. Check bot has "Read Messages" permission
3. Verify bot token in `.env` is correct
4. Check logs in `logs/` folder

### "Forbidden" or permission errors
1. Make sure your User ID is in `ADMIN_USER_IDS`
2. Invite bot with Administrator permission
3. Check bot role is above other roles in server settings

### n8n webhook errors
1. Verify n8n webhook URL is accessible
2. Check n8n workflow is activated
3. Set `ALLOW_LOCAL_WEBHOOKS=true` for testing
4. Check n8n logs for incoming webhook calls

### Bot crashes immediately
1. Check `.env` file exists and has BOT_TOKEN
2. Verify Python version is 3.8+ (`python --version`)
3. Check all dependencies installed (`pip list | findstr discord`)
4. Look at error message and logs

## 📊 Monitoring

### View Logs
```powershell
# Real-time logs
Get-Content -Path "logs\bot.log" -Wait

# View specific log level
Select-String -Path "logs\bot.log" -Pattern "ERROR"

# Last 50 lines
Get-Content -Path "logs\bot.log" -Tail 50
```

### Check Bot Status
The bot logs show:
- Command executions
- Admin actions
- Webhook calls
- Errors and warnings
- Rate limiting events

## 🔥 Quick Test Checklist

After starting the bot, verify:

- [ ] Bot shows as online (green) in Discord
- [ ] `!help` command works
- [ ] `!ping` command responds
- [ ] `!addcommand` creates a command (admin only)
- [ ] Custom command executes
- [ ] n8n webhook receives data
- [ ] `!listcommands` shows your commands
- [ ] `!removecommand` deletes commands
- [ ] `!backup` creates a backup file
- [ ] Logs are written to `logs/` folder

## 🎉 Success Indicators

You'll know it's working when:

1. **Bot is online** - Shows green status in Discord
2. **Commands respond** - `!help` and `!ping` work
3. **Admin access works** - You can create/delete commands
4. **n8n integration works** - Webhooks receive data
5. **Logs are clean** - No ERROR messages in logs

## 🛠️ Advanced Testing

### Test n8n Webhook Manually

```powershell
$body = @{
    command = "test"
    user_id = "123456789"
    parameters = @{}
} | ConvertTo-Json

Invoke-RestMethod -Uri "https://n8n.zelipt.me/webhook/cbf630d0-2a9d-4b6f-83de-31a5b383647f" -Method Post -Body $body -ContentType "application/json"
```

### Test with Multiple Users

1. Create a test Discord account
2. Invite to your server
3. Try using commands (should work for public commands, fail for admin commands)
4. Verify rate limiting works

### Load Testing

```powershell
# Run 10 commands rapidly
1..10 | ForEach-Object { 
    Write-Host "Command $_"
    # Type !ping in Discord rapidly
}
```

## 📞 Need Help?

If you encounter issues:

1. **Check logs:** `logs/bot.log`
2. **Verify configuration:** `.env` file
3. **Test components:**
   - Bot token valid?
   - n8n webhook accessible?
   - User ID correct?
4. **Run in DEBUG mode:** Already enabled in your `.env`

## 🎮 Example Test Session

```
YOU: !help
BOT: [Shows help menu with all commands]

YOU: !addcommand greet https://n8n.zelipt.me/webhook/cbf630d0-2a9d-4b6f-83de-31a5b383647f
BOT: ✅ Command `greet` created successfully!

YOU: !greet
BOT: [Sends webhook to n8n, shows response]

YOU: !listcommands
BOT: Custom Commands:
     - greet

YOU: !removecommand greet
BOT: ✅ Command `greet` removed successfully!
```

---

## 🚀 Ready to Start?

Run this now:

```powershell
# Step 1: Get your User ID
python get_user_id.py

# Step 2: Update .env with your User ID (replace 123456789 with yours)
(Get-Content .env) -replace 'ADMIN_USER_IDS=.*', 'ADMIN_USER_IDS=123456789' | Set-Content .env

# Step 3: Start the bot
python start_bot.py
```

Then test in Discord! 🎉
