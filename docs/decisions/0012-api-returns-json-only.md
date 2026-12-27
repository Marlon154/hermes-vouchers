# 0012: The API returns JSON only

Date: 2026-12-27 · Status: Accepted

## Situation

A plugin page reaches its API through `ctx.rest`, which adds the login and expects JSON. An `<img>` tag cannot add a login
when Hermes uses tokens, as in Hermes Desktop.

## Decision

Files are returned as data URLs inside JSON, and barcodes as SVG text. The page shows both as images.

## Consequences

- Photos work the same way in the Webapp and in Hermes Desktop.
- Files grow by a third on the way. With at most 10 MB per file, that is acceptable.
- Photos are loaded one by one when they are opened, not with the item.
- An SVG inside an `<img>` cannot run scripts.

## Rejected

- **A file address with a one-time key.** More code and another secret, for a small saving.
