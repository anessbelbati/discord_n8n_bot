# Discord n8n Bot

![Version](https://img.shields.io/badge/version-2.0-blue.svg) ![License](https://img.shields.io/badge/license-MIT-green.svg) ![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg) ![Discord.py](https://img.shields.io/badge/discord.py-2.0%2B-blue.svg)

## Overview
Discord n8n Bot connects Discord servers to n8n workflows, letting administrators create automation commands without deploying new code. Commands, permissions, analytics, and backups are managed from within Discord, so teams can ship integrations quickly and safely.

## Key Features
- **Dynamic command builder** – define or update commands interactively, including parameterised, async, and file-upload variants.
- **First-class n8n integration** – map commands to workflows, enforce webhook validation, and guard against SSRF attacks.
- **Granular permissions** – centralised allow/deny lists for roles, users, and channels with export/import helpers.
- **Operational tooling** – analytics, backups, rate limiting, and rich response handling for embeds, files, and multi-message responses.
- **Template library** – ship ready-to-use command skeletons to keep teams consistent.

## Quick Start
1. Clone the repository and install dependencies:
   ```bash
   git clone https://github.com/XE55/discord_n8n_bot.git
   cd discord_n8n_bot
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and provide your Discord bot token, n8n base URL, and other required settings.
3. Launch the bot locally:
   ```bash
   python start_bot.py
   ```
4. Use `!buildcommand` or the provided slash commands to create your first workflow-backed command.

## Running Tests
Execute the full test suite (coverage threshold 70%):
```bash
pytest
```
Individual suites can be targeted, e.g. response handling:
```bash
pytest tests/test_response_handler.py
```

## Documentation & Guides
- `QUICK_START.md` – concise setup instructions.
- `DEPLOYMENT_GUIDE.md` – Docker and production deployment notes.
- `docs/` – n8n API references and workflow export details.
- `COMMAND_CONFIG_CENTRALIZATION.md` – rationale behind the central config module.

## Contributing
Please open an issue or pull request for enhancements or bug fixes. Ensure new code is linted, covered by tests, and avoids introducing regressions in the interactive command flow.

## License
Released under the [MIT License](LICENSE).
