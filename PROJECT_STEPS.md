# Project Action Steps

This document outlines the concrete steps to complete, harden, and ship the `discord_n8n_bot` project. It is prioritized, outcome-focused, and includes commands to validate each stage.

## Purpose
- Deliver a stable bot with intuitive command creation (UI-driven), secure n8n integration, and strong observability.

## Prerequisites
- Configure environment via `.env` or host environment:
  - `BOT_TOKEN`, `N8N_BASE_URL`, `N8N_API_KEY`
  - Optional: `ALLOWED_GUILD_IDS`, `ADMIN_ROLE_IDS`, `ALLOW_LOCAL_WEBHOOKS`, backup/retention settings
- Verify Python and dependencies are installed: `pip install -r requirements-dev.txt`
- Ensure Discord application intents and bot permissions are correctly set in the Discord Developer Portal.

## High-Priority Steps (Enable UI Builder)
- Enable interactive builder for command creation
  - In `cogs/interactive_builder.py`, add the decorator to expose the menu:
    - Add `@commands.command(name="buildcommand")` above `build_command`
  - Confirm `async def setup(bot): await bot.add_cog(InteractiveBuilder(bot))` exists
  - Start bot and verify `!buildcommand` displays the UI
- Validate form and data flow
  - Confirm buttons/modal from `bot/modal_forms.py` function: Simple, Single Param, Multi Param, File Upload, Async
  - Ensure `CommandTypeSelectView` collects values and passes to `_create_*` methods
- Generate commands end-to-end
  - Use `!buildcommand` to create a sample command (each type) and verify the cog loads without restart
  - Confirm command files are created in `cogs/` and templates render correctly from `templates/*.template`

## Medium-Priority Steps (Harden and Unify)
- Improve error logging (replace silent catches)
  - In `cogs/n8n_setup.py` and `bot/workflow_view.py`, replace `except: pass` with logging using `logger.warning(...)` or `logger.error(...)`
  - Ensure user-facing messages remain graceful when message edits/deletes fail
- Align admin text commands with UI builder
  - Prefer the builder workflow; keep admin text commands for power users
  - Document the recommended path and deprecate older flows once the builder is stable
- Cover remaining lines in key modules
  - Add tests for edge cases in `bot/config.py`, `bot/permissions.py`, `bot/response_handler.py` (e.g., invalid inputs, denied precedence, embed fallbacks)

## Operational Steps (Security, Backup, Permissions)
- Review permissions
  - Use `cogs/permissions.py` to set role/user/channel access for sensitive commands
  - Confirm denied rules override allowed rules
- Configure backups
  - Use `!exportcommands` to snapshot `data/custom_commands.json`
  - Use `!cleanupbackups` with retention from config or a specified `days` value
- Validate webhook safety
  - Use `InputValidator.validate_webhook_url` protections (scheme/host/port) and set `ALLOW_LOCAL_WEBHOOKS` judiciously

## Validation Steps (Run and Test)
- Run unit and integration tests
  - `pytest -q`
  - Confirm coverage ≥ 70% (current ~87%) and zero failures
- Local run and manual checks
  - Start: `python start_bot.py`
  - In Discord:
    - `!buildcommand` → create one command per type
    - Execute new commands and verify webhook responses (simple text, embeds, files, async status)
    - Check permissions behavior with different roles/users/channels

## Release Checklist
- Configuration
  - `.env` present and validated by `BotConfig` at startup
  - Guild and role ids configured for production server
- Observability
  - Logging level set via config (`LOG_LEVEL`)
  - Admin actions logged (`log_admin_action`) for audits
- Functionality
  - Interactive builder verified
  - n8n client connectivity tested (`N8nClient.test_connection()`)
  - Backups and retention policies working
- Final test run
  - `pytest -q` passes
  - Smoke-test commands in production-like Discord server

## Risks & Mitigations
- UI/Interaction changes can fail silently on edited/deleted messages
  - Mitigation: log exceptions; use ephemeral followups; avoid bare `except`
- SSRF or unsafe webhook targets
  - Mitigation: rely on `InputValidator.validate_webhook_url`; restrict `ALLOW_LOCAL_WEBHOOKS`
- Rate limiting for command creation
  - Mitigation: configure `RateLimiter`; communicate limits in admin docs

## Estimated Effort
- Enable builder and verify end-to-end: 2–4 hours
- Logging hardening across views/setup: 1–2 hours
- Test gap coverage (config/permissions/response handler): 2–3 hours
- Documentation updates and deprecation notice for old flows: 1 hour

## Commands Reference
- Install dev deps: `pip install -r requirements-dev.txt`
- Run tests: `pytest -q`
- Start bot: `python start_bot.py`
- Export commands: `!exportcommands`
- Cleanup backups: `!cleanupbackups`
- Open builder: `!buildcommand`

## Acceptance Criteria
- Builder fully usable to create all command types
- All commands generated load without restart and execute against n8n
- Tests pass with maintained or improved coverage
- Logging captures actionable diagnostics without noisy false positives

