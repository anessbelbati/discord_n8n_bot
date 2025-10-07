# 🎉 YOUR BOT IS RUNNING!

## ✅ Status: Bot is ONLINE and Connected

Your Discord bot "**Zelipt Bot**" is now running and connected to Discord!

```
✅ Loaded cog: cogs.admin
✅ Loaded cog: cogs.examples
✅ Loaded cog: cogs.help
✅ Bot ready: Zelipt Bot
🔗 Logged in as 1424345826943303710
📊 Connected to 1 servers
```

---

## 🚀 QUICK START - Test Your Bot NOW!

### Step 1: Get Your User ID (IMPORTANT!)

You need your Discord User ID to use admin commands. Choose one method:

**Method A: Use the helper script**
```powershell
# In a NEW terminal (keep bot running), run:
python get_user_id.py
```
Then mention the bot in Discord to see your User ID.

**Method B: Manual (Faster)**
1. Open Discord → Settings → Advanced
2. Enable "Developer Mode"
3. Close settings, right-click your username anywhere
4. Click "Copy User ID"

**Your User ID will look like:** `123456789012345678` (a long number)

### Step 2: Add Your User ID to .env

Once you have your User ID, run this command (replace with YOUR actual ID):

```powershell
(Get-Content .env) -replace 'ADMIN_USER_IDS=.*', 'ADMIN_USER_IDS=YOUR_USER_ID_HERE' | Set-Content .env
```

Example:
```powershell
(Get-Content .env) -replace 'ADMIN_USER_IDS=.*', 'ADMIN_USER_IDS=274690989546389504' | Set-Content .env
```

### Step 3: Restart the Bot

Stop the bot (Ctrl+C in the terminal) and restart:
```powershell
python start_bot.py
```

---

## 🧪 TEST COMMANDS

### Test 1: Basic Commands (Anyone can use)

Go to your Discord server and type:

```
!help
```
**Expected:** Bot shows help menu with all available commands

```
!ping  
```
**Expected:** Bot responds with "Pong!" and latency

```
!hello
```
**Expected:** Bot says hello!

### Test 2: Example Commands (Anyone can use)

```
!weather London
```
**Expected:** Sends data to your n8n webhook

```
!greet Alice
```
**Expected:** Sends greeting data to n8n webhook

### Test 3: Admin Commands (Only after adding your User ID!)

```
!addcommand test https://n8n.zelipt.me/webhook/cbf630d0-2a9d-4b6f-83de-31a5b383647f
```
**Expected:** Creates a new custom command called "test"

```
!listcommands
```
**Expected:** Shows all custom commands you've created

```
!test
```
**Expected:** Executes your custom command!

```
!removecommand test
```
**Expected:** Removes the "test" command

---

## 🔧 Bot Invite Link

If your bot isn't in your server yet, use this link:

```
https://discord.com/api/oauth2/authorize?client_id=1424345826943303710&permissions=8&scope=bot
```

---

## 📊 Monitor Bot Activity

### View Real-time Logs

In a new PowerShell terminal:
```powershell
Get-Content -Path "logs\bot.log" -Wait
```

### Check Last 20 Log Lines
```powershell
Get-Content -Path "logs\bot.log" -Tail 20
```

### Filter for Errors
```powershell
Select-String -Path "logs\bot.log" -Pattern "ERROR"
```

---

## 🎮 Example Test Session

Here's what a successful test looks like:

```
YOU:  !help
BOT:  [Shows detailed help menu]

YOU:  !ping
BOT:  🏓 Pong! Latency: 45ms

YOU:  !hello
BOT:  👋 Hello there!

YOU:  !weather Tokyo
BOT:  ✅ Weather data sent to n8n
      [n8n receives: {"command": "weather", "user_id": "...", "location": "Tokyo"}]

YOU:  !addcommand greet https://n8n.zelipt.me/webhook/...
BOT:  ✅ Command `greet` created successfully!

YOU:  !greet
BOT:  [Executes your custom command, sends to n8n]

YOU:  !listcommands
BOT:  📋 Custom Commands:
      • greet
      
YOU:  !removecommand greet
BOT:  ✅ Command `greet` removed
```

---

## ❓ Troubleshooting

### Bot doesn't respond to commands

1. **Check bot has "Read Messages" permission** in the channel
2. **Verify command prefix** - default is `!`
3. **Check bot is online** (green dot in Discord)
4. **Look at logs** for errors:
   ```powershell
   Get-Content logs\bot.log -Tail 50
   ```

### "You don't have permission" error

- You forgot to add your User ID to `ADMIN_USER_IDS` in `.env`
- Or you didn't restart the bot after adding it

### Bot goes offline immediately

- Check logs: `Get-Content logs\bot.log`
- Verify `.env` has correct `BOT_TOKEN`
- Check internet connection

### n8n webhook not receiving data

1. **Verify webhook URL** in `.env` is correct
2. **Check n8n workflow is active**
3. **Test webhook manually:**
   ```powershell
   $body = '{"test":"data"}' 
   Invoke-RestMethod -Uri "https://n8n.zelipt.me/webhook/..." -Method Post -Body $body -ContentType "application/json"
   ```
4. **Check n8n execution logs**

---

## 🎯 What to Try Next

1. **Create your first command:**
   ```
   !addcommand hello https://n8n.zelipt.me/webhook/cbf630d0-2a9d-4b6f-83de-31a5b383647f
   ```

2. **Test it:**
   ```
   !hello
   ```

3. **Check n8n** to see if webhook was called

4. **Create a command with parameters:**
   ```
   !addcommand weather https://n8n.zelipt.me/webhook/cbf630d0-2a9d-4b6f-83de-31a5b383647f location
   ```

5. **Use it:**
   ```
   !weather London
   ```

6. **Create a backup:**
   ```
   !backup
   ```

---

## 📞 Current Bot Info

- **Bot Name:** Zelipt Bot
- **Bot ID:** 1424345826943303710
- **Command Prefix:** `!`
- **Log Level:** DEBUG (very verbose)
- **n8n Webhook:** https://n8n.zelipt.me/webhook/cbf630d0-2a9d-4b6f-83de-31a5b383647f

---

## ✅ Checklist

- [ ] Bot is running (you see "Bot ready" message)
- [ ] Bot is in your Discord server
- [ ] You have your Discord User ID
- [ ] User ID is added to `.env` as `ADMIN_USER_IDS`
- [ ] Bot restarted after adding User ID
- [ ] Test `!help` command works
- [ ] Test `!ping` command works
- [ ] Test admin commands work (create/list/remove)
- [ ] n8n receives webhook data

---

## 🎉 SUCCESS = Green Checkmarks Above!

**Your bot is LIVE and READY!** Start testing in Discord! 🚀

Bot logs location: `logs/bot.log`  
Keep the terminal open to see real-time activity.

**To stop bot:** Press `Ctrl+C` in the terminal
