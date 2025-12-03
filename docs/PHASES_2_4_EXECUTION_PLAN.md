# Phases 2–4 Execution Plan (CI/CD skipped)

This document details the concrete tasks, deliverables, and acceptance criteria for Phases 2–4. Phase 1 (CI/CD) is intentionally skipped.

## Guiding Principles
- Single Responsibility: each function/module does one clear job.
- Separation of Concerns: UI, logic, and data handling live in separate layers.
- Avoid Hardcoding: all configs via environment variables or configuration files.
- Explicit, Defensive Code: validate external inputs, handle edge cases gracefully.
- Minimalism: keep implementations lean, expressive, and testable.
- No Magic: prefer readable and predictable behavior.
- Prefer Iterative over Recursive where applicable.
- Optimize I/O and CPU: avoid N+1 queries and redundant loops.
- No Global State: use clean dependency injection and scoped configuration.
- Max 15–20 LOC per function; split helpers when needed.
- Tests should run like real usage; avoid fake data just to pass tests.

## Phase 2 — Logging & Monitoring

### Objectives
- Standardize structured logging across the codebase.
- Instrument metrics for key actions and latencies.
- Provide Prometheus and Grafana configurations for observability.

### Tasks
- Introduce centralized logging configuration:
  - Add `bot/logging_config.py` or `logging.yaml` with JSON or key-value formatting.
  - Parameters: `LOG_LEVEL`, `LOG_FORMAT`, `LOG_JSON` (boolean), `LOG_SAMPLING_RATE`.
  - Initialize logging in `bot.py` or `start_bot.py` before any other imports that log.
- Standardize logger usage:
  - Use `logging.getLogger(__name__)` in all modules.
  - Ensure consistent fields: timestamp, level, logger, message, correlation id.
- Correlation IDs and context:
  - Generate a `correlation_id` per Discord interaction/command.
  - Propagate `correlation_id` through n8n client requests and responses.
- Sensitive data handling:
  - Scrub secrets/PII from logs by default (tokens, webhook secrets, emails).
  - Provide an allowlist for fields permitted in debug logs.
- Metrics instrumentation (Prometheus):
  - Add `prometheus_client` exposition: `METRICS_ENABLED` and `METRICS_PORT`.
  - Counters:
    - `discord_command_total{command, status}` — increments on command invocations.
    - `bot_errors_total{error_type}` — increments on handled errors.
  - Histograms:
    - `n8n_request_latency_seconds{endpoint}` — observe n8n call latencies.
  - Gauges (optional):
    - `rate_limit_active{scope}` — current active rate limits by scope.
- Prometheus + Grafana setup:
  - Add `monitoring/prometheus.yml` scraping the metrics endpoint (config-driven).
  - Add `monitoring/grafana/dashboards/bot.json` visualizing counters/histograms.
- Documentation:
  - Update `docs/setup-guide.md` with logging flags and metrics endpoints.

### Deliverables
- Central logging configuration file and init wiring.
- Metrics endpoint or push-integration enabled and documented.
- Prometheus configuration and Grafana dashboard JSON.

### Acceptance Criteria
- All modules use standardized logging with correlation IDs.
- Metrics counters/histograms report during command use and n8n calls.
- Grafana dashboard displays live metrics using the Prometheus scrape config.

## Phase 3 — Test Coverage & Quality

### Objectives
- Strengthen unit coverage for critical modules (n8n client, visualization stack).
- Add integration tests that mimic real usage via containers and HTTP.

### Tasks
- Unit tests (no fake data that only makes tests pass):
  - `bot/n8n_client.py`:
    - Validate SSRF protections (reject private/loopback addresses unless allowed).
    - Test timeouts, retries/backoff, error handling, and response validation.
    - Exercise payload creation and header handling with real HTTP against a test service.
  - Visualization stack:
    - `bot/visualizer.py`, `bot/workflow_view.py`, `bot/visualization_view.py` — verify generated content (embeds/HTML) for representative inputs.
  - Diagram generators:
    - `bot/plotly_workflow_generator.py`, `bot/workflow_diagram_generator.py` — assert structural properties of outputs (keys, types, essential fields).
