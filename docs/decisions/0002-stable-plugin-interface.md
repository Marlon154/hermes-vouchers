# 0002: Hermes' stable plugin interface

Date: 2026-12-27 · Status: Accepted

## Situation

Hermes 1.1 added a new Python SDK, `hermes_sdk`. Versions 1.0.0 and 1.0.6 do not have it. The older `register(ctx)`
function works in all of them. The Webapp and its plugin pages exist since 1.0.0.

Hermes documents which of its modules plugins may import. Other modules can change in any release.

## Decision

- Require Hermes 1.0.0 or newer.
- Use `register(ctx)`.
- Import only documented Hermes modules, and only in `host.py` (data directory, configuration) and `cli.py` (Hermes home
  directory). `core/` imports nothing from Hermes.
- Create the cron job by calling `hermes cron create`, like a user would.

## Consequences

- The plugin runs on every version that has the Webapp.
- Storage, barcodes and reminders are tested without Hermes.
- Hermes' time zone is read from the configuration, because its own clock function is not a documented import.

## Rejected

- **`hermes_sdk`.** It would exclude Hermes 1.0 without giving this plugin anything it needs.
- **Writing the cron job into Hermes' files.** Their format is internal.
