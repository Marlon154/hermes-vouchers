# 0007: Data model

Date: 2026-12-27 · Status: Accepted

## Situation

Tools, API, reminders and backups use the same data. Hermes may run several of them at the same time, in different
processes.

## Decision

- One SQLite database in Hermes' directory for plugin data, used only through `core/store.py`. One connection per
  operation, and every write in an immediate transaction.
- Codes are text. Numbers are refused.
- Money is whole cents. Amounts with more than two decimals are refused.
- A gift card's balance is the sum of its transactions and is not stored. The opening balance is a transaction too.
- One table for all four kinds. A gift card cannot become another kind, or the other way round.
- The schema version is in `PRAGMA user_version`. A newer schema than the plugin knows is an error.
- Photos are files with random names. The type is taken from the content, not from the name. The same file is stored once
  per item.

## Consequences

- `0012` stays `0012`, 0.1 + 0.2 is 0.30, and a balance can always be explained.
- Going back to an older plugin version may need a restored backup.
- Hermes' helper for plugin databases is not used, because it is written for one shared connection.

## Rejected

- **Storing the balance.** Two sources for one number, which will differ one day.
- **One table per kind.** The kinds share almost all fields.
- **Files in the database.** Every backup would contain every photo again.
