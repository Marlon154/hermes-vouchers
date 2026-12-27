# 0013: What is left out

Date: 2026-12-27 · Status: Accepted

## Situation

VoucherVault has more features than this plugin needs, and Hermes already has some of them.

## Decision

Extra features for the first version are live camera scanning and offline access. Left out are:

| Left out | Why |
|---|---|
| Users, sharing, single sign-on | Hermes has the login. Everyone who can log in shares one collection |
| Own notification service | Hermes cron delivers to every channel Hermes knows |
| Statistics for Home Assistant | Not wanted now |
| HEIC photos | Phones convert them on upload, and browsers cannot show them |
| Translated server errors | Few messages, rarely seen. They are in English |
| Import from VoucherVault or version 1.0.0 | No data to import |

The plugin changes nothing in Hermes itself, its environment, or the reverse proxy.

## Consequences

People who need separate collections can use separate Hermes profiles.
