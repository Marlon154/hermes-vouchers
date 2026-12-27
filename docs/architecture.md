# Architecture

## Overview

```
 Phone / browser                          Hermes gateway
┌───────────────────────────┐           ┌──────────────────────────────────────────────┐
│ Vouchers page             │ ctx.rest  │ dashboard/plugin_api.py                      │
│ desktop/plugin.js         ├──────────►│   /api/plugins/vouchers/…                    │
│   │ writes                │           │            │                                 │
│   ▼                       │  Chat     │ tools.py ──┤     ┌───────────────────────┐   │
│ Cache Storage             │ ─────────►│ voucher_*  ├────►│ core/                 │   │
│   ▲ reads                 │           │            │     │  store.py   SQLite    │   │
│   │                       │  Reminder │ cli.py ────┘     │  codes.py   zxing-cpp │   │
│ Offline page              │ ◄─────────│ hermes vouchers  │  daily.py   reminders │   │
│ dashboard/offline/        │           │ daily (cron)     │             backups   │   │
└───────────────────────────┘           └──────────────────┴───────────────────────┴───┘
```

Three entry points, one core. The tools, the API and the command line contain no rules of their own: they translate
between their caller and `core/`, which validates everything.

| File | Task |
|---|---|
| `plugin.yaml`, `pyproject.toml` | Manifest, settings, Python dependency |
| `__init__.py` | Registers tools, command and skill |
| `core/store.py` | Items, transactions, files, validation, migrations |
| `core/codes.py` | Reading and drawing barcodes |
| `core/daily.py` | Which reminders are due, their text, backups |
| `host.py` | The only run-time access to Hermes: data directory, time zone, language |
| `schemas.py`, `tools.py` | Agent tools |
| `cli.py` | `hermes vouchers daily` and `hermes vouchers setup` |
| `dashboard/plugin_api.py` | HTTP API |
| `dashboard/offline/` | Offline page and its service worker |
| `desktop/plugin.js` | Page in the Webapp and Hermes Desktop |
| `skills/vouchers/SKILL.md` | Instructions for the agent |

`core/` does not import Hermes, and Hermes does not know about `core/`. That is why most tests need no Hermes.

`plugin_api.py` is special: Hermes loads it alone, by its path. It therefore imports the plugin directory itself as the
package `hermes_vouchers_api`, and drops modules of an older version first.

## Data model

| Table | Content |
|---|---|
| `items` | One row per voucher, coupon, gift card or loyalty card |
| `transactions` | Opening balance, payments, top-ups and corrections of gift cards, in signed cents |
| `files` | Name, type, size and SHA-256 of each stored file |
| `reminders` | Which reminder was sent for which expiry date |

Rules that must hold:

- **Codes are text.** `0012` and `12` are different. A JSON number is refused, because its zeros are already lost.
- **Money is whole cents.** Amounts are parsed from text. `1.234` is refused, because it could mean two things.
- **A gift card's balance is never stored.** It is the sum of its transactions, and it cannot become negative.
- **A barcode is only drawn if scanning it returns exactly the stored code.** Otherwise the type is `other` and the item
  shows its photo.
- **Item ids are never reused**, so an old chat message cannot point to a different item.

`PRAGMA user_version` holds the schema version. To change the schema, append a tuple of statements to `MIGRATIONS` in
`core/store.py`. Never edit a released one.

## API

All paths are below `/api/plugins/vouchers` and need a Hermes login. Errors are `{"detail": "text for the user"}` with
status 400 or 404.

| Request | Purpose |
|---|---|
| `GET /items?q=&kind=&status=` | Masked list. `status=all` for every status |
| `POST /items` | Add |
| `GET /items/{id}` | One item with full code, barcode as SVG, transactions, files |
| `PATCH /items/{id}` | Change the given fields |
| `DELETE /items/{id}` | Delete with files |
| `GET /items/{id}/pin` | The PIN |
| `POST /items/{id}/transactions` | `{"type": "payment", "amount": "12.50", "note": ""}` |
| `POST /items/{id}/files` | Upload, multipart field `file` |
| `GET /files/{id}` | File as a data URL |
| `DELETE /files/{id}` | Delete a file |
| `POST /scan?live=` | Decode a photo or camera frame, multipart field `file`. Stores nothing |
| `GET /offline?include_pins=` | Content of the offline copy |

Fields of an item: `kind`, `name`, `merchant`, `code`, `code_type`, `pin`, `value`, `currency`, `discount`,
`expires_on`, `notes`, `status`. Unknown fields are refused.

## Agent tools

| Tool | Purpose |
|---|---|
| `voucher_list` | Masked list with search and filters |
| `voucher_get` | One item. The PIN only with `reveal_pin` |
| `voucher_add` | Preview first, saves only with `confirmed: true` |
| `voucher_update` | Change fields or status, add a photo |
| `voucher_transaction` | Payment, top-up, correction |
| `voucher_scan_photo` | Decode the barcodes in a photo |
| `voucher_show_code` | Barcode as a picture for the chat |

Every tool returns JSON, also for errors: `{"error": "…"}`.

## How a scan works

1. The browser sends a camera frame of at most 1280 pixels width, waits for the answer, and sends the next one.
2. The server decodes it. For each barcode, it draws the same code again, reads the drawing, and compares the bytes and
   the symbology marker with the original.
3. If they are equal, the code gets its type, such as `ean13`. If not, it becomes `other`.
4. The page accepts a code after two equal answers in a row and shows it in the form.
5. For `other`, the frame itself is saved as the item's photo.

## How the offline copy works

The Vouchers page fetches `/offline` with the user's login and stores the answer in the browser's Cache Storage. The
offline page is a separate static page. Its service worker keeps the page's own files, and the page reads the vouchers
from Cache Storage. It never asks the server for data, so it needs no login.
