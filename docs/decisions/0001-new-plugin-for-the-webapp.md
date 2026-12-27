# 0001: A new plugin for the Webapp

Date: 2026-12-27 · Status: Accepted

## Situation

A plugin `vouchers` 1.0.0 existed on a private Hermes installation. Its page was a tab in the Hermes dashboard. Its code
was not available in this repository, and its database was empty.

Hermes has two web interfaces. The dashboard (port 9119) is deprecated and will be removed. The Webapp (served by the
gateway, port 9120 by default) replaces it, and uses the same plugin interface as Hermes Desktop. A dashboard tab never
appears in the Webapp.

## Decision

Write a new plugin in this repository, with its page in `desktop/plugin.js` for the Webapp and Hermes Desktop. Keep the
name `vouchers` and start at version 2.0.0.

## Consequences

- One page works in the Webapp and in Hermes Desktop, on phone and computer.
- The page has its own switch in Hermes, which is off after installation. The README has to say so clearly.
- Both versions cannot be installed at the same time.
- There is no data migration. A database of 1.0.0 with items would need one.

## Rejected

- **Dashboard tab.** It would stop working when Hermes removes the dashboard.
- **Both pages.** Twice the work for an interface that is going away.
- **Separate web application, like VoucherVault.** It would need its own login, port and reverse proxy rules.
