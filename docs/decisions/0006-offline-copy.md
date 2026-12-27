# 0006: Offline copy

Date: 2026-12-27 · Status: Accepted

## Situation

Shops often have no reception. The Webapp needs a connection, and a plugin cannot change its service worker.

Hermes serves static plugin files at `/dashboard-plugins/vouchers/…`, without a login. A service worker may control the
directory it is served from.

## Decision

A separate, very small page at `/dashboard-plugins/vouchers/offline/index.html`, with its own service worker.

- The user turns it on for each device. It is off by default.
- The Vouchers page, which is logged in, fetches the data and stores it in the browser's Cache Storage. The offline page
  only reads from there.
- The copy contains active items that have not expired, with drawn barcodes, and a reduced photo for type `other`.
- PINs are only included if the user ticks a box.
- The server sets an end 7 days ahead. Every visit to the Vouchers page renews it. After the end, the offline page deletes
  the copy.
- Turning it off deletes data and service worker.

## Consequences

- The page without data is public, but shows nothing by itself.
- The copy is not encrypted beyond what the device does. The page says so before the user turns it on.
- The 7-day limit protects against forgotten devices. It does not stop someone who has the unlocked device, because the
  copy is only deleted when the page is opened.
- Changes made by chat reach the copy only at the next visit to the Vouchers page.
- Needs HTTPS. Does not exist in Hermes Desktop.
- Tested with Chromium. On iPhones, home-screen pages may have separate storage from Safari, and Safari may delete data
  of sites that are not used. This has not been tested.

## Rejected

- **On by default.** Codes are worth money. They should not be on a device without the user's decision.
- **Encryption with a password.** One more password at the checkout, for data the device lock already protects.
- **Offline changes, such as recording payments.** They would need conflict handling. A payment can be recorded later.