- Integration tests (compose-driven):
  - Use `docker-compose.test.yml` to run `bot-test` + `mock-n8n` (a minimal HTTP service).
  - End-to-end flows:
    - Admin command lifecycle: create → validate → list → remove.
    - Interactive builder and command invocation end-to-end.
    - Rate limiting behaviors per user/guild/channel under configurable thresholds.
    - Webhook roundtrip with n8n response formatting (embeds, files, multi-message).
- Coverage improvement:
  - Track module-level coverage and raise overall threshold progressively.
  - Update `tests/README.md` with current test counts and coverage.

### Deliverables
- Additional tests under `tests/` covering the above modules and flows.
- Compose-based integration runs using `docker-compose.test.yml` locally.
- Updated `tests/README.md` reflecting accurate counts and coverage.

### Acceptance Criteria
- Tests exercise real HTTP and realistic command flows (no artificial passthroughs).
- Coverage increases meaningfully for `bot/` and `cogs/` modules.
- Integration suite passes reliably with container orchestration.

## Phase 4 — Deployment & Roadmap Features

### Objectives
- Finalize deployment profiles and complete roadmap features.
- Remove transitional artifacts and align documentation.

### Tasks
- Nginx profile:
  - Provide `nginx.conf` aligned with compose profile (reverse proxy, rate limiting optional).
  - Or remove Nginx profile references from `docker-compose.yml` if not required.
- Commands:
  - `!version`: pull from `BOT_VERSION` env or package metadata; display semver.
  - `!uptime`: track process start in `bot.py` and compute on demand.
- Rate limiting enhancements:
  - Implement configurable limits per user/guild/channel via environment variables:
    - `RATE_LIMIT_USER`, `RATE_LIMIT_GUILD`, `RATE_LIMIT_CHANNEL`, `RATE_LIMIT_WINDOW_SECONDS`.
  - Use sliding-window or token-bucket to avoid bursty failures.
  - Persist minimal state in-memory or via configured store; avoid global mutable state.
- Command aliases:
  - Add alias support in `bot/command_config.py` and help output.
  - Ensure permissions and analytics capture canonical command names.
- Transitional artifact cleanup:
  - Remove `cogs/n8n_setup.py.backup` and legacy visualize scripts if superseded.
- Documentation alignment:
  - Update `README.md` and `docs/n8n-endpoints.md` to reflect final command set and configurations.

### Deliverables
- Working deployment stack with either a valid `nginx.conf` or a simplified profile.
- New commands (`!version`, `!uptime`) and alias support implemented and documented.
- Cleaned repository free of outdated transitional files.

### Acceptance Criteria
- Deployment via compose starts cleanly with no missing configs.
- Rate limiter respects configured thresholds and does not degrade UX.
- Aliases function transparently with permissions and help.

## Parameters (Environment Variables)
- `LOG_LEVEL`, `LOG_FORMAT`, `LOG_JSON`, `LOG_SAMPLING_RATE`
- `METRICS_ENABLED`, `METRICS_PORT`
- `PROMETHEUS_SCRAPE_INTERVAL` (used in `prometheus.yml`)
- `BOT_VERSION`, `BOT_START_TIME` (set at boot)
- `RATE_LIMIT_USER`, `RATE_LIMIT_GUILD`, `RATE_LIMIT_CHANNEL`, `RATE_LIMIT_WINDOW_SECONDS`
- `ALLOWED_N8N_HOSTS` (hostname allowlist for outbound calls)

## Risks & Mitigations
- Flaky integration runs: use health checks and backoff in compose tests.
- Excessive logging volume: support sampling and level control via env.
- Sensitive data exposure: scrub logs by default; enforce redaction middleware.
- Coverage regression: stage threshold increases and track per-module coverage.

---

Owner can execute this plan iteratively; each subtask should result in visible logs, metrics, tests, or deployment behavior without relying on mock data purely to pass tests.
